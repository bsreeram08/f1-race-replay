"""
NiceGUI Components for F1 Race Replay

This package contains reusable UI components for the web interface.
"""

from .weather_panel import WeatherPanel
from .driver_info import DriverInfoPanel
from .team_radio import TeamRadioNotification, RaceControlMessages
from .sector_timing import SectorTimingPanel
from .championship_standings import ChampionshipStandingsPanel
from .driver_comparison import DriverComparisonPanel

__all__ = [
    'WeatherPanel',
    'DriverInfoPanel',
    'TeamRadioNotification',
    'RaceControlMessages',
    'SectorTimingPanel',
    'ChampionshipStandingsPanel',
    'DriverComparisonPanel',
]
