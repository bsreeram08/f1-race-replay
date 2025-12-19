"""
Launcher Page for F1 Race Replay

This page allows users to select a year, event, and session type
to replay an F1 race or qualifying session.
"""

from nicegui import ui, app
from typing import List, Dict, Optional
import asyncio

from ..theme import F1Theme, APP_CSS
from ..state import get_state, reset_state


class LauncherPage:
    """Session selection launcher page."""

    def __init__(self):
        self.years = list(range(2026, 2017, -1))  # 2026 down to 2018
        self.events: List[Dict] = []
        self.selected_year: Optional[int] = 2025
        self.selected_event: Optional[Dict] = None
        self.selected_session: str = 'R'
        self.loading_events: bool = False
        self.error_message: Optional[str] = None

        # UI references
        self.event_select = None
        self.loading_indicator = None

    async def load_events(self, year: int):
        """Load available events for a given year."""
        self.loading_events = True
        self.error_message = None

        if self.loading_indicator:
            self.loading_indicator.set_visibility(True)

        try:
            # Run blocking FastF1 call in thread pool
            import fastf1
            schedule = await asyncio.get_event_loop().run_in_executor(
                None, lambda: fastf1.get_event_schedule(year)
            )

            self.events = []
            for _, row in schedule.iterrows():
                if row['EventFormat'] != 'testing':
                    self.events.append({
                        'round': int(row['RoundNumber']),
                        'name': row['EventName'],
                        'country': row['Country'],
                        'location': row['Location'],
                    })

            if self.event_select:
                options = {
                    e['round']: f"R{e['round']}: {e['name']}"
                    for e in self.events
                }
                self.event_select.options = options
                self.event_select.update()

        except Exception as e:
            self.error_message = f"Failed to load events: {str(e)}"
            print(f"Error loading events: {e}")

        finally:
            self.loading_events = False
            if self.loading_indicator:
                self.loading_indicator.set_visibility(False)

    def on_year_change(self, e):
        """Handle year selection change."""
        self.selected_year = e.value
        asyncio.create_task(self.load_events(e.value))

    def on_event_change(self, e):
        """Handle event selection change."""
        round_num = e.value
        self.selected_event = next(
            (ev for ev in self.events if ev['round'] == round_num),
            None
        )

    def on_session_change(self, e):
        """Handle session type selection."""
        self.selected_session = e.value

    async def start_replay(self):
        """Navigate to the replay page with selected parameters."""
        if not self.selected_year or not self.selected_event:
            ui.notify("Please select a year and event", type='warning')
            return

        # Reset state and set parameters
        state = reset_state()
        state.year = self.selected_year
        state.round_number = self.selected_event['round']
        state.session_type = self.selected_session
        state.country = self.selected_event.get('country', '')
        state.track_name = self.selected_event.get('name', '')

        # Navigate to replay page
        ui.navigate.to(
            f"/replay/{self.selected_year}/{self.selected_event['round']}"
            f"?session={self.selected_session}"
        )

    def build(self):
        """Build the launcher page UI."""
        ui.add_css(APP_CSS)

        with ui.column().classes('w-full min-h-screen items-center justify-center p-8'):
            # Header
            with ui.column().classes('items-center mb-8'):
                ui.label('F1 RACE REPLAY').classes(
                    'text-4xl font-bold tracking-wider'
                ).style(f'color: {F1Theme.RED}')
                ui.label('Select a session to replay').classes(
                    'text-lg text-gray-400 mt-2'
                )

            # Selection card
            with ui.card().classes('glass-panel w-full max-w-md p-6'):
                # Year selection
                ui.label('Season').classes('text-sm text-gray-400 mb-1')
                year_select = ui.select(
                    options={y: str(y) for y in self.years},
                    value=self.selected_year,
                    on_change=self.on_year_change
                ).classes('w-full mb-4')

                # Event selection
                ui.label('Event').classes('text-sm text-gray-400 mb-1')
                self.event_select = ui.select(
                    options={},
                    on_change=self.on_event_change
                ).classes('w-full mb-4')

                # Loading indicator for events
                self.loading_indicator = ui.spinner('dots', size='sm').classes('ml-2')
                self.loading_indicator.set_visibility(False)

                # Session type selection
                ui.label('Session').classes('text-sm text-gray-400 mb-1')
                session_options = {
                    'R': 'Race',
                    'Q': 'Qualifying',
                    'S': 'Sprint',
                    'SQ': 'Sprint Qualifying',
                }
                ui.select(
                    options=session_options,
                    value=self.selected_session,
                    on_change=self.on_session_change
                ).classes('w-full mb-6')

                # Start button
                ui.button(
                    'Start Replay',
                    on_click=self.start_replay
                ).classes('w-full f1-button py-3 text-lg')

            # Info text
            with ui.row().classes('mt-8 gap-4 text-sm text-gray-500'):
                ui.label('Data provided by FastF1')
                ui.label('|')
                ui.link('GitHub', 'https://github.com/theOehrly/Fast-F1').classes(
                    'text-gray-400 hover:text-white'
                )

        # Load initial events
        asyncio.create_task(self.load_events(self.selected_year))


def create_launcher_page():
    """Create and return the launcher page."""
    page = LauncherPage()
    page.build()
    return page
