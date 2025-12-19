"""
NiceGUI Application Configuration for F1 Race Replay

This module sets up the NiceGUI application routes and configuration.
"""

from nicegui import ui, app
from .theme import APP_CSS


def add_page_css():
    """Add the global CSS to the current page."""
    ui.add_css(APP_CSS)


def setup_routes():
    """Set up all application routes."""

    @ui.page('/')
    def index_page():
        """Root page - launcher."""
        add_page_css()
        from .pages.launcher import create_launcher_page
        create_launcher_page()

    @ui.page('/launcher')
    def launcher_page():
        """Session selection page."""
        add_page_css()
        from .pages.launcher import create_launcher_page
        create_launcher_page()

    @ui.page('/replay/{year}/{round_num}')
    def replay_page(year: int, round_num: int, session: str = 'R'):
        """Race replay page."""
        add_page_css()
        from .pages.race_replay import create_race_replay_page
        create_race_replay_page(year, round_num, session)

    @ui.page('/qualifying/{year}/{round_num}')
    def qualifying_page(year: int, round_num: int):
        """Qualifying replay page."""
        add_page_css()
        from .pages.race_replay import create_race_replay_page
        create_race_replay_page(year, round_num, 'Q')


def run_app(host: str = '0.0.0.0', port: int = 8080, reload: bool = False):
    """
    Run the NiceGUI application.

    Args:
        host: Host to bind to
        port: Port to listen on
        reload: Enable auto-reload for development
    """
    # Set up routes before running
    setup_routes()

    ui.run(
        host=host,
        port=port,
        reload=reload,
        title='F1 Race Replay',
        favicon='🏎️',
        dark=True,
        show=True,
    )
