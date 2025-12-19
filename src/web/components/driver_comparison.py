"""
Driver Comparison Component for F1 Race Replay

Displays comparison charts between drivers:
- Lap time comparison
- Speed traces
- Telemetry overlay
- Gap analysis
"""

from nicegui import ui
from typing import Optional, List, Dict, Tuple
import plotly.graph_objects as go
from plotly.subplots import make_subplots

from ..theme import F1Theme


class DriverComparisonPanel:
    """Driver comparison charts panel."""

    def __init__(self):
        self.container = None
        self.driver1: Optional[str] = None
        self.driver2: Optional[str] = None
        self.driver1_color: Tuple[int, int, int] = (255, 0, 0)
        self.driver2_color: Tuple[int, int, int] = (0, 0, 255)
        self.lap_times_data: Dict[str, List[float]] = {}
        self.speed_data: Dict[str, Dict] = {}  # {driver: {distance: [], speed: []}}
        self.chart = None
        self.chart_type: str = 'lap_times'  # 'lap_times', 'speed', 'gap'

    def set_drivers(
        self,
        driver1: str,
        driver2: str,
        color1: Tuple[int, int, int] = None,
        color2: Tuple[int, int, int] = None
    ):
        """Set the two drivers to compare."""
        self.driver1 = driver1
        self.driver2 = driver2
        if color1:
            self.driver1_color = color1
        if color2:
            self.driver2_color = color2
        self._refresh()

    def set_lap_times(self, lap_times: Dict[str, List[float]]):
        """
        Set lap times data for comparison.

        lap_times: {driver_code: [lap1_time, lap2_time, ...]}
        """
        self.lap_times_data = lap_times
        if self.chart_type == 'lap_times':
            self._refresh()

    def set_speed_data(self, speed_data: Dict[str, Dict]):
        """
        Set speed trace data for comparison.

        speed_data: {driver_code: {'distance': [...], 'speed': [...]}}
        """
        self.speed_data = speed_data
        if self.chart_type == 'speed':
            self._refresh()

    def _switch_chart(self, chart_type: str):
        """Switch between chart types."""
        self.chart_type = chart_type
        self._refresh()

    def _color_to_rgba(self, color: Tuple[int, int, int], alpha: float = 1.0) -> str:
        """Convert RGB tuple to rgba string."""
        return f'rgba({color[0]}, {color[1]}, {color[2]}, {alpha})'

    def _create_lap_times_chart(self) -> go.Figure:
        """Create lap times comparison chart."""
        fig = go.Figure()

        if self.driver1 and self.driver1 in self.lap_times_data:
            times1 = self.lap_times_data[self.driver1]
            laps1 = list(range(1, len(times1) + 1))
            fig.add_trace(go.Scatter(
                x=laps1,
                y=times1,
                mode='lines+markers',
                name=self.driver1,
                line=dict(color=self._color_to_rgba(self.driver1_color), width=2),
                marker=dict(size=6),
            ))

        if self.driver2 and self.driver2 in self.lap_times_data:
            times2 = self.lap_times_data[self.driver2]
            laps2 = list(range(1, len(times2) + 1))
            fig.add_trace(go.Scatter(
                x=laps2,
                y=times2,
                mode='lines+markers',
                name=self.driver2,
                line=dict(color=self._color_to_rgba(self.driver2_color), width=2),
                marker=dict(size=6),
            ))

        fig.update_layout(
            title=None,
            xaxis_title='Lap',
            yaxis_title='Time (s)',
            template='plotly_dark',
            paper_bgcolor='rgba(0,0,0,0)',
            plot_bgcolor='rgba(0,0,0,0)',
            font=dict(color='#888'),
            legend=dict(
                orientation='h',
                yanchor='bottom',
                y=1.02,
                xanchor='right',
                x=1
            ),
            margin=dict(l=40, r=20, t=30, b=40),
            height=250,
        )

        fig.update_xaxes(gridcolor='rgba(255,255,255,0.1)')
        fig.update_yaxes(gridcolor='rgba(255,255,255,0.1)')

        return fig

    def _create_speed_chart(self) -> go.Figure:
        """Create speed trace comparison chart."""
        fig = go.Figure()

        if self.driver1 and self.driver1 in self.speed_data:
            data1 = self.speed_data[self.driver1]
            fig.add_trace(go.Scatter(
                x=data1.get('distance', []),
                y=data1.get('speed', []),
                mode='lines',
                name=self.driver1,
                line=dict(color=self._color_to_rgba(self.driver1_color), width=1.5),
            ))

        if self.driver2 and self.driver2 in self.speed_data:
            data2 = self.speed_data[self.driver2]
            fig.add_trace(go.Scatter(
                x=data2.get('distance', []),
                y=data2.get('speed', []),
                mode='lines',
                name=self.driver2,
                line=dict(color=self._color_to_rgba(self.driver2_color), width=1.5),
            ))

        fig.update_layout(
            title=None,
            xaxis_title='Distance (m)',
            yaxis_title='Speed (km/h)',
            template='plotly_dark',
            paper_bgcolor='rgba(0,0,0,0)',
            plot_bgcolor='rgba(0,0,0,0)',
            font=dict(color='#888'),
            legend=dict(
                orientation='h',
                yanchor='bottom',
                y=1.02,
                xanchor='right',
                x=1
            ),
            margin=dict(l=40, r=20, t=30, b=40),
            height=250,
        )

        fig.update_xaxes(gridcolor='rgba(255,255,255,0.1)')
        fig.update_yaxes(gridcolor='rgba(255,255,255,0.1)')

        return fig

    def _create_gap_chart(self) -> go.Figure:
        """Create cumulative gap chart."""
        fig = go.Figure()

        if (self.driver1 and self.driver1 in self.lap_times_data and
            self.driver2 and self.driver2 in self.lap_times_data):

            times1 = self.lap_times_data[self.driver1]
            times2 = self.lap_times_data[self.driver2]

            # Calculate cumulative gap
            min_laps = min(len(times1), len(times2))
            gaps = []
            cumulative_gap = 0

            for i in range(min_laps):
                diff = times1[i] - times2[i]
                cumulative_gap += diff
                gaps.append(cumulative_gap)

            laps = list(range(1, min_laps + 1))

            # Color based on who's ahead
            colors = [F1Theme.RED if g > 0 else F1Theme.GREEN for g in gaps]

            fig.add_trace(go.Bar(
                x=laps,
                y=gaps,
                marker=dict(
                    color=colors,
                    opacity=0.7,
                ),
                name='Gap',
            ))

            # Add zero line
            fig.add_hline(y=0, line_dash='dash', line_color='#666')

        fig.update_layout(
            title=None,
            xaxis_title='Lap',
            yaxis_title=f'Gap (s) - {self.driver1 or "D1"} vs {self.driver2 or "D2"}',
            template='plotly_dark',
            paper_bgcolor='rgba(0,0,0,0)',
            plot_bgcolor='rgba(0,0,0,0)',
            font=dict(color='#888'),
            showlegend=False,
            margin=dict(l=40, r=20, t=30, b=40),
            height=250,
        )

        fig.update_xaxes(gridcolor='rgba(255,255,255,0.1)')
        fig.update_yaxes(gridcolor='rgba(255,255,255,0.1)')

        return fig

    def _refresh(self):
        """Refresh the chart display."""
        if not self.container:
            return

        self.container.clear()

        with self.container:
            if not self.driver1 and not self.driver2:
                ui.label('Select two drivers to compare').classes(
                    'text-gray-500 text-sm text-center w-full py-8'
                )
                return

            # Create appropriate chart
            if self.chart_type == 'lap_times':
                fig = self._create_lap_times_chart()
            elif self.chart_type == 'speed':
                fig = self._create_speed_chart()
            else:
                fig = self._create_gap_chart()

            self.chart = ui.plotly(fig).classes('w-full')

    def build(self) -> ui.element:
        """Build and return the driver comparison panel."""
        with ui.card().classes('glass-panel p-4 w-full') as card:
            # Header with chart type selector
            with ui.row().classes('w-full justify-between items-center mb-3'):
                ui.label('COMPARISON').classes(
                    'text-xs font-bold text-gray-400 tracking-wider'
                )

                # Chart type toggle
                with ui.button_group().props('flat dense'):
                    ui.button(
                        'Laps',
                        on_click=lambda: self._switch_chart('lap_times')
                    ).props('flat dense').classes('text-xs px-2').style(
                        f'color: {F1Theme.RED if self.chart_type == "lap_times" else "#666"}'
                    )
                    ui.button(
                        'Speed',
                        on_click=lambda: self._switch_chart('speed')
                    ).props('flat dense').classes('text-xs px-2').style(
                        f'color: {F1Theme.RED if self.chart_type == "speed" else "#666"}'
                    )
                    ui.button(
                        'Gap',
                        on_click=lambda: self._switch_chart('gap')
                    ).props('flat dense').classes('text-xs px-2').style(
                        f'color: {F1Theme.RED if self.chart_type == "gap" else "#666"}'
                    )

            # Driver selectors (placeholder - will be populated by parent)
            with ui.row().classes('w-full gap-2 mb-2'):
                ui.label(self.driver1 or '---').classes(
                    'text-sm font-bold px-2 py-1 rounded'
                ).style(
                    f'background: {self._color_to_rgba(self.driver1_color, 0.3)}; '
                    f'color: {self._color_to_rgba(self.driver1_color)}'
                ) if self.driver1 else None

                ui.label('vs').classes('text-gray-500 text-sm')

                ui.label(self.driver2 or '---').classes(
                    'text-sm font-bold px-2 py-1 rounded'
                ).style(
                    f'background: {self._color_to_rgba(self.driver2_color, 0.3)}; '
                    f'color: {self._color_to_rgba(self.driver2_color)}'
                ) if self.driver2 else None

            # Chart container
            self.container = ui.column().classes('w-full')
            self._refresh()

        return card
