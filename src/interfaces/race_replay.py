import os
import time
import arcade
import threading
import numpy as np
from src.f1_data import FPS, get_race_telemetry, get_driver_teams
from src.lib.path_utils import get_resource_path
from src.ui_components import (
    LeaderboardComponent,
    WeatherComponent,
    LegendComponent,
    DriverInfoComponent,
    RaceProgressBarComponent,
    RaceInfoComponent,
    RaceControlsComponent,
    RaceControlComponent,
    ModernHUD,
    ControlHelpOverlay,
    extract_race_events,
    build_track_from_example_lap,
    # New modern UI components
    TeamRadioComponent,
    ChampionshipStandingsComponent,
    PlaybackControlsComponent,
    SectorTimingComponent,
    DriverComparisonComponent
)


SCREEN_WIDTH = 1920
SCREEN_HEIGHT = 1200
SCREEN_TITLE = "F1 Race Replay"

class F1RaceReplayWindow(arcade.Window):
    def __init__(self, session, track_statuses, example_lap, drivers, title,
                 frames=None, playback_speed=1.0, driver_colors=None, circuit_rotation=0.0,
                 left_ui_margin=340, right_ui_margin=420, total_laps=None, session_type='R'):
        # Set resizable to True so the user can adjust mid-sim
        super().__init__(SCREEN_WIDTH, SCREEN_HEIGHT, title, resizable=True)

        self.session = session
        self.session_type = session_type
        self.frames = frames
        self.track_statuses = track_statuses
        self.loading = frames is None
        self.n_frames = len(frames) if frames else 0
        self.drivers = list(drivers)
        self.playback_speed = playback_speed
        self.driver_colors = driver_colors or {}
        self.frame_index = 0.0  # use float for fractional-frame accumulation
        self.paused = False
        self.total_laps = total_laps
        self.race_control_messages = []
        self.driver_teams = get_driver_teams(session) if session else {}
        self.has_weather = any("weather" in frame for frame in frames) if frames else False
        
        # Loading screen state
        self.loading_start_time = time.time()
        self.loading_messages = [
            "Warming up the Pirelli tyres...",
            "Checking DRS activation zones...",
            "Bono, my tyres are loading!",
            "Calibrating MGU-K and MGU-H...",
            "Calculating aerodynamic drag...",
            "Consulting with Adrian Newey...",
            "Optimizing pit stop strategy...",
            "Fueling the car for the race distance...",
            "Waiting for the five red lights...",
            "Box box, box box!"
        ]
        self.loading_text_obj = None
        self.loading_subtext_obj = None
        self.loading_bar_progress = 0.0

        # Rotation (degrees) to apply to the whole circuit around its centre
        self.circuit_rotation = circuit_rotation
        self._rot_rad = float(np.deg2rad(self.circuit_rotation)) if self.circuit_rotation else 0.0
        self._cos_rot = float(np.cos(self._rot_rad))
        self._sin_rot = float(np.sin(self._rot_rad))
        self.finished_drivers = []
        self.left_ui_margin = left_ui_margin
        self.right_ui_margin = right_ui_margin
        self.toggle_drs_zones = True 
        # UI components
        leaderboard_x = max(20, self.width - self.right_ui_margin + 12)
        self.leaderboard_comp = LeaderboardComponent(x=leaderboard_x, width=400)
        self.weather_comp = WeatherComponent(left=20, top_offset=170)
        self.legend_comp = LegendComponent(x=max(12, self.left_ui_margin - 320))
        self.driver_info_comp = DriverInfoComponent(left=20, width=300)
        self.help_overlay = ControlHelpOverlay()
        self.race_control_comp = RaceControlComponent(width=400, height=130, margin=20)
        
        # Race info component
        self.race_info_comp = RaceInfoComponent(right_margin=self.right_ui_margin, top_offset=40)
        if self.session:
            # Extract race information from session
            country = self.session.event.Country
            track_name = self.session.event.EventName
            year = self.session.event.EventDate.year
            round_num = self.session.event.RoundNumber
            self.race_info_comp.set_race_info(country=country, track_name=track_name, year=str(year), round_num=str(round_num))
        
        # Progress bar component with race event markers
        self.progress_bar_comp = RaceProgressBarComponent(
            left_margin=left_ui_margin,
            right_margin=right_ui_margin,
            bottom=30,
            height=24,
            marker_height=16
        )

        # Race control buttons component
        self.race_controls_comp = RaceControlsComponent(
            center_x=self.width // 2,
            center_y=100
        )

        # New modern UI components
        self.team_radio_comp = TeamRadioComponent(right_margin=20, top_offset=200)
        self.championship_comp = ChampionshipStandingsComponent(left_margin=20, bottom_offset=150)
        self.playback_controls_comp = PlaybackControlsComponent(bottom_offset=50)
        self.sector_timing_comp = SectorTimingComponent(left_margin=20, top_offset=450)
        self.driver_comparison_comp = DriverComparisonComponent()

        # OpenF1 data (will be populated if available)
        self.openf1_session_key = None
        self.team_radio_data = []

        if self.frames:
            self._init_data_dependent_components()

        # Build track geometry (Raw World Coordinates)
        if example_lap is not None:
            self._init_track_geometry(example_lap)

        if self.loading:
            threading.Thread(target=self._bg_load_telemetry, daemon=True).start()

        # These will hold the actual screen coordinates to draw
        self.screen_inner_points = []
        self.screen_outer_points = []
        
        # Scaling parameters (initialized to 0, calculated in update_scaling)
        self.world_scale = 1.0
        self.tx = 0
        self.ty = 0

        # Load Background
        bg_path = get_resource_path(os.path.join("resources", "background.png"))
        self.bg_texture = arcade.load_texture(bg_path) if os.path.exists(bg_path) else None

        arcade.set_background_color(arcade.color.BLACK)

        # Trigger initial scaling calculation
        self.update_scaling(self.width, self.height)

        # Selection & hit-testing state for leaderboard
        self.selected_driver = None
        self.leaderboard_rects = []  # list of tuples: (code, left, bottom, right, top)
        self.error_message = None

    def _init_track_geometry(self, example_lap):
        (self.plot_x_ref, self.plot_y_ref,
         self.x_inner, self.y_inner,
         self.x_outer, self.y_outer,
         self.x_min, self.x_max,
         self.y_min, self.y_max, self.drs_zones) = build_track_from_example_lap(example_lap)

        # Build a dense reference polyline (used for projecting car (x,y) -> along-track distance)
        ref_points = self._interpolate_points(self.plot_x_ref, self.plot_y_ref, interp_points=4000)
        # store as numpy arrays for vectorized ops
        self._ref_xs = np.array([p[0] for p in ref_points])
        self._ref_ys = np.array([p[1] for p in ref_points])

        # cumulative distances along the reference polyline (metres)
        diffs = np.sqrt(np.diff(self._ref_xs)**2 + np.diff(self._ref_ys)**2)
        self._ref_seg_len = diffs
        self._ref_cumdist = np.concatenate(([0.0], np.cumsum(diffs)))
        self._ref_total_length = float(self._ref_cumdist[-1]) if len(self._ref_cumdist) > 0 else 0.0

        # Pre-calculate interpolated world points ONCE (optimization)
        self.world_inner_points = self._interpolate_points(self.x_inner, self.y_inner)
        self.world_outer_points = self._interpolate_points(self.x_outer, self.y_outer)

    def _init_data_dependent_components(self):
        # Extract race events for the progress bar
        race_events = extract_race_events(self.frames, self.track_statuses, self.total_laps or 0)
        self.progress_bar_comp.set_race_data(
            total_frames=len(self.frames),
            total_laps=self.total_laps or 0,
            events=race_events
        )
        self.n_frames = len(self.frames)
        self.has_weather = any("weather" in frame for frame in self.frames) if self.frames else False

    def _bg_load_telemetry(self):
        try:
            print("Background loading telemetry for session...")
            data = get_race_telemetry(self.session, self.session_type)
            self.frames = data.get("frames", [])
            self.driver_colors = data.get("driver_colors", {})
            self.track_statuses = data.get("track_statuses", [])
            self.race_control_messages = data.get("race_control_messages", [])
            self.total_laps = data.get("total_laps", self.total_laps)
            self.has_weather = any("weather" in frame for frame in self.frames)
            self._init_data_dependent_components()
            self.loading_bar_progress = 1.0
            self.loading = False
            print("Background load complete.")
        except Exception as e:
            print(f"Error in background loading: {e}")
            import traceback
            traceback.print_exc()
            self.error_message = str(e)
            self.loading = False

    def _interpolate_points(self, xs, ys, interp_points=2000):
        t_old = np.linspace(0, 1, len(xs))
        t_new = np.linspace(0, 1, interp_points)
        xs_i = np.interp(t_new, t_old, xs)
        ys_i = np.interp(t_new, t_old, ys)
        return list(zip(xs_i, ys_i))

    def _project_to_reference(self, x, y):
        if self._ref_total_length == 0.0:
            return 0.0

        # Vectorized nearest-point to dense polyline points (sufficient for our purposes)
        dx = self._ref_xs - x
        dy = self._ref_ys - y
        d2 = dx * dx + dy * dy
        idx = int(np.argmin(d2))

        # For a slightly better estimate, optionally project onto the adjacent segment
        if idx < len(self._ref_xs) - 1:
            x1, y1 = self._ref_xs[idx], self._ref_ys[idx]
            x2, y2 = self._ref_xs[idx+1], self._ref_ys[idx+1]
            vx, vy = x2 - x1, y2 - y1
            seg_len2 = vx*vx + vy*vy
            if seg_len2 > 0:
                t = ((x - x1) * vx + (y - y1) * vy) / seg_len2
                t_clamped = max(0.0, min(1.0, t))
                proj_x = x1 + t_clamped * vx
                proj_y = y1 + t_clamped * vy
                # distance along segment from x1,y1
                seg_dist = np.sqrt((proj_x - x1)**2 + (proj_y - y1)**2)
                return float(self._ref_cumdist[idx] + seg_dist)

        # Fallback: return the cumulative distance at the closest dense sample
        return float(self._ref_cumdist[idx])

    def update_scaling(self, screen_w, screen_h):
        """
        Recalculates the scale and translation to fit the track 
        perfectly within the new screen dimensions while maintaining aspect ratio.
        """
        if not hasattr(self, 'world_inner_points') or not self.world_inner_points:
            return

        padding = 0.05
        # If a rotation is applied, we must compute the rotated bounds
        world_cx = (self.x_min + self.x_max) / 2
        world_cy = (self.y_min + self.y_max) / 2

        def _rotate_about_center(x, y):
            # Translate to centre, rotate, translate back
            tx = x - world_cx
            ty = y - world_cy
            rx = tx * self._cos_rot - ty * self._sin_rot
            ry = tx * self._sin_rot + ty * self._cos_rot
            return rx + world_cx, ry + world_cy

        # Build rotated extents from inner/outer world points
        rotated_points = []
        for x, y in self.world_inner_points:
            rotated_points.append(_rotate_about_center(x, y))
        for x, y in self.world_outer_points:
            rotated_points.append(_rotate_about_center(x, y))

        xs = [p[0] for p in rotated_points]
        ys = [p[1] for p in rotated_points]
        world_x_min = min(xs) if xs else self.x_min
        world_x_max = max(xs) if xs else self.x_max
        world_y_min = min(ys) if ys else self.y_min
        world_y_max = max(ys) if ys else self.y_max

        world_w = max(1.0, world_x_max - world_x_min)
        world_h = max(1.0, world_y_max - world_y_min)
        
        # Reserve left/right UI margins before applying padding so the track
        # never overlaps side UI elements (leaderboard, telemetry, legends).
        inner_w = max(1.0, screen_w - self.left_ui_margin - self.right_ui_margin)
        usable_w = inner_w * (1 - 2 * padding)
        usable_h = screen_h * (1 - 2 * padding)

        # Calculate scale to fit whichever dimension is the limiting factor
        scale_x = usable_w / world_w
        scale_y = usable_h / world_h
        self.world_scale = min(scale_x, scale_y)

        # Center the world in the screen (rotation done about original centre)
        # world_cx/world_cy are unchanged by rotation about centre
        # Center within the available inner area (left_ui_margin .. screen_w - right_ui_margin)
        screen_cx = self.left_ui_margin + inner_w / 2
        screen_cy = screen_h / 2

        self.tx = screen_cx - self.world_scale * world_cx
        self.ty = screen_cy - self.world_scale * world_cy

        # Update the polyline screen coordinates based on new scale
        self.screen_inner_points = [self.world_to_screen(x, y) for x, y in self.world_inner_points]
        self.screen_outer_points = [self.world_to_screen(x, y) for x, y in self.world_outer_points]

    def on_resize(self, width, height):
        """Called automatically by Arcade when window is resized."""
        super().on_resize(width, height)
        self.update_scaling(width, height)
        # notify components
        self.leaderboard_comp.x = max(20, self.width - self.right_ui_margin + 12)
        for c in (self.leaderboard_comp, self.weather_comp, self.legend_comp, self.driver_info_comp, self.progress_bar_comp, self.race_info_comp, self.race_controls_comp, self.race_control_comp, self.help_overlay):
            c.on_resize(self)

    def world_to_screen(self, x, y):
        # Rotate around the track centre (if rotation is set), then scale+translate
        world_cx = (self.x_min + self.x_max) / 2
        world_cy = (self.y_min + self.y_max) / 2

        if self._rot_rad:
            tx = x - world_cx
            ty = y - world_cy
            rx = tx * self._cos_rot - ty * self._sin_rot
            ry = tx * self._sin_rot + ty * self._cos_rot
            x, y = rx + world_cx, ry + world_cy

        sx = self.world_scale * x + self.tx
        sy = self.world_scale * y + self.ty
        return sx, sy

    def _format_wind_direction(self, degrees):
        if degrees is None:
            return "N/A"
        deg_norm = degrees % 360
        dirs = [
            "N", "NNE", "NE", "ENE", "E", "ESE", "SE", "SSE",
            "S", "SSW", "SW", "WSW", "W", "WNW", "NW", "NNW",
        ]
        idx = int((deg_norm / 22.5) + 0.5) % len(dirs)
        return dirs[idx]

    def on_draw(self):
        self.clear()

        # 1. Draw Background (stretched to fit new window size)
        if self.bg_texture:
            arcade.draw_lrbt_rectangle_textured(
                left=0, right=self.width,
                bottom=0, top=self.height,
                texture=self.bg_texture
            )

        if self.loading:
            self._draw_loading_screen()
            return

        if self.error_message:
            arcade.Text(f"Error: {self.error_message}", self.width/2, self.height/2, 
                        arcade.color.RED, 20, anchor_x="center", anchor_y="center").draw()
            return

        if not self.frames or self.n_frames == 0:
            arcade.Text("No data available.", self.width/2, self.height/2, 
                        arcade.color.WHITE, 30, anchor_x="center", anchor_y="center").draw()
            return

        # 2. Draw Track (using pre-calculated screen points)
        idx = min(int(self.frame_index), self.n_frames - 1)
        frame = self.frames[idx]
        current_time = frame["t"]
        current_track_status = "GREEN"
        for status in self.track_statuses:
            if status['start_time'] <= current_time and (status['end_time'] is None or current_time < status['end_time']):
                current_track_status = status['status']
                break

        # Map track status -> colour (R,G,B)
        STATUS_COLORS = {
            "GREEN": (150, 150, 150),    # normal grey
            "YELLOW": (220, 180,   0),   # caution
            "RED": (200,  30,  30),      # red-flag
            "VSC": (200, 130,  50),      # virtual safety car / amber-brown
            "SC": (180, 100,  30),       # safety car (darker brown)
        }
        track_color = STATUS_COLORS.get("GREEN", (150, 150, 150))
        status_str = "GREEN" # Default for race info component

        if current_track_status == "2":
            track_color = STATUS_COLORS.get("YELLOW")
            status_str = "YELLOW FLAG"
        elif current_track_status == "4":
            track_color = STATUS_COLORS.get("SC")
            status_str = "SAFETY CAR"
        elif current_track_status == "5":
            track_color = STATUS_COLORS.get("RED")
            status_str = "RED FLAG"
        elif current_track_status == "6" or current_track_status == "7":
            track_color = STATUS_COLORS.get("VSC")
            status_str = "VIRTUAL SAFETY CAR"
 
        if len(self.screen_inner_points) > 1:
            arcade.draw_line_strip(self.screen_inner_points, track_color, 4)
        if len(self.screen_outer_points) > 1:
            arcade.draw_line_strip(self.screen_outer_points, track_color, 4)
        
        # 2.5 Draw DRS Zones (green segments on outer track edge)
        if hasattr(self, 'drs_zones') and self.drs_zones and self.toggle_drs_zones:
            drs_color = (0, 255, 0)  # Bright green for DRS zones
            
            for _, zone in enumerate(self.drs_zones):
                start_idx = zone["start"]["index"]
                end_idx = zone["end"]["index"]
                
                # Extract the outer track points for this DRS zone segment
                drs_outer_points = []
                for i in range(start_idx, min(end_idx + 1, len(self.x_outer))):
                    x = self.x_outer.iloc[i]
                    y = self.y_outer.iloc[i]
                    sx, sy = self.world_to_screen(x, y)
                    drs_outer_points.append((sx, sy))
                
                # Draw the DRS zone segment
                if len(drs_outer_points) > 1:
                    arcade.draw_line_strip(drs_outer_points, drs_color, 6)

        # 3. Draw Cars
        for code, pos in frame["drivers"].items():
            sx, sy = self.world_to_screen(pos["x"], pos["y"])
            color = self.driver_colors.get(code, arcade.color.WHITE)
            
            if self.selected_driver == code:
                # Highlight selected driver with a larger circle
                circle_radius = 10
                arcade.draw_circle_filled(sx, sy, circle_radius, color)
                
                # Add a high-visibility text label with background
                label_text = arcade.Text(code, sx, sy + 25, color, 14, bold=True, anchor_x="center", anchor_y="center")
                
                # Draw label background
                bg_color = (
                    min(255, color[0] + 50), 
                    min(255, color[1] + 50), 
                    min(255, color[2] + 50), 
                    180                  
                )
                
                # Measure text for background box
                # (Simple approximation as arcade.Text doesn't expose easy width/height before draw in some versions)
                label_w = 40
                label_h = 20
                arcade.draw_rect_filled(arcade.XYWH(sx, sy + 25, label_w, label_h), bg_color)
                arcade.draw_rect_outline(arcade.XYWH(sx, sy + 25, label_w, label_h), arcade.color.BLACK, 1)
                
                label_text.draw()
            else:
                arcade.draw_circle_filled(sx, sy, 6, color)
                # Small abbreviation for non-selected drivers for accessibility (merged from PR #70)
                if getattr(self, "show_abbreviations", True):
                    arcade.Text(
                        code,
                        sx,
                        sy + 12,
                        arcade.color.WHITE,
                        font_size=8,
                        anchor_x="center",
                        anchor_y="center"
                    ).draw()
        # 3. Draw Modern HUD (Lap, Time, Speed)
        lap_display = int(frame.get("lap", 1))
        # Ensure lap is within bounds for display
        if self.total_laps:
            lap_display = min(lap_display, self.total_laps)
        
        ModernHUD.draw(self, 
                       lap=lap_display, 
                       total_laps=self.total_laps, 
                       time_s=current_time, 
                       playback_speed=self.playback_speed,
                       track_status=current_track_status)

        # --- UI ELEMENTS (Dynamic Positioning) ---
        
        # Determine Leader info using projected along-track distance (more robust than dist)
        # Use the progress metric in metres for each driver and use that to order the leaderboard.
        driver_progress = {}
        for code, pos in frame["drivers"].items():
            # parse lap defensively
            lap_raw = pos.get("lap", 1)
            try:
                lap = int(lap_raw)
            except Exception:
                lap = 1

            # Project (x,y) to reference and combine with lap count
            projected_m = self._project_to_reference(pos.get("x", 0.0), pos.get("y", 0.0))
            # progress in metres since race start: use the dist directly from data
            progress_m = float(pos.get("dist", 0.0))

            driver_progress[code] = progress_m

        # Leader is the one with greatest progress_m
        if driver_progress:
            leader_code = max(driver_progress, key=lambda c: driver_progress[c])
            leader_lap = frame["drivers"][leader_code].get("lap", 1)
        else:
            leader_code = None
            leader_lap = 1

        # Weather component (set info then draw)
        weather_info = frame.get("weather") if frame else None
        self.weather_comp.set_info(weather_info)
        self.weather_comp.draw(self)
        # optionally expose weather_bottom for driver info layout
        self.weather_bottom = self.height - 170 - 130 if (weather_info or self.has_weather) else None

        # Draw leaderboard via component
        driver_list = []
        for code, pos in frame["drivers"].items():
            color = self.driver_colors.get(code, arcade.color.WHITE)
            progress_m = driver_progress.get(code, float(pos.get("dist", 0.0)))
            last_lap_time_str = pos.get("last_lap_time_str", "---")
            interval_str = pos.get("interval_str", "---")
            driver_list.append((code, color, pos, progress_m, last_lap_time_str, interval_str))
            
        driver_list.sort(key=lambda x: x[3], reverse=True)
        self.leaderboard_comp.set_entries(driver_list)
        self.leaderboard_comp.draw(self)
        
        # Draw race info component
        self.race_info_comp.set_track_status(status_str)
        self.race_info_comp.draw(self)
        # expose rects for existing hit test compatibility if needed
        self.leaderboard_rects = self.leaderboard_comp.rects

        # Race Control Component
        self.race_control_comp.draw(self)
        
        # Selected driver info component
        self.driver_info_comp.draw(self)
        
        # Help Button and Overlay
        self.help_overlay.draw(self)
        
        # Race Progress Bar with event markers (DNF, flags, leader changes)
        self.progress_bar_comp.draw(self)
        
        # Race playback control buttons
        self.race_controls_comp.draw(self)

        # New modern UI components
        # Team Radio notifications (slides in from right)
        self.team_radio_comp.draw(self)

        # Sector timing for selected driver
        if self.selected_driver:
            self.sector_timing_comp.set_driver(self.selected_driver)
        self.sector_timing_comp.draw(self)

        # Championship standings (toggle with 'P')
        # Update current race positions for the championship component
        race_positions = {}
        for i, (code, _, _, _, _, _) in enumerate(driver_list):
            race_positions[code] = i + 1
        self.championship_comp.update_race_positions(race_positions)
        self.championship_comp.draw(self)

        # Playback controls (modern pill design at bottom)
        self.playback_controls_comp.draw(self)

        # Driver comparison overlay (centered, toggle with 'X')
        self.driver_comparison_comp.draw(self)

        # Draw tooltips and overlays on top of everything
        self.progress_bar_comp.draw_overlays(self)
                    
    def on_update(self, delta_time: float):
        if self.loading:
            # Update fake progress bar for visual feedback
            self.loading_bar_progress = min(0.95, self.loading_bar_progress + delta_time * 0.05)
            return

        # Update race controls component (for flash animations)
        self.race_controls_comp.on_update(delta_time)

        # Update new UI components
        self.playback_controls_comp.update(delta_time)

        # Update team radio with current replay time
        if self.frames and self.n_frames > 0:
            idx = min(int(self.frame_index), self.n_frames - 1)
            current_time = self.frames[idx].get("t", 0)
            self.team_radio_comp.update(current_time, delta_time)

        if self.paused:
            return

        self.frame_index += delta_time * FPS * self.playback_speed
        if self.frame_index >= self.n_frames:
            self.frame_index = float(self.n_frames - 1)

    def on_key_press(self, symbol: int, modifiers: int):
        if symbol == arcade.key.SPACE:
            self.paused = not self.paused
            self.race_controls_comp.flash_button('play_pause')
        elif symbol == arcade.key.RIGHT:
            self.frame_index = min(self.frame_index + 10.0, self.n_frames - 1)
            self.race_controls_comp.flash_button('forward')
        elif symbol == arcade.key.LEFT:
            self.frame_index = max(self.frame_index - 10.0, 0.0)
            self.race_controls_comp.flash_button('rewind')
        elif symbol == arcade.key.UP:
            self.playback_speed *= 2.0
            self.race_controls_comp.flash_button('speed_increase')
        elif symbol == arcade.key.DOWN:
            self.playback_speed = max(0.1, self.playback_speed / 2.0)
            self.race_controls_comp.flash_button('speed_decrease')
        elif symbol == arcade.key.KEY_1:
            self.playback_speed = 0.5
            self.race_controls_comp.flash_button('speed_decrease')
        elif symbol == arcade.key.KEY_2:
            self.playback_speed = 1.0
            self.race_controls_comp.flash_button('speed_decrease')
        elif symbol == arcade.key.KEY_3:
            self.playback_speed = 2.0
            self.race_controls_comp.flash_button('speed_increase')
        elif symbol == arcade.key.KEY_4:
            self.playback_speed = 4.0
            self.race_controls_comp.flash_button('speed_increase')
        elif symbol == arcade.key.R:
            self.frame_index = 0.0
            self.playback_speed = 1.0
            self.race_controls_comp.flash_button('rewind')
        elif symbol == arcade.key.D:
            self.toggle_drs_zones = not self.toggle_drs_zones
        elif symbol == arcade.key.B:
            self.progress_bar_comp.toggle_visibility() # toggle progress bar visibility
        elif symbol == arcade.key.I:
            self.race_info_comp.toggle_panel() # toggle race info panel
        elif symbol == arcade.key.C:
            self.race_info_comp.toggle_country() # toggle country
        elif symbol == arcade.key.T:
            self.race_info_comp.toggle_track() # toggle track name
        elif symbol == arcade.key.Y:
            self.race_info_comp.toggle_year() # toggle year
        elif symbol == arcade.key.N:
            self.race_info_comp.toggle_round() # toggle round number
        elif symbol == arcade.key.H:
            self.help_overlay.visible = not self.help_overlay.visible
        # New component toggles
        elif symbol == arcade.key.P:
            self.championship_comp.toggle_visibility()  # toggle championship standings
        elif symbol == arcade.key.X:
            # Toggle driver comparison mode (needs two drivers selected)
            if self.selected_driver:
                self.driver_comparison_comp.toggle_visibility()

    def on_mouse_press(self, x: float, y: float, button: int, modifiers: int):
        if self.loading or not self.frames:
            return
            
        # Handle help overlay first
        if self.help_overlay.on_mouse_press(self, x, y, button, modifiers):
            return

        # forward to components; stop at first that handled it
        if self.race_control_comp.on_mouse_press(self, x, y, button, modifiers):
            return
            
        if self.race_controls_comp.on_mouse_press(self, x, y, button, modifiers):
            return
        if self.progress_bar_comp.on_mouse_press(self, x, y, button, modifiers):
            return
        if self.leaderboard_comp.on_mouse_press(self, x, y, button, modifiers):
            return
        if self.legend_comp.on_mouse_press(self, x, y, button, modifiers):
            return

        # New component mouse handlers
        if self.driver_comparison_comp.on_mouse_press(self, x, y, button, modifiers):
            return
        if self.team_radio_comp.on_mouse_press(self, x, y, button, modifiers):
            return
        if self.playback_controls_comp.on_mouse_press(self, x, y, button, modifiers):
            return

        # Default: check if any driver was clicked on the racetrack
        idx = min(int(self.frame_index), self.n_frames - 1)
        frame = self.frames[idx]
        
        best_dist = 20.0  # Click radius in pixels
        best_code = None
        
        for code, pos in frame["drivers"].items():
            sx, sy = self.world_to_screen(pos["x"], pos["y"])
            dist = ((sx - x)**2 + (sy - y)**2)**0.5 # Using **0.5 instead of np.sqrt for no numpy dependency
            if dist < best_dist:
                best_dist = dist
                best_code = code
        
        self.selected_driver = best_code
        self.leaderboard_comp.selected = best_code
        
    def _draw_loading_screen(self):
        """Draw an enhanced, interactive loading screen."""
        elapsed = time.time() - self.loading_start_time
        msg_idx = int(elapsed // 2.5) % len(self.loading_messages)
        current_msg = self.loading_messages[msg_idx]

        # Draw a semi-transparent overlay
        arcade.draw_rect_filled(arcade.XYWH(self.width/2, self.height/2, self.width, self.height), (0, 0, 0, 150))
        
        # Draw Logo/Title
        arcade.Text("F1 RACE REPLAY", self.width/2, self.height/2 + 100, 
                    arcade.color.RED, 40, bold=True, anchor_x="center", font_name="Kenney Future").draw()
        
        # Loading message
        arcade.Text(current_msg, self.width/2, self.height/2, 
                    arcade.color.WHITE, 20, anchor_x="center").draw()
        
        # Progress bar
        bar_width = 400
        bar_height = 10
        bar_x = self.width/2
        bar_y = self.height/2 - 50
        
        # Background bar
        arcade.draw_rect_filled(arcade.XYWH(bar_x, bar_y, bar_width, bar_height), (50, 50, 50))
        # Foreground bar (progress)
        arcade.draw_rect_filled(arcade.XYWH(bar_x - (bar_width/2) + (bar_width * self.loading_bar_progress / 2), 
                                           bar_y, bar_width * self.loading_bar_progress, bar_height), 
                                arcade.color.RED)
        
        # Animated dot
        dot_x = bar_x - (bar_width/2) + (bar_width * self.loading_bar_progress)
        arcade.draw_circle_filled(dot_x, bar_y, 8, arcade.color.WHITE)
        
        # Subtext
        arcade.Text("Telemetry data is being processed in the background...", 
                    self.width/2, self.height/2 - 100, 
                    arcade.color.LIGHT_GRAY, 14, anchor_x="center").draw()

    def on_mouse_motion(self, x: float, y: float, dx: float, dy: float):
        """Handle mouse motion for hover effects on progress bar and controls."""
        self.progress_bar_comp.on_mouse_motion(self, x, y, dx, dy)
        self.race_controls_comp.on_mouse_motion(self, x, y, dx, dy)
        self.playback_controls_comp.on_mouse_motion(self, x, y, dx, dy)