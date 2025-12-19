"""
Playback State Management for F1 Race Replay

This module contains the central state class that manages all playback
and UI state for the race replay application.
"""

from dataclasses import dataclass, field
from typing import Optional, Dict, List, Any


@dataclass
class PlaybackState:
    """
    Central state container for the race replay application.

    This class holds all state related to playback, session data,
    and UI settings. It's designed to be reactive with NiceGUI bindings.
    """

    # Session metadata
    year: int = 2024
    round_number: int = 1
    session_type: str = 'R'
    title: str = ""
    country: str = ""
    track_name: str = ""

    # Frame data
    frames: List[dict] = field(default_factory=list)
    n_frames: int = 0
    frame_index: float = 0.0
    total_laps: int = 0

    # Playback control
    paused: bool = True
    playback_speed: float = 1.0

    # Selection
    selected_driver: Optional[str] = None
    comparison_driver: Optional[str] = None

    # Visual settings
    show_drs_zones: bool = True
    show_abbreviations: bool = True
    show_championship: bool = False
    show_help: bool = False

    # Driver data
    driver_colors: Dict[str, tuple] = field(default_factory=dict)
    driver_teams: Dict[str, str] = field(default_factory=dict)
    drivers: List[str] = field(default_factory=list)

    # Race data
    track_statuses: List[dict] = field(default_factory=list)
    race_control_messages: List[dict] = field(default_factory=list)
    team_radio_messages: List[dict] = field(default_factory=list)

    # Track geometry
    track_inner: List[tuple] = field(default_factory=list)
    track_outer: List[tuple] = field(default_factory=list)
    drs_zones: List[dict] = field(default_factory=list)
    track_bounds: Dict[str, float] = field(default_factory=dict)

    # Loading state
    loading: bool = False
    loading_progress: float = 0.0
    loading_message: str = ""
    error_message: Optional[str] = None

    # FastF1 session object (stored for data access)
    session: Any = None

    def current_frame(self) -> Optional[dict]:
        """Get the current frame based on frame_index."""
        if not self.frames or self.n_frames == 0:
            return None
        idx = min(int(self.frame_index), self.n_frames - 1)
        return self.frames[idx]

    def current_time(self) -> float:
        """Get the current replay time in seconds."""
        frame = self.current_frame()
        return frame.get('t', 0.0) if frame else 0.0

    def current_lap(self) -> int:
        """Get the current lap number."""
        frame = self.current_frame()
        return frame.get('lap', 1) if frame else 1

    def advance_frame(self, delta_time: float, fps: int = 25):
        """Advance the frame index based on elapsed time and playback speed."""
        if not self.paused and self.n_frames > 0:
            self.frame_index += delta_time * fps * self.playback_speed
            if self.frame_index >= self.n_frames:
                self.frame_index = self.n_frames - 1
                self.paused = True  # Pause at end

    def seek_to_frame(self, frame_idx: float):
        """Seek to a specific frame index."""
        if self.n_frames > 0:
            self.frame_index = max(0, min(frame_idx, self.n_frames - 1))

    def seek_to_percent(self, percent: float):
        """Seek to a percentage of the total duration."""
        if self.n_frames > 0:
            self.frame_index = (percent / 100.0) * (self.n_frames - 1)

    def toggle_playback(self):
        """Toggle between play and pause."""
        self.paused = not self.paused

    def set_speed(self, speed: float):
        """Set the playback speed."""
        self.playback_speed = max(0.25, min(8.0, speed))

    def skip_forward(self, seconds: float = 10.0, fps: int = 25):
        """Skip forward by a number of seconds."""
        frames_to_skip = seconds * fps
        self.seek_to_frame(self.frame_index + frames_to_skip)

    def skip_backward(self, seconds: float = 10.0, fps: int = 25):
        """Skip backward by a number of seconds."""
        frames_to_skip = seconds * fps
        self.seek_to_frame(self.frame_index - frames_to_skip)

    def reset(self):
        """Reset playback to the beginning."""
        self.frame_index = 0.0
        self.paused = True
        self.playback_speed = 1.0

    def get_current_track_status(self) -> str:
        """Get the current track status (GREEN, YELLOW, SC, VSC, RED)."""
        current_time = self.current_time()
        for status in self.track_statuses:
            start = status.get('start_time', 0)
            end = status.get('end_time')
            if start <= current_time and (end is None or current_time < end):
                return status.get('status', 'GREEN')
        return 'GREEN'

    def get_driver_positions(self) -> List[tuple]:
        """Get sorted list of (driver_code, position_data) by race progress."""
        frame = self.current_frame()
        if not frame:
            return []

        drivers = frame.get('drivers', {})
        driver_list = []

        for code, pos in drivers.items():
            progress = pos.get('dist', 0.0)
            driver_list.append((code, pos, progress))

        # Sort by distance (descending = leading)
        driver_list.sort(key=lambda x: x[2], reverse=True)
        return [(code, pos) for code, pos, _ in driver_list]

    def progress_percent(self) -> float:
        """Get the current progress as a percentage."""
        if self.n_frames <= 1:
            return 0.0
        return (self.frame_index / (self.n_frames - 1)) * 100.0


# Global state instance (singleton pattern for NiceGUI)
_state: Optional[PlaybackState] = None


def get_state() -> PlaybackState:
    """Get the global playback state instance."""
    global _state
    if _state is None:
        _state = PlaybackState()
    return _state


def reset_state():
    """Reset the global state to a fresh instance."""
    global _state
    _state = PlaybackState()
    return _state
