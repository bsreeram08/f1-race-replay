"""
Race Replay Page for F1 Race Replay

This is the main replay page showing the track visualization,
leaderboard, telemetry, and playback controls.
"""

from nicegui import ui, app
from typing import Optional, List
import asyncio
import random

from ..theme import F1Theme
from ..state import get_state, PlaybackState
from ..track_canvas import TrackVisualization, build_track_from_session
from ..components import (
    WeatherPanel,
    DriverInfoPanel,
    TeamRadioNotification,
    RaceControlMessages,
    SectorTimingPanel,
    ChampionshipStandingsPanel,
    DriverComparisonPanel,
)


class RaceReplayPage:
    """Main race replay page with all visualization components."""

    # Funny loading messages - F1 memes and quirky texts
    LOADING_MESSAGES = {
        'init': [
            "🏎️ Warming up the engine...",
            "🔧 Tightening wheel nuts... hopefully all of them",
            "📻 'Copy, we are checking...'",
            "☕ Making coffee for the strategy team...",
            "🎮 Loading like it's a Ferrari strategy call...",
            "⏳ Buffering faster than Latifi's career...",
            "🚀 Engaging DRS on the data pipeline...",
            "💨 Inhaling that sweet race fuel aroma...",
        ],
        'metadata': [
            "📋 Reading the race script... wait, there's no script?!",
            "🗂️ Finding session data (it's always in the last place you look)",
            "🔍 Searching harder than teams search for loopholes...",
            "📡 Stealing Ferrari's strategy documents... jk, loading metadata",
            "🧠 Asking the AWS supercomputer for help...",
            "🎯 Acquiring target... I mean, session data",
            "📊 Crunching numbers like Red Bull crunches budgets",
        ],
        'track': [
            "🛤️ Drawing the track... hope you like corners!",
            "🎨 Painting kerbs... *aggressive Italian hand gestures*",
            "📐 Measuring track limits (FIA style: very loosely)",
            "🏗️ Building the track... no gravel, we're professionals",
            "🗺️ Mapping out every place Verstappen will overtake",
            "✏️ Sketching DRS zones... BEEP BEEP incoming!",
            "🎢 Designing Eau Rouge... pray for your neck",
        ],
        'telemetry': [
            "📈 Downloading driver data... VER VER VER",
            "🔢 Counting all the 'box box box' calls...",
            "💾 Loading telemetry (faster than Aston's pit stops)",
            "📻 'Get in there Lewis!'... loading his data first",
            "🏁 Processing more data than Ferrari processes strategies",
            "⚡ Fetching speeds... 'Is that Glock?!'",
            "🎮 Loading driver inputs... 'NO MICHAEL NO!'",
            "📊 Analyzing data... 'Bono my tires are gone' detected 47 times",
            "🔄 Syncing telemetry... 'Slow button on, slow button on'",
            "💿 'We are checking' intensifies...",
            "🛞 Calculating tire deg... it's called a motor race, okay?",
        ],
        'ready': [
            "✅ AND IT'S LIGHTS OUT AND AWAY WE GO!",
            "🏁 Ready! May the best strategist win (not Ferrari)",
            "🎬 Action! *Crofty voice* IT'S GO GO GO!",
            "🚦 Five lights... let's do this!",
            "✨ Vamos! Ready to relive the drama!",
            "🏆 All systems go! Unlike Ricciardo's car...",
        ],
    }

    def __init__(self, year: int, round_num: int, session_type: str = 'R'):
        self.year = year
        self.round_num = round_num
        self.session_type = session_type

        self.state = get_state()
        self.track_viz = TrackVisualization()
        self.playback_timer = None

        # UI element references
        self.track_container = None
        self.leaderboard_container = None
        self.hud_container = None
        self.playback_controls = None
        self.loading_overlay = None

        # Component instances
        self.weather_panel = WeatherPanel()
        self.driver_info_panel = DriverInfoPanel()
        self.team_radio = TeamRadioNotification()
        self.race_control = RaceControlMessages()
        self.sector_timing = SectorTimingPanel()
        self.championship_panel = ChampionshipStandingsPanel()
        self.driver_comparison = DriverComparisonPanel()

    def _get_loading_message(self, stage: str) -> str:
        """Get a random funny loading message for the given stage."""
        messages = self.LOADING_MESSAGES.get(stage, self.LOADING_MESSAGES['init'])
        return random.choice(messages)

    async def load_session_data(self):
        """Load session data in the background."""
        self.state.loading = True
        self.state.loading_message = self._get_loading_message('init')

        try:
            # Import here to avoid circular imports
            from src.f1_data import load_session_minimal, get_race_telemetry

            # Step 1: Load session metadata (fast)
            self.state.loading_message = self._get_loading_message('metadata')
            session = await asyncio.get_event_loop().run_in_executor(
                None,
                lambda: load_session_minimal(self.year, self.round_num, self.session_type)
            )

            if session is None:
                raise Exception("Failed to load session")

            self.state.session = session
            self.state.title = f"{session.event.EventName} - {session.name}"
            self.state.country = session.event.Country
            self.state.track_name = session.event.EventName

            # Step 2: Build track geometry
            self.state.loading_message = self._get_loading_message('track')
            self.state.loading_progress = 0.2
            inner, outer, drs, bounds = await asyncio.get_event_loop().run_in_executor(
                None,
                lambda: build_track_from_session(session)
            )

            self.state.track_inner = inner
            self.state.track_outer = outer
            self.state.drs_zones = drs
            self.state.track_bounds = bounds

            self.track_viz.set_track_data(inner, outer, drs)

            # Update track display with static view
            self._update_track_display()

            # Step 3: Load full telemetry (slower) - cycle through messages
            self.state.loading_message = self._get_loading_message('telemetry')
            self.state.loading_progress = 0.3

            # Start a background task to cycle telemetry messages
            message_task = asyncio.create_task(self._cycle_telemetry_messages())

            data = await asyncio.get_event_loop().run_in_executor(
                None,
                lambda: get_race_telemetry(session, self.session_type)
            )

            # Stop cycling messages
            message_task.cancel()
            try:
                await message_task
            except asyncio.CancelledError:
                pass

            if data:
                self.state.frames = data.get('frames', [])
                self.state.n_frames = len(self.state.frames)
                self.state.driver_colors = data.get('driver_colors', {})
                self.state.track_statuses = data.get('track_statuses', [])
                self.state.race_control_messages = data.get('race_control_messages', [])
                self.state.total_laps = data.get('total_laps', 0)
                self.state.drivers = list(self.state.driver_colors.keys())

                # Set up component data
                self.race_control.set_messages(self.state.race_control_messages)

                # Set up team radio if available
                team_radio_messages = data.get('team_radio', [])
                if team_radio_messages:
                    self.team_radio.set_messages(team_radio_messages)

            self.state.loading_progress = 1.0
            self.state.loading_message = self._get_loading_message('ready')

        except Exception as e:
            self.state.error_message = str(e)
            print(f"Error loading session: {e}")
            import traceback
            traceback.print_exc()

        finally:
            self.state.loading = False

    async def _cycle_telemetry_messages(self):
        """Cycle through telemetry loading messages every few seconds."""
        try:
            while True:
                await asyncio.sleep(3)  # Change message every 3 seconds
                self.state.loading_message = self._get_loading_message('telemetry')
                # Gradually increase progress
                if self.state.loading_progress < 0.9:
                    self.state.loading_progress += 0.1
        except asyncio.CancelledError:
            pass

    def _update_track_display(self):
        """Update the track SVG display."""
        if not self.track_container:
            return

        frame = self.state.current_frame()
        driver_positions = frame.get('drivers', {}) if frame else {}

        # Get track status color
        status = self.state.get_current_track_status()
        track_color = F1Theme.get_status_color(status)

        svg = self.track_viz.generate_svg(
            driver_positions=driver_positions,
            driver_colors=self.state.driver_colors,
            selected_driver=self.state.selected_driver,
            show_drs=self.state.show_drs_zones,
            track_color=track_color
        )

        # Use set_content method and update for proper rendering
        self.track_container.set_content(svg)

    def _update_leaderboard(self):
        """Update the leaderboard display."""
        if not self.leaderboard_container:
            return

        self.leaderboard_container.clear()

        positions = self.state.get_driver_positions()

        with self.leaderboard_container:
            for i, (code, pos) in enumerate(positions[:20]):
                position = i + 1
                color = self.state.driver_colors.get(code, (200, 200, 200))
                color_str = f'rgb({color[0]}, {color[1]}, {color[2]})'

                is_selected = code == self.state.selected_driver
                row_classes = 'leaderboard-row'
                if is_selected:
                    row_classes += ' selected'

                with ui.row().classes(row_classes).on(
                    'click', lambda c=code: self._select_driver(c)
                ):
                    # Position badge
                    pos_class = f'position-{position}' if position <= 3 else ''
                    ui.label(str(position)).classes(
                        f'position-badge {pos_class}'
                    ).style('background: rgba(60,60,70,0.8)' if position > 3 else '')

                    # Team color bar
                    ui.element('div').classes('team-color-bar').style(
                        f'background: {color_str}'
                    )

                    # Driver code
                    ui.label(code).classes('font-bold text-white w-12')

                    # Interval
                    interval = pos.get('interval_str', '---')
                    ui.label(interval).classes('text-gray-400 text-sm ml-auto')

    def _update_hud(self):
        """Update the HUD display."""
        if not self.hud_container:
            return

        self.hud_container.clear()

        with self.hud_container:
            with ui.row().classes('hud-overlay gap-6'):
                # Lap counter
                with ui.column().classes('hud-item items-center'):
                    ui.label('LAP').classes('hud-label')
                    lap = self.state.current_lap()
                    total = self.state.total_laps or '?'
                    ui.label(f'{lap}/{total}').classes('hud-value')

                # Time
                with ui.column().classes('hud-item items-center'):
                    ui.label('TIME').classes('hud-label')
                    time_s = self.state.current_time()
                    mins = int(time_s // 60)
                    secs = int(time_s % 60)
                    ui.label(f'{mins:02d}:{secs:02d}').classes('hud-value')

                # Speed
                with ui.column().classes('hud-item items-center'):
                    ui.label('SPEED').classes('hud-label')
                    speed = f'{self.state.playback_speed:.1f}x'
                    ui.label(speed).classes('hud-value')

                # Track status
                status = self.state.get_current_track_status()
                if status != 'GREEN' and status != '1':
                    with ui.column().classes('hud-item items-center'):
                        ui.label('STATUS').classes('hud-label')
                        status_text = {
                            '2': 'YELLOW', 'YELLOW': 'YELLOW',
                            '4': 'SC', 'SC': 'SC',
                            '5': 'RED', 'RED': 'RED',
                            '6': 'VSC', '7': 'VSC', 'VSC': 'VSC',
                        }.get(status, status)
                        ui.label(status_text).classes('hud-value').style(
                            f'color: {F1Theme.get_status_color(status)}'
                        )

    def _select_driver(self, code: str):
        """Handle driver selection."""
        if self.state.selected_driver == code:
            self.state.selected_driver = None
        else:
            self.state.selected_driver = code
        self._update_track_display()
        self._update_leaderboard()

    def _toggle_playback(self):
        """Toggle play/pause."""
        self.state.toggle_playback()

    def _set_speed(self, speed: float):
        """Set playback speed."""
        self.state.set_speed(speed)

    def _seek(self, percent: float):
        """Seek to a percentage of the replay."""
        self.state.seek_to_percent(percent)

    def _playback_tick(self):
        """Called every frame to advance playback."""
        if not self.state.loading:
            self.state.advance_frame(1/25, fps=25)  # 25 FPS
            self._update_track_display()
            self._update_leaderboard()
            self._update_hud()
            self._update_components()

    def _update_components(self):
        """Update all UI components with current frame data."""
        frame = self.state.current_frame()
        if not frame:
            return

        current_time = self.state.current_time()

        # Update team radio notifications
        self.team_radio.update(current_time)

        # Update race control messages
        self.race_control.update(current_time)

        # Update weather if available in frame
        weather = frame.get('weather')
        if weather:
            self.weather_panel.set_weather(weather)

        # Update selected driver telemetry
        if self.state.selected_driver:
            driver_data = frame.get('drivers', {}).get(self.state.selected_driver)
            if driver_data:
                color = self.state.driver_colors.get(self.state.selected_driver, (255, 255, 255))
                self.driver_info_panel.set_driver(
                    self.state.selected_driver,
                    color=color,
                    team=driver_data.get('team', '')
                )
                self.driver_info_panel.update_telemetry(driver_data)

                # Update sector timing
                self.sector_timing.set_driver(self.state.selected_driver)

    def build(self):
        """Build the race replay page UI."""
        # Team radio notifications (floating)
        self.team_radio.build()

        # Main layout
        with ui.row().classes('w-full h-screen'):
            # Left sidebar - Leaderboard + Race Control
            with ui.column().classes('w-80 h-full glass-panel p-4 gap-4'):
                ui.label('LEADERBOARD').classes(
                    'text-sm font-bold text-gray-400 tracking-wider mb-2'
                )
                self.leaderboard_container = ui.column().classes(
                    'w-full overflow-y-auto'
                ).style('max-height: 50vh')

                # Race control messages
                self.race_control.build()

            # Center - Track visualization
            with ui.column().classes('flex-grow h-full p-4'):
                # HUD overlay
                self.hud_container = ui.element('div').classes('w-full')

                # Track container
                with ui.column().classes('flex-grow w-full items-center justify-center'):
                    self.track_container = ui.html('', sanitize=False).classes(
                        'track-container w-full'
                    ).style('height: calc(100vh - 300px)')

                # Playback controls at bottom
                with ui.row().classes('w-full justify-center mt-4'):
                    self._build_playback_controls()

            # Right sidebar - Driver info, weather, sectors
            with ui.column().classes('w-80 h-full glass-panel p-4 gap-4 overflow-y-auto'):
                # Weather panel (always visible)
                self.weather_panel.build()

                # Driver info panel (shown when driver selected)
                with ui.column().classes('w-full').bind_visibility_from(
                    self.state, 'selected_driver', backward=lambda x: x is not None
                ):
                    self.driver_info_panel.build()

                    # Sector timing
                    self.sector_timing.build()

                # Championship standings (collapsible)
                with ui.expansion('STANDINGS', icon='emoji_events').classes('w-full'):
                    self.championship_panel.build()

                # Driver comparison (collapsible)
                with ui.expansion('COMPARISON', icon='compare_arrows').classes('w-full'):
                    self.driver_comparison.build()

        # Loading overlay with funny messages
        with ui.dialog() as self.loading_dialog, ui.card().classes('glass-panel p-8 text-center'):
            # F1 themed header
            ui.label('🏎️ F1 RACE REPLAY').classes('text-sm font-bold tracking-wider mb-2').style(f'color: {F1Theme.RED}')

            # The funny loading message - make it prominent!
            ui.label().bind_text_from(self.state, 'loading_message').classes(
                'text-xl font-bold text-white mb-4 min-w-80'
            )

            # Progress bar
            ui.linear_progress().bind_value_from(self.state, 'loading_progress').classes('w-80 mt-4').style(
                f'--q-linear-progress-stripe-color: {F1Theme.RED}'
            )

            # Cheeky subtitle
            ui.label('Patience... unlike Ferrari strategy').classes('text-xs text-gray-500 mt-3 italic')

        # Create playback timer (starts inactive until data is loaded)
        self.playback_timer = ui.timer(1/25, self._playback_tick, active=False)

        # Show loading dialog and start data load
        self.loading_dialog.open()
        asyncio.create_task(self._start_loading())

    async def _start_loading(self):
        """Start loading data and close dialog when done."""
        await self.load_session_data()
        self.loading_dialog.close()

        # Activate the playback timer now that data is loaded
        if self.playback_timer:
            self.playback_timer.active = True

    def _build_playback_controls(self):
        """Build the playback control bar."""
        with ui.row().classes('playback-controls'):
            # Rewind
            ui.button(icon='fast_rewind', on_click=lambda: self.state.skip_backward(10)).classes(
                'playback-button'
            )

            # Play/Pause
            play_btn = ui.button(
                icon='pause' if not self.state.paused else 'play_arrow',
                on_click=self._toggle_playback
            ).classes('playback-button active')

            # Forward
            ui.button(icon='fast_forward', on_click=lambda: self.state.skip_forward(10)).classes(
                'playback-button'
            )

            ui.separator().classes('mx-2').style('height: 30px; background: rgba(255,255,255,0.2)')

            # Speed selector
            for speed in [0.5, 1.0, 2.0, 4.0]:
                is_active = abs(self.state.playback_speed - speed) < 0.01
                ui.button(
                    f'{speed}x',
                    on_click=lambda s=speed: self._set_speed(s)
                ).classes(
                    f'speed-chip {"active" if is_active else ""}'
                ).style('background: rgba(60,60,70,0.8)' if not is_active else '')

            ui.separator().classes('mx-2').style('height: 30px; background: rgba(255,255,255,0.2)')

            # Progress slider
            ui.slider(
                min=0, max=100, step=0.1,
                on_change=lambda e: self._seek(e.value)
            ).bind_value_from(
                self.state, 'frame_index',
                backward=lambda x: (x / max(1, self.state.n_frames - 1)) * 100
            ).classes('w-48').style('color: #E10600')

def create_race_replay_page(year: int, round_num: int, session_type: str = 'R'):
    """Create and return the race replay page."""
    page = RaceReplayPage(year, round_num, session_type)
    page.build()
    return page
