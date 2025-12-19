"""
F1 Theme - Colors and Styling for NiceGUI

This module contains the F1-themed color palette, CSS styles,
and utility functions for consistent styling across the web UI.
"""


class F1Theme:
    """F1-themed color palette and styling constants."""

    # Primary F1 colors
    RED = '#E10600'
    RED_RGB = (225, 6, 0)

    DARK = '#15151E'
    DARK_RGB = (21, 21, 30)

    ACCENT = '#0066CC'
    ACCENT_RGB = (0, 102, 204)

    # Background colors
    BG_PRIMARY = '#1a1a2e'
    BG_SECONDARY = '#16213e'
    BG_CARD = 'rgba(30, 30, 40, 0.85)'
    BG_GLASS = 'rgba(21, 21, 30, 0.75)'

    # Text colors
    TEXT_PRIMARY = '#ffffff'
    TEXT_SECONDARY = '#a0a0a0'
    TEXT_MUTED = '#666666'

    # Status colors
    GREEN = '#00D46A'
    YELLOW = '#FFD700'
    ORANGE = '#FF8C00'
    PURPLE = '#AA32DC'

    # Sector timing colors
    SECTOR_PURPLE = '#AA32DC'  # Overall best
    SECTOR_GREEN = '#00C853'   # Personal best
    SECTOR_YELLOW = '#FFC800'  # Slower

    # Track status colors
    STATUS_GREEN = '#4CAF50'
    STATUS_YELLOW = '#DCC800'
    STATUS_RED = '#C8323C'
    STATUS_SC = '#B46414'
    STATUS_VSC = '#C88C32'

    # Tyre compound colors
    TYRE_SOFT = '#FF1801'
    TYRE_MEDIUM = '#FFF200'
    TYRE_HARD = '#FFFFFF'
    TYRE_INTER = '#39B54A'
    TYRE_WET = '#00AEEF'

    @staticmethod
    def get_tyre_color(compound: int) -> str:
        """Get the color for a tyre compound."""
        colors = {
            0: F1Theme.TYRE_SOFT,
            1: F1Theme.TYRE_MEDIUM,
            2: F1Theme.TYRE_HARD,
            3: F1Theme.TYRE_INTER,
            4: F1Theme.TYRE_WET,
        }
        return colors.get(compound, '#888888')

    @staticmethod
    def get_status_color(status: str) -> str:
        """Get the color for a track status."""
        status_colors = {
            'GREEN': F1Theme.STATUS_GREEN,
            '1': F1Theme.STATUS_GREEN,
            'YELLOW': F1Theme.STATUS_YELLOW,
            '2': F1Theme.STATUS_YELLOW,
            'SC': F1Theme.STATUS_SC,
            '4': F1Theme.STATUS_SC,
            'RED': F1Theme.STATUS_RED,
            '5': F1Theme.STATUS_RED,
            'VSC': F1Theme.STATUS_VSC,
            '6': F1Theme.STATUS_VSC,
            '7': F1Theme.STATUS_VSC,
        }
        return status_colors.get(status, F1Theme.STATUS_GREEN)


# CSS styles for the application
APP_CSS = """
/* Base styles */
body {
    background: linear-gradient(135deg, #1a1a2e 0%, #16213e 100%);
    font-family: 'Inter', 'SF Pro Display', -apple-system, BlinkMacSystemFont, sans-serif;
}

/* Glass panel effect */
.glass-panel {
    background: rgba(30, 30, 40, 0.85);
    backdrop-filter: blur(10px);
    -webkit-backdrop-filter: blur(10px);
    border: 1px solid rgba(255, 255, 255, 0.1);
    border-radius: 12px;
    box-shadow:
        0 4px 6px rgba(0, 0, 0, 0.3),
        0 1px 3px rgba(0, 0, 0, 0.2),
        inset 0 1px 0 rgba(255, 255, 255, 0.05);
}

/* Card with hover effect */
.f1-card {
    background: rgba(30, 30, 40, 0.9);
    border-radius: 12px;
    border: 1px solid rgba(255, 255, 255, 0.08);
    transition: all 0.2s ease;
}

.f1-card:hover {
    border-color: rgba(225, 6, 0, 0.5);
    box-shadow: 0 4px 12px rgba(225, 6, 0, 0.15);
}

/* Button styles */
.f1-button {
    background: rgba(225, 6, 0, 0.9);
    border: none;
    border-radius: 8px;
    color: white;
    font-weight: 600;
    transition: all 0.2s ease;
}

.f1-button:hover {
    background: #ff1a0d;
    transform: translateY(-1px);
    box-shadow: 0 4px 12px rgba(225, 6, 0, 0.4);
}

/* Secondary button */
.f1-button-secondary {
    background: rgba(60, 60, 70, 0.8);
    border: 1px solid rgba(255, 255, 255, 0.1);
}

.f1-button-secondary:hover {
    background: rgba(80, 80, 90, 0.9);
    border-color: rgba(255, 255, 255, 0.2);
}

/* Leaderboard row */
.leaderboard-row {
    display: flex;
    align-items: center;
    padding: 8px 12px;
    border-radius: 6px;
    transition: background 0.15s ease;
    cursor: pointer;
}

.leaderboard-row:hover {
    background: rgba(255, 255, 255, 0.05);
}

.leaderboard-row.selected {
    background: rgba(225, 6, 0, 0.2);
    border-left: 3px solid #E10600;
}

/* Position badge */
.position-badge {
    width: 28px;
    height: 28px;
    border-radius: 6px;
    display: flex;
    align-items: center;
    justify-content: center;
    font-weight: bold;
    font-size: 14px;
}

.position-1 { background: linear-gradient(135deg, #FFD700, #FFA500); color: #000; }
.position-2 { background: linear-gradient(135deg, #C0C0C0, #A0A0A0); color: #000; }
.position-3 { background: linear-gradient(135deg, #CD7F32, #8B4513); color: #fff; }

/* Team color bar */
.team-color-bar {
    width: 4px;
    height: 24px;
    border-radius: 2px;
    margin-right: 8px;
}

/* Progress bar */
.race-progress {
    height: 6px;
    background: rgba(255, 255, 255, 0.1);
    border-radius: 3px;
    overflow: hidden;
}

.race-progress-fill {
    height: 100%;
    background: linear-gradient(90deg, #E10600, #ff4444);
    border-radius: 3px;
    transition: width 0.1s linear;
}

/* Playback controls */
.playback-controls {
    background: rgba(30, 30, 40, 0.95);
    backdrop-filter: blur(10px);
    border-radius: 25px;
    padding: 8px 16px;
    display: flex;
    align-items: center;
    gap: 12px;
}

.playback-button {
    width: 40px;
    height: 40px;
    border-radius: 50%;
    background: rgba(60, 60, 70, 0.8);
    border: none;
    color: white;
    display: flex;
    align-items: center;
    justify-content: center;
    cursor: pointer;
    transition: all 0.2s ease;
}

.playback-button:hover {
    background: rgba(225, 6, 0, 0.8);
    transform: scale(1.05);
}

.playback-button.active {
    background: #E10600;
}

/* Speed selector */
.speed-chip {
    padding: 4px 10px;
    border-radius: 12px;
    font-size: 12px;
    font-weight: 600;
    cursor: pointer;
    transition: all 0.15s ease;
}

.speed-chip.active {
    background: #E10600;
    color: white;
}

/* HUD overlay */
.hud-overlay {
    position: fixed;
    top: 20px;
    left: 50%;
    transform: translateX(-50%);
    background: rgba(21, 21, 30, 0.9);
    backdrop-filter: blur(10px);
    border-radius: 12px;
    padding: 12px 24px;
    display: flex;
    gap: 24px;
    z-index: 100;
}

.hud-item {
    text-align: center;
}

.hud-label {
    font-size: 10px;
    color: #888;
    text-transform: uppercase;
    letter-spacing: 1px;
}

.hud-value {
    font-size: 24px;
    font-weight: bold;
    color: white;
}

/* Track SVG container */
.track-container {
    width: 100%;
    height: 100%;
    display: flex;
    align-items: center;
    justify-content: center;
    background: rgba(10, 10, 15, 0.5);
    border-radius: 12px;
}

.track-svg {
    max-width: 100%;
    max-height: 100%;
}

/* Driver info panel */
.driver-info-panel {
    background: rgba(30, 30, 40, 0.9);
    border-radius: 12px;
    padding: 16px;
}

.telemetry-bar {
    height: 8px;
    background: rgba(255, 255, 255, 0.1);
    border-radius: 4px;
    overflow: hidden;
}

.throttle-fill {
    height: 100%;
    background: linear-gradient(90deg, #00C853, #69F0AE);
    border-radius: 4px;
}

.brake-fill {
    height: 100%;
    background: linear-gradient(90deg, #FF1744, #FF5252);
    border-radius: 4px;
}

/* Sector timing */
.sector-box {
    padding: 8px 12px;
    border-radius: 6px;
    text-align: center;
    min-width: 60px;
}

.sector-purple { background: rgba(170, 50, 220, 0.3); border: 2px solid #AA32DC; }
.sector-green { background: rgba(0, 200, 83, 0.3); border: 2px solid #00C853; }
.sector-yellow { background: rgba(255, 200, 0, 0.3); border: 2px solid #FFC800; }
.sector-gray { background: rgba(100, 100, 100, 0.3); border: 2px solid #666; }

/* Weather panel */
.weather-icon {
    font-size: 24px;
}

/* Scrollbar styling */
::-webkit-scrollbar {
    width: 8px;
    height: 8px;
}

::-webkit-scrollbar-track {
    background: rgba(255, 255, 255, 0.05);
    border-radius: 4px;
}

::-webkit-scrollbar-thumb {
    background: rgba(255, 255, 255, 0.2);
    border-radius: 4px;
}

::-webkit-scrollbar-thumb:hover {
    background: rgba(255, 255, 255, 0.3);
}

/* Animations */
@keyframes pulse {
    0%, 100% { opacity: 1; }
    50% { opacity: 0.5; }
}

.loading-pulse {
    animation: pulse 1.5s ease-in-out infinite;
}

@keyframes slideIn {
    from { transform: translateX(100%); opacity: 0; }
    to { transform: translateX(0); opacity: 1; }
}

.slide-in {
    animation: slideIn 0.3s ease-out;
}
"""
