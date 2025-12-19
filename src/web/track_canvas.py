"""
Track Visualization for F1 Race Replay

This module handles the SVG-based track rendering and car position updates
for the web-based race replay interface.
"""

from typing import List, Dict, Tuple, Optional
import numpy as np

from .theme import F1Theme


class TrackVisualization:
    """
    Generates and manages SVG visualization of the F1 track.

    The track is rendered as SVG paths with:
    - Inner and outer track boundaries
    - DRS zones highlighted in green
    - Car positions as colored circles
    """

    def __init__(self):
        self.inner_points: List[Tuple[float, float]] = []
        self.outer_points: List[Tuple[float, float]] = []
        self.drs_zones: List[dict] = []
        self.bounds: Dict[str, float] = {}
        self.svg_width = 800
        self.svg_height = 600
        self.padding = 40

    def set_track_data(self, inner_points: List[Tuple[float, float]],
                       outer_points: List[Tuple[float, float]],
                       drs_zones: List[dict] = None):
        """Set the track geometry data."""
        self.inner_points = inner_points
        self.outer_points = outer_points
        self.drs_zones = drs_zones or []
        self._calculate_bounds()
        print(f"[TrackViz] Track data set: {len(self.inner_points)} inner, {len(self.outer_points)} outer points")

    def _calculate_bounds(self):
        """Calculate the bounding box of the track."""
        if not self.inner_points and not self.outer_points:
            return

        all_points = self.inner_points + self.outer_points
        xs = [p[0] for p in all_points]
        ys = [p[1] for p in all_points]

        self.bounds = {
            'x_min': min(xs),
            'x_max': max(xs),
            'y_min': min(ys),
            'y_max': max(ys),
        }

    def world_to_svg(self, x: float, y: float) -> Tuple[float, float]:
        """Convert world coordinates to SVG coordinates."""
        if not self.bounds:
            return (0, 0)

        world_width = self.bounds['x_max'] - self.bounds['x_min']
        world_height = self.bounds['y_max'] - self.bounds['y_min']

        if world_width == 0 or world_height == 0:
            return (0, 0)

        # Calculate scale to fit track in SVG with padding
        available_width = self.svg_width - 2 * self.padding
        available_height = self.svg_height - 2 * self.padding

        scale_x = available_width / world_width
        scale_y = available_height / world_height
        scale = min(scale_x, scale_y)

        # Center the track
        scaled_width = world_width * scale
        scaled_height = world_height * scale
        offset_x = self.padding + (available_width - scaled_width) / 2
        offset_y = self.padding + (available_height - scaled_height) / 2

        # Transform coordinates (flip Y axis for SVG)
        svg_x = offset_x + (x - self.bounds['x_min']) * scale
        svg_y = offset_y + (self.bounds['y_max'] - y) * scale

        return (svg_x, svg_y)

    def _points_to_path(self, points: List[Tuple[float, float]]) -> str:
        """Convert a list of points to an SVG path 'd' attribute."""
        if not points:
            return ""

        svg_points = [self.world_to_svg(p[0], p[1]) for p in points]

        # Start with first point
        path_parts = [f"M {svg_points[0][0]:.1f} {svg_points[0][1]:.1f}"]

        # Add line segments
        for x, y in svg_points[1:]:
            path_parts.append(f"L {x:.1f} {y:.1f}")

        return " ".join(path_parts)

    def generate_svg(self, driver_positions: Dict[str, dict] = None,
                     driver_colors: Dict[str, tuple] = None,
                     selected_driver: str = None,
                     show_drs: bool = True,
                     track_color: str = '#888888') -> str:
        """
        Generate the complete SVG string for the track visualization.

        Args:
            driver_positions: Dict mapping driver code to {x, y, ...} position data
            driver_colors: Dict mapping driver code to RGB color tuple
            selected_driver: Code of the currently selected driver
            show_drs: Whether to show DRS zones
            track_color: Color for the track boundaries

        Returns:
            Complete SVG string
        """
        driver_positions = driver_positions or {}
        driver_colors = driver_colors or {}

        # Debug: check track data
        if not self.inner_points:
            print(f"[TrackViz] WARNING: No inner points when generating SVG!")

        svg_parts = [
            f'<svg viewBox="0 0 {self.svg_width} {self.svg_height}" '
            f'xmlns="http://www.w3.org/2000/svg" class="track-svg" '
            f'style="width: 100%; height: 100%;">'
        ]

        # Background with subtle border
        svg_parts.append(
            f'<rect width="{self.svg_width}" height="{self.svg_height}" '
            f'fill="rgba(15, 15, 25, 0.8)" stroke="rgba(255,255,255,0.1)" '
            f'stroke-width="2" rx="12"/>'
        )

        # Track boundaries - make them more visible
        if self.inner_points:
            inner_path = self._points_to_path(self.inner_points)
            svg_parts.append(
                f'<path d="{inner_path}" fill="none" stroke="{track_color}" '
                f'stroke-width="4" stroke-linecap="round" stroke-linejoin="round" opacity="0.9"/>'
            )

        if self.outer_points:
            outer_path = self._points_to_path(self.outer_points)
            svg_parts.append(
                f'<path d="{outer_path}" fill="none" stroke="{track_color}" '
                f'stroke-width="4" stroke-linecap="round" stroke-linejoin="round" opacity="0.9"/>'
            )

        # If no track data, show a message
        if not self.inner_points and not self.outer_points:
            svg_parts.append(
                f'<text x="{self.svg_width/2}" y="{self.svg_height/2}" '
                f'text-anchor="middle" fill="#888" font-size="16" '
                f'font-family="Inter, sans-serif">Track data loading...</text>'
            )

        # DRS zones (on outer track)
        if show_drs and self.drs_zones and self.outer_points:
            for zone in self.drs_zones:
                start_idx = zone.get('start', {}).get('index', 0)
                end_idx = zone.get('end', {}).get('index', 0)

                if end_idx > start_idx and end_idx < len(self.outer_points):
                    drs_points = self.outer_points[start_idx:end_idx + 1]
                    drs_path = self._points_to_path(drs_points)
                    svg_parts.append(
                        f'<path d="{drs_path}" fill="none" stroke="#00FF00" '
                        f'stroke-width="5" stroke-linecap="round" opacity="0.8"/>'
                    )

        # Driver cars
        for code, pos in driver_positions.items():
            x = pos.get('x', 0)
            y = pos.get('y', 0)
            svg_x, svg_y = self.world_to_svg(x, y)

            # Get driver color
            color = driver_colors.get(code, (255, 255, 255))
            if isinstance(color, (list, tuple)):
                color_str = f'rgb({color[0]}, {color[1]}, {color[2]})'
            else:
                color_str = str(color)

            # Determine if selected
            is_selected = code == selected_driver
            radius = 10 if is_selected else 6
            stroke_width = 3 if is_selected else 1

            # Car circle
            svg_parts.append(
                f'<circle id="car-{code}" cx="{svg_x:.1f}" cy="{svg_y:.1f}" '
                f'r="{radius}" fill="{color_str}" stroke="white" '
                f'stroke-width="{stroke_width}" style="cursor: pointer;"/>'
            )

            # Driver label (always show for selected, hover for others)
            if is_selected:
                svg_parts.append(
                    f'<text x="{svg_x:.1f}" y="{svg_y - 18:.1f}" '
                    f'text-anchor="middle" fill="white" font-size="12" '
                    f'font-weight="bold" font-family="Inter, sans-serif">{code}</text>'
                )

        svg_parts.append('</svg>')
        return '\n'.join(svg_parts)

    def generate_car_positions_js(self, driver_positions: Dict[str, dict]) -> str:
        """
        Generate JavaScript to update car positions without re-rendering the full SVG.

        This is more performant for animations.
        """
        js_parts = []

        for code, pos in driver_positions.items():
            x = pos.get('x', 0)
            y = pos.get('y', 0)
            svg_x, svg_y = self.world_to_svg(x, y)

            js_parts.append(
                f'const car_{code} = document.getElementById("car-{code}");'
                f'if (car_{code}) {{ '
                f'car_{code}.setAttribute("cx", "{svg_x:.1f}"); '
                f'car_{code}.setAttribute("cy", "{svg_y:.1f}"); '
                f'}}'
            )

        return '\n'.join(js_parts)


def build_track_from_session(session) -> Tuple[List[Tuple], List[Tuple], List[dict], Dict]:
    """
    Build track geometry from a FastF1 session.

    This is a simplified version of the existing build_track_from_example_lap function.

    Returns:
        Tuple of (inner_points, outer_points, drs_zones, bounds)
    """
    try:
        from src.ui_components import build_track_from_example_lap

        # Get an example lap for track geometry
        try:
            lap = session.laps.pick_fastest()
        except Exception:
            # Fallback to first valid lap
            lap = session.laps.iloc[0] if not session.laps.empty else None

        if lap is None:
            print("No valid lap found for track geometry")
            return [], [], [], {}

        # Need to get telemetry for the lap (contains X, Y coordinates)
        telemetry = lap.get_telemetry()
        if telemetry is None or telemetry.empty:
            print("No telemetry data for lap")
            return [], [], [], {}

        # Build track using existing function
        result = build_track_from_example_lap(telemetry)

        if result is None:
            return [], [], [], {}

        (plot_x_ref, plot_y_ref,
         x_inner, y_inner,
         x_outer, y_outer,
         x_min, x_max,
         y_min, y_max, drs_zones) = result

        # Convert to point lists
        inner_points = list(zip(x_inner.tolist(), y_inner.tolist()))
        outer_points = list(zip(x_outer.tolist(), y_outer.tolist()))

        bounds = {
            'x_min': x_min,
            'x_max': x_max,
            'y_min': y_min,
            'y_max': y_max,
        }

        return inner_points, outer_points, drs_zones, bounds

    except Exception as e:
        print(f"Error building track: {e}")
        return [], [], [], {}


def interpolate_points(xs, ys, n_points: int = 500) -> List[Tuple[float, float]]:
    """Interpolate a smoother polyline from x/y coordinate arrays."""
    if len(xs) < 2:
        return list(zip(xs, ys))

    t_old = np.linspace(0, 1, len(xs))
    t_new = np.linspace(0, 1, n_points)
    xs_i = np.interp(t_new, t_old, xs)
    ys_i = np.interp(t_new, t_old, ys)
    return list(zip(xs_i, ys_i))
