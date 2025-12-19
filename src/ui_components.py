import arcade
from typing import List, Literal, Tuple, Optional
from typing import Sequence, Optional, Tuple
from src.lib.time import format_time
import numpy as np
import os
from src.lib.path_utils import get_resource_path

def _format_wind_direction(degrees: Optional[float]) -> str:
  if degrees is None:
      return "N/A"
  deg_norm = degrees % 360
  dirs = [
      "N", "NNE", "NE", "ENE", "E", "ESE", "SE", "SSE",
      "S", "SSW", "SW", "WSW", "W", "WNW", "NW", "NNW",
  ]
  idx = int((deg_norm / 22.5) + 0.5) % len(dirs)
  return dirs[idx]

class BaseComponent:
    def on_resize(self, window): pass
    def draw(self, window): pass
    def on_mouse_press(self, window, x: float, y: float, button: int, modifiers: int) -> bool: return False

class LegendComponent(BaseComponent):
    def __init__(self, x: int = 20, y: int = 150):
        self.x = x
        self.y = y
        self._control_icons_textures = {}
        # Load control icons from images/icons folder (all files)
        icons_folder = get_resource_path(os.path.join("images", "controls"))
        if os.path.exists(icons_folder):
            for filename in os.listdir(icons_folder):
                if filename.lower().endswith(('.png', '.jpg', '.jpeg')):
                    texture_name = os.path.splitext(filename)[0]
                    texture_path = os.path.join(icons_folder, filename)
                    self._control_icons_textures[texture_name] = arcade.load_texture(texture_path)
        self.lines = [
            "Controls:",
            "[SPACE]  Pause/Resume",
            "[←/→]    Rewind / FastForward",
            "[↑/↓]    Speed +/- (0.5x, 1x, 2x, 4x)",
            "[R]       Restart",
            "[D]       Toggle DRS Zones",
            "[Click]   Select Driver",
        ]
    def draw(self, window):
        for i, line in enumerate(self.lines):
            arcade.Text(
                line,
                self.x,
                self.y - (i * 25),
                arcade.color.LIGHT_GRAY if i > 0 else arcade.color.WHITE,
                14,
                bold=(i == 0)
            ).draw()

    def on_mouse_press(self, window, x: float, y: float, button: int, modifiers: int):
        # Check if user clicked on "[D] Toggle DRS Zones"
        # It's at index 5 in self.lines
        i = 5
        line_y = self.y - (i * 25)
        # Simple hit box check
        if self.x <= x <= self.x + 200 and line_y - 10 <= y <= line_y + 15:
            if hasattr(window, 'toggle_drs_zones'):
                window.toggle_drs_zones = not window.toggle_drs_zones
                return True
        return False

class WeatherComponent(BaseComponent):
    def __init__(self, left=20, width=280, height=130, top_offset=170):
        self.left = left
        self.width = width
        self.height = height
        self.top_offset = top_offset
        self.info = None
        self._weather_icon_textures = {}
        # Load weather icons from images/weather folder (all files)
        weather_folder = get_resource_path(os.path.join("images", "weather"))
        if os.path.exists(weather_folder):
            for filename in os.listdir(weather_folder):
                if filename.lower().endswith(('.png', '.jpg', '.jpeg')):
                    texture_name = os.path.splitext(filename)[0]
                    texture_path = os.path.join(weather_folder, filename)
                    self._weather_icon_textures[texture_name] = arcade.load_texture(texture_path)

    def set_info(self, info: Optional[dict]):
        self.info = info
    def draw(self, window):
        panel_top = window.height - self.top_offset
        if not self.info and not getattr(window, "has_weather", False):
            return
        # Draw background panel
        arcade.draw_rect_filled(
            arcade.XYWH(self.left + self.width/2, panel_top - self.height/2, self.width, self.height),
            (20, 20, 20, 180)
        )
        arcade.draw_rect_outline(
            arcade.XYWH(self.left + self.width/2, panel_top - self.height/2, self.width, self.height),
            (100, 100, 100, 255),
            1
        )

        arcade.Text("Weather", self.left + 12, panel_top - 10, arcade.color.WHITE, 18, bold=True, anchor_y="top").draw()
        def _fmt(val, suffix="", precision=1):
            return f"{val:.{precision}f}{suffix}" if val is not None else "N/A"
        info = self.info or {}
        # Map each weather line to its corresponding icon
        weather_lines = [
            ("Track", f"{_fmt(info.get('track_temp'), '°C')}", "thermometer"),
            ("Air", f"{_fmt(info.get('air_temp'), '°C')}", "thermometer"),
            ("Humidity", f"{_fmt(info.get('humidity'), '%', precision=0)}", "drop"),
            ("Wind", f"{_fmt(info.get('wind_speed'), ' km/h')} {_format_wind_direction(info.get('wind_direction'))}", "wind"),
            ("Rain", f"{info.get('rain_state','N/A')}", "rain"),
        ]
        
        start_y = panel_top - 38
        for idx, (label, value, icon_key) in enumerate(weather_lines):
            line_y = start_y - idx * 18
            # Draw weather icon
            weather_texture = self._weather_icon_textures.get(icon_key)
            if weather_texture:
                weather_icon_x = self.left + 24
                weather_icon_y = line_y - 12
                icon_size = 14
                rect = arcade.XYWH(weather_icon_x, weather_icon_y, icon_size, icon_size)
                arcade.draw_texture_rect(weather_texture, rect, alpha=255)
            
            # Draw text
            line_text = f"{label}: {value}"
            arcade.Text(line_text, self.left + 38, line_y, arcade.color.LIGHT_GRAY, 12, anchor_y="top").draw()

class LeaderboardComponent(BaseComponent):
    def __init__(self, x: int, right_margin: int = 260, width: int = 400):
        self.x = x
        self.width = width
        self.entries = []  # list of tuples (code, color, pos, progress_m, last_lap_time_str, interval_str)
        self.rects = []    # clickable rects per entry
        self.selected = None
        self.row_height = 26
        self._tyre_textures = {}
        self._previous_intervals = {}  # Track intervals for trend detection
        self._interval_trends = {}  # Store trend: 'closing', 'extending', 'stable'
        # Import the tyre textures from the images/tyres folder (all files)
        tyres_folder = get_resource_path(os.path.join("images", "tyres"))
        if os.path.exists(tyres_folder):
            for filename in os.listdir(tyres_folder):
                if filename.lower().endswith(('.png', '.jpg', '.jpeg')):
                    texture_name = os.path.splitext(filename)[0]
                    texture_path = os.path.join(tyres_folder, filename)
                    self._tyre_textures[texture_name] = arcade.load_texture(texture_path)

    def _parse_interval(self, interval_str: str) -> float:
        """Parse interval string to float seconds. Returns None if not parseable."""
        if not interval_str or interval_str in ['---', 'Interval', '']:
            return None
        try:
            # Handle "+1.234s" format
            cleaned = interval_str.replace('+', '').replace('s', '').strip()
            return float(cleaned)
        except (ValueError, AttributeError):
            return None

    def _update_trends(self, code: str, interval_str: str):
        """Update interval trends for a driver."""
        current = self._parse_interval(interval_str)
        if current is None:
            self._interval_trends[code] = 'stable'
            return

        previous = self._previous_intervals.get(code)
        if previous is not None:
            diff = current - previous
            if diff < -0.05:  # Closing gap by more than 0.05s
                self._interval_trends[code] = 'closing'
            elif diff > 0.05:  # Extending gap
                self._interval_trends[code] = 'extending'
            else:
                self._interval_trends[code] = 'stable'
        else:
            self._interval_trends[code] = 'stable'

        self._previous_intervals[code] = current

    def set_entries(self, entries: List[Tuple[str, Tuple[int,int,int], dict, float, str, str]]):
        # entries sorted as expected
        self.entries = entries
        # Update trends for each driver
        for code, _, _, _, _, interval_str in entries:
            self._update_trends(code, interval_str)

    def draw(self, window):
        leaderboard_y = window.height - 40
        box_width = self.width
        box_height = min(window.height - 200, len(self.entries) * self.row_height + 65)

        center_x = self.x + (box_width / 2)
        center_y = leaderboard_y - (box_height / 2) + 20

        # Draw Glass Container with modern styling
        GlassPanel.draw(center_x, center_y, box_width, box_height, title="LIVE STANDINGS")

        # Header row
        header_text_color = (150, 150, 150)
        header_y = leaderboard_y - 28
        lap_time_x = self.x + self.width - 130
        interval_x = self.x + self.width - 50

        arcade.Text("LAST", lap_time_x - 5, header_y, header_text_color, 8, anchor_x="right", anchor_y="center").draw()
        arcade.Text("GAP", interval_x - 5, header_y, header_text_color, 8, anchor_x="right", anchor_y="center").draw()

        self.rects = []
        for i, (code, color, pos, progress_m, last_lap_time_str, interval_str) in enumerate(self.entries):
            current_pos = i + 1
            row_y = leaderboard_y - 55 - (i * self.row_height)

            # Skip if out of box
            if row_y < center_y - (box_height/2) + 10:
                break

            left_x = self.x + 10
            right_x = self.x + self.width - 10
            self.rects.append((code, left_x, row_y - 12, right_x, row_y + 12))

            # Selection Highlight with accent color
            if code == self.selected:
                arcade.draw_rect_filled(arcade.XYWH(center_x, row_y, box_width - 8, self.row_height - 2), (225, 6, 0, 60))
                arcade.draw_rect_outline(arcade.XYWH(center_x, row_y, box_width - 8, self.row_height - 2), (225, 6, 0, 150), 1)
                text_color = arcade.color.WHITE
            else:
                text_color = color

            # Position badge with color for podium
            pos_color = (255, 215, 0) if current_pos == 1 else (192, 192, 192) if current_pos == 2 else (205, 127, 50) if current_pos == 3 else (100, 100, 100)
            arcade.draw_rect_filled(arcade.XYWH(left_x + 10, row_y, 22, 18), pos_color)
            arcade.Text(f"{current_pos}", left_x + 10, row_y, arcade.color.BLACK if current_pos <= 3 else arcade.color.WHITE, 11, anchor_x="center", anchor_y="center", bold=True).draw()

            # Driver Code
            arcade.Text(code, left_x + 32, row_y, text_color, 12, anchor_x="left", anchor_y="center", bold=True).draw()

            # Team color bar
            arcade.draw_rect_filled(arcade.XYWH(left_x + 28, row_y, 2, 14), color)

            # Status indicators
            is_out = pos.get("rel_dist", 0) == 1 or pos.get("dist", 0) == 0
            if is_out:
                arcade.Text("OUT", left_x + 72, row_y, (255, 80, 80), 9, anchor_x="left", anchor_y="center", bold=True).draw()

            # DRS indicator - show when interval is under 1 second
            interval_val = self._parse_interval(interval_str)
            if interval_val is not None and interval_val <= 1.0 and current_pos > 1:
                drs_x = left_x + 72 if not is_out else left_x + 100
                arcade.draw_rect_filled(arcade.XYWH(drs_x + 15, row_y, 28, 14), (0, 180, 0, 200))
                arcade.Text("DRS", drs_x + 15, row_y, arcade.color.WHITE, 8, anchor_x="center", anchor_y="center", bold=True).draw()

            # Lap time
            arcade.Text(last_lap_time_str, lap_time_x, row_y, (200, 200, 200), 11, anchor_x="right", anchor_y="center").draw()

            # Interval with color-coded trend
            trend = self._interval_trends.get(code, 'stable')
            if current_pos == 1:
                interval_color = (150, 150, 150)  # Leader - gray
                trend_indicator = ""
            elif trend == 'closing':
                interval_color = (0, 220, 100)  # Green - closing gap
                trend_indicator = "▲"
            elif trend == 'extending':
                interval_color = (255, 80, 80)  # Red - extending gap
                trend_indicator = "▼"
            else:
                interval_color = (200, 200, 200)  # White - stable
                trend_indicator = ""

            # Draw interval with trend
            interval_display = f"{trend_indicator}{interval_str}" if trend_indicator else interval_str
            arcade.Text(interval_display, interval_x, row_y, interval_color, 11, anchor_x="right", anchor_y="center", bold=(trend != 'stable')).draw()

            # Tyre Icon
            tyre = str(pos.get("tyre", "?")).upper()
            tyre_texture = self._tyre_textures.get(tyre)
            if tyre_texture:
                icon_x = self.x + self.width - 22
                arcade.draw_texture_rect(tyre_texture, arcade.XYWH(icon_x, row_y, 16, 16))


    def on_mouse_press(self, window, x: float, y: float, button: int, modifiers: int):
        for code, left, bottom, right, top in self.rects:
            if left <= x <= right and bottom <= y <= top:
                if self.selected == code:
                    self.selected = None
                else:
                    self.selected = code
                # propagate selection to window for compatibility
                window.selected_driver = self.selected
                return True
        return False

class LapTimeLeaderboardComponent(BaseComponent):
    def __init__(self, x: int, right_margin: int = 260, width: int = 240):
        self.x = x
        self.width = width
        self.entries = []  # list of dicts: {'pos', 'code', 'color', 'time'}
        self.rects = []    # clickable rects per entry
        self.selected = None
        self.row_height = 25

    def set_entries(self, entries: List[dict]):
        """Accept a list of dicts with keys: pos, code, color, time"""
        self.entries = entries or []

    def draw(self, window):
        leaderboard_y = window.height - 40
        arcade.Text("Lap Times", self.x, leaderboard_y, arcade.color.WHITE, 20, bold=True, anchor_x="left", anchor_y="top").draw()
        self.rects = []
        for i, entry in enumerate(self.entries):
            pos = entry.get('pos', i + 1)
            code = entry.get('code', '')
            color = entry.get('color', arcade.color.WHITE)
            time_str = entry.get('time', '')
            current_pos = i + 1
            top_y = leaderboard_y - 30 - ((current_pos - 1) * self.row_height)
            bottom_y = top_y - self.row_height
            left_x = self.x
            right_x = self.x + self.width
            # store clickable rect (code, left, bottom, right, top)
            self.rects.append((code, left_x, bottom_y, right_x, top_y))

            # selection highlight
            if code == self.selected:
                rect = arcade.XYWH((left_x + right_x) / 2, (top_y + bottom_y) / 2, right_x - left_x, top_y - bottom_y)
                arcade.draw_rect_filled(rect, arcade.color.LIGHT_GRAY)
                text_color = arcade.color.BLACK
            else:
                # accept tuple rgb or fallback to white
                text_color = tuple(color) if isinstance(color, (list, tuple)) else arcade.color.WHITE

            # Draw code on left, time right-aligned
            arcade.Text(f"{pos}. {code}", left_x + 8, top_y, text_color, 16, anchor_x="left", anchor_y="top").draw()
            arcade.Text(time_str, right_x - 8, top_y, text_color, 14, anchor_x="right", anchor_y="top").draw()

    def on_mouse_press(self, window, x: float, y: float, button: int, modifiers: int):
        for code, left, bottom, right, top in self.rects:
            if left <= x <= right and bottom <= y <= top:
                if self.selected == code:
                    self.selected = None
                else:
                    self.selected = code
                # propagate selection to window
                window.selected_driver = self.selected
                return True
        return False

class QualifyingSegmentSelectorComponent(BaseComponent):
    def __init__(self, width=400, height=300):
        self.width = width
        self.height = height
        self.driver_result = None
        self.selected_segment = None
        
    def draw(self, window):
        if not getattr(window, "selected_driver", None):
            return
        
        code = window.selected_driver
        results = window.data['results']
        driver_result = next((res for res in results if res['code'] == code), None)
        # Calculate modal position (centered)
        center_x = window.width // 2
        center_y = window.height // 2
        left = center_x - self.width // 2
        right = center_x + self.width // 2
        top = center_y + self.height // 2
        bottom = center_y - self.height // 2
        
        # Draw modal background
        modal_rect = arcade.XYWH(center_x, center_y, self.width, self.height)
        arcade.draw_rect_filled(modal_rect, (40, 40, 40, 230))
        arcade.draw_rect_outline(modal_rect, arcade.color.WHITE, 2)
        
        # Draw title
        title = f"Qualifying Sessions - {driver_result.get('code','')}"
        arcade.Text(title, left + 20, top - 30, arcade.color.WHITE, 18, 
               bold=True, anchor_x="left", anchor_y="center").draw()
        
        # Draw segments
        segment_height = 50
        start_y = top - 80

        segments = []

        if driver_result.get('Q1') is not None:
            segments.append({
                'time': driver_result['Q1'],
                'segment': 1
            })
        if driver_result.get('Q2') is not None:
            segments.append({
                'time': driver_result['Q2'],
                'segment': 2
            })
        if driver_result.get('Q3') is not None:
            segments.append({
                'time': driver_result['Q3'],
                'segment': 3
            })
        
        for i, data in enumerate(segments):
            segment = f"Q{data['segment']}"
            segment_top = start_y - (i * (segment_height + 10))
            segment_bottom = segment_top - segment_height
            
            # Highlight if selected
            segment_rect = arcade.XYWH(center_x, segment_top - segment_height//2, 
                                     self.width - 40, segment_height)
            
            if segment == self.selected_segment:
                arcade.draw_rect_filled(segment_rect, arcade.color.LIGHT_GRAY)
                text_color = arcade.color.BLACK
            else:
                arcade.draw_rect_filled(segment_rect, (60, 60, 60))
                text_color = arcade.color.WHITE
                
            arcade.draw_rect_outline(segment_rect, arcade.color.WHITE, 1)
            
            # Draw segment info
            segment_text = f"{segment.upper()}"
            time_text = format_time(float(data.get('time', 'No Time')))
            
            arcade.Text(segment_text, left + 30, segment_top - 20, 
                       text_color, 16, bold=True, anchor_x="left", anchor_y="center").draw()
            arcade.Text(time_text, right - 30, segment_top - 20, 
                       text_color, 14, anchor_x="right", anchor_y="center").draw()
        
        # Draw close button
        close_btn_rect = arcade.XYWH(right - 30, top - 30, 20, 20)
        arcade.draw_rect_filled(close_btn_rect, arcade.color.RED)
        arcade.Text("×", right - 30, top - 30, arcade.color.WHITE, 16, 
               bold=True, anchor_x="center", anchor_y="center").draw()

    def on_mouse_press(self, window, x: float, y: float, button: int, modifiers: int):        
        if not getattr(window, "selected_driver", None):
            return False
        
        # Calculate modal position (same as in draw)
        center_x = window.width // 2
        center_y = window.height // 2
        left = center_x - self.width // 2
        right = center_x + self.width // 2
        top = center_y + self.height // 2
        bottom = center_y - self.height // 2
        
        # Check close button (match the rect from draw method)
        close_btn_left = right - 30 - 10  # center - half width
        close_btn_right = right - 30 + 10  # center + half width
        close_btn_bottom = top - 30 - 10  # center - half height
        close_btn_top = top - 30 + 10     # center + half height
        
        if close_btn_left <= x <= close_btn_right and close_btn_bottom <= y <= close_btn_top:
            window.selected_driver = None
            # Also clear leaderboard selection state so UI highlight is removed
            if hasattr(window, "leaderboard") and getattr(window.leaderboard, "selected", None):
                window.leaderboard.selected = None
            self.selected_segment = None
            return True
        
        # Check segment clicks
        code = window.selected_driver
        results = window.data['results']
        driver_result = next((res for res in results if res['code'] == code), None)
        
        if driver_result:
            segments = []
            if driver_result.get('Q1') is not None:
                segments.append({'time': driver_result['Q1'], 'segment': 1})
            if driver_result.get('Q2') is not None:
                segments.append({'time': driver_result['Q2'], 'segment': 2})
            if driver_result.get('Q3') is not None:
                segments.append({'time': driver_result['Q3'], 'segment': 3})
            
            segment_height = 50
            start_y = top - 80
            
            for i, data in enumerate(segments):
                segment_top = start_y - (i * (segment_height + 10))
                segment_bottom = segment_top - segment_height
                segment_left = left + 20
                segment_right = right - 20
            
                # If click falls inside this segment rect, toggle selection and start telemetry load
                if segment_left <= x <= segment_right and segment_bottom <= y <= segment_top:
                    segment = f"Q{data['segment']}"
                    # call window API to load telemetry and hide modal/selection
                    try:
                        # start loading telemetry on the main window
                        if hasattr(window, "load_driver_telemetry"):
                            window.load_driver_telemetry(code, segment)
                        # hide selector/modal and clear leaderboard highlight
                        window.selected_driver = None
                        if hasattr(window, "leaderboard"):
                            window.leaderboard.selected = None
                    except Exception as e:
                        print("Error starting telemetry load:", e)

                    return True
        
        return True  # Consume all clicks when visible


class GhostDriverSelectorComponent(BaseComponent):
    """Modal for selecting a ghost driver to compare against the main driver"""
    def __init__(self, width=550, height=600):
        self.width = width
        self.height = height
        self.selected_ghost_driver = None
        self.selected_ghost_segment = None
        self.scroll_offset = 0  # For scrolling through drivers
        
    def draw(self, window):
        # Only show when ghost_mode selector is active
        if not getattr(window, "show_ghost_selector", False):
            return
        
        results = window.data.get('results', [])
        
        # Calculate modal position (centered)
        center_x = window.width // 2
        center_y = window.height // 2
        left = center_x - self.width // 2
        right = center_x + self.width // 2
        top = center_y + self.height // 2
        bottom = center_y - self.height // 2
        
        # Draw modal background
        modal_rect = arcade.XYWH(center_x, center_y, self.width, self.height)
        arcade.draw_rect_filled(modal_rect, (25, 25, 25, 250))
        arcade.draw_rect_outline(modal_rect, arcade.color.CYAN, 3)
        
        # Draw title
        main_driver = getattr(window, "loaded_driver_code", None) or "Driver"
        main_segment = getattr(window, "loaded_driver_segment", None) or ""
        title = f"Ghost Comparison - Select Driver to Compare with {main_driver}"
        arcade.Text(title, center_x, top - 25, arcade.color.CYAN, 16, 
               bold=True, anchor_x="center", anchor_y="center").draw()
        
        # Draw close button
        close_btn_rect = arcade.XYWH(right - 25, top - 25, 30, 30)
        arcade.draw_rect_filled(close_btn_rect, arcade.color.RED)
        arcade.Text("×", right - 25, top - 25, arcade.color.WHITE, 18, 
               bold=True, anchor_x="center", anchor_y="center").draw()
        
        # Helper to safely format time (handle string/numeric/None)
        def safe_format_time(val):
            if val is None:
                return None
            try:
                return format_time(float(val))
            except (ValueError, TypeError):
                return str(val)
        
        # Two-column layout: drivers on left, segment selection on right
        divider_x = left + 280
        
        # LEFT SIDE: Driver list
        arcade.Text("Select Driver:", left + 20, top - 55, arcade.color.WHITE, 14, 
                   bold=True, anchor_x="left", anchor_y="center").draw()
        
        # Draw drivers list
        row_height = 32
        start_y = top - 85
        visible_rows = min(len(results), 15)
        
        for i, entry in enumerate(results):
            if i >= visible_rows:
                break
                
            code = entry.get('code', '')
            color = entry.get('color', (255, 255, 255))
            pos = entry.get('position', i + 1)
            
            row_top = start_y - (i * row_height)
            row_center_y = row_top - row_height // 2 + 2
            
            row_rect = arcade.XYWH(left + 140, row_center_y, 240, row_height - 4)
            
            # Highlight if this driver is selected for ghost
            if code == self.selected_ghost_driver:
                arcade.draw_rect_filled(row_rect, (60, 100, 100))
                arcade.draw_rect_outline(row_rect, arcade.color.CYAN, 2)
            else:
                arcade.draw_rect_filled(row_rect, (45, 45, 45))
            
            # Driver color bar
            color_bar_rect = arcade.XYWH(left + 25, row_center_y, 6, row_height - 8)
            arcade.draw_rect_filled(color_bar_rect, tuple(color) if isinstance(color, (list, tuple)) else color)
            
            # Draw driver code and position
            arcade.Text(f"{pos}. {code}", left + 40, row_center_y, 
                       arcade.color.WHITE, 13, anchor_x="left", anchor_y="center").draw()
            
            # Show best time (Q3 > Q2 > Q1)
            best_time = entry.get('Q3') or entry.get('Q2') or entry.get('Q1')
            if best_time:
                arcade.Text(safe_format_time(best_time), left + 250, row_center_y, 
                           arcade.color.LIGHT_GRAY, 11, anchor_x="right", anchor_y="center").draw()
        
        # Draw divider line
        arcade.draw_line(divider_x, top - 50, divider_x, bottom + 20, arcade.color.GRAY, 2)
        
        # RIGHT SIDE: Segment selection (always visible, but enabled only when driver selected)
        right_center_x = divider_x + (right - divider_x) // 2
        
        arcade.Text("Select Session:", right_center_x, top - 55, arcade.color.WHITE, 14, 
                   bold=True, anchor_x="center", anchor_y="center").draw()
        
        if self.selected_ghost_driver:
            driver_result = next((r for r in results if r.get('code') == self.selected_ghost_driver), None)
            if driver_result:
                # Get driver color for accent
                drv_color = driver_result.get('color', (255, 255, 255))
                if isinstance(drv_color, (list, tuple)):
                    drv_color = tuple(drv_color)
                
                arcade.Text(f"Driver: {self.selected_ghost_driver}", right_center_x, top - 85, 
                           drv_color, 16, bold=True, anchor_x="center", anchor_y="center").draw()
                
                # Large segment buttons stacked vertically
                btn_width = 200
                btn_height = 60
                btn_spacing = 15
                segment_start_y = top - 130
                
                segments = []
                if driver_result.get('Q1') is not None:
                    segments.append(('Q1', driver_result['Q1']))
                if driver_result.get('Q2') is not None:
                    segments.append(('Q2', driver_result['Q2']))
                if driver_result.get('Q3') is not None:
                    segments.append(('Q3', driver_result['Q3']))
                
                for j, (seg_name, seg_time) in enumerate(segments):
                    btn_y = segment_start_y - j * (btn_height + btn_spacing)
                    btn_rect = arcade.XYWH(right_center_x, btn_y, btn_width, btn_height)
                    
                    if seg_name == self.selected_ghost_segment:
                        arcade.draw_rect_filled(btn_rect, arcade.color.CYAN)
                        text_color = arcade.color.BLACK
                        time_color = (40, 40, 40)
                    else:
                        arcade.draw_rect_filled(btn_rect, (60, 60, 60))
                        text_color = arcade.color.WHITE
                        time_color = arcade.color.LIGHT_GRAY
                    
                    arcade.draw_rect_outline(btn_rect, arcade.color.WHITE, 2)
                    arcade.Text(seg_name, right_center_x, btn_y + 12, text_color, 20, 
                               bold=True, anchor_x="center", anchor_y="center").draw()
                    # Safely format time
                    try:
                        time_str = format_time(float(seg_time))
                    except (ValueError, TypeError):
                        time_str = str(seg_time)
                    arcade.Text(time_str, right_center_x, btn_y - 12, 
                               time_color, 14, anchor_x="center", anchor_y="center").draw()
                
                # Confirm button at bottom right
                confirm_y = bottom + 45
                confirm_rect = arcade.XYWH(right_center_x, confirm_y, 180, 40)
                
                if self.selected_ghost_segment:
                    arcade.draw_rect_filled(confirm_rect, arcade.color.GREEN)
                    text_color = arcade.color.BLACK
                else:
                    arcade.draw_rect_filled(confirm_rect, (50, 50, 50))
                    text_color = arcade.color.GRAY
                
                arcade.draw_rect_outline(confirm_rect, arcade.color.WHITE, 2)
                arcade.Text("Start Comparison", right_center_x, confirm_y, text_color, 14, 
                           bold=True, anchor_x="center", anchor_y="center").draw()
        else:
            # No driver selected - show prompt
            arcade.Text("← Select a driver first", right_center_x, center_y, 
                       arcade.color.GRAY, 14, anchor_x="center", anchor_y="center").draw()

    def on_mouse_press(self, window, x: float, y: float, button: int, modifiers: int):
        if not getattr(window, "show_ghost_selector", False):
            return False
        
        results = window.data.get('results', [])
        
        center_x = window.width // 2
        center_y = window.height // 2
        left = center_x - self.width // 2
        right = center_x + self.width // 2
        top = center_y + self.height // 2
        bottom = center_y - self.height // 2
        
        # Check close button
        close_btn_left = right - 25 - 15
        close_btn_right = right - 25 + 15
        close_btn_bottom = top - 25 - 15
        close_btn_top = top - 25 + 15
        
        if close_btn_left <= x <= close_btn_right and close_btn_bottom <= y <= close_btn_top:
            window.show_ghost_selector = False
            self.selected_ghost_driver = None
            self.selected_ghost_segment = None
            return True
        
        # Divider position for two-column layout
        divider_x = left + 280
        right_center_x = divider_x + (right - divider_x) // 2
        
        # Check driver row clicks (left column)
        row_height = 32
        start_y = top - 85
        visible_rows = min(len(results), 15)
        
        for i, entry in enumerate(results):
            if i >= visible_rows:
                break
            
            code = entry.get('code', '')
            row_top = start_y - (i * row_height)
            row_center_y = row_top - row_height // 2 + 2
            row_bottom = row_center_y - (row_height - 4) // 2
            row_top_bound = row_center_y + (row_height - 4) // 2
            
            if left + 20 <= x <= divider_x - 10 and row_bottom <= y <= row_top_bound:
                if self.selected_ghost_driver == code:
                    self.selected_ghost_driver = None
                    self.selected_ghost_segment = None
                else:
                    self.selected_ghost_driver = code
                    self.selected_ghost_segment = None
                return True
        
        # Check segment button clicks (right column, if driver selected)
        if self.selected_ghost_driver:
            driver_result = next((r for r in results if r.get('code') == self.selected_ghost_driver), None)
            if driver_result:
                btn_width = 200
                btn_height = 60
                btn_spacing = 15
                segment_start_y = top - 130
                
                segments = []
                if driver_result.get('Q1') is not None:
                    segments.append('Q1')
                if driver_result.get('Q2') is not None:
                    segments.append('Q2')
                if driver_result.get('Q3') is not None:
                    segments.append('Q3')
                
                for j, seg_name in enumerate(segments):
                    btn_y = segment_start_y - j * (btn_height + btn_spacing)
                    btn_left = right_center_x - btn_width // 2
                    btn_right = right_center_x + btn_width // 2
                    btn_bottom = btn_y - btn_height // 2
                    btn_top = btn_y + btn_height // 2
                    
                    if btn_left <= x <= btn_right and btn_bottom <= y <= btn_top:
                        self.selected_ghost_segment = seg_name
                        return True
                
                # Check confirm button (only when driver selected)
                confirm_y = bottom + 45
                confirm_left = right_center_x - 90
                confirm_right = right_center_x + 90
                confirm_bottom = confirm_y - 20
                confirm_top = confirm_y + 20
                
                if confirm_left <= x <= confirm_right and confirm_bottom <= y <= confirm_top:
                    if self.selected_ghost_segment:
                        if hasattr(window, "load_ghost_driver_telemetry"):
                            window.load_ghost_driver_telemetry(
                                self.selected_ghost_driver, 
                                self.selected_ghost_segment
                            )
                        window.show_ghost_selector = False
                        return True
        
        return True  # Consume all clicks when modal is visible


class DriverInfoComponent(BaseComponent):
    def __init__(self, left=20, width=220, min_top=220):
        self.left = left
        self.width = width
        self.min_top = min_top

    def draw(self, window):
        if not getattr(window, "selected_driver", None):
            return

        code = window.selected_driver
        if not window.frames: return

        idx = min(int(window.frame_index), window.n_frames - 1)
        frame = window.frames[idx]

        if code not in frame["drivers"]: return
        driver_pos = frame["drivers"][code]

        box_width = self.width
        box_height = 180  # Height for driver info panel

        center_x = self.left + box_width / 2

        default_y = window.height / 2
        weather_bottom = getattr(window, "weather_bottom", None)

        if weather_bottom:
            top_limit = weather_bottom - 20
            center_y = top_limit - (box_height / 2)
        else:
            center_y = default_y

        center_y -= 30

        # driver box height limit
        center_y = max(center_y, self.min_top + box_height / 2)

        # actual drawing area  (Top / Bottom / Left / Right)
        top = center_y + box_height / 2
        bottom = center_y - box_height / 2
        left = center_x - box_width / 2
        right = center_x + box_width / 2

        rect = arcade.XYWH(center_x, center_y, box_width, box_height)
        arcade.draw_rect_filled(rect, (0, 0, 0, 200))

        team_color = window.driver_colors.get(code, arcade.color.GRAY)
        arcade.draw_rect_outline(rect, team_color, 2)

        header_height = 30
        header_cy = top - (header_height / 2)
        header_rect = arcade.XYWH(center_x, header_cy, box_width, header_height)
        arcade.draw_rect_filled(header_rect, team_color)

        arcade.Text(f"Driver: {code}", left + 10, header_cy,
                    arcade.color.BLACK, 14, anchor_y="center", bold=True).draw()
        
        team_name = getattr(window, "driver_teams", {}).get(code, "")
        if team_name:
            arcade.Text(team_name, right - 10, header_cy,
                        arcade.color.BLACK, 10, anchor_x="right", anchor_y="center", italic=True).draw()

        header_bottom = top - header_height
        cursor_y = header_bottom - 25
        left_text_x = left + 15
        row_gap = 25

        # (A) Speed
        speed = driver_pos.get('speed', 0)
        arcade.Text(f"Speed: {speed:.0f} km/h", left_text_x, cursor_y, arcade.color.WHITE, 12, anchor_y="center").draw()
        cursor_y -= row_gap

        # (B) Gear
        gear = driver_pos.get('gear', '-')
        arcade.Text(f"Gear: {gear}", left_text_x, cursor_y, arcade.color.WHITE, 12, anchor_y="center").draw()
        cursor_y -= row_gap

        # (C) DRS
        drs_val = driver_pos.get('drs', 0)
        drs_str = "DRS: OFF"
        drs_color = arcade.color.GRAY
        bg_drs_color = (60, 60, 60)

        if drs_val in [10, 12, 14]:
            drs_str = "DRS: ON"
            drs_color = arcade.color.WHITE
            bg_drs_color = arcade.color.GREEN
        elif drs_val == 8:
            drs_str = "DRS: AVAIL"
            drs_color = arcade.color.BLACK
            bg_drs_color = arcade.color.YELLOW

        # Draw DRS status box
        drs_box_w, drs_box_h = 70, 22
        drs_box_x = left_text_x + drs_box_w/2
        arcade.draw_rect_filled(arcade.XYWH(drs_box_x, cursor_y, drs_box_w, drs_box_h), bg_drs_color)
        arcade.Text(drs_str, drs_box_x, cursor_y, drs_color, 11, anchor_x="center", anchor_y="center", bold=True).draw()
        
        cursor_y -= (row_gap + 10)

        # ---------------------------------------------------
        # vertical stick graphs (right side) - Throttle & Brake
        # ---------------------------------------------------
        throttle = driver_pos.get('throttle', 0)
        brake = driver_pos.get('brake', 0)

        t_ratio = max(0.0, min(1.0, throttle / 100.0))
        b_ratio = max(0.0, min(1.0, (brake / 100.0) if brake > 1.0 else brake))

        bar_width = 18 # Slimmer bars
        bar_max_height = 100 # Taller bars
        bar_bottom_y = bottom + 35

        right_section_center = right - 40

        # Throttle Bar
        th_x = right_section_center - 14
        bg_cy = bar_bottom_y + (bar_max_height / 2)
        arcade.draw_rect_filled(arcade.XYWH(th_x, bg_cy, bar_width, bar_max_height), (40, 40, 40))
        
        if t_ratio > 0:
            val_height = bar_max_height * t_ratio
            val_cy = bar_bottom_y + (val_height / 2)
            arcade.draw_rect_filled(arcade.XYWH(th_x, val_cy, bar_width, val_height), arcade.color.GREEN)
        
        arcade.Text("T", th_x, bar_bottom_y - 15, arcade.color.GREEN, 10, bold=True, anchor_x="center").draw()

        # Brake Bar
        br_x = right_section_center + 14
        arcade.draw_rect_filled(arcade.XYWH(br_x, bg_cy, bar_width, bar_max_height), (40, 40, 40))

        if b_ratio > 0:
            val_height = bar_max_height * b_ratio
            val_cy = bar_bottom_y + (val_height / 2)
            arcade.draw_rect_filled(arcade.XYWH(br_x, val_cy, bar_width, val_height), arcade.color.RED)

        arcade.Text("B", br_x, bar_bottom_y - 15, arcade.color.RED, 10, bold=True, anchor_x="center").draw()

    def _get_driver_color(self, window, code):
        return window.driver_colors.get(code, arcade.color.GRAY)
      
# Feature: race progress bar with event markers
class RaceProgressBarComponent(BaseComponent):
    """
    A visual progress bar showing race timeline with event markers:
    - DNF markers (red X)
    - Lap transition markers (vertical lines)
    - Flag markers (red/yellow rectangles)
    
    Uses best practices:
    - Single responsibility: only handles progress bar rendering
    - Efficient rendering with cached markers
    - Clear separation of concerns for event detection
    """
    
    # Event type constants for clear identification
    EVENT_DNF = "dnf"
    EVENT_LAP = "lap"
    EVENT_YELLOW_FLAG = "yellow_flag"
    EVENT_RED_FLAG = "red_flag"
    EVENT_SAFETY_CAR = "safety_car"
    EVENT_VSC = "vsc"
    
    # Color palette following F1 conventions
    COLORS = {
        "background": (30, 30, 30, 200),
        "progress_fill": (0, 180, 0),
        "progress_border": (100, 100, 100),
        "dnf": (220, 50, 50),
        "lap_marker": (80, 80, 80),
        "yellow_flag": (255, 220, 0),
        "red_flag": (220, 30, 30),
        "safety_car": (255, 140, 0),
        "vsc": (255, 165, 0),
        "text": (220, 220, 220),
        "current_position": (255, 255, 255),
    }
    
    def __init__(self, 
                 left_margin: int = 340, 
                 right_margin: int = 260,
                 bottom: int = 30,
                 height: int = 24,
                 marker_height: int = 16):
        """
        Initialize the progress bar component.
        
        Args:
            left_margin: Left margin from window edge
            right_margin: Right margin from window edge
            bottom: Distance from bottom of window
            height: Height of the progress bar
            marker_height: Height of event markers
        """
        self.left_margin = left_margin
        self.right_margin = right_margin
        self.bottom = bottom
        self.height = height
        self.marker_height = marker_height
        
        self._visible: bool = False
        
        # Cached data
        self._events: List[dict] = []
        self._total_frames: int = 0
        self._total_laps: int = 0
        self._bar_left: float = 0
        self._bar_width: float = 0
        
        # Hover state for tooltips
        self._hover_event: Optional[dict] = None
        self._mouse_x: float = 0
        self._mouse_y: float = 0
        
    def set_race_data(self, 
                      total_frames: int, 
                      total_laps: int,
                      events: List[dict]):
        """
        set the race data for the progress bar so the calc for markers can be done once time
        
        - total_frames: Total number of frames in the race
        - total_laps: Total number of laps in the race
        - events: List of event dictionaries with keys
        """
        self._total_frames = max(1, total_frames)
        self._total_laps = total_laps or 1
        self._events = sorted(events, key=lambda e: e.get("frame", 0))
    
    @property
    def visible(self) -> bool:
        return self._visible
    
    @visible.setter
    def visible(self, value: bool):
        self._visible = value
    
    def toggle_visibility(self) -> bool:
        """
        Toggle the visibility of the progress bar
        """
        self._visible = not self._visible
        return self._visible
        
    def _calculate_bar_dimensions(self, window):
        self._bar_left = self.left_margin
        self._bar_width = max(100, window.width - self.left_margin - self.right_margin)
        
    def _frame_to_x(self, frame: int, clamp: bool = True) -> float:
        """
        well here convert a frame number to an X position on the bar
        this must receive clamp=True to prevent out-of-bounds rendering
        Args:
            frame: Frame number to convert
            clamp: Whether to clamp frame to valid range [0, total_frames]
        """
        if self._total_frames <= 0:
            return self._bar_left
        
        # here we use Clamp frame to valid range to prevent rendering outside bar bounds
        if clamp:
            frame = max(0, min(frame, self._total_frames))
        
        progress = frame / self._total_frames
        return self._bar_left + (progress * self._bar_width)
    
    def _x_to_frame(self, x: float) -> int:
        # reverse of _frame_to_x
        if self._bar_width <= 0:
            return 0
        progress = (x - self._bar_left) / self._bar_width
        return int(progress * self._total_frames)
        
    def on_resize(self, window):
        self._calculate_bar_dimensions(window)
        
    def draw(self, window):
        """Render the progress bar with all markers"""
        # Skip rendering entirely if hidden
        if not self._visible:
            return
            
        self._calculate_bar_dimensions(window)
        
        current_frame = int(getattr(window, 'frame_index', 0))
        
        bar_center_y = self.bottom + self.height / 2
        
        # 1. Draw background bar
        bg_rect = arcade.XYWH(
            self._bar_left + self._bar_width / 2,
            bar_center_y,
            self._bar_width,
            self.height
        )
        arcade.draw_rect_filled(bg_rect, self.COLORS["background"])
        arcade.draw_rect_outline(bg_rect, self.COLORS["progress_border"], 2)
        
        # 2. Draw progress fill
        if self._total_frames > 0:
            progress_ratio = min(1.0, current_frame / self._total_frames)
            progress_width = progress_ratio * self._bar_width
            if progress_width > 0:
                progress_rect = arcade.XYWH(
                    self._bar_left + progress_width / 2,
                    bar_center_y,
                    progress_width,
                    self.height - 4
                )
                arcade.draw_rect_filled(progress_rect, self.COLORS["progress_fill"])
        
        # 3. Draw lap markers (vertical lines)
        if self._total_laps > 1:
            for lap in range(1, self._total_laps + 1):
                # Approximate frame for lap transition
                lap_frame = int((lap / self._total_laps) * self._total_frames)
                lap_x = self._frame_to_x(lap_frame)
                
                # Draw subtle vertical line
                arcade.draw_line(
                    lap_x, self.bottom + 2,
                    lap_x, self.bottom + self.height - 2,
                    self.COLORS["lap_marker"], 1
                )
                
                # Draw lap number below for major laps (every 5 laps or first/last)
                if lap == 1 or lap == self._total_laps or lap % 10 == 0:
                    arcade.Text(
                        str(lap),
                        lap_x, self.bottom - 4,
                        self.COLORS["text"], 9,
                        anchor_x="center", anchor_y="top"
                    ).draw()
        
        # 4. Draw event markers
        for event in self._events:
            event_x = self._frame_to_x(event.get("frame", 0))
            self._draw_event_marker(event, event_x, bar_center_y)
        
        # 5. Draw current position indicator (playhead)
        current_x = self._frame_to_x(current_frame)
        arcade.draw_line(
            current_x, self.bottom - 2,
            current_x, self.bottom + self.height + 2,
            self.COLORS["current_position"], 3
        )
        
        # 6. Draw legend
        self._draw_legend(window)
    
    # 7. Draw tooltips and overlays after the main draw to prevent them being occluded
    def draw_overlays(self, window):
        """Draw tooltips and other overlays that should appear on top of all UI elements."""
        if not self._visible:
            return
        # Draw hover tooltip if applicable
        if self._hover_event:
            self._draw_tooltip(window, self._hover_event)
            
    def _draw_event_marker(self, event: dict, x: float, center_y: float):
        """Draw a single event marker based on type."""
        event_type = event.get("type", "")
        marker_top = self.bottom + self.height + self.marker_height
        marker_bottom = self.bottom + self.height
        
        if event_type == self.EVENT_DNF:
            # Draw red X marker above the bar
            size = 6
            color = self.COLORS["dnf"]
            y = marker_top - size
            arcade.draw_line(x - size, y - size, x + size, y + size, color, 2)
            arcade.draw_line(x - size, y + size, x + size, y - size, color, 2)
            
        elif event_type == self.EVENT_YELLOW_FLAG:
            # Draw yellow flag indicator on the bar
            self._draw_flag_segment(event, self.COLORS["yellow_flag"])
            
        elif event_type == self.EVENT_RED_FLAG:
            # Draw red flag indicator on the bar
            self._draw_flag_segment(event, self.COLORS["red_flag"])
            
        elif event_type == self.EVENT_SAFETY_CAR:
            # Draw orange segment for safety car
            self._draw_flag_segment(event, self.COLORS["safety_car"])
            
        elif event_type == self.EVENT_VSC:
            # Draw amber segment for VSC
            self._draw_flag_segment(event, self.COLORS["vsc"])
            
    def _draw_flag_segment(self, event: dict, color: tuple):
        start_frame = event.get("frame", 0)
        end_frame = event.get("end_frame", start_frame + 100)  # default duration
        
        clamped_start = max(0, min(start_frame, self._total_frames))
        clamped_end = max(0, min(end_frame, self._total_frames))
        
        if clamped_start >= clamped_end:
            # after clamping, if start >= end, the segment is fully outside the
            # visible race window (e.g., flag ended before frame 0)
            return
        
        # Convert clamped frames to X positions
        start_x = self._frame_to_x(clamped_start)
        end_x = self._frame_to_x(clamped_end)
        
        # Additional safety: clamp X positions to bar boundaries.
        # This provides defense-in-depth against floating-point edge cases
        # that might otherwise cause slight visual overflow on some platforms
        bar_right = self._bar_left + self._bar_width
        start_x = max(self._bar_left, min(start_x, bar_right))
        end_x = max(self._bar_left, min(end_x, bar_right))
        
        # Calculate segment width with minimum visibility threshold
        segment_width = end_x - start_x
        
        # Skip segments with zero or negative visible width after clamping
        if segment_width <= 0:
            return
        
        # Ensure minimum width for visibility (thin flags are hard to see)
        segment_width = max(4, segment_width)
        
        # Draw as a thin bar above the main progress bar
        segment_rect = arcade.XYWH(
            start_x + segment_width / 2,
            self.bottom + self.height + 4,
            segment_width,
            6
        )
        arcade.draw_rect_filled(segment_rect, color)
        
    def _draw_tooltip(self, window, event: dict):
        event_type = event.get("type", "")
        label = event.get("label", "")
        lap = event.get("lap", "")
        
        # Build tooltip text
        type_names = {
            self.EVENT_DNF: "DNF",
            self.EVENT_YELLOW_FLAG: "Yellow Flag",
            self.EVENT_RED_FLAG: "Red Flag",
            self.EVENT_SAFETY_CAR: "Safety Car",
            self.EVENT_VSC: "Virtual SC",
        }
        
        tooltip_text = type_names.get(event_type, "Event")
        if label:
            tooltip_text = f"{tooltip_text}: {label}"
        if lap:
            tooltip_text = f"{tooltip_text} (Lap {lap})"
            
        # Calculate position
        event_x = self._frame_to_x(event.get("frame", 0))
        tooltip_x = min(max(event_x, 100), window.width - 100)
        tooltip_y = self.bottom + self.height + self.marker_height + 20
        
        # Draw tooltip background
        padding = 8
        text_obj = arcade.Text(tooltip_text, 0, 0, (255, 255, 255), 12)
        text_width = text_obj.content_width
        
        bg_rect = arcade.XYWH(
            tooltip_x,
            tooltip_y,
            text_width + padding * 2,
            20
        )
        arcade.draw_rect_filled(bg_rect, (40, 40, 40, 230))
        arcade.draw_rect_outline(bg_rect, (100, 100, 100), 1)
        
        # Draw text
        arcade.Text(
            tooltip_text,
            tooltip_x, tooltip_y,
            (255, 255, 255), 12,
            anchor_x="center", anchor_y="center"
        ).draw()
        
    def _draw_legend(self, window):
        """Draw a small legend explaining the markers."""
        legend_items = [
            (self.COLORS["yellow_flag"], "■", "Yellow"),
            (self.COLORS["red_flag"], "■", "Red"),
            (self.COLORS["safety_car"], "■", "SC"),
            (self.COLORS["vsc"], "■", "VSC"),
        ]
        
        legend_x = self._bar_left + self._bar_width + 50
        legend_y = self.bottom + self.height / 2
        
        for i, (color, symbol, label) in enumerate(legend_items):
            x = legend_x + (i * 45)
            arcade.Text(
                symbol,
                x, legend_y + 2,
                color, 10, bold=True,
                anchor_x="center", anchor_y="center"
            ).draw()
            arcade.Text(
                label,
                x, legend_y - 10,
                self.COLORS["text"], 8,
                anchor_x="center", anchor_y="top"
            ).draw()
        
    def on_mouse_motion(self, window, x: float, y: float, dx: float, dy: float):
        """Handle mouse motion for hover effects."""
        if not self._visible:
            return
            
        self._mouse_x = x
        self._mouse_y = y
        
        # Check if mouse is over the progress bar area
        if (self._bar_left <= x <= self._bar_left + self._bar_width and
            self.bottom <= y <= self.bottom + self.height + self.marker_height + 10):
            
            # Find nearest event
            mouse_frame = self._x_to_frame(x)
            nearest_event = None
            min_dist = float('inf')
            
            for event in self._events:
                event_frame = event.get("frame", 0)
                dist = abs(event_frame - mouse_frame)
                if dist < min_dist and dist < self._total_frames * 0.02:  # Within 2% of timeline
                    min_dist = dist
                    nearest_event = event
                    
            self._hover_event = nearest_event
        else:
            self._hover_event = None
            
    def on_mouse_press(self, window, x: float, y: float, button: int, modifiers: int):
        """Handle mouse click to seek to position."""
        if not self._visible:
            return False
            
        if (self._bar_left <= x <= self._bar_left + self._bar_width and
            self.bottom - 5 <= y <= self.bottom + self.height + 5):
            
            # Seek to clicked position
            target_frame = self._x_to_frame(x)
            if hasattr(window, 'frame_index'):
                window.frame_index = float(max(0, min(target_frame, self._total_frames - 1)))
            return True
        return False

# Feature: control race playback (play/pause, speed control, rewind/fast-forward)
class RaceControlsComponent(BaseComponent):
    """
    A visual component with playback control buttons:
    - Rewind button (left)
    - Play/Pause button (center)
    - Forward button (right)
    """
    def __init__(self, center_x: int = 100, center_y: int = 60, button_size: int = 40):
        self.center_x = center_x
        self.center_y = center_y
        self.button_size = button_size
        self.button_spacing = 70
        self.speed_container_offset = 200
        self._hide_speed_text = False
        self._control_textures = {}
        
        # Button rectangles for hit testing
        self.rewind_rect = None
        self.play_pause_rect = None
        self.forward_rect = None
        self.speed_increase_rect = None
        self.speed_decrease_rect = None
        
        # Hover state
        self.hover_button = None  # 'rewind/forward', 'play/pause', 'speed_increase', 'speed_decrease'
        # Flash feedback state for keyboard shortcuts
        self._flash_button = None
        self._flash_timer = 0.0
        self._flash_duration = 0.3  # seconds

        _controls_folder = os.path.join("images", "controls")
        if os.path.exists(_controls_folder):
            for filename in os.listdir(_controls_folder):
                if filename.lower().endswith(('.png', '.jpg', '.jpeg')):
                    texture_name = os.path.splitext(filename)[0]
                    texture_path = os.path.join(_controls_folder, filename)
                    self._control_textures[texture_name] = arcade.load_texture(texture_path)

    def on_resize(self, window):
        """Recalculate control positions on window resize."""
        self.center_x = window.width / 2
        # Scale spacing and offset proportionally to window width (based on 1920px reference)
        self.button_spacing = window.width * (70 / 1920)
        self.speed_container_offset = window.width * (200 / 1920)
        self._hide_speed_text = window.width < 1000
    
    def on_update(self, delta_time: float):
        """Update flash timer for keyboard feedback animation."""
        if self._flash_timer > 0:
            self._flash_timer = max(0, self._flash_timer - delta_time)
            if self._flash_timer == 0:
                self._flash_button = None
    
    def flash_button(self, button_name: str):
        """Trigger a visual flash effect for a button (used for keyboard feedback)."""
        self._flash_button = button_name
        self._flash_timer = self._flash_duration

    def draw(self, window):
        """Draw the three playback control buttons."""
        is_paused = getattr(window, 'paused', False)
        
        # Button positions
        rewind_x = self.center_x - self.button_spacing
        play_x = self.center_x
        forward_x = self.center_x + self.button_spacing
    
        self._draw_rewind_icon(rewind_x, self.center_y)
        
        if is_paused:
            self._draw_play_icon(play_x, self.center_y)
        else:
            self._draw_pause_icon(play_x, self.center_y)

        self._draw_forward_icon(forward_x, self.center_y)

        self._draw_speed_comp(forward_x + self.speed_container_offset, self.center_y, getattr(window, 'playback_speed', 1.0))

    def draw_hover_effect(self, button_name: str, x: float, y: float, radius_offset: int = 2, border_width: int = 4):
        """Draw hover outline effect for a button if it's currently hovered."""
        if self.hover_button == button_name and getattr(self, f"{button_name}_rect", None):
            arcade.draw_circle_outline(x, y, self.button_size // 2 + radius_offset, arcade.color.WHITE, border_width)
        
        # Show flash effect for keyboard feedback
        if self._flash_button == button_name and self._flash_timer > 0:
            # Pulsing ring effect based on timer
            alpha = int(255 * (self._flash_timer / self._flash_duration))
            flash_color = (*arcade.color.DIM_GRAY[:3], alpha)
            arcade.draw_circle_outline(x, y, self.button_size // 2 + radius_offset + 2, flash_color, border_width + 1)

    def _draw_play_icon(self, x: float, y: float):
        self.draw_hover_effect('play_pause', x, self.center_y)
        if 'play' in self._control_textures:
            texture = self._control_textures['play']
            rect = arcade.XYWH(x, y, self.button_size, self.button_size)
            self.play_pause_rect = (x - self.button_size//2, y - self.button_size//2,
                                   x + self.button_size//2, y + self.button_size//2)
            arcade.draw_texture_rect(texture, rect, alpha=255)
    def _draw_pause_icon(self, x: float, y: float):
        self.draw_hover_effect('play_pause', x, self.center_y)
        if 'pause' in self._control_textures:
            texture = self._control_textures['pause']
            rect = arcade.XYWH(x, y, self.button_size, self.button_size)
            self.play_pause_rect = (x - self.button_size//2, y - self.button_size//2,
                                   x + self.button_size//2, y + self.button_size//2)
            arcade.draw_texture_rect(texture, rect, alpha=255)
    def _draw_forward_icon(self, x: float, y: float):
        self.draw_hover_effect('forward', x, self.center_y)
        if 'rewind' in self._control_textures:
            texture = self._control_textures['rewind']
            rect = arcade.XYWH(x, y, self.button_size, self.button_size)
            self.forward_rect = (x - self.button_size//2, y - self.button_size//2,
                                x + self.button_size//2, y + self.button_size//2)
            arcade.draw_texture_rect(texture, rect, angle=180, alpha=255)
    def _draw_rewind_icon(self, x: float, y: float):
        self.draw_hover_effect('rewind', x, self.center_y)
        if 'rewind' in self._control_textures:
            texture = self._control_textures['rewind']
            rect = arcade.XYWH(x, y, self.button_size, self.button_size)
            self.rewind_rect = (x - self.button_size//2, y - self.button_size//2,
                               x + self.button_size//2, y + self.button_size//2)
            arcade.draw_texture_rect(texture, rect, alpha=255)
    def _draw_speed_comp(self, x: float, y: float, speed: float):
        """Draw speed multiplier text."""
        if 'speed+' and 'speed-' in self._control_textures:
            texture_plus = self._control_textures['speed+']
            texture_minus = self._control_textures['speed-']
            
            # Container dimensions
            if self._hide_speed_text:
                container_width = self.button_size * 2.4
            else:
                container_width = self.button_size * 3.6
            container_height = self.button_size * 1.2
            
            # Draw container background box
            rect_container = arcade.XYWH(x, y, container_width, container_height)
            arcade.draw_rect_filled(rect_container, (40, 40, 40, 200))

            # Button positions inside container
            button_offset = (container_width / 2) - (self.button_size / 2) - 5
            
            rect_minus = arcade.XYWH(x - button_offset, y, self.button_size, self.button_size)
            rect_plus = arcade.XYWH(x + button_offset, y, self.button_size, self.button_size)
            
            self.speed_decrease_rect = (x - button_offset - self.button_size//2, y - self.button_size//2,
                                       x - button_offset + self.button_size//2, y + self.button_size//2)
            self.speed_increase_rect = (x + button_offset - self.button_size//2, y - self.button_size//2,
                                       x + button_offset + self.button_size//2, y + self.button_size//2)
            
            # Draw minus button
            arcade.draw_texture_rect(texture_minus, rect_minus, alpha=255)
            
            # Draw speed text in center
            if not self._hide_speed_text:
                arcade.Text(f"{speed:.1f}x", x, y - 5,
                            arcade.color.WHITE, 14,
                            anchor_x="center",
                            bold=True).draw()
            
            # Draw plus button
            arcade.draw_texture_rect(texture_plus, rect_plus, alpha=255)

            # Draw hover highlights for speed buttons
            self.draw_hover_effect('speed_increase', rect_plus.center_x, rect_plus.center_y, radius_offset=1, border_width=2)
            self.draw_hover_effect('speed_decrease', rect_minus.center_x, rect_minus.center_y, radius_offset=1, border_width=2)
            

    def on_mouse_motion(self, window, x: float, y: float, dx: float, dy: float):
        """Handle mouse hover effects."""
        if self._point_in_rect(x, y, self.rewind_rect):
            self.hover_button = 'rewind'
        elif self._point_in_rect(x, y, self.play_pause_rect):
            self.hover_button = 'play_pause'
        elif self._point_in_rect(x, y, self.forward_rect):
            self.hover_button = 'forward'
        elif self._point_in_rect(x, y, self.speed_increase_rect):
            self.hover_button = 'speed_increase'
        elif self._point_in_rect(x, y, self.speed_decrease_rect):
            self.hover_button = 'speed_decrease'
        else:
            self.hover_button = None
    
    def on_mouse_press(self, window, x: float, y: float, button: int, modifiers: int):
        """Handle button clicks."""
        if self._point_in_rect(x, y, self.rewind_rect):
            # Rewind 10 frames
            if hasattr(window, 'frame_index'):
                window.frame_index = int(max(0, window.frame_index - 10))
            return True
        elif self._point_in_rect(x, y, self.play_pause_rect):
            # Toggle pause
            if hasattr(window, 'paused'):
                window.paused = not window.paused
            return True
        elif self._point_in_rect(x, y, self.forward_rect):
            # Forward 10 frames
            if hasattr(window, 'frame_index') and hasattr(window, 'n_frames'):
                window.frame_index = int(min(window.n_frames - 1, window.frame_index + 10))
            return True
        elif self._point_in_rect(x, y,self.speed_increase_rect):
            # Increase speed
            if hasattr(window, 'playback_speed'):
                window.playback_speed = window.playback_speed * 2
            return True
        elif self._point_in_rect(x, y,self.speed_decrease_rect):
            # Decrease speed
            if hasattr(window, 'playback_speed'):
                window.playback_speed = max(0.1, window.playback_speed / 2)
            return True
        return False
    
    def _point_in_rect(self, x: float, y: float, rect: tuple[float, float, float, float] | None) -> bool:
        """Check if point is inside rectangle."""
        if rect is None:
            return False
        left, bottom, right, top = rect
        return left <= x <= right and bottom <= y <= top

def extract_race_events(frames: List[dict], track_statuses: List[dict], total_laps: int) -> List[dict]:
    """
    Extract race events from frame data for the progress bar.
    
    This function analyzes the telemetry frames to identify:
    - DNF events (when a driver stops appearing)
    - Leader changes (when the P1 position changes hands)
    - Flag events (from track_statuses)
    
    Args:
        frames: List of frame dictionaries from telemetry
        track_statuses: List of track status events
        total_laps: Total number of laps in the race
        
    Returns:
        List of event dictionaries for the progress bar
    """
    events = []
    
    if not frames:
        return events
        
    n_frames = len(frames)
    
    # Track drivers present in each frame
    prev_drivers = set()
    
    # Sample frames at regular intervals for performance (every 25 frames = 1 second)
    sample_rate = 25
    
    for i in range(0, n_frames, sample_rate):
        frame = frames[i]
        drivers_data = frame.get("drivers", {})
        current_drivers = set(drivers_data.keys())
        
        # Detect DNFs (drivers who disappeared)
        if prev_drivers:
            dnf_drivers = prev_drivers - current_drivers
            for driver_code in dnf_drivers:
                # Get the lap from previous frame if available
                prev_frame = frames[max(0, i - sample_rate)]
                driver_info = prev_frame.get("drivers", {}).get(driver_code, {})
                lap = driver_info.get("lap", "?")
                
                events.append({
                    "type": RaceProgressBarComponent.EVENT_DNF,
                    "frame": i,
                    "label": driver_code,
                    "lap": lap,
                })
        
        prev_drivers = current_drivers
    
    # Add flag events from track_statuses
    for status in track_statuses:
        status_code = str(status.get("status", ""))
        start_time = status.get("start_time", 0)
        end_time = status.get("end_time")
        
        # Convert time to frame (assuming 25 FPS)
        fps = 25
        start_frame = int(start_time * fps)
        end_frame = int(end_time * fps) if end_time else start_frame + 250  # Default 10 seconds
        
        # This prevents rendering artifacts from pre-race track status events
        # that shouldn't appear on the timeline... Events that span frame 0
        # (start < 0 but end > 0) are kept; the drawing code will clamp them
        if end_frame <= 0:
            continue
        
        # Note: The drawing code also clamps, but normalizing here improves data quality
        if n_frames > 0:
            end_frame = min(end_frame, n_frames)
        
        event_type = None
        if status_code == "2":  # Yellow flag
            event_type = RaceProgressBarComponent.EVENT_YELLOW_FLAG
        elif status_code == "4":  # Safety Car
            event_type = RaceProgressBarComponent.EVENT_SAFETY_CAR
        elif status_code == "5":  # Red flag
            event_type = RaceProgressBarComponent.EVENT_RED_FLAG
        elif status_code in ("6", "7"):  # VSC
            event_type = RaceProgressBarComponent.EVENT_VSC
            
        if event_type:
            events.append({
                "type": event_type,
                "frame": start_frame,
                "end_frame": end_frame,
                "label": "",
                "lap": None,
            })
    
    return events


# Build track geometry from example lap telemetry


class RaceInfoComponent(BaseComponent):
    """
    Display race information (country, track name, year, round) in the GUI.
    Users can toggle individual fields on/off to avoid visual clutter.
    """
    
    def __init__(self, right_margin: int = 260, top_offset: int = 40):
        """
        Initialize the race info component.
        
        Args:
            right_margin: Right margin from window edge
            top_offset: Distance from top of window
        """
        self.right_margin = right_margin
        self.top_offset = top_offset
        
        # Race information
        self.country: str = ""
        self.track_name: str = ""
        self.year: str = ""
        self.round: str = ""
        self.track_status: str = "GREEN"
        
        # Visibility toggles for each field
        self._show_panel: bool = True
        self._show_country: bool = False
        self._show_track: bool = True
        self._show_year: bool = True
        self._show_round: bool = False
        
    def set_race_info(self, country: str = "", track_name: str = "", year: str = "", round_num: str = ""):
        """Set the race information to display."""
        self.country = country
        self.track_name = track_name
        self.year = str(year) if year else ""
        self.round = str(round_num) if round_num else ""
        
    def set_track_status(self, status: str):
        """Set the current track status (e.g. GREEN, YELLOW, SAFETY CAR)."""
        self.track_status = status
        
    def toggle_panel(self) -> bool:
        """Toggle the entire panel visibility."""
        self._show_panel = not self._show_panel
        return self._show_panel
        
    def toggle_country(self) -> bool:
        """Toggle country visibility."""
        self._show_country = not self._show_country
        return self._show_country
        
    def toggle_track(self) -> bool:
        """Toggle track name visibility."""
        self._show_track = not self._show_track
        return self._show_track
        
    def toggle_year(self) -> bool:
        """Toggle year visibility."""
        self._show_year = not self._show_year
        return self._show_year
        
    def toggle_round(self) -> bool:
        """Toggle round visibility."""
        self._show_round = not self._show_round
        return self._show_round
        
    def draw(self, window):
        """Render the race information using a modern glass panel."""
        if not self._show_panel:
            return
            
        visible_fields = []
        if self._show_country and self.country: visible_fields.append(("Country", self.country))
        if self._show_track and self.track_name: visible_fields.append(("Track", self.track_name))
        if self._show_year and self.year: visible_fields.append(("Year", self.year))
        if self.track_status and self.track_status != "GREEN": visible_fields.append(("Status", self.track_status))
        if self._show_round and self.round: visible_fields.append(("Round", self.round))
            
        if not visible_fields: return

        line_height = 22
        padding = 12
        box_width = 300
        box_height = len(visible_fields) * line_height + 40
        
        spacing_from_right = self.right_margin + 20
        center_x = window.width - spacing_from_right - (box_width / 2)
        center_y = window.height - self.top_offset - (box_height / 2)
        
        GlassPanel.draw(center_x, center_y, box_width, box_height, title="SESSION INFO")
        
        cursor_y = center_y + (box_height / 2) - 45
        for label, value in visible_fields:
            arcade.Text(f"{label}:", center_x - (box_width/2) + 15, cursor_y, arcade.color.LIGHT_GRAY, 11, anchor_x="left", anchor_y="center").draw()
            arcade.Text(str(value), center_x + (box_width/2) - 15, cursor_y, arcade.color.WHITE, 12, bold=True, anchor_x="right", anchor_y="center").draw()
            cursor_y -= line_height

def build_track_from_example_lap(example_lap, track_width=200):
    drs_zones = plotDRSzones(example_lap)
    plot_x_ref = example_lap["X"]
    plot_y_ref = example_lap["Y"]

    # compute tangents
    dx = np.gradient(plot_x_ref)
    dy = np.gradient(plot_y_ref)

    norm = np.sqrt(dx**2 + dy**2)
    norm[norm == 0] = 1.0
    dx /= norm
    dy /= norm

    nx = -dy
    ny = dx

    x_outer = plot_x_ref + nx * (track_width / 2)
    y_outer = plot_y_ref + ny * (track_width / 2)
    x_inner = plot_x_ref - nx * (track_width / 2)
    y_inner = plot_y_ref - ny * (track_width / 2)

    # world bounds
    x_min = min(plot_x_ref.min(), x_inner.min(), x_outer.min())
    x_max = max(plot_x_ref.max(), x_inner.max(), x_outer.max())
    y_min = min(plot_y_ref.min(), y_inner.min(), y_outer.min())
    y_max = max(plot_y_ref.max(), y_inner.max(), y_outer.max())

    return (plot_x_ref, plot_y_ref, x_inner, y_inner, x_outer, y_outer,
            x_min, x_max, y_min, y_max, drs_zones)

# Plot DRS Zones along the track sides to show DRS Zones on the track
def plotDRSzones(example_lap):
    if "DRS" not in example_lap:
        return []
        
    x_val = example_lap["X"]
    y_val = example_lap["Y"]
    drs_zones = []
    drs_start = None
    
    # 8 = DRS available, 10/12/14 = DRS active
    # By including 8, we catch the whole zone where DRS is permitted
    for i, val in enumerate(example_lap["DRS"]):
        if val in [8, 10, 12, 14]:
            if drs_start is None:
                drs_start = i
        else:
            if drs_start is not None:
                drs_end = i - 1
                # Handle edge case where index wraps or is out of bounds
                if drs_end >= drs_start:
                    zone = {
                        "start": {"x": x_val.iloc[drs_start], "y": y_val.iloc[drs_start], "index": drs_start},
                        "end": {"x": x_val.iloc[drs_end], "y": y_val.iloc[drs_end], "index": drs_end}
                    }
                    drs_zones.append(zone)
                drs_start = None
    
    if drs_start is not None:
        drs_end = len(example_lap["DRS"]) - 1
        zone = {
            "start": {"x": x_val.iloc[drs_start], "y": y_val.iloc[drs_start], "index": drs_start},
            "end": {"x": x_val.iloc[drs_end], "y": y_val.iloc[drs_end], "index": drs_end}
        }
        drs_zones.append(zone)
    
    return drs_zones

class GlassPanel:
    """A utility class to draw modern macOS-style glassmorphism panels."""

    # F1 Theme Colors
    F1_RED = (225, 6, 0)
    F1_DARK = (21, 21, 30)
    F1_ACCENT = (0, 102, 204)

    @staticmethod
    def draw(x, y, width, height, title=None, color=(21, 21, 30, 220), border_color=(255, 255, 255, 40), accent_color=None):
        # Outer shadow for depth (macOS style)
        arcade.draw_rect_filled(arcade.XYWH(x + 3, y - 3, width, height), (0, 0, 0, 40))
        arcade.draw_rect_filled(arcade.XYWH(x + 1, y - 1, width, height), (0, 0, 0, 20))

        # Main background with subtle gradient effect (darker at bottom)
        arcade.draw_rect_filled(arcade.XYWH(x, y, width, height), color)

        # Inner highlight (top edge - simulates light from above)
        arcade.draw_line(x - width/2 + 1, y + height/2 - 1, x + width/2 - 1, y + height/2 - 1, (255, 255, 255, 15), 1)

        # Border with subtle glow
        arcade.draw_rect_outline(arcade.XYWH(x, y, width, height), border_color, 1)
        
        if title:
            # Modern header bar at top of panel
            header_height = 28
            header_y = y + (height / 2) - (header_height / 2)

            # Header background with subtle gradient
            arcade.draw_rect_filled(arcade.XYWH(x, header_y, width, header_height), (255, 255, 255, 12))

            # Accent line (F1 red) at top of header
            if accent_color:
                arcade.draw_line(x - width/2, header_y + header_height/2, x + width/2, header_y + header_height/2, accent_color + (255,), 2)

            # Title text with subtle shadow
            arcade.Text(title, x - (width/2) + 13, header_y - 1, (0, 0, 0, 100), 10, bold=True, anchor_x="left", anchor_y="center").draw()
            arcade.Text(title, x - (width/2) + 12, header_y, (220, 220, 220), 10, bold=True, anchor_x="left", anchor_y="center").draw()


class RaceControlComponent(BaseComponent):
    def __init__(self, width=400, height=200, margin=20):
        self.width = width
        self.height = height
        self.margin = margin
        self.visible = False # Start hidden as requested (button to open)

    def draw(self, window):
        # Coordinates for toggle button (Bottom Right)
        btn_w, btn_h = 100, 35
        btn_x = window.width - self.margin - btn_w/2
        btn_y = self.margin + btn_h/2
        
        # Draw Toggle Button
        btn_color = (0, 100, 200, 200) if not self.visible else (200, 50, 50, 200)
        arcade.draw_rect_filled(arcade.XYWH(btn_x, btn_y, btn_w, btn_h), btn_color)
        arcade.draw_rect_outline(arcade.XYWH(btn_x, btn_y, btn_w, btn_h), arcade.color.WHITE, 1)
        arcade.Text("MESSAGES", btn_x, btn_y, arcade.color.WHITE, 10, bold=True, anchor_x="center", anchor_y="center").draw()

        if not self.visible:
            return

        # didn't draw without data
        if not hasattr(window, 'race_control_messages') or not window.race_control_messages:
            return

        idx = min(int(window.frame_index), window.n_frames - 1)
        current_time = window.frames[idx]["t"]

        # [coordinate] Bottom Right (above button)
        rc_x_center = window.width - self.margin - (self.width / 2)
        rc_y_center = self.margin + btn_h + self.margin + (self.height / 2)

        # Glass background
        GlassPanel.draw(rc_x_center, rc_y_center, self.width, self.height, title="RACE CONTROL LOG")
        # filtering messages & aligning
        valid_msgs = [m for m in window.race_control_messages if m['time'] <= current_time]
        valid_msgs.sort(key=lambda x: x['time'], reverse=True)
        display_msgs = valid_msgs[:5]

        start_y = rc_y_center + (self.height / 2) - 35
        line_height = 18

        if not display_msgs:
            arcade.Text("No messages yet", rc_x_center, rc_y_center,
                        arcade.color.GRAY, 10, anchor_x="center").draw()

        for i, msg in enumerate(display_msgs):
            m_time = msg['time']
            time_str = f"{int(m_time // 60):02}:{int(m_time % 60):02}" if m_time >= 0 else "PRE"
            full_text = f"[{time_str}] {msg['message']}"

            if len(full_text) > 55: full_text = full_text[:52] + "..."

            text_color = arcade.color.WHITE
            upper_text = full_text.upper()
            if 'YELLOW' in upper_text:
                text_color = arcade.color.YELLOW
            elif 'RED' in upper_text:
                text_color = arcade.color.RED
            elif 'SAFETY' in upper_text or 'VSC' in upper_text:
                text_color = arcade.color.ORANGE
            elif 'BLACK' in upper_text or 'PENALTY' in upper_text:
                text_color = (255, 100, 100)
            elif 'GREEN' in upper_text:
                text_color = arcade.color.GREEN
            elif 'CLEAR' in upper_text:
                text_color = arcade.color.LIGHT_BLUE

            draw_y = start_y - (i * line_height)
            # Split text if too long
            max_len = 50
            if len(full_text) > max_len:
                words = full_text.split(' ')
                lines = []
                current_line = []
                for word in words:
                    if len(' '.join(current_line + [word])) <= max_len:
                        current_line.append(word)
                    else:
                        lines.append(' '.join(current_line))
                        current_line = [word]
                if current_line:
                    lines.append(' '.join(current_line))
                
                for j, line in enumerate(lines):
                     arcade.Text(line.upper(), rc_x_center - (self.width / 2) + 10, draw_y - (j * line_height),
                            text_color, 11, anchor_x="left", anchor_y="top").draw()
            else:
                arcade.Text(full_text.upper(), rc_x_center - (self.width / 2) + 10, draw_y,
                            text_color, 11, anchor_x="left", anchor_y="top").draw()

    def on_mouse_press(self, window, x: float, y: float, button: int, modifiers: int) -> bool:
        btn_w, btn_h = 100, 35
        btn_x = window.width - self.margin - btn_w/2
        btn_y = self.margin + btn_h/2
        
        if btn_x - btn_w/2 <= x <= btn_x + btn_w/2 and btn_y - btn_h/2 <= y <= btn_y + btn_h/2:
            self.visible = not self.visible
            return True
        return False

class ModernHUD:
    """Modern macOS-style HUD for race information display."""

    @staticmethod
    def draw(window, lap, total_laps, time_s, playback_speed, track_status="1"):
        width, height = 300, 100
        x = 20 + width/2
        y = window.height - 20 - height/2

        # Flag status colors with glow effect
        flag_configs = {
            "1": {"color": (0, 200, 0), "label": "GREEN FLAG", "glow": False},
            "2": {"color": (255, 230, 0), "label": "YELLOW FLAG", "glow": True},
            "4": {"color": (255, 140, 0), "label": "SAFETY CAR", "glow": True},
            "5": {"color": (255, 0, 0), "label": "RED FLAG", "glow": True},
            "6": {"color": (255, 100, 0), "label": "VSC", "glow": True},
            "7": {"color": (255, 255, 255), "label": "CHEQUERED", "glow": False},
        }
        flag_config = flag_configs.get(track_status, {"color": (100, 100, 100), "label": "", "glow": False})

        # Draw glow effect for active flags
        if flag_config["glow"]:
            glow_color = flag_config["color"] + (30,)
            arcade.draw_rect_filled(arcade.XYWH(x, y, width + 10, height + 10), glow_color)

        # Main panel
        border_color = flag_config["color"] + (100,) if flag_config["glow"] else (255, 255, 255, 40)
        GlassPanel.draw(x, y, width, height, color=(21, 21, 30, 230), border_color=border_color)

        # Time formatting
        minutes = int(time_s // 60)
        seconds = int(time_s % 60)
        time_str = f"{minutes:02}:{seconds:02}"

        inner_x = x - width/2 + 18
        inner_top = y + height/2 - 18

        # LAP indicator with large number
        arcade.Text("LAP", inner_x, inner_top, (150, 150, 150), 10, anchor_x="left", anchor_y="top").draw()
        lap_text = f"{lap}"
        arcade.Text(lap_text, inner_x, inner_top - 15, arcade.color.WHITE, 32, bold=True, anchor_x="left", anchor_y="top").draw()
        if total_laps:
            lap_width = len(lap_text) * 20
            arcade.Text(f"/{total_laps}", inner_x + lap_width + 5, inner_top - 25, (120, 120, 120), 14, anchor_x="left", anchor_y="top").draw()

        # Session time
        arcade.Text("TIME", x + width/2 - 18, inner_top, (150, 150, 150), 10, anchor_x="right", anchor_y="top").draw()
        arcade.Text(time_str, x + width/2 - 18, inner_top - 18, (255, 180, 0), 22, bold=True, anchor_x="right", anchor_y="top").draw()

        # Playback speed pill
        speed_text = f"{playback_speed:.1f}x"
        pill_width = 45
        pill_x = x + width/2 - pill_width/2 - 10
        pill_y = y - height/2 + 18
        arcade.draw_rect_filled(arcade.XYWH(pill_x, pill_y, pill_width, 20), (60, 60, 70, 200))
        arcade.draw_rect_outline(arcade.XYWH(pill_x, pill_y, pill_width, 20), (100, 100, 110), 1)
        arcade.Text(speed_text, pill_x, pill_y, arcade.color.WHITE, 11, anchor_x="center", anchor_y="center").draw()

        # Flag status label (if active)
        if flag_config["label"] and track_status != "1":
            label_x = inner_x
            label_y = y - height/2 + 18
            arcade.draw_rect_filled(arcade.XYWH(label_x + 50, label_y, 100, 20), flag_config["color"] + (200,))
            arcade.Text(flag_config["label"], label_x + 50, label_y, arcade.color.BLACK, 10, bold=True, anchor_x="center", anchor_y="center").draw()

class ControlHelpOverlay(BaseComponent):
    def __init__(self):
        self.visible = False
        
    def draw(self, window):
        if not self.visible:
            # Draw a subtle "HELP" trigger button at bottom left
            arcade.draw_rect_filled(arcade.XYWH(60, 40, 80, 40), (255, 255, 255, 30))
            arcade.draw_rect_outline(arcade.XYWH(60, 40, 80, 40), (255, 255, 255, 100), 1)
            arcade.Text("[?] HELP", 60, 40, arcade.color.WHITE, 12, bold=True, anchor_x="center", anchor_y="center").draw()
            return

        # Full Screen Dim
        arcade.draw_rect_filled(arcade.XYWH(window.width/2, window.height/2, window.width, window.height), (0, 0, 0, 200))
        
        # Central Menu
        menu_w, menu_h = 700, 500
        cx, cy = window.width/2, window.height/2
        GlassPanel.draw(cx, cy, menu_w, menu_h, title="CONTROLS & SHORTCUTS")
        
        controls = [
            ("SPACE", "Play / Pause Replay"),
            ("LEFT / RIGHT", "Rewind / Fast Forward (10 frames)"),
            ("UP / DOWN", "Increase / Decrease Playback Speed"),
            ("1 / 2 / 3 / 4", "Set Speed to 0.5x, 1x, 2x, 4x"),
            ("R", "Restart Session from Frame 0"),
            ("D", "Toggle DRS Zones on Map"),
            ("B", "Toggle Bottom Progress Bar"),
            ("I", "Toggle Session Info Panel"),
            ("C / T / Y / N", "Toggle Country / Track / Year / Round info"),
            ("CLICK ON TRACK", "Select Driver to follow"),
            ("CLICK LEADERBOARD", "Highlight specific driver")
        ]
        
        start_y = cy + (menu_h/2) - 80
        for i, (key, action) in enumerate(controls):
            arcade.Text(key, cx - 300, start_y - i*30, arcade.color.ORANGE, 13, bold=True, anchor_x="left").draw()
            arcade.Text(action, cx - 100, start_y - i*30, arcade.color.WHITE, 13, anchor_x="left").draw()
            
        arcade.Text("Press [H] or Click anywhere to close", cx, cy - (menu_h/2) + 30, arcade.color.LIGHT_GRAY, 11, italic=True, anchor_x="center").draw()

    def on_mouse_press(self, window, x: float, y: float, button: int, modifiers: int) -> bool:
        # Trigger button area
        if not self.visible:
            if 20 <= x <= 100 and 20 <= y <= 60:
                self.visible = True
                return True
        else:
            self.visible = False # Close on click anywhere
            return True
        return False


# =============================================================================
# NEW UI COMPONENTS - Modern macOS-style design
# =============================================================================

class TeamRadioComponent(BaseComponent):
    """
    Shows team radio notifications during replay.
    - Display radio icon and driver name when radio is available
    - Slide-in animation from right side
    - Click to play audio (store URL for later)
    - Show timestamp
    """

    # F1 accent colors
    F1_RED = (225, 6, 0)        # #E10600
    F1_BLUE = (0, 102, 204)     # #0066CC

    def __init__(self, right_margin: int = 20, top_offset: int = 200, width: int = 300, height: int = 80):
        self.right_margin = right_margin
        self.top_offset = top_offset
        self.width = width
        self.height = height

        # Radio message data
        self._messages: List[dict] = []  # List of {driver, timestamp, audio_url, text, time}
        self._active_message: Optional[dict] = None
        self._message_timer: float = 0.0
        self._display_duration: float = 5.0  # seconds

        # Animation state
        self._slide_progress: float = 0.0  # 0 = hidden, 1 = fully visible
        self._slide_speed: float = 4.0  # animation speed
        self._target_visible: bool = False

        # Click state
        self._panel_rect: Optional[tuple] = None
        self._clicked_audio_url: Optional[str] = None

    def set_radio_messages(self, messages: List[dict]):
        """
        Set the list of team radio messages.
        Each message should have: driver, timestamp (seconds), audio_url, text
        """
        self._messages = sorted(messages, key=lambda m: m.get('time', 0))

    def update(self, current_time: float, delta_time: float):
        """Update animation and check for new messages to display."""
        # Find the most recent message that should be displayed
        new_message = None
        for msg in reversed(self._messages):
            msg_time = msg.get('time', 0)
            if msg_time <= current_time and current_time - msg_time < self._display_duration:
                new_message = msg
                break

        # Update active message
        if new_message and new_message != self._active_message:
            self._active_message = new_message
            self._message_timer = self._display_duration
            self._target_visible = True
        elif self._active_message:
            self._message_timer -= delta_time
            if self._message_timer <= 0:
                self._target_visible = False
                if self._slide_progress <= 0:
                    self._active_message = None

        # Animate slide
        if self._target_visible and self._slide_progress < 1.0:
            self._slide_progress = min(1.0, self._slide_progress + self._slide_speed * delta_time)
        elif not self._target_visible and self._slide_progress > 0.0:
            self._slide_progress = max(0.0, self._slide_progress - self._slide_speed * delta_time)

    def draw(self, window):
        """Draw the team radio notification panel."""
        if not self._active_message or self._slide_progress <= 0:
            self._panel_rect = None
            return

        # Calculate position with slide animation
        full_x = window.width - self.right_margin - self.width / 2
        hidden_x = window.width + self.width / 2

        # Ease-out animation
        ease_progress = 1 - (1 - self._slide_progress) ** 2
        center_x = hidden_x - (hidden_x - full_x) * ease_progress
        center_y = window.height - self.top_offset - self.height / 2

        # Store panel rect for click detection
        self._panel_rect = (
            center_x - self.width / 2,
            center_y - self.height / 2,
            center_x + self.width / 2,
            center_y + self.height / 2
        )

        # Draw glass panel background
        GlassPanel.draw(center_x, center_y, self.width, self.height,
                       color=(30, 30, 30, 200), border_color=self.F1_RED + (150,))

        # Get message data
        driver = self._active_message.get('driver', 'DRIVER')
        text = self._active_message.get('text', 'Team radio available')
        timestamp = self._active_message.get('time', 0)

        # Radio icon (simple circle representation)
        icon_x = center_x - self.width / 2 + 30
        icon_y = center_y
        arcade.draw_circle_filled(icon_x, icon_y, 18, self.F1_RED)
        arcade.draw_circle_outline(icon_x, icon_y, 18, (255, 255, 255, 200), 2)
        # Radio wave lines
        for i in range(3):
            alpha = 200 - i * 50
            arcade.draw_arc_outline(icon_x + 5, icon_y, 8 + i * 6, 8 + i * 6,
                                   (255, 255, 255, alpha), -45, 45, 2)

        # Driver name
        arcade.Text(driver, icon_x + 35, center_y + 15, arcade.color.WHITE, 16,
                   bold=True, anchor_x="left", anchor_y="center").draw()

        # Timestamp
        time_str = f"{int(timestamp // 60):02}:{int(timestamp % 60):02}"
        arcade.Text(time_str, center_x + self.width / 2 - 15, center_y + 15,
                   arcade.color.LIGHT_GRAY, 11, anchor_x="right", anchor_y="center").draw()

        # Message text (truncated if needed)
        display_text = text if len(text) <= 35 else text[:32] + "..."
        arcade.Text(display_text, icon_x + 35, center_y - 10,
                   arcade.color.LIGHT_GRAY, 12, anchor_x="left", anchor_y="center").draw()

        # Click hint
        arcade.Text("Click to play", center_x, center_y - self.height / 2 + 12,
                   (150, 150, 150), 9, anchor_x="center", anchor_y="center").draw()

    def on_mouse_press(self, window, x: float, y: float, button: int, modifiers: int) -> bool:
        """Handle click to play audio."""
        if self._panel_rect and self._active_message:
            left, bottom, right, top = self._panel_rect
            if left <= x <= right and bottom <= y <= top:
                self._clicked_audio_url = self._active_message.get('audio_url')
                # Store the URL for the application to handle playback
                if hasattr(window, 'play_team_radio'):
                    window.play_team_radio(self._clicked_audio_url)
                return True
        return False


class ChampionshipStandingsComponent(BaseComponent):
    """
    Live projected championship points display.
    - Show top 10 drivers with current points
    - Highlight point changes based on current race position
    - Color-coded: green for gains, red for losses
    """

    F1_RED = (225, 6, 0)
    F1_BLUE = (0, 102, 204)

    # Points system (2010-present)
    POINTS_SYSTEM = {1: 25, 2: 18, 3: 15, 4: 12, 5: 10, 6: 8, 7: 6, 8: 4, 9: 2, 10: 1}

    def __init__(self, left_margin: int = 20, bottom_offset: int = 150, width: int = 280, height: int = 320):
        self.left_margin = left_margin
        self.bottom_offset = bottom_offset
        self.width = width
        self.height = height

        # Championship data
        self._standings: List[dict] = []  # List of {driver, team_color, points_before}
        self._current_positions: dict = {}  # driver -> current race position
        self._visible: bool = False

    def set_standings(self, standings: List[dict]):
        """
        Set championship standings before the race.
        Each entry: {driver, team_color, points_before}
        """
        self._standings = standings[:10]  # Top 10 only

    def update_race_positions(self, positions: dict):
        """Update current race positions. positions: {driver -> position}"""
        self._current_positions = positions

    def toggle_visibility(self) -> bool:
        self._visible = not self._visible
        return self._visible

    def _calculate_projected_points(self, driver: str, points_before: int) -> tuple:
        """Calculate projected points and delta."""
        race_pos = self._current_positions.get(driver)
        if race_pos is None:
            return points_before, 0

        race_points = self.POINTS_SYSTEM.get(race_pos, 0)
        projected = points_before + race_points
        return projected, race_points

    def draw(self, window):
        if not self._visible or not self._standings:
            return

        center_x = self.left_margin + self.width / 2
        center_y = self.bottom_offset + self.height / 2

        # Glass panel background
        GlassPanel.draw(center_x, center_y, self.width, self.height,
                       title="CHAMPIONSHIP", color=(30, 30, 30, 180))

        # Header row
        header_y = center_y + self.height / 2 - 45
        arcade.Text("POS", center_x - self.width / 2 + 15, header_y,
                   arcade.color.LIGHT_GRAY, 10, anchor_x="left", anchor_y="center").draw()
        arcade.Text("DRIVER", center_x - self.width / 2 + 50, header_y,
                   arcade.color.LIGHT_GRAY, 10, anchor_x="left", anchor_y="center").draw()
        arcade.Text("PTS", center_x + self.width / 2 - 60, header_y,
                   arcade.color.LIGHT_GRAY, 10, anchor_x="right", anchor_y="center").draw()
        arcade.Text("+/-", center_x + self.width / 2 - 15, header_y,
                   arcade.color.LIGHT_GRAY, 10, anchor_x="right", anchor_y="center").draw()

        # Driver rows
        row_height = 26
        start_y = header_y - 25

        # Calculate projected standings for sorting
        projected_data = []
        for entry in self._standings:
            driver = entry.get('driver', '')
            points_before = entry.get('points_before', 0)
            team_color = entry.get('team_color', (200, 200, 200))
            projected, delta = self._calculate_projected_points(driver, points_before)
            projected_data.append({
                'driver': driver,
                'team_color': team_color,
                'projected': projected,
                'delta': delta,
                'points_before': points_before
            })

        # Sort by projected points
        projected_data.sort(key=lambda x: x['projected'], reverse=True)

        for i, data in enumerate(projected_data[:10]):
            row_y = start_y - i * row_height

            driver = data['driver']
            team_color = tuple(data['team_color']) if isinstance(data['team_color'], (list, tuple)) else (200, 200, 200)
            projected = data['projected']
            delta = data['delta']

            # Position
            arcade.Text(f"{i + 1}", center_x - self.width / 2 + 15, row_y,
                       arcade.color.WHITE, 12, bold=True, anchor_x="left", anchor_y="center").draw()

            # Team color bar
            bar_x = center_x - self.width / 2 + 38
            arcade.draw_rect_filled(arcade.XYWH(bar_x, row_y, 4, 18), team_color)

            # Driver name
            arcade.Text(driver, center_x - self.width / 2 + 50, row_y,
                       arcade.color.WHITE, 12, anchor_x="left", anchor_y="center").draw()

            # Projected points
            arcade.Text(str(projected), center_x + self.width / 2 - 60, row_y,
                       arcade.color.WHITE, 12, anchor_x="right", anchor_y="center").draw()

            # Delta with color coding
            if delta > 0:
                delta_color = arcade.color.GREEN
                delta_str = f"+{delta}"
            elif delta < 0:
                delta_color = arcade.color.RED
                delta_str = str(delta)
            else:
                delta_color = arcade.color.GRAY
                delta_str = "-"

            arcade.Text(delta_str, center_x + self.width / 2 - 15, row_y,
                       delta_color, 11, bold=True, anchor_x="right", anchor_y="center").draw()

    def on_mouse_press(self, window, x: float, y: float, button: int, modifiers: int) -> bool:
        return False


class PlaybackControlsComponent(BaseComponent):
    """
    Visual playback buttons with modern pill-shaped design.
    - Play/Pause button (large, centered)
    - Rewind/Forward buttons
    - Speed selector buttons (0.5x, 1x, 2x, 4x)
    - Visual feedback on click/keyboard trigger
    """

    F1_RED = (225, 6, 0)
    F1_BLUE = (0, 102, 204)

    SPEEDS = [0.5, 1.0, 2.0, 4.0]

    def __init__(self, bottom_offset: int = 100, height: int = 60):
        self.bottom_offset = bottom_offset
        self.height = height

        # Button states
        self._hover_button: Optional[str] = None
        self._flash_button: Optional[str] = None
        self._flash_timer: float = 0.0
        self._flash_duration: float = 0.15

        # Button rects for hit testing
        self._button_rects: dict = {}

    def update(self, delta_time: float):
        """Update flash animation timer."""
        if self._flash_timer > 0:
            self._flash_timer = max(0, self._flash_timer - delta_time)
            if self._flash_timer <= 0:
                self._flash_button = None

    def flash_button(self, button_name: str):
        """Trigger visual feedback for a button."""
        self._flash_button = button_name
        self._flash_timer = self._flash_duration

    def draw(self, window):
        center_x = window.width / 2
        center_y = self.bottom_offset

        # Main control pill container
        pill_width = 340
        pill_height = 50

        # Draw pill background
        arcade.draw_rect_filled(
            arcade.XYWH(center_x, center_y, pill_width, pill_height),
            (30, 30, 30, 200)
        )
        arcade.draw_rect_outline(
            arcade.XYWH(center_x, center_y, pill_width, pill_height),
            (80, 80, 80, 150), 1
        )

        # Button dimensions
        btn_size = 36
        btn_spacing = 55

        # Rewind button
        rewind_x = center_x - btn_spacing * 1.5
        self._draw_control_button(rewind_x, center_y, btn_size, 'rewind', '<<')

        # Play/Pause button (larger)
        play_size = 44
        is_paused = getattr(window, 'paused', False)
        play_icon = '>' if is_paused else '||'
        self._draw_control_button(center_x - btn_spacing * 0.5, center_y, play_size, 'play_pause', play_icon,
                                  accent=True)

        # Forward button
        forward_x = center_x + btn_spacing * 0.5
        self._draw_control_button(forward_x, center_y, btn_size, 'forward', '>>')

        # Speed selector pills
        speed_start_x = center_x + btn_spacing * 1.2
        current_speed = getattr(window, 'playback_speed', 1.0)

        for i, speed in enumerate(self.SPEEDS):
            speed_x = speed_start_x + i * 38
            is_active = abs(current_speed - speed) < 0.01
            self._draw_speed_pill(speed_x, center_y, speed, f'speed_{speed}', is_active)

    def _draw_control_button(self, x: float, y: float, size: float, name: str, icon: str, accent: bool = False):
        """Draw a circular control button."""
        # Check states
        is_hovered = self._hover_button == name
        is_flashing = self._flash_button == name and self._flash_timer > 0

        # Background color
        if is_flashing:
            bg_color = self.F1_RED
        elif is_hovered:
            bg_color = (80, 80, 80)
        elif accent:
            bg_color = (60, 60, 60)
        else:
            bg_color = (45, 45, 45)

        # Draw button
        arcade.draw_circle_filled(x, y, size / 2, bg_color)

        if is_hovered or accent:
            arcade.draw_circle_outline(x, y, size / 2, (255, 255, 255, 100), 2)

        # Draw icon
        text_color = arcade.color.WHITE if is_flashing or is_hovered else (200, 200, 200)
        arcade.Text(icon, x, y, text_color, 14 if accent else 12, bold=True,
                   anchor_x="center", anchor_y="center").draw()

        # Store rect for hit testing
        self._button_rects[name] = (x - size / 2, y - size / 2, x + size / 2, y + size / 2)

    def _draw_speed_pill(self, x: float, y: float, speed: float, name: str, is_active: bool):
        """Draw a speed selector pill."""
        pill_w, pill_h = 32, 24

        is_hovered = self._hover_button == name
        is_flashing = self._flash_button == name and self._flash_timer > 0

        # Colors
        if is_flashing:
            bg_color = self.F1_BLUE
        elif is_active:
            bg_color = self.F1_RED
        elif is_hovered:
            bg_color = (70, 70, 70)
        else:
            bg_color = (40, 40, 40)

        # Draw pill
        arcade.draw_rect_filled(arcade.XYWH(x, y, pill_w, pill_h), bg_color)

        if is_hovered or is_active:
            arcade.draw_rect_outline(arcade.XYWH(x, y, pill_w, pill_h), (255, 255, 255, 80), 1)

        # Speed text
        speed_str = f"{speed:.1f}x" if speed != int(speed) else f"{int(speed)}x"
        text_color = arcade.color.WHITE if is_active or is_flashing else (180, 180, 180)
        arcade.Text(speed_str, x, y, text_color, 10, bold=is_active,
                   anchor_x="center", anchor_y="center").draw()

        # Store rect
        self._button_rects[name] = (x - pill_w / 2, y - pill_h / 2, x + pill_w / 2, y + pill_h / 2)

    def on_mouse_motion(self, window, x: float, y: float, dx: float, dy: float):
        """Track hover state."""
        self._hover_button = None
        for name, rect in self._button_rects.items():
            if self._point_in_rect(x, y, rect):
                self._hover_button = name
                break

    def on_mouse_press(self, window, x: float, y: float, button: int, modifiers: int) -> bool:
        """Handle button clicks."""
        for name, rect in self._button_rects.items():
            if self._point_in_rect(x, y, rect):
                self.flash_button(name)

                if name == 'rewind':
                    if hasattr(window, 'frame_index'):
                        window.frame_index = max(0, window.frame_index - 250)  # ~10 seconds
                    return True
                elif name == 'play_pause':
                    if hasattr(window, 'paused'):
                        window.paused = not window.paused
                    return True
                elif name == 'forward':
                    if hasattr(window, 'frame_index') and hasattr(window, 'n_frames'):
                        window.frame_index = min(window.n_frames - 1, window.frame_index + 250)
                    return True
                elif name.startswith('speed_'):
                    speed = float(name.replace('speed_', ''))
                    if hasattr(window, 'playback_speed'):
                        window.playback_speed = speed
                    return True

        return False

    def _point_in_rect(self, x: float, y: float, rect: tuple) -> bool:
        if rect is None:
            return False
        left, bottom, right, top = rect
        return left <= x <= right and bottom <= y <= top


class SectorTimingComponent(BaseComponent):
    """
    Mini sector display for selected driver.
    - Show S1, S2, S3 with times
    - Colors: Purple (overall best), Green (personal best), Yellow (slower)
    """

    F1_RED = (225, 6, 0)

    # Sector colors
    COLOR_PURPLE = (170, 50, 220)    # Overall best
    COLOR_GREEN = (0, 200, 80)       # Personal best
    COLOR_YELLOW = (255, 200, 0)     # Slower
    COLOR_WHITE = (255, 255, 255)    # Current/no comparison
    COLOR_GRAY = (120, 120, 120)     # No data

    def __init__(self, left_margin: int = 20, top_offset: int = 450, width: int = 220, height: int = 100):
        self.left_margin = left_margin
        self.top_offset = top_offset
        self.width = width
        self.height = height

        # Sector data
        self._driver: Optional[str] = None
        self._sectors: dict = {}  # {1: {time, status}, 2: {...}, 3: {...}}
        self._overall_best: dict = {}  # {1: time, 2: time, 3: time}
        self._personal_best: dict = {}  # {1: time, 2: time, 3: time}

    def set_driver(self, driver_code: Optional[str]):
        """Set the driver to display sector times for."""
        self._driver = driver_code

    def set_sector_data(self, sectors: dict, overall_best: dict, personal_best: dict):
        """
        Set sector timing data.
        sectors: {1: {time: float, status: str}, ...}
        overall_best: {1: time, 2: time, 3: time}
        personal_best: {1: time, 2: time, 3: time}
        """
        self._sectors = sectors
        self._overall_best = overall_best
        self._personal_best = personal_best

    def _get_sector_color(self, sector_num: int, time: Optional[float]) -> tuple:
        """Determine sector color based on comparison."""
        if time is None:
            return self.COLOR_GRAY

        overall = self._overall_best.get(sector_num)
        personal = self._personal_best.get(sector_num)

        if overall and time <= overall:
            return self.COLOR_PURPLE
        elif personal and time <= personal:
            return self.COLOR_GREEN
        elif personal and time > personal:
            return self.COLOR_YELLOW
        else:
            return self.COLOR_WHITE

    def draw(self, window):
        if not self._driver:
            return

        center_x = self.left_margin + self.width / 2
        center_y = window.height - self.top_offset - self.height / 2

        # Glass panel
        GlassPanel.draw(center_x, center_y, self.width, self.height,
                       title=f"SECTORS - {self._driver}", color=(30, 30, 30, 180))

        # Sector boxes
        sector_width = 60
        sector_height = 45
        spacing = 8
        total_width = 3 * sector_width + 2 * spacing
        start_x = center_x - total_width / 2 + sector_width / 2
        sector_y = center_y - 8

        for i in range(1, 4):
            sector_x = start_x + (i - 1) * (sector_width + spacing)
            sector_data = self._sectors.get(i, {})
            time = sector_data.get('time')

            # Get color
            color = self._get_sector_color(i, time)

            # Draw sector box
            arcade.draw_rect_filled(
                arcade.XYWH(sector_x, sector_y, sector_width, sector_height),
                (40, 40, 40)
            )
            arcade.draw_rect_outline(
                arcade.XYWH(sector_x, sector_y, sector_width, sector_height),
                color + (200,), 2
            )

            # Sector label
            arcade.Text(f"S{i}", sector_x, sector_y + 12, arcade.color.LIGHT_GRAY, 10,
                       anchor_x="center", anchor_y="center").draw()

            # Time or dash
            if time is not None:
                time_str = f"{time:.3f}"
            else:
                time_str = "---.---"

            arcade.Text(time_str, sector_x, sector_y - 8, color, 12, bold=True,
                       anchor_x="center", anchor_y="center").draw()

    def on_mouse_press(self, window, x: float, y: float, button: int, modifiers: int) -> bool:
        return False


class DriverComparisonComponent(BaseComponent):
    """
    Two-driver telemetry comparison panel.
    - Side by side speed graphs
    - Throttle/Brake overlay
    - Gap delta display
    """

    F1_RED = (225, 6, 0)
    F1_BLUE = (0, 102, 204)

    def __init__(self, width: int = 500, height: int = 350):
        self.width = width
        self.height = height
        self._visible: bool = False

        # Driver data
        self._driver1: Optional[str] = None
        self._driver2: Optional[str] = None
        self._driver1_color: tuple = (255, 255, 255)
        self._driver2_color: tuple = (200, 200, 200)

        # Telemetry data (arrays of values)
        self._speed1: List[float] = []
        self._speed2: List[float] = []
        self._throttle1: List[float] = []
        self._throttle2: List[float] = []
        self._brake1: List[float] = []
        self._brake2: List[float] = []
        self._gap_delta: float = 0.0

    def set_drivers(self, driver1: str, driver2: str, color1: tuple = None, color2: tuple = None):
        """Set the two drivers to compare."""
        self._driver1 = driver1
        self._driver2 = driver2
        if color1:
            self._driver1_color = tuple(color1)
        if color2:
            self._driver2_color = tuple(color2)

    def set_telemetry(self, speed1: List[float], speed2: List[float],
                      throttle1: List[float], throttle2: List[float],
                      brake1: List[float], brake2: List[float],
                      gap_delta: float = 0.0):
        """Set telemetry data for comparison."""
        self._speed1 = speed1
        self._speed2 = speed2
        self._throttle1 = throttle1
        self._throttle2 = throttle2
        self._brake1 = brake1
        self._brake2 = brake2
        self._gap_delta = gap_delta

    def toggle_visibility(self) -> bool:
        self._visible = not self._visible
        return self._visible

    def draw(self, window):
        if not self._visible or not self._driver1 or not self._driver2:
            return

        center_x = window.width / 2
        center_y = window.height / 2

        # Glass panel background
        GlassPanel.draw(center_x, center_y, self.width, self.height,
                       title="DRIVER COMPARISON", color=(30, 30, 30, 220))

        left = center_x - self.width / 2
        top = center_y + self.height / 2

        # Driver labels
        label_y = top - 50
        arcade.draw_rect_filled(arcade.XYWH(left + 80, label_y, 12, 12), self._driver1_color)
        arcade.Text(self._driver1, left + 95, label_y, arcade.color.WHITE, 14, bold=True,
                   anchor_x="left", anchor_y="center").draw()

        arcade.draw_rect_filled(arcade.XYWH(center_x + 30, label_y, 12, 12), self._driver2_color)
        arcade.Text(self._driver2, center_x + 45, label_y, arcade.color.WHITE, 14, bold=True,
                   anchor_x="left", anchor_y="center").draw()

        # Gap delta display
        gap_x = center_x + self.width / 2 - 60
        gap_color = arcade.color.GREEN if self._gap_delta < 0 else arcade.color.RED if self._gap_delta > 0 else arcade.color.WHITE
        gap_str = f"{self._gap_delta:+.3f}s"
        arcade.Text("GAP", gap_x, label_y + 10, arcade.color.LIGHT_GRAY, 9,
                   anchor_x="center", anchor_y="center").draw()
        arcade.Text(gap_str, gap_x, label_y - 8, gap_color, 14, bold=True,
                   anchor_x="center", anchor_y="center").draw()

        # Speed graph area
        graph_left = left + 30
        graph_width = self.width - 60
        graph_height = 100
        speed_graph_y = center_y + 20

        # Speed graph background
        arcade.draw_rect_filled(
            arcade.XYWH(center_x, speed_graph_y, graph_width, graph_height),
            (20, 20, 20)
        )
        arcade.draw_rect_outline(
            arcade.XYWH(center_x, speed_graph_y, graph_width, graph_height),
            (60, 60, 60), 1
        )

        # Draw speed label
        arcade.Text("SPEED (km/h)", graph_left, speed_graph_y + graph_height / 2 + 8,
                   arcade.color.LIGHT_GRAY, 9, anchor_x="left", anchor_y="center").draw()

        # Draw speed lines
        self._draw_graph_line(self._speed1, graph_left, speed_graph_y - graph_height / 2,
                             graph_width, graph_height, self._driver1_color, 350)
        self._draw_graph_line(self._speed2, graph_left, speed_graph_y - graph_height / 2,
                             graph_width, graph_height, self._driver2_color, 350)

        # Throttle/Brake overlay area
        overlay_y = center_y - 90
        overlay_height = 60

        arcade.draw_rect_filled(
            arcade.XYWH(center_x, overlay_y, graph_width, overlay_height),
            (20, 20, 20)
        )
        arcade.draw_rect_outline(
            arcade.XYWH(center_x, overlay_y, graph_width, overlay_height),
            (60, 60, 60), 1
        )

        # Labels
        arcade.Text("THROTTLE / BRAKE", graph_left, overlay_y + overlay_height / 2 + 8,
                   arcade.color.LIGHT_GRAY, 9, anchor_x="left", anchor_y="center").draw()

        # Draw throttle (green) and brake (red) for driver 1
        self._draw_graph_line(self._throttle1, graph_left, overlay_y - overlay_height / 2,
                             graph_width, overlay_height, (0, 200, 0, 150), 100)
        self._draw_graph_line(self._brake1, graph_left, overlay_y - overlay_height / 2,
                             graph_width, overlay_height, (200, 0, 0, 150), 100)

        # Close hint
        arcade.Text("Press [X] or click to close", center_x, center_y - self.height / 2 + 20,
                   (120, 120, 120), 10, anchor_x="center", anchor_y="center").draw()

    def _draw_graph_line(self, data: List[float], x: float, y: float,
                        width: float, height: float, color: tuple, max_val: float):
        """Draw a line graph from data points."""
        if not data or len(data) < 2:
            return

        n = len(data)
        points = []

        for i, val in enumerate(data):
            px = x + (i / (n - 1)) * width
            py = y + (val / max_val) * height
            points.append((px, py))

        # Draw line segments
        for i in range(len(points) - 1):
            arcade.draw_line(points[i][0], points[i][1],
                           points[i + 1][0], points[i + 1][1], color, 2)

    def on_mouse_press(self, window, x: float, y: float, button: int, modifiers: int) -> bool:
        if not self._visible:
            return False

        center_x = window.width / 2
        center_y = window.height / 2

        # Check if click is within panel
        if (center_x - self.width / 2 <= x <= center_x + self.width / 2 and
            center_y - self.height / 2 <= y <= center_y + self.height / 2):
            self._visible = False
            return True

        return False
