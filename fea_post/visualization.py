# ABOUTME: Visualization utilities for FEA stress results using Plotly.
# ABOUTME: Creates interactive charts for stress distributions and analysis.

"""
Stress Visualization Module

Interactive plotting utilities for FEA stress results using Plotly.
Generates histograms, bar charts, heatmaps, and utilization plots.
"""

from pathlib import Path
from typing import Sequence

import pandas as pd
import plotly.graph_objects as go
import plotly.express as px
from plotly.subplots import make_subplots

from fea_post.analysis import StressResult, StressState


class StressPlotter:
    """
    Interactive visualization generator for FEA stress results.

    Creates Plotly figures for various stress visualizations including:
    - Stress distribution histograms
    - Top stressed elements bar charts
    - Utilization factor plots
    - Stress vs. allowable comparisons
    - State distribution pie charts

    Example:
        >>> plotter = StressPlotter(results, title="Plate Analysis")
        >>> fig = plotter.stress_histogram()
        >>> fig.show()
        >>> plotter.save_all("./plots")
    """

    def __init__(
        self,
        results: list[StressResult],
        title: str = "FEA Stress Analysis",
        allowable: float | None = None,
    ):
        """
        Initialize plotter with stress results.

        Args:
            results: List of StressResult objects from analyzer
            title: Title prefix for all plots
            allowable: Override allowable stress for reference lines
        """
        self.results = results
        self.title = title
        self.allowable = allowable or (
            results[0].allowable.allowable_stress if results else None
        )
        self._df = self._to_dataframe()

    def _to_dataframe(self) -> pd.DataFrame:
        """Convert results to DataFrame."""
        return pd.DataFrame([r.to_dict() for r in self.results])

    def stress_histogram(
        self,
        stress_field: str = "von_mises",
        bins: int = 50,
        show_allowable: bool = True,
    ) -> go.Figure:
        """
        Create histogram of stress distribution.

        Args:
            stress_field: Stress component to plot
            bins: Number of histogram bins
            show_allowable: Show allowable stress line

        Returns:
            Plotly Figure object
        """
        fig = px.histogram(
            self._df,
            x=stress_field,
            nbins=bins,
            title=f"{self.title} - {stress_field.replace('_', ' ').title()} Distribution",
            labels={stress_field: f"{stress_field.replace('_', ' ').title()} (stress units)"},
            color_discrete_sequence=["steelblue"],
        )

        if show_allowable and self.allowable:
            fig.add_vline(
                x=self.allowable,
                line_dash="dash",
                line_color="red",
                annotation_text=f"Allowable: {self.allowable:,.0f}",
                annotation_position="top right",
            )

        fig.update_layout(
            xaxis_title="Stress",
            yaxis_title="Element Count",
            showlegend=False,
        )

        return fig

    def top_stressed_bar(self, n: int = 20) -> go.Figure:
        """
        Create bar chart of top n stressed elements.

        Args:
            n: Number of elements to show

        Returns:
            Plotly Figure object
        """
        top_df = self._df.nlargest(n, "von_mises")

        colors = [
            "red" if s == "CRITICAL"
            else "orange" if s == "WARNING"
            else "green"
            for s in top_df["state"]
        ]

        fig = go.Figure(data=[
            go.Bar(
                x=[str(eid) for eid in top_df["element_id"]],
                y=top_df["von_mises"],
                marker_color=colors,
                text=[f"{u:.1%}" for u in top_df["utilization"]],
                textposition="outside",
            )
        ])

        if self.allowable:
            fig.add_hline(
                y=self.allowable,
                line_dash="dash",
                line_color="red",
                annotation_text="Allowable",
            )

        fig.update_layout(
            title=f"{self.title} - Top {n} Stressed Elements",
            xaxis_title="Element ID",
            yaxis_title="Von Mises Stress",
            xaxis_tickangle=-45,
        )

        return fig

    def utilization_histogram(self, bins: int = 50) -> go.Figure:
        """
        Create histogram of utilization factors.

        Args:
            bins: Number of histogram bins

        Returns:
            Plotly Figure object
        """
        fig = px.histogram(
            self._df,
            x="utilization",
            nbins=bins,
            title=f"{self.title} - Utilization Factor Distribution",
            color_discrete_sequence=["steelblue"],
        )

        # Add reference lines
        fig.add_vline(
            x=1.0, line_dash="dash", line_color="red",
            annotation_text="Limit (100%)",
        )
        fig.add_vline(
            x=0.8, line_dash="dot", line_color="orange",
            annotation_text="Warning (80%)",
        )

        fig.update_layout(
            xaxis_title="Utilization Factor",
            yaxis_title="Element Count",
            xaxis_tickformat=".0%",
        )

        return fig

    def state_pie_chart(self) -> go.Figure:
        """
        Create pie chart of stress state distribution.

        Returns:
            Plotly Figure object
        """
        state_counts = self._df["state"].value_counts()

        colors = {
            "SAFE": "green",
            "WARNING": "orange",
            "CRITICAL": "red",
        }

        fig = go.Figure(data=[
            go.Pie(
                labels=state_counts.index,
                values=state_counts.values,
                marker_colors=[colors.get(s, "gray") for s in state_counts.index],
                textinfo="label+percent+value",
                hole=0.3,
            )
        ])

        fig.update_layout(
            title=f"{self.title} - Stress State Distribution",
        )

        return fig

    def utilization_bar_by_element_type(self) -> go.Figure:
        """
        Create bar chart of average utilization by element type.

        Returns:
            Plotly Figure object
        """
        type_stats = self._df.groupby("element_type").agg({
            "utilization": ["mean", "max", "count"]
        }).reset_index()
        type_stats.columns = ["element_type", "mean_util", "max_util", "count"]

        fig = go.Figure()

        fig.add_trace(go.Bar(
            name="Mean Utilization",
            x=type_stats["element_type"],
            y=type_stats["mean_util"],
            marker_color="steelblue",
        ))

        fig.add_trace(go.Bar(
            name="Max Utilization",
            x=type_stats["element_type"],
            y=type_stats["max_util"],
            marker_color="coral",
        ))

        fig.add_hline(y=1.0, line_dash="dash", line_color="red")
        fig.add_hline(y=0.8, line_dash="dot", line_color="orange")

        fig.update_layout(
            title=f"{self.title} - Utilization by Element Type",
            xaxis_title="Element Type",
            yaxis_title="Utilization Factor",
            barmode="group",
            yaxis_tickformat=".0%",
        )

        return fig

    def stress_vs_allowable_scatter(self) -> go.Figure:
        """
        Create scatter plot of stress vs. element ID with allowable line.

        Returns:
            Plotly Figure object
        """
        fig = px.scatter(
            self._df,
            x="element_id",
            y="von_mises",
            color="state",
            color_discrete_map={
                "SAFE": "green",
                "WARNING": "orange",
                "CRITICAL": "red",
            },
            hover_data=["element_type", "utilization", "margin_of_safety"],
            title=f"{self.title} - Stress vs. Element ID",
        )

        if self.allowable:
            fig.add_hline(
                y=self.allowable,
                line_dash="dash",
                line_color="red",
                annotation_text="Allowable",
            )

        fig.update_layout(
            xaxis_title="Element ID",
            yaxis_title="Von Mises Stress",
        )

        return fig

    def subcase_comparison(self) -> go.Figure:
        """
        Create box plot comparing stress distributions across subcases.

        Returns:
            Plotly Figure object
        """
        fig = px.box(
            self._df,
            x="subcase_id",
            y="von_mises",
            color="subcase_id",
            title=f"{self.title} - Stress Distribution by Load Case",
        )

        if self.allowable:
            fig.add_hline(
                y=self.allowable,
                line_dash="dash",
                line_color="red",
                annotation_text="Allowable",
            )

        fig.update_layout(
            xaxis_title="Subcase ID",
            yaxis_title="Von Mises Stress",
        )

        return fig

    def margin_of_safety_bar(self, n: int = 20) -> go.Figure:
        """
        Create bar chart of lowest margin of safety elements.

        Args:
            n: Number of elements to show

        Returns:
            Plotly Figure object
        """
        # Filter out infinite margins and get lowest
        finite_df = self._df[self._df["margin_of_safety"] < float('inf')]
        low_ms = finite_df.nsmallest(n, "margin_of_safety")

        colors = [
            "red" if ms < 0
            else "orange" if ms < 0.25
            else "green"
            for ms in low_ms["margin_of_safety"]
        ]

        fig = go.Figure(data=[
            go.Bar(
                x=[str(eid) for eid in low_ms["element_id"]],
                y=low_ms["margin_of_safety"],
                marker_color=colors,
                text=[f"{ms:.2f}" for ms in low_ms["margin_of_safety"]],
                textposition="outside",
            )
        ])

        fig.add_hline(y=0, line_color="red", line_width=2)

        fig.update_layout(
            title=f"{self.title} - Lowest {n} Margins of Safety",
            xaxis_title="Element ID",
            yaxis_title="Margin of Safety",
            xaxis_tickangle=-45,
        )

        return fig

    def summary_dashboard(self) -> go.Figure:
        """
        Create multi-panel dashboard with key metrics.

        Returns:
            Plotly Figure with 4 subplots
        """
        fig = make_subplots(
            rows=2, cols=2,
            subplot_titles=(
                "Stress Distribution",
                "Top 10 Stressed Elements",
                "State Distribution",
                "Utilization by Element Type"
            ),
            specs=[
                [{"type": "histogram"}, {"type": "bar"}],
                [{"type": "pie"}, {"type": "bar"}]
            ]
        )

        # Stress histogram
        fig.add_trace(
            go.Histogram(x=self._df["von_mises"], nbinsx=30, name="Von Mises"),
            row=1, col=1
        )

        # Top 10 bar chart
        top10 = self._df.nlargest(10, "von_mises")
        fig.add_trace(
            go.Bar(
                x=[str(eid) for eid in top10["element_id"]],
                y=top10["von_mises"],
                name="Top 10"
            ),
            row=1, col=2
        )

        # State pie chart
        state_counts = self._df["state"].value_counts()
        fig.add_trace(
            go.Pie(
                labels=state_counts.index,
                values=state_counts.values,
                marker_colors=["green" if s == "SAFE" else "orange" if s == "WARNING" else "red"
                              for s in state_counts.index],
                name="States"
            ),
            row=2, col=1
        )

        # Utilization by type
        type_util = self._df.groupby("element_type")["utilization"].mean()
        fig.add_trace(
            go.Bar(x=type_util.index, y=type_util.values, name="Avg Util"),
            row=2, col=2
        )

        fig.update_layout(
            title=f"{self.title} - Summary Dashboard",
            height=800,
            showlegend=False,
        )

        return fig

    def save_all(self, output_dir: str | Path, format: str = "html") -> list[Path]:
        """
        Save all standard plots to directory.

        Args:
            output_dir: Directory to save plots
            format: Output format ('html' or 'png')

        Returns:
            List of saved file paths
        """
        output_path = Path(output_dir)
        output_path.mkdir(parents=True, exist_ok=True)

        plots = {
            "stress_histogram": self.stress_histogram(),
            "top_stressed": self.top_stressed_bar(),
            "utilization_hist": self.utilization_histogram(),
            "state_pie": self.state_pie_chart(),
            "utilization_by_type": self.utilization_bar_by_element_type(),
            "stress_scatter": self.stress_vs_allowable_scatter(),
            "margin_of_safety": self.margin_of_safety_bar(),
            "dashboard": self.summary_dashboard(),
        }

        saved_files = []
        for name, fig in plots.items():
            if format == "html":
                filepath = output_path / f"{name}.html"
                fig.write_html(str(filepath))
            else:
                filepath = output_path / f"{name}.png"
                fig.write_image(str(filepath))
            saved_files.append(filepath)

        return saved_files
