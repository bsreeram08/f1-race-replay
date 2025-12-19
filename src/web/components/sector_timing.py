"""
Sector Timing Component for F1 Race Replay

Displays sector times with color coding:
- Purple: Overall session best
- Green: Personal best
- Yellow: Slower than personal best
- Gray: No data
"""

from nicegui import ui
from typing import Optional, Dict

from ..theme import F1Theme


class SectorTimingPanel:
    """Sector timing display for selected driver."""

    def __init__(self):
        self.driver_code: Optional[str] = None
        self.sectors: Dict[int, Dict] = {}  # {1: {time: float}, 2: {...}, 3: {...}}
        self.overall_best: Dict[int, float] = {}  # {1: time, 2: time, 3: time}
        self.personal_best: Dict[int, float] = {}
        self.container = None

    def set_driver(self, code: Optional[str]):
        """Set the driver to display sectors for."""
        self.driver_code = code
        self._refresh()

    def set_sector_data(self, sectors: Dict, overall_best: Dict, personal_best: Dict):
        """Set sector timing data."""
        self.sectors = sectors
        self.overall_best = overall_best
        self.personal_best = personal_best
        self._refresh()

    def _get_sector_status(self, sector_num: int, time: Optional[float]) -> str:
        """Determine sector status (purple, green, yellow, gray)."""
        if time is None:
            return 'gray'

        overall = self.overall_best.get(sector_num)
        personal = self.personal_best.get(sector_num)

        if overall and time <= overall:
            return 'purple'
        elif personal and time <= personal:
            return 'green'
        elif personal and time > personal:
            return 'yellow'
        else:
            return 'white'

    def _get_status_style(self, status: str) -> tuple:
        """Get CSS styles for a status."""
        styles = {
            'purple': (F1Theme.SECTOR_PURPLE, 'rgba(170, 50, 220, 0.2)'),
            'green': (F1Theme.SECTOR_GREEN, 'rgba(0, 200, 83, 0.2)'),
            'yellow': (F1Theme.SECTOR_YELLOW, 'rgba(255, 200, 0, 0.2)'),
            'white': ('#ffffff', 'rgba(255, 255, 255, 0.1)'),
            'gray': ('#666666', 'rgba(100, 100, 100, 0.2)'),
        }
        return styles.get(status, styles['gray'])

    def _format_time(self, time: Optional[float]) -> str:
        """Format sector time for display."""
        if time is None:
            return '---.---'
        return f'{time:.3f}'

    def _refresh(self):
        """Refresh the sector display."""
        if not self.container:
            return

        self.container.clear()

        with self.container:
            if not self.driver_code:
                ui.label('Select a driver').classes('text-gray-500 text-sm')
                return

            # Sector boxes
            with ui.row().classes('w-full justify-center gap-2'):
                for sector_num in [1, 2, 3]:
                    sector_data = self.sectors.get(sector_num, {})
                    time = sector_data.get('time')
                    status = self._get_sector_status(sector_num, time)
                    text_color, bg_color = self._get_status_style(status)

                    with ui.column().classes(
                        'items-center p-3 rounded-lg'
                    ).style(
                        f'background: {bg_color}; '
                        f'border: 2px solid {text_color}; '
                        f'min-width: 70px;'
                    ):
                        ui.label(f'S{sector_num}').classes('text-xs text-gray-400')
                        ui.label(self._format_time(time)).classes(
                            'text-lg font-bold font-mono'
                        ).style(f'color: {text_color}')

            # Legend
            with ui.row().classes('w-full justify-center gap-4 mt-4'):
                for label, color in [
                    ('Best', F1Theme.SECTOR_PURPLE),
                    ('PB', F1Theme.SECTOR_GREEN),
                    ('Slower', F1Theme.SECTOR_YELLOW),
                ]:
                    with ui.row().classes('items-center gap-1'):
                        ui.element('div').classes('w-3 h-3 rounded').style(
                            f'background: {color}'
                        )
                        ui.label(label).classes('text-xs text-gray-400')

    def build(self) -> ui.element:
        """Build and return the sector timing panel."""
        with ui.card().classes('glass-panel p-4 w-full') as card:
            with ui.row().classes('w-full justify-between items-center mb-3'):
                ui.label('SECTORS').classes(
                    'text-xs font-bold text-gray-400 tracking-wider'
                )
                if self.driver_code:
                    ui.label(self.driver_code).classes(
                        'text-xs font-bold text-white'
                    )

            self.container = ui.column().classes('w-full')
            self._refresh()

        return card
