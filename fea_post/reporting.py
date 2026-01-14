# ABOUTME: HTML report generator for FEA stress analysis results.
# ABOUTME: Creates self-contained reports with embedded Plotly charts and tables.

"""
Report Generation Module

Generates comprehensive HTML reports for FEA stress analysis results.
Reports include summary statistics, interactive charts, and detailed tables.
"""

import json
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Any

import pandas as pd

from fea_post.analysis import StressResult, StressAnalyzer, MaterialAllowable
from fea_post.visualization import StressPlotter


@dataclass
class ReportConfig:
    """
    Configuration for report generation.

    Attributes:
        title: Report title
        project: Project name or number
        analyst: Analyst name
        date: Analysis date
        units: Stress units description
        include_plots: Include interactive plots
        include_table: Include detailed results table
        top_n_elements: Number of top stressed elements to highlight
        show_all_elements: Include full element table
        custom_logo: Path to logo image file
    """
    title: str = "FEA Stress Analysis Report"
    project: str = ""
    analyst: str = ""
    date: str = ""
    units: str = "psi"
    include_plots: bool = True
    include_table: bool = True
    top_n_elements: int = 20
    show_all_elements: bool = False
    custom_logo: str | None = None

    def __post_init__(self):
        if not self.date:
            self.date = datetime.now().strftime("%Y-%m-%d")


class HTMLReportGenerator:
    """
    Generator for HTML stress analysis reports.

    Creates self-contained HTML reports with:
    - Executive summary with key metrics
    - Interactive Plotly visualizations
    - Detailed stress result tables
    - Material and allowable information

    Example:
        >>> generator = HTMLReportGenerator(analyzer, config)
        >>> generator.generate("stress_report.html")
    """

    def __init__(
        self,
        analyzer: StressAnalyzer,
        config: ReportConfig | None = None,
    ):
        """
        Initialize report generator.

        Args:
            analyzer: StressAnalyzer with checked results
            config: Report configuration options
        """
        self.analyzer = analyzer
        self.config = config or ReportConfig()
        self._results = analyzer._results
        self._summary = analyzer.get_summary()

    def generate(self, output_path: str | Path) -> Path:
        """
        Generate complete HTML report.

        Args:
            output_path: Path for output HTML file

        Returns:
            Path to generated report
        """
        output = Path(output_path)
        output.parent.mkdir(parents=True, exist_ok=True)

        html_content = self._build_html()

        with open(output, 'w', encoding='utf-8') as f:
            f.write(html_content)

        return output

    def _build_html(self) -> str:
        """Build complete HTML document."""
        return f"""<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>{self.config.title}</title>
    <script src="https://cdn.plot.ly/plotly-latest.min.js"></script>
    {self._get_styles()}
</head>
<body>
    <div class="container">
        {self._build_header()}
        {self._build_summary()}
        {self._build_material_info()}
        {self._build_plots() if self.config.include_plots else ""}
        {self._build_top_elements()}
        {self._build_full_table() if self.config.show_all_elements else ""}
        {self._build_footer()}
    </div>
</body>
</html>"""

    def _get_styles(self) -> str:
        """Get CSS styles for report."""
        return """
    <style>
        :root {
            --primary: #2c3e50;
            --success: #27ae60;
            --warning: #f39c12;
            --danger: #e74c3c;
            --light: #ecf0f1;
            --dark: #34495e;
        }

        * {
            margin: 0;
            padding: 0;
            box-sizing: border-box;
        }

        body {
            font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, Oxygen, Ubuntu, sans-serif;
            line-height: 1.6;
            color: var(--dark);
            background: #f5f6fa;
        }

        .container {
            max-width: 1200px;
            margin: 0 auto;
            padding: 20px;
        }

        header {
            background: linear-gradient(135deg, var(--primary), var(--dark));
            color: white;
            padding: 30px;
            border-radius: 10px;
            margin-bottom: 30px;
        }

        header h1 {
            font-size: 2rem;
            margin-bottom: 10px;
        }

        .meta-info {
            display: flex;
            gap: 30px;
            font-size: 0.9rem;
            opacity: 0.9;
        }

        .card {
            background: white;
            border-radius: 10px;
            padding: 25px;
            margin-bottom: 25px;
            box-shadow: 0 2px 10px rgba(0,0,0,0.1);
        }

        .card h2 {
            color: var(--primary);
            border-bottom: 2px solid var(--light);
            padding-bottom: 10px;
            margin-bottom: 20px;
        }

        .summary-grid {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
            gap: 20px;
        }

        .metric {
            text-align: center;
            padding: 20px;
            background: var(--light);
            border-radius: 8px;
        }

        .metric-value {
            font-size: 2rem;
            font-weight: bold;
            color: var(--primary);
        }

        .metric-label {
            font-size: 0.9rem;
            color: #666;
            margin-top: 5px;
        }

        .status-safe { color: var(--success); }
        .status-warning { color: var(--warning); }
        .status-critical { color: var(--danger); }

        .plot-container {
            margin: 20px 0;
        }

        table {
            width: 100%;
            border-collapse: collapse;
            margin-top: 15px;
        }

        th, td {
            padding: 12px 15px;
            text-align: left;
            border-bottom: 1px solid var(--light);
        }

        th {
            background: var(--primary);
            color: white;
            font-weight: 600;
        }

        tr:hover {
            background: #f8f9fa;
        }

        .state-badge {
            padding: 4px 12px;
            border-radius: 20px;
            font-size: 0.8rem;
            font-weight: 600;
        }

        .state-SAFE { background: #d4edda; color: #155724; }
        .state-WARNING { background: #fff3cd; color: #856404; }
        .state-CRITICAL { background: #f8d7da; color: #721c24; }

        footer {
            text-align: center;
            padding: 20px;
            color: #666;
            font-size: 0.9rem;
        }

        .material-table {
            max-width: 500px;
        }

        .material-table td:first-child {
            font-weight: 600;
            width: 50%;
        }
    </style>"""

    def _build_header(self) -> str:
        """Build report header section."""
        return f"""
        <header>
            <h1>{self.config.title}</h1>
            <div class="meta-info">
                <span><strong>Project:</strong> {self.config.project or 'N/A'}</span>
                <span><strong>Analyst:</strong> {self.config.analyst or 'N/A'}</span>
                <span><strong>Date:</strong> {self.config.date}</span>
            </div>
        </header>"""

    def _build_summary(self) -> str:
        """Build executive summary section."""
        s = self._summary

        # Determine overall status
        if s.get("critical_count", 0) > 0:
            status = "CRITICAL"
            status_class = "status-critical"
            status_msg = f"{s['critical_count']} elements exceed allowable"
        elif s.get("warning_count", 0) > 0:
            status = "WARNING"
            status_class = "status-warning"
            status_msg = f"{s['warning_count']} elements approaching allowable"
        else:
            status = "PASS"
            status_class = "status-safe"
            status_msg = "All elements within allowable limits"

        return f"""
        <div class="card">
            <h2>Executive Summary</h2>
            <div class="summary-grid">
                <div class="metric">
                    <div class="metric-value {status_class}">{status}</div>
                    <div class="metric-label">Overall Status</div>
                </div>
                <div class="metric">
                    <div class="metric-value">{s.get('total_elements', 0):,}</div>
                    <div class="metric-label">Total Elements</div>
                </div>
                <div class="metric">
                    <div class="metric-value">{s.get('max_von_mises', 0):,.0f}</div>
                    <div class="metric-label">Max Von Mises ({self.config.units})</div>
                </div>
                <div class="metric">
                    <div class="metric-value">{s.get('max_utilization', 0):.1%}</div>
                    <div class="metric-label">Max Utilization</div>
                </div>
                <div class="metric">
                    <div class="metric-value status-critical">{s.get('critical_count', 0)}</div>
                    <div class="metric-label">Critical Elements</div>
                </div>
                <div class="metric">
                    <div class="metric-value status-warning">{s.get('warning_count', 0)}</div>
                    <div class="metric-label">Warning Elements</div>
                </div>
                <div class="metric">
                    <div class="metric-value status-safe">{s.get('safe_count', 0)}</div>
                    <div class="metric-label">Safe Elements</div>
                </div>
                <div class="metric">
                    <div class="metric-value">{s.get('min_margin_of_safety', 0):.2f}</div>
                    <div class="metric-label">Min Margin of Safety</div>
                </div>
            </div>
            <p style="margin-top: 20px; color: #666;"><strong>Status:</strong> {status_msg}</p>
        </div>"""

    def _build_material_info(self) -> str:
        """Build material information section."""
        mat = self.analyzer.material

        return f"""
        <div class="card">
            <h2>Material Properties</h2>
            <table class="material-table">
                <tr><td>Material</td><td>{mat.name}</td></tr>
                <tr><td>Yield Strength</td><td>{mat.yield_strength:,.0f} {self.config.units}</td></tr>
                <tr><td>Ultimate Strength</td><td>{mat.ultimate_strength:,.0f} {self.config.units}</td></tr>
                <tr><td>Allowable Stress</td><td>{mat.allowable_stress:,.0f} {self.config.units}</td></tr>
                <tr><td>Safety Factor</td><td>{mat.safety_factor:.2f}</td></tr>
            </table>
        </div>"""

    def _build_plots(self) -> str:
        """Build interactive plot section."""
        plotter = StressPlotter(self._results, title=self.config.title)

        # Generate plots and convert to JSON
        dashboard = plotter.summary_dashboard()
        stress_hist = plotter.stress_histogram()
        top_bar = plotter.top_stressed_bar(self.config.top_n_elements)
        util_hist = plotter.utilization_histogram()

        return f"""
        <div class="card">
            <h2>Analysis Dashboard</h2>
            <div class="plot-container" id="dashboard"></div>
        </div>

        <div class="card">
            <h2>Stress Distribution</h2>
            <div class="plot-container" id="stress-hist"></div>
        </div>

        <div class="card">
            <h2>Top {self.config.top_n_elements} Stressed Elements</h2>
            <div class="plot-container" id="top-bar"></div>
        </div>

        <div class="card">
            <h2>Utilization Distribution</h2>
            <div class="plot-container" id="util-hist"></div>
        </div>

        <script>
            Plotly.newPlot('dashboard', {json.dumps(dashboard.to_dict()['data'])},
                          {json.dumps(dashboard.to_dict()['layout'])});
            Plotly.newPlot('stress-hist', {json.dumps(stress_hist.to_dict()['data'])},
                          {json.dumps(stress_hist.to_dict()['layout'])});
            Plotly.newPlot('top-bar', {json.dumps(top_bar.to_dict()['data'])},
                          {json.dumps(top_bar.to_dict()['layout'])});
            Plotly.newPlot('util-hist', {json.dumps(util_hist.to_dict()['data'])},
                          {json.dumps(util_hist.to_dict()['layout'])});
        </script>"""

    def _build_top_elements(self) -> str:
        """Build top stressed elements table."""
        top = self.analyzer.get_top_stressed(self.config.top_n_elements)

        rows = ""
        for r in top:
            rows += f"""
                <tr>
                    <td>{r.element.element_id}</td>
                    <td>{r.element.element_type}</td>
                    <td>{r.element.subcase_id}</td>
                    <td>{r.element.von_mises:,.1f}</td>
                    <td>{r.utilization:.1%}</td>
                    <td>{r.margin_of_safety:.2f}</td>
                    <td><span class="state-badge state-{r.state.value}">{r.state.value}</span></td>
                </tr>"""

        return f"""
        <div class="card">
            <h2>Top {self.config.top_n_elements} Highest Stressed Elements</h2>
            <table>
                <thead>
                    <tr>
                        <th>Element ID</th>
                        <th>Type</th>
                        <th>Subcase</th>
                        <th>Von Mises ({self.config.units})</th>
                        <th>Utilization</th>
                        <th>Margin of Safety</th>
                        <th>Status</th>
                    </tr>
                </thead>
                <tbody>
                    {rows}
                </tbody>
            </table>
        </div>"""

    def _build_full_table(self) -> str:
        """Build full results table (optional)."""
        df = self.analyzer.to_dataframe()

        rows = ""
        for _, r in df.iterrows():
            rows += f"""
                <tr>
                    <td>{r['element_id']}</td>
                    <td>{r['element_type']}</td>
                    <td>{r['subcase_id']}</td>
                    <td>{r['von_mises']:,.1f}</td>
                    <td>{r['utilization']:.1%}</td>
                    <td>{r['margin_of_safety']:.2f}</td>
                    <td><span class="state-badge state-{r['state']}">{r['state']}</span></td>
                </tr>"""

        return f"""
        <div class="card">
            <h2>Complete Results Table</h2>
            <table>
                <thead>
                    <tr>
                        <th>Element ID</th>
                        <th>Type</th>
                        <th>Subcase</th>
                        <th>Von Mises ({self.config.units})</th>
                        <th>Utilization</th>
                        <th>Margin of Safety</th>
                        <th>Status</th>
                    </tr>
                </thead>
                <tbody>
                    {rows}
                </tbody>
            </table>
        </div>"""

    def _build_footer(self) -> str:
        """Build report footer."""
        return f"""
        <footer>
            <p>Generated by FEA Post-Processing Library v0.1.0</p>
            <p>Report generated: {datetime.now().strftime("%Y-%m-%d %H:%M:%S")}</p>
        </footer>"""


def generate_quick_report(
    analyzer: StressAnalyzer,
    output_path: str | Path,
    title: str = "FEA Stress Analysis",
    project: str = "",
) -> Path:
    """
    Quick function to generate a standard report.

    Args:
        analyzer: StressAnalyzer with results
        output_path: Output file path
        title: Report title
        project: Project name

    Returns:
        Path to generated report
    """
    config = ReportConfig(
        title=title,
        project=project,
        include_plots=True,
        include_table=True,
        top_n_elements=20,
    )

    generator = HTMLReportGenerator(analyzer, config)
    return generator.generate(output_path)
