"""
Championship Standings Component for F1 Race Replay

Displays current championship standings:
- Driver championship with points
- Constructor championship with points
- Position changes during session
"""

from nicegui import ui
from typing import Optional, List, Dict

from ..theme import F1Theme


class ChampionshipStandingsPanel:
    """Championship standings display panel."""

    def __init__(self):
        self.container = None
        self.driver_standings: List[Dict] = []
        self.constructor_standings: List[Dict] = []
        self.view_mode: str = 'drivers'  # 'drivers' or 'constructors'

    def set_driver_standings(self, standings: List[Dict]):
        """
        Set driver championship standings.

        Each entry should have:
        - position: int
        - driver: str (driver code)
        - team: str
        - points: float
        - color: tuple (R, G, B)
        """
        self.driver_standings = standings
        if self.view_mode == 'drivers':
            self._refresh()

    def set_constructor_standings(self, standings: List[Dict]):
        """
        Set constructor championship standings.

        Each entry should have:
        - position: int
        - team: str
        - points: float
        - color: tuple (R, G, B)
        """
        self.constructor_standings = standings
        if self.view_mode == 'constructors':
            self._refresh()

    def _switch_view(self, mode: str):
        """Switch between drivers and constructors view."""
        self.view_mode = mode
        self._refresh()

    def _format_points(self, points: float) -> str:
        """Format points for display."""
        if points == int(points):
            return str(int(points))
        return f'{points:.1f}'

    def _get_position_style(self, position: int) -> str:
        """Get style for position badge."""
        if position == 1:
            return f'background: linear-gradient(135deg, #FFD700, #FFA500); color: black;'
        elif position == 2:
            return f'background: linear-gradient(135deg, #C0C0C0, #A0A0A0); color: black;'
        elif position == 3:
            return f'background: linear-gradient(135deg, #CD7F32, #8B4513); color: white;'
        else:
            return f'background: rgba(255,255,255,0.1); color: white;'

    def _refresh(self):
        """Refresh the standings display."""
        if not self.container:
            return

        self.container.clear()

        with self.container:
            if self.view_mode == 'drivers':
                self._render_driver_standings()
            else:
                self._render_constructor_standings()

    def _render_driver_standings(self):
        """Render driver championship standings."""
        if not self.driver_standings:
            ui.label('No standings data').classes('text-gray-500 text-sm')
            return

        for entry in self.driver_standings[:10]:  # Top 10
            position = entry.get('position', 0)
            driver = entry.get('driver', '---')
            team = entry.get('team', '')
            points = entry.get('points', 0)
            color = entry.get('color', (255, 255, 255))

            color_str = f'rgb({color[0]}, {color[1]}, {color[2]})'

            with ui.row().classes('w-full items-center gap-2 py-1'):
                # Position badge
                ui.label(str(position)).classes(
                    'w-6 h-6 rounded text-xs font-bold flex items-center justify-center'
                ).style(self._get_position_style(position))

                # Team color indicator
                ui.element('div').classes('w-1 h-6 rounded').style(
                    f'background: {color_str}'
                )

                # Driver code
                ui.label(driver).classes('font-bold text-white w-12')

                # Points (right-aligned)
                ui.label(self._format_points(points)).classes(
                    'ml-auto text-sm font-mono text-gray-300'
                )
                ui.label('PTS').classes('text-xs text-gray-500')

    def _render_constructor_standings(self):
        """Render constructor championship standings."""
        if not self.constructor_standings:
            ui.label('No standings data').classes('text-gray-500 text-sm')
            return

        for entry in self.constructor_standings:
            position = entry.get('position', 0)
            team = entry.get('team', '---')
            points = entry.get('points', 0)
            color = entry.get('color', (255, 255, 255))

            color_str = f'rgb({color[0]}, {color[1]}, {color[2]})'

            with ui.row().classes('w-full items-center gap-2 py-1'):
                # Position badge
                ui.label(str(position)).classes(
                    'w-6 h-6 rounded text-xs font-bold flex items-center justify-center'
                ).style(self._get_position_style(position))

                # Team color bar
                ui.element('div').classes('w-1 h-6 rounded').style(
                    f'background: {color_str}'
                )

                # Team name
                ui.label(team).classes('font-bold text-white flex-grow text-sm')

                # Points
                ui.label(self._format_points(points)).classes(
                    'text-sm font-mono text-gray-300'
                )
                ui.label('PTS').classes('text-xs text-gray-500')

    def build(self) -> ui.element:
        """Build and return the championship standings panel."""
        with ui.card().classes('glass-panel p-4 w-full') as card:
            # Header with view toggle
            with ui.row().classes('w-full justify-between items-center mb-3'):
                ui.label('CHAMPIONSHIP').classes(
                    'text-xs font-bold text-gray-400 tracking-wider'
                )

                # Toggle buttons
                with ui.button_group().props('flat dense'):
                    ui.button(
                        'Drivers',
                        on_click=lambda: self._switch_view('drivers')
                    ).props('flat dense').classes(
                        'text-xs px-2'
                    ).style(
                        f'color: {F1Theme.RED if self.view_mode == "drivers" else "#666"}'
                    )
                    ui.button(
                        'Teams',
                        on_click=lambda: self._switch_view('constructors')
                    ).props('flat dense').classes(
                        'text-xs px-2'
                    ).style(
                        f'color: {F1Theme.RED if self.view_mode == "constructors" else "#666"}'
                    )

            # Standings container with scrollable area
            self.container = ui.column().classes(
                'w-full gap-1 max-h-64 overflow-y-auto'
            )
            self._refresh()

        return card
