"""
Driver Info Panel Component for F1 Race Replay

Displays detailed telemetry for the selected driver:
- Speed
- Gear
- Throttle/Brake bars
- DRS status
- Tyre compound
- Last lap time
"""

from nicegui import ui
from typing import Optional, Dict, Tuple

from ..theme import F1Theme


class DriverInfoPanel:
    """Detailed driver telemetry display panel."""

    def __init__(self):
        self.container = None
        self.driver_code: Optional[str] = None
        self.driver_data: Optional[Dict] = None
        self.driver_color: Tuple[int, int, int] = (255, 255, 255)
        self.team_name: str = ""

        # UI element references for updates
        self.speed_label = None
        self.gear_label = None
        self.throttle_bar = None
        self.brake_bar = None
        self.drs_label = None
        self.lap_time_label = None

    def set_driver(self, code: Optional[str], color: Tuple = None, team: str = ""):
        """Set the selected driver."""
        self.driver_code = code
        if color:
            self.driver_color = color
        self.team_name = team
        self._refresh_header()

    def update_telemetry(self, data: Optional[Dict]):
        """Update telemetry data for the driver."""
        self.driver_data = data
        self._refresh_telemetry()

    def _refresh_header(self):
        """Refresh the driver header."""
        if not self.container:
            return
        # Header is refreshed as part of full refresh

    def _refresh_telemetry(self):
        """Refresh telemetry values."""
        if not self.driver_data:
            return

        # Speed
        if self.speed_label:
            speed = self.driver_data.get('speed', 0)
            self.speed_label.text = f'{int(speed)}'

        # Gear
        if self.gear_label:
            gear = self.driver_data.get('gear', 0)
            self.gear_label.text = str(int(gear)) if gear else 'N'

        # Throttle
        if self.throttle_bar:
            throttle = self.driver_data.get('throttle', 0) / 100.0
            self.throttle_bar.value = throttle

        # Brake
        if self.brake_bar:
            brake = self.driver_data.get('brake', 0)
            # Brake can be bool or float
            if isinstance(brake, bool):
                brake = 100 if brake else 0
            self.brake_bar.value = brake / 100.0

        # DRS
        if self.drs_label:
            drs = self.driver_data.get('drs', 0)
            is_active = drs >= 10 if drs else False
            self.drs_label.text = 'OPEN' if is_active else 'CLOSED'
            self.drs_label.style(
                f'color: {F1Theme.GREEN}' if is_active else 'color: #666'
            )

        # Lap time
        if self.lap_time_label:
            lap_time = self.driver_data.get('last_lap_time_str', '---')
            self.lap_time_label.text = lap_time

    def _get_tyre_display(self, tyre: int) -> Tuple[str, str, str]:
        """Get tyre display info (name, color, icon)."""
        tyres = {
            0: ('SOFT', F1Theme.TYRE_SOFT, '🔴'),
            1: ('MEDIUM', F1Theme.TYRE_MEDIUM, '🟡'),
            2: ('HARD', F1Theme.TYRE_HARD, '⚪'),
            3: ('INTER', F1Theme.TYRE_INTER, '🟢'),
            4: ('WET', F1Theme.TYRE_WET, '🔵'),
        }
        return tyres.get(int(tyre) if tyre else 0, ('UNKNOWN', '#888', '⚫'))

    def build(self) -> ui.element:
        """Build and return the driver info panel."""
        with ui.card().classes('glass-panel p-4 w-full') as card:
            self.container = ui.column().classes('w-full gap-4')

            with self.container:
                # Header with driver code and team color
                with ui.row().classes('w-full items-center gap-3 mb-2'):
                    # Team color bar
                    color_str = f'rgb({self.driver_color[0]}, {self.driver_color[1]}, {self.driver_color[2]})'
                    ui.element('div').classes('w-1 h-12 rounded').style(
                        f'background: {color_str}'
                    )
                    with ui.column():
                        ui.label(self.driver_code or '---').classes(
                            'text-2xl font-bold text-white'
                        )
                        ui.label(self.team_name or '').classes('text-xs text-gray-400')

                # Speed and Gear row
                with ui.row().classes('w-full justify-around'):
                    with ui.column().classes('items-center'):
                        ui.label('SPEED').classes('text-xs text-gray-400')
                        with ui.row().classes('items-baseline'):
                            self.speed_label = ui.label('---').classes(
                                'text-3xl font-bold text-white'
                            )
                            ui.label('km/h').classes('text-xs text-gray-500 ml-1')

                    with ui.column().classes('items-center'):
                        ui.label('GEAR').classes('text-xs text-gray-400')
                        self.gear_label = ui.label('-').classes(
                            'text-3xl font-bold text-white'
                        )

                # Throttle bar
                with ui.column().classes('w-full gap-1'):
                    with ui.row().classes('w-full justify-between'):
                        ui.label('THROTTLE').classes('text-xs text-gray-400')
                        ui.label('').classes('text-xs text-gray-400')  # percentage placeholder
                    self.throttle_bar = ui.linear_progress(value=0).classes('w-full')
                    self.throttle_bar.style(
                        'height: 10px; '
                        f'--q-linear-progress-track-color: rgba(255,255,255,0.1); '
                        f'--q-linear-progress-stripe-color: {F1Theme.GREEN}'
                    )

                # Brake bar
                with ui.column().classes('w-full gap-1'):
                    with ui.row().classes('w-full justify-between'):
                        ui.label('BRAKE').classes('text-xs text-gray-400')
                    self.brake_bar = ui.linear_progress(value=0).classes('w-full')
                    self.brake_bar.style(
                        'height: 10px; '
                        f'--q-linear-progress-track-color: rgba(255,255,255,0.1); '
                        f'--q-linear-progress-stripe-color: {F1Theme.RED}'
                    )

                # DRS Status
                with ui.row().classes('w-full justify-between items-center mt-2'):
                    ui.label('DRS').classes('text-sm text-gray-400')
                    self.drs_label = ui.label('CLOSED').classes(
                        'text-sm font-bold'
                    ).style('color: #666')

                # Last Lap Time
                with ui.row().classes('w-full justify-between items-center'):
                    ui.label('LAST LAP').classes('text-sm text-gray-400')
                    self.lap_time_label = ui.label('---').classes(
                        'text-sm font-bold text-white'
                    )

                # Tyre compound
                with ui.row().classes('w-full justify-between items-center'):
                    ui.label('TYRE').classes('text-sm text-gray-400')
                    tyre = self.driver_data.get('tyre', 0) if self.driver_data else 0
                    name, color, icon = self._get_tyre_display(tyre)
                    with ui.row().classes('items-center gap-1'):
                        ui.label(icon)
                        ui.label(name).classes('text-sm font-bold').style(f'color: {color}')

        return card
