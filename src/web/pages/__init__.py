"""
NiceGUI Pages for F1 Race Replay

This package contains the page definitions for the web interface.
"""

from .launcher import create_launcher_page
from .race_replay import create_race_replay_page

__all__ = ['create_launcher_page', 'create_race_replay_page']
