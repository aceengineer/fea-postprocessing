# ABOUTME: Generic CSV reader for FEA stress results from various solvers.
# ABOUTME: Flexible column mapping to support different CSV formats.

"""
Generic CSV Result Reader

Flexible reader for FEA stress results exported as CSV files.
Supports configurable column mapping for different export formats.
"""

import csv
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable

import pandas as pd


@dataclass
class ColumnMapping:
    """
    Defines mapping between CSV columns and stress result fields.

    All fields are optional - unmapped fields will be set to 0.0.
    """
    element_id: str = "element_id"
    element_type: str = "element_type"
    node_id: str | None = None
    stress_xx: str | None = "stress_xx"
    stress_yy: str | None = "stress_yy"
    stress_zz: str | None = None
    stress_xy: str | None = "stress_xy"
    stress_xz: str | None = None
    stress_yz: str | None = None
    stress_major: str | None = "stress_major"
    stress_minor: str | None = "stress_minor"
    von_mises: str | None = "von_mises"
    max_shear: str | None = None
    subcase_id: str | None = "subcase_id"
    layer: str | None = "layer"


@dataclass
class CSVStressResult:
    """
    Stress result from CSV import.

    Attributes:
        element_id: Element identifier
        element_type: Element type string
        node_id: Node ID (for nodal results)
        stress_xx: Normal stress XX component
        stress_yy: Normal stress YY component
        stress_zz: Normal stress ZZ component
        stress_xy: Shear stress XY component
        stress_xz: Shear stress XZ component
        stress_yz: Shear stress YZ component
        stress_major: Maximum principal stress
        stress_minor: Minimum principal stress
        von_mises: Von Mises equivalent stress
        max_shear: Maximum shear stress
        subcase_id: Load case identifier
        layer: Layer position (for layered elements)
    """
    element_id: int
    element_type: str = "UNKNOWN"
    node_id: int | None = None
    stress_xx: float = 0.0
    stress_yy: float = 0.0
    stress_zz: float = 0.0
    stress_xy: float = 0.0
    stress_xz: float = 0.0
    stress_yz: float = 0.0
    stress_major: float = 0.0
    stress_minor: float = 0.0
    von_mises: float = 0.0
    max_shear: float = 0.0
    subcase_id: int = 1
    layer: str = ""

    def to_dict(self) -> dict:
        """Convert to dictionary for DataFrame creation."""
        return {
            "element_id": self.element_id,
            "element_type": self.element_type,
            "node_id": self.node_id,
            "stress_xx": self.stress_xx,
            "stress_yy": self.stress_yy,
            "stress_zz": self.stress_zz,
            "stress_xy": self.stress_xy,
            "stress_xz": self.stress_xz,
            "stress_yz": self.stress_yz,
            "stress_major": self.stress_major,
            "stress_minor": self.stress_minor,
            "von_mises": self.von_mises,
            "max_shear": self.max_shear,
            "subcase_id": self.subcase_id,
            "layer": self.layer,
        }


class CSVResultReader:
    """
    Flexible CSV reader for FEA stress results.

    Supports various CSV formats through configurable column mapping.
    Can calculate derived quantities (Von Mises, principal stresses).

    Example:
        >>> # Read with default column names
        >>> reader = CSVResultReader("results.csv")
        >>> results = reader.read()

        >>> # Custom column mapping
        >>> mapping = ColumnMapping(
        ...     element_id="EID",
        ...     stress_xx="SXX",
        ...     von_mises="VONMISES"
        ... )
        >>> reader = CSVResultReader("custom_results.csv", mapping)
        >>> results = reader.read()
    """

    def __init__(
        self,
        filepath: str | Path,
        column_mapping: ColumnMapping | None = None,
        delimiter: str = ",",
        skip_rows: int = 0,
    ):
        """
        Initialize CSV reader.

        Args:
            filepath: Path to CSV file
            column_mapping: Custom column name mapping
            delimiter: CSV delimiter character
            skip_rows: Number of header rows to skip

        Raises:
            FileNotFoundError: If file does not exist
        """
        self.filepath = Path(filepath)
        if not self.filepath.exists():
            raise FileNotFoundError(f"CSV file not found: {filepath}")

        self.mapping = column_mapping or ColumnMapping()
        self.delimiter = delimiter
        self.skip_rows = skip_rows
        self._results: list[CSVStressResult] = []
        self._dataframe: pd.DataFrame | None = None

    def read(self) -> list[CSVStressResult]:
        """
        Read and parse the CSV file.

        Returns:
            List of CSVStressResult objects
        """
        self._dataframe = pd.read_csv(
            self.filepath,
            delimiter=self.delimiter,
            skiprows=self.skip_rows,
        )

        self._results = []
        for _, row in self._dataframe.iterrows():
            result = self._parse_row(row)
            if result:
                self._results.append(result)

        return self._results

    def _parse_row(self, row: pd.Series) -> CSVStressResult | None:
        """Parse a single CSV row into a stress result."""
        try:
            # Required field: element_id
            element_id = int(row.get(self.mapping.element_id, 0))
            if element_id == 0:
                return None

            result = CSVStressResult(element_id=element_id)

            # Map optional fields
            if self.mapping.element_type and self.mapping.element_type in row:
                result.element_type = str(row[self.mapping.element_type])

            if self.mapping.node_id and self.mapping.node_id in row:
                result.node_id = int(row[self.mapping.node_id])

            if self.mapping.subcase_id and self.mapping.subcase_id in row:
                result.subcase_id = int(row[self.mapping.subcase_id])

            if self.mapping.layer and self.mapping.layer in row:
                result.layer = str(row[self.mapping.layer])

            # Map stress components
            stress_fields = [
                ("stress_xx", "stress_xx"),
                ("stress_yy", "stress_yy"),
                ("stress_zz", "stress_zz"),
                ("stress_xy", "stress_xy"),
                ("stress_xz", "stress_xz"),
                ("stress_yz", "stress_yz"),
                ("stress_major", "stress_major"),
                ("stress_minor", "stress_minor"),
                ("von_mises", "von_mises"),
                ("max_shear", "max_shear"),
            ]

            for attr_name, mapping_attr in stress_fields:
                col_name = getattr(self.mapping, mapping_attr)
                if col_name and col_name in row:
                    setattr(result, attr_name, float(row[col_name]))

            return result

        except (ValueError, KeyError, TypeError):
            return None

    def to_dataframe(self) -> pd.DataFrame:
        """
        Convert results to pandas DataFrame.

        Returns:
            DataFrame with all stress results
        """
        if not self._results:
            self.read()

        return pd.DataFrame([r.to_dict() for r in self._results])

    def calculate_von_mises(self) -> list[CSVStressResult]:
        """
        Calculate Von Mises stress from stress components.

        For results where von_mises is 0 but components exist,
        calculates: VM = sqrt(0.5*((sxx-syy)^2 + (syy-szz)^2 + (szz-sxx)^2
                                   + 6*(sxy^2 + sxz^2 + syz^2)))

        Returns:
            Results with calculated Von Mises values
        """
        if not self._results:
            self.read()

        for result in self._results:
            if result.von_mises == 0.0:
                sxx, syy, szz = result.stress_xx, result.stress_yy, result.stress_zz
                sxy, sxz, syz = result.stress_xy, result.stress_xz, result.stress_yz

                vm_sq = 0.5 * (
                    (sxx - syy)**2 +
                    (syy - szz)**2 +
                    (szz - sxx)**2 +
                    6 * (sxy**2 + sxz**2 + syz**2)
                )
                result.von_mises = vm_sq ** 0.5

        return self._results

    def calculate_principal_stresses(self) -> list[CSVStressResult]:
        """
        Calculate principal stresses for 2D stress state.

        For plane stress (szz=0), calculates:
        - Major principal = (sxx + syy)/2 + sqrt(((sxx-syy)/2)^2 + sxy^2)
        - Minor principal = (sxx + syy)/2 - sqrt(((sxx-syy)/2)^2 + sxy^2)

        Returns:
            Results with calculated principal stresses
        """
        if not self._results:
            self.read()

        for result in self._results:
            if result.stress_major == 0.0 and result.stress_minor == 0.0:
                sxx, syy, sxy = result.stress_xx, result.stress_yy, result.stress_xy
                center = (sxx + syy) / 2
                radius = ((sxx - syy) / 2)**2 + sxy**2
                radius = radius ** 0.5

                result.stress_major = center + radius
                result.stress_minor = center - radius
                result.max_shear = radius

        return self._results

    def filter_by_threshold(
        self,
        field: str = "von_mises",
        threshold: float = 0.0,
        above: bool = True
    ) -> list[CSVStressResult]:
        """
        Filter results by stress threshold.

        Args:
            field: Stress field to filter on
            threshold: Threshold value
            above: If True, keep results above threshold; else below

        Returns:
            Filtered list of results
        """
        if not self._results:
            self.read()

        filtered = []
        for result in self._results:
            value = getattr(result, field, 0.0)
            if above and value >= threshold:
                filtered.append(result)
            elif not above and value <= threshold:
                filtered.append(result)

        return filtered

    def get_statistics(self) -> dict:
        """
        Calculate statistics for stress results.

        Returns:
            Dictionary with min, max, mean, std for key stress values
        """
        if not self._results:
            self.read()

        df = self.to_dataframe()
        stress_cols = ["stress_xx", "stress_yy", "stress_xy", "von_mises"]

        stats = {}
        for col in stress_cols:
            if col in df.columns and df[col].notna().any():
                stats[col] = {
                    "min": float(df[col].min()),
                    "max": float(df[col].max()),
                    "mean": float(df[col].mean()),
                    "std": float(df[col].std()),
                }

        return stats
