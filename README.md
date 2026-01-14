# FEA Post-Processing Library

A Python library for parsing, analyzing, and visualizing Finite Element Analysis (FEA) stress results. Designed for engineers working with NASTRAN and other FEA solvers.

## Features

- **NASTRAN Parser**: Read stress results from `.f06` output files
- **CSV Reader**: Flexible import for stress data from any FEA solver
- **Stress Analysis**: Check against material allowables, calculate safety factors
- **Interactive Visualization**: Plotly-based charts for stress distributions
- **HTML Reports**: Generate comprehensive analysis reports with embedded charts

## Installation

```bash
# Clone the repository
git clone https://github.com/aceengineer/fea-postprocessing.git
cd fea-postprocessing

# Install in development mode
pip install -e ".[dev]"

# Or install dependencies only
pip install -r requirements.txt
```

## Quick Start

### Reading NASTRAN Results

```python
from fea_post.readers import NastranReader
from fea_post import StressAnalyzer
from fea_post.analysis import MATERIALS

# Read .f06 file
reader = NastranReader("model.f06")
stress_blocks = reader.read_stresses()

# Get top 10 stressed elements
top_stressed = reader.get_max_stress_elements(10)
for block in top_stressed:
    print(f"Element {block.element_id}: Von Mises = {block.von_mises:,.0f} psi")

# Analyze against A36 steel allowable
analyzer = StressAnalyzer(material=MATERIALS["A36_STEEL"])
analyzer.add_nastran_results(stress_blocks)
results = analyzer.check_stresses()

# Print summary
summary = analyzer.get_summary()
print(f"Critical elements: {summary['critical_count']}")
print(f"Max utilization: {summary['max_utilization']:.1%}")
```

### Reading CSV Results

```python
from fea_post.readers import CSVResultReader, ColumnMapping

# Define column mapping for your CSV format
mapping = ColumnMapping(
    element_id="EID",
    element_type="ETYPE",
    stress_xx="SXX",
    stress_yy="SYY",
    stress_xy="TXY",
    von_mises="VONMISES",
)

reader = CSVResultReader("results.csv", mapping)
results = reader.read()

# Calculate derived quantities
reader.calculate_principal_stresses()
reader.calculate_von_mises()

# Get statistics
stats = reader.get_statistics()
print(f"Max Von Mises: {stats['von_mises']['max']:,.0f}")
```

### Generating Reports

```python
from fea_post import HTMLReportGenerator, ReportConfig

config = ReportConfig(
    title="Structural Analysis Report",
    project="Project-001",
    analyst="J. Engineer",
    units="psi",
    top_n_elements=20,
)

generator = HTMLReportGenerator(analyzer, config)
generator.generate("stress_report.html")
```

### Creating Visualizations

```python
from fea_post import StressPlotter

plotter = StressPlotter(results, title="Plate Analysis")

# Individual plots
fig = plotter.stress_histogram()
fig.show()

fig = plotter.top_stressed_bar(n=15)
fig.show()

# Save all standard plots
plotter.save_all("./plots")
```

## Supported Element Types

- **Shell Elements**: CQUAD4, CTRIA3
- **Bar Elements**: CBAR, CROD
- **Generic CSV**: Any element type through column mapping

## Material Allowables

Built-in material presets:

```python
from fea_post.analysis import MATERIALS

# Available materials
MATERIALS["A36_STEEL"]      # ASTM A36 Steel (Fy=36 ksi)
MATERIALS["A572_GR50"]      # ASTM A572 Grade 50 (Fy=50 ksi)
MATERIALS["316_SS"]         # 316 Stainless Steel
MATERIALS["AL_6061_T6"]     # Aluminum 6061-T6
```

Custom materials:

```python
from fea_post.analysis import MaterialAllowable

material = MaterialAllowable(
    name="Custom Alloy",
    yield_strength=45000,
    ultimate_strength=65000,
    safety_factor=1.5,
    units="psi",
)
```

## Project Structure

```
fea-postprocessing/
├── fea_post/
│   ├── __init__.py          # Package exports
│   ├── readers/
│   │   ├── nastran.py       # NASTRAN .f06 parser
│   │   └── csv_reader.py    # Generic CSV reader
│   ├── analysis.py          # Stress analysis utilities
│   ├── visualization.py     # Plotly chart generation
│   └── reporting.py         # HTML report generation
├── examples/
│   └── process_results.py   # Usage examples
├── tests/
│   └── test_readers.py      # Unit tests
├── requirements.txt
└── setup.py
```

## Running Tests

```bash
# Run all tests
pytest

# Run with coverage
pytest --cov=fea_post

# Run specific test file
pytest tests/test_readers.py -v
```

## Examples

Run the demo with synthetic data:

```bash
python examples/process_results.py
```

This generates:
- Interactive plots in `./output/`
- Comprehensive HTML report at `./output/demo_report.html`

## API Reference

### Core Classes

| Class | Description |
|-------|-------------|
| `NastranReader` | Parse NASTRAN .f06 output files |
| `CSVResultReader` | Read stress results from CSV files |
| `StressAnalyzer` | Analyze stresses against allowables |
| `StressPlotter` | Generate interactive visualizations |
| `HTMLReportGenerator` | Create comprehensive HTML reports |

### Data Classes

| Class | Description |
|-------|-------------|
| `NastranStressBlock` | Stress result from NASTRAN element |
| `CSVStressResult` | Stress result from CSV import |
| `ElementStress` | Unified stress representation |
| `StressResult` | Analysis result with utilization |
| `MaterialAllowable` | Material properties and limits |

## Contributing

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/new-feature`)
3. Write tests for new functionality
4. Ensure all tests pass (`pytest`)
5. Submit a pull request

## License

MIT License - see [LICENSE](LICENSE) for details.

## Related Projects

- [pyNastran](https://github.com/SteveDoyle2/pyNastran) - Comprehensive NASTRAN file handling
- [meshio](https://github.com/nschloe/meshio) - Mesh file I/O for various formats

## Author

AceEngineer - [aceengineer.com](https://aceengineer.com)
