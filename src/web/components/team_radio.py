"""
Team Radio Component for F1 Race Replay

Shows team radio notifications during replay:
- Slide-in notification from the right
- Driver name and timestamp
- Click to play audio (if available)
"""

from nicegui import ui
from typing import Optional, List, Dict
import asyncio

from ..theme import F1Theme


class TeamRadioNotification:
    """Team radio notification manager."""

    def __init__(self):
        self.messages: List[Dict] = []
        self.active_message: Optional[Dict] = None
        self.display_duration: float = 5.0  # seconds
        self.container = None
        self._visible = False

    def set_messages(self, messages: List[Dict]):
        """
        Set the list of team radio messages.

        Each message should have:
        - driver: Driver code (e.g., 'VER')
        - time: Replay time in seconds
        - recording_url: URL to audio file (optional)
        - text: Description text (optional)
        """
        self.messages = sorted(messages, key=lambda m: m.get('time', 0))

    def check_for_message(self, current_time: float) -> Optional[Dict]:
        """Check if there's a message to display at the current time."""
        for msg in reversed(self.messages):
            msg_time = msg.get('time', 0)
            if msg_time <= current_time < msg_time + self.display_duration:
                return msg
        return None

    def update(self, current_time: float):
        """Update based on current replay time."""
        message = self.check_for_message(current_time)

        if message and message != self.active_message:
            self.active_message = message
            self._show_notification(message)
        elif not message and self.active_message:
            self.active_message = None
            self._hide_notification()

    def _show_notification(self, message: Dict):
        """Show a team radio notification."""
        if not self.container:
            return

        self.container.clear()
        self._visible = True

        driver = message.get('driver', 'DRIVER')
        time_s = message.get('time', 0)
        text = message.get('text', 'Team radio')
        audio_url = message.get('recording_url')

        time_str = f'{int(time_s // 60):02d}:{int(time_s % 60):02d}'

        with self.container:
            with ui.card().classes(
                'glass-panel p-4 slide-in cursor-pointer'
            ).style(
                f'border-left: 4px solid {F1Theme.RED}; min-width: 280px;'
            ).on('click', lambda: self._play_audio(audio_url) if audio_url else None):
                with ui.row().classes('w-full items-center gap-3'):
                    # Radio icon
                    with ui.element('div').classes(
                        'w-10 h-10 rounded-full flex items-center justify-center'
                    ).style(f'background: {F1Theme.RED}'):
                        ui.label('📻').classes('text-lg')

                    # Content
                    with ui.column().classes('flex-grow'):
                        with ui.row().classes('w-full justify-between items-center'):
                            ui.label(driver).classes('font-bold text-white')
                            ui.label(time_str).classes('text-xs text-gray-400')

                        display_text = text[:40] + '...' if len(text) > 40 else text
                        ui.label(display_text).classes('text-sm text-gray-300')

                # Play hint
                if audio_url:
                    ui.label('Click to play').classes(
                        'text-xs text-gray-500 mt-2'
                    )

        self.container.set_visibility(True)

    def _hide_notification(self):
        """Hide the notification."""
        if self.container:
            self.container.set_visibility(False)
        self._visible = False

    def _play_audio(self, url: str):
        """Play audio from URL."""
        if url:
            # Use JavaScript to play audio
            ui.run_javascript(f'''
                const audio = new Audio("{url}");
                audio.play().catch(e => console.log("Audio play failed:", e));
            ''')
            ui.notify(f'Playing team radio...', type='info', timeout=2000)

    def build(self) -> ui.element:
        """Build and return the notification container."""
        self.container = ui.column().classes(
            'fixed top-4 right-4 z-50'
        )
        self.container.set_visibility(False)
        return self.container


class RaceControlMessages:
    """Race control messages panel (flags, penalties, etc.)."""

    def __init__(self):
        self.messages: List[Dict] = []
        self.container = None
        self.visible = True

    def set_messages(self, messages: List[Dict]):
        """Set race control messages."""
        self.messages = messages

    def get_messages_at_time(self, current_time: float, window: float = 30.0) -> List[Dict]:
        """Get messages within a time window of the current time."""
        recent = []
        for msg in self.messages:
            msg_time = msg.get('time', 0)
            if current_time - window <= msg_time <= current_time:
                recent.append(msg)
        return recent[-5:]  # Last 5 messages

    def update(self, current_time: float):
        """Update the messages display."""
        if not self.container or not self.visible:
            return

        self.container.clear()
        recent = self.get_messages_at_time(current_time)

        with self.container:
            if not recent:
                ui.label('No recent messages').classes('text-gray-500 text-sm')
                return

            for msg in reversed(recent):
                category = msg.get('category', 'INFO')
                text = msg.get('message', '')
                time_s = msg.get('time', 0)
                time_str = f'{int(time_s // 60):02d}:{int(time_s % 60):02d}'

                # Determine color based on category
                color = {
                    'Flag': F1Theme.STATUS_YELLOW,
                    'SafetyCar': F1Theme.STATUS_SC,
                    'Drs': F1Theme.GREEN,
                    'Other': F1Theme.TEXT_SECONDARY,
                }.get(category, F1Theme.TEXT_SECONDARY)

                with ui.row().classes('w-full items-start gap-2 py-1'):
                    ui.label(time_str).classes('text-xs text-gray-500 w-12')
                    ui.label(text).classes('text-sm flex-grow').style(f'color: {color}')

    def build(self) -> ui.element:
        """Build the race control messages panel."""
        with ui.card().classes('glass-panel p-4 w-full') as card:
            with ui.row().classes('w-full justify-between items-center mb-3'):
                ui.label('RACE CONTROL').classes(
                    'text-xs font-bold text-gray-400 tracking-wider'
                )
                ui.button(
                    icon='visibility_off' if self.visible else 'visibility',
                    on_click=lambda: self.toggle_visibility()
                ).classes('text-xs').props('flat dense')

            self.container = ui.column().classes('w-full gap-1 max-h-40 overflow-y-auto')

        return card

    def toggle_visibility(self):
        """Toggle visibility of messages."""
        self.visible = not self.visible
