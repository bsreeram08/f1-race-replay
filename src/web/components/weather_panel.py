"""
Weather Panel Component for F1 Race Replay

Displays current weather conditions including:
- Track temperature
- Air temperature
- Humidity
- Wind speed and direction
- Rain status
"""

from nicegui import ui
from typing import Optional, Dict

from ..theme import F1Theme


class WeatherPanel:
    """Weather information display panel."""

    def __init__(self):
        self.container = None
        self.weather_data: Optional[Dict] = None

    def set_weather(self, weather: Optional[Dict]):
        """Update weather data."""
        self.weather_data = weather
        if self.container:
            self._refresh()

    def _format_wind_direction(self, degrees: Optional[float]) -> str:
        """Convert wind direction degrees to cardinal direction."""
        if degrees is None:
            return "N/A"
        deg_norm = degrees % 360
        directions = [
            "N", "NNE", "NE", "ENE", "E", "ESE", "SE", "SSE",
            "S", "SSW", "SW", "WSW", "W", "WNW", "NW", "NNW",
        ]
        idx = int((deg_norm / 22.5) + 0.5) % len(directions)
        return directions[idx]

    def _get_rain_icon(self, rain_state: str) -> str:
        """Get icon for rain state."""
        if rain_state and rain_state.upper() in ['RAINING', 'WET']:
            return '🌧️'
        return '☀️'

    def _refresh(self):
        """Refresh the weather display."""
        if not self.container:
            return

        self.container.clear()

        with self.container:
            if not self.weather_data:
                ui.label('Weather data unavailable').classes('text-gray-500 text-sm')
                return

            # Track temperature
            with ui.row().classes('w-full items-center gap-3 py-2'):
                ui.label('🏁').classes('text-xl')
                with ui.column().classes('flex-grow'):
                    ui.label('Track').classes('text-xs text-gray-400')
                    track_temp = self.weather_data.get('track_temp', '--')
                    ui.label(f'{track_temp}°C').classes('text-lg font-bold text-white')

            # Air temperature
            with ui.row().classes('w-full items-center gap-3 py-2'):
                ui.label('🌡️').classes('text-xl')
                with ui.column().classes('flex-grow'):
                    ui.label('Air').classes('text-xs text-gray-400')
                    air_temp = self.weather_data.get('air_temp', '--')
                    ui.label(f'{air_temp}°C').classes('text-lg font-bold text-white')

            # Humidity
            with ui.row().classes('w-full items-center gap-3 py-2'):
                ui.label('💧').classes('text-xl')
                with ui.column().classes('flex-grow'):
                    ui.label('Humidity').classes('text-xs text-gray-400')
                    humidity = self.weather_data.get('humidity', '--')
                    ui.label(f'{humidity}%').classes('text-lg font-bold text-white')

            # Wind
            with ui.row().classes('w-full items-center gap-3 py-2'):
                ui.label('💨').classes('text-xl')
                with ui.column().classes('flex-grow'):
                    ui.label('Wind').classes('text-xs text-gray-400')
                    wind_speed = self.weather_data.get('wind_speed', '--')
                    wind_dir = self._format_wind_direction(
                        self.weather_data.get('wind_direction')
                    )
                    ui.label(f'{wind_speed} km/h {wind_dir}').classes(
                        'text-lg font-bold text-white'
                    )

            # Rain status
            rain_state = self.weather_data.get('rain_state', 'DRY')
            rain_icon = self._get_rain_icon(rain_state)
            with ui.row().classes('w-full items-center gap-3 py-2'):
                ui.label(rain_icon).classes('text-xl')
                with ui.column().classes('flex-grow'):
                    ui.label('Conditions').classes('text-xs text-gray-400')
                    display_state = 'Wet' if rain_state and rain_state.upper() in ['RAINING', 'WET'] else 'Dry'
                    color = F1Theme.ACCENT if display_state == 'Wet' else F1Theme.GREEN
                    ui.label(display_state).classes('text-lg font-bold').style(f'color: {color}')

    def build(self) -> ui.element:
        """Build and return the weather panel."""
        with ui.card().classes('glass-panel p-4 w-full') as card:
            ui.label('WEATHER').classes(
                'text-xs font-bold text-gray-400 tracking-wider mb-3'
            )
            self.container = ui.column().classes('w-full gap-1')
            self._refresh()

        return card
