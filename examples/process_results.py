#!/usr/bin/env python3
# ABOUTME: Example script demonstrating FEA post-processing workflow.
# ABOUTME: Shows parsing, analysis, visualization, and report generation.

"""
FEA Post-Processing Example

Demonstrates complete workflow for processing FEA stress results:
1. Read stress data from NASTRAN or CSV files
2. Analyze stresses against material allowables
3. Generate interactive visualizations
4. Create comprehensive HTML report
"""

from pathlib import Path

from fea_post import (
    StressAnalyzer,
    ElementStress,
    HTMLReportGenerator,
    ReportConfig,
    StressPlotter,
)
from fea_post.readers import NastranReader, CSVResultReader, ColumnMapping
from fea_post.analysis import MATERIALS, MaterialAllowable


def process_nastran_results(filepath: Path) -> None:
    """
    Process NASTRAN .f06 output file.

    Args:
        filepath: Path to .f06 file
    """
    print(f"Processing NASTRAN file: {filepath}")

    # Read stress results
    reader = NastranReader(filepath)
    stress_blocks = reader.read_stresses()
    print(f"  Found {len(stress_blocks)} stress results")

    # Get top 10 stressed elements
    top_stressed = reader.get_max_stress_elements(10)
    print("\n  Top 10 stressed elements:")
    for block in top_stressed:
        print(f"    Element {block.element_id}: VM = {block.von_mises:,.0f}")

    # Analyze with A36 steel allowable
    analyzer = StressAnalyzer(material=MATERIALS["A36_STEEL"])
    analyzer.add_nastran_results(stress_blocks)
    results = analyzer.check_stresses()

    # Print summary
    summary = analyzer.get_summary()
    print(f"\n  Analysis Summary:")
    print(f"    Total elements: {summary['total_elements']}")
    print(f"    Critical: {summary['critical_count']}")
    print(f"    Warning: {summary['warning_count']}")
    print(f"    Safe: {summary['safe_count']}")
    print(f"    Max utilization: {summary['max_utilization']:.1%}")

    # Generate report
    config = ReportConfig(
        title="NASTRAN Stress Analysis Report",
        project="Example Analysis",
        analyst="FEA Post-Processing",
        units="psi",
    )

    output_path = filepath.parent / "stress_report.html"
    generator = HTMLReportGenerator(analyzer, config)
    generator.generate(output_path)
    print(f"\n  Report saved: {output_path}")


def process_csv_results(filepath: Path) -> None:
    """
    Process CSV stress results file.

    Args:
        filepath: Path to CSV file
    """
    print(f"Processing CSV file: {filepath}")

    # Define column mapping for this CSV format
    mapping = ColumnMapping(
        element_id="element_id",
        element_type="element_type",
        stress_xx="stress_xx",
        stress_yy="stress_yy",
        stress_xy="stress_xy",
        von_mises="von_mises",
    )

    # Read results
    reader = CSVResultReader(filepath, mapping)
    csv_results = reader.read()
    print(f"  Found {len(csv_results)} stress results")

    # Calculate derived quantities if needed
    reader.calculate_principal_stresses()
    reader.calculate_von_mises()

    # Get statistics
    stats = reader.get_statistics()
    print("\n  Statistics:")
    for field, values in stats.items():
        print(f"    {field}: min={values['min']:.1f}, max={values['max']:.1f}")

    # Analyze
    analyzer = StressAnalyzer(material=MATERIALS["A572_GR50"])
    analyzer.add_csv_results(csv_results)
    results = analyzer.check_stresses()

    summary = analyzer.get_summary()
    print(f"\n  Analysis Summary:")
    print(f"    Max Von Mises: {summary['max_von_mises']:,.0f}")
    print(f"    Max utilization: {summary['max_utilization']:.1%}")


def demo_with_synthetic_data() -> None:
    """
    Demonstrate workflow with synthetic stress data.

    Creates example stress data and generates visualizations/report.
    """
    print("Running demo with synthetic data...")

    # Create synthetic stress results
    import random
    random.seed(42)

    stresses = []
    element_types = ["CQUAD4", "CTRIA3", "CBAR"]

    for i in range(1, 101):
        # Generate realistic-looking stress data
        base_stress = random.gauss(15000, 5000)
        stress = ElementStress(
            element_id=i,
            element_type=random.choice(element_types),
            subcase_id=random.choice([1, 2]),
            stress_xx=base_stress * random.uniform(0.8, 1.2),
            stress_yy=base_stress * random.uniform(0.6, 1.0),
            stress_xy=base_stress * random.uniform(0.1, 0.4),
            stress_major=base_stress * 1.1,
            stress_minor=base_stress * 0.3,
            von_mises=base_stress * random.uniform(0.9, 1.3),
        )
        stresses.append(stress)

    print(f"  Generated {len(stresses)} synthetic stress results")

    # Define custom material
    material = MaterialAllowable(
        name="Custom Steel",
        yield_strength=36000,
        ultimate_strength=58000,
        safety_factor=1.5,
        units="psi",
    )

    # Analyze
    analyzer = StressAnalyzer(material=material)
    analyzer.add_stresses(stresses)
    results = analyzer.check_stresses()

    # Get summary
    summary = analyzer.get_summary()
    print(f"\n  Analysis Results:")
    print(f"    Material: {summary['material']}")
    print(f"    Allowable: {summary['allowable_stress']:,.0f} psi")
    print(f"    Total elements: {summary['total_elements']}")
    print(f"    Critical: {summary['critical_count']}")
    print(f"    Warning: {summary['warning_count']}")
    print(f"    Safe: {summary['safe_count']}")
    print(f"    Max utilization: {summary['max_utilization']:.1%}")
    print(f"    Min margin of safety: {summary['min_margin_of_safety']:.2f}")

    # Create visualizations
    output_dir = Path("output")
    output_dir.mkdir(exist_ok=True)

    plotter = StressPlotter(results, title="Demo Analysis")

    # Save individual plots
    print("\n  Generating plots...")
    plots = plotter.save_all(output_dir)
    for p in plots:
        print(f"    Saved: {p.name}")

    # Generate HTML report
    config = ReportConfig(
        title="FEA Stress Analysis Demo",
        project="Demo Project",
        analyst="Demo User",
        units="psi",
        top_n_elements=15,
        show_all_elements=True,
    )

    report_path = output_dir / "demo_report.html"
    generator = HTMLReportGenerator(analyzer, config)
    generator.generate(report_path)
    print(f"\n  Report saved: {report_path}")

    # Show critical elements
    critical = analyzer.get_critical_elements()
    if critical:
        print(f"\n  Critical elements ({len(critical)}):")
        for r in critical[:5]:
            print(f"    Element {r.element.element_id}: "
                  f"VM={r.element.von_mises:,.0f}, "
                  f"Util={r.utilization:.1%}")


def main():
    """Main entry point for examples."""
    print("=" * 60)
    print("FEA Post-Processing Library - Examples")
    print("=" * 60)
    print()

    # Run synthetic data demo
    demo_with_synthetic_data()

    print()
    print("=" * 60)
    print("Examples complete!")
    print()
    print("To process your own files:")
    print("  - NASTRAN: process_nastran_results(Path('your_file.f06'))")
    print("  - CSV: process_csv_results(Path('your_file.csv'))")
    print("=" * 60)


if __name__ == "__main__":
    main()
