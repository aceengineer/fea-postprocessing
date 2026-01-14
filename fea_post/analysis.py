# ABOUTME: Stress analysis utilities for FEA post-processing.
# ABOUTME: Provides stress allowable checking, safety factors, and result aggregation.

"""
Stress Analysis Module

Provides utilities for analyzing FEA stress results including:
- Allowable stress checking against material limits
- Safety factor calculations
- Result aggregation and statistical analysis
- Element grouping and filtering
"""

from dataclasses import dataclass, field
from enum import Enum
from typing import Callable

import pandas as pd

from fea_post.readers.nastran import NastranStressBlock, ElementType
from fea_post.readers.csv_reader import CSVStressResult


class StressState(Enum):
    """Classification of stress state relative to allowable."""
    SAFE = "SAFE"           # Below allowable with margin
    WARNING = "WARNING"     # Approaching allowable (>80%)
    CRITICAL = "CRITICAL"   # At or exceeding allowable


@dataclass
class MaterialAllowable:
    """
    Material stress allowables for design checking.

    Attributes:
        name: Material designation
        yield_strength: Yield strength (psi or MPa)
        ultimate_strength: Ultimate tensile strength
        allowable_stress: Design allowable stress
        allowable_shear: Allowable shear stress
        safety_factor: Required safety factor
        units: Stress units ('psi' or 'MPa')
    """
    name: str
    yield_strength: float
    ultimate_strength: float
    allowable_stress: float | None = None
    allowable_shear: float | None = None
    safety_factor: float = 1.5
    units: str = "psi"

    def __post_init__(self):
        """Calculate default allowables if not provided."""
        if self.allowable_stress is None:
            self.allowable_stress = self.yield_strength / self.safety_factor
        if self.allowable_shear is None:
            self.allowable_shear = self.allowable_stress * 0.577  # Von Mises


# Common material presets
MATERIALS = {
    "A36_STEEL": MaterialAllowable(
        name="ASTM A36 Steel",
        yield_strength=36000,
        ultimate_strength=58000,
        units="psi"
    ),
    "A572_GR50": MaterialAllowable(
        name="ASTM A572 Grade 50",
        yield_strength=50000,
        ultimate_strength=65000,
        units="psi"
    ),
    "316_SS": MaterialAllowable(
        name="316 Stainless Steel",
        yield_strength=30000,
        ultimate_strength=75000,
        units="psi"
    ),
    "AL_6061_T6": MaterialAllowable(
        name="Aluminum 6061-T6",
        yield_strength=40000,
        ultimate_strength=45000,
        units="psi"
    ),
}


@dataclass
class ElementStress:
    """
    Unified stress result for analysis.

    Normalized representation supporting both NASTRAN and CSV sources.
    """
    element_id: int
    element_type: str
    subcase_id: int = 1
    layer: str = ""
    stress_xx: float = 0.0
    stress_yy: float = 0.0
    stress_xy: float = 0.0
    stress_major: float = 0.0
    stress_minor: float = 0.0
    von_mises: float = 0.0
    max_shear: float = 0.0

    @classmethod
    def from_nastran(cls, block: NastranStressBlock) -> "ElementStress":
        """Create from NASTRAN stress block."""
        return cls(
            element_id=block.element_id,
            element_type=block.element_type.value,
            subcase_id=block.subcase_id,
            layer=block.layer,
            stress_xx=block.stress_xx,
            stress_yy=block.stress_yy,
            stress_xy=block.stress_xy,
            stress_major=block.stress_major,
            stress_minor=block.stress_minor,
            von_mises=block.von_mises,
            max_shear=block.max_shear,
        )

    @classmethod
    def from_csv(cls, result: CSVStressResult) -> "ElementStress":
        """Create from CSV stress result."""
        return cls(
            element_id=result.element_id,
            element_type=result.element_type,
            subcase_id=result.subcase_id,
            layer=result.layer,
            stress_xx=result.stress_xx,
            stress_yy=result.stress_yy,
            stress_xy=result.stress_xy,
            stress_major=result.stress_major,
            stress_minor=result.stress_minor,
            von_mises=result.von_mises,
            max_shear=result.max_shear,
        )

    def to_dict(self) -> dict:
        """Convert to dictionary."""
        return {
            "element_id": self.element_id,
            "element_type": self.element_type,
            "subcase_id": self.subcase_id,
            "layer": self.layer,
            "stress_xx": self.stress_xx,
            "stress_yy": self.stress_yy,
            "stress_xy": self.stress_xy,
            "stress_major": self.stress_major,
            "stress_minor": self.stress_minor,
            "von_mises": self.von_mises,
            "max_shear": self.max_shear,
        }


@dataclass
class StressResult:
    """
    Result of stress check against allowable.

    Attributes:
        element: Element stress data
        allowable: Material allowable used
        state: Classification (SAFE, WARNING, CRITICAL)
        utilization: Stress / Allowable ratio
        margin_of_safety: (Allowable / Stress) - 1
    """
    element: ElementStress
    allowable: MaterialAllowable
    state: StressState
    utilization: float
    margin_of_safety: float

    def to_dict(self) -> dict:
        """Convert to dictionary for reporting."""
        return {
            "element_id": self.element.element_id,
            "element_type": self.element.element_type,
            "subcase_id": self.element.subcase_id,
            "von_mises": self.element.von_mises,
            "allowable": self.allowable.allowable_stress,
            "utilization": self.utilization,
            "margin_of_safety": self.margin_of_safety,
            "state": self.state.value,
        }


class StressAnalyzer:
    """
    Analyzer for FEA stress results.

    Performs stress checking, calculates safety factors, and provides
    statistical analysis of stress distributions.

    Example:
        >>> analyzer = StressAnalyzer(material=MATERIALS["A36_STEEL"])
        >>> results = analyzer.check_stresses(stress_data)
        >>> critical = analyzer.get_critical_elements()
        >>> summary = analyzer.get_summary()
    """

    def __init__(
        self,
        material: MaterialAllowable | None = None,
        warning_threshold: float = 0.8,
    ):
        """
        Initialize stress analyzer.

        Args:
            material: Material allowable for stress checking
            warning_threshold: Utilization threshold for WARNING state (default 0.8)
        """
        self.material = material or MATERIALS["A36_STEEL"]
        self.warning_threshold = warning_threshold
        self._results: list[StressResult] = []
        self._stresses: list[ElementStress] = []

    def add_nastran_results(self, blocks: list[NastranStressBlock]) -> None:
        """Add NASTRAN stress results for analysis."""
        for block in blocks:
            self._stresses.append(ElementStress.from_nastran(block))

    def add_csv_results(self, results: list[CSVStressResult]) -> None:
        """Add CSV stress results for analysis."""
        for result in results:
            self._stresses.append(ElementStress.from_csv(result))

    def add_stresses(self, stresses: list[ElementStress]) -> None:
        """Add ElementStress objects directly."""
        self._stresses.extend(stresses)

    def check_stresses(
        self,
        stresses: list[ElementStress] | None = None,
        stress_field: str = "von_mises"
    ) -> list[StressResult]:
        """
        Check stresses against material allowable.

        Args:
            stresses: List of stresses to check (uses internal list if None)
            stress_field: Which stress component to check

        Returns:
            List of StressResult objects with utilization and state
        """
        if stresses:
            self._stresses = stresses

        allowable = self.material.allowable_stress
        self._results = []

        for stress in self._stresses:
            stress_value = getattr(stress, stress_field, stress.von_mises)

            if allowable and allowable > 0:
                utilization = abs(stress_value) / allowable
                margin = (allowable / abs(stress_value) - 1) if stress_value != 0 else float('inf')
            else:
                utilization = 0.0
                margin = float('inf')

            if utilization >= 1.0:
                state = StressState.CRITICAL
            elif utilization >= self.warning_threshold:
                state = StressState.WARNING
            else:
                state = StressState.SAFE

            result = StressResult(
                element=stress,
                allowable=self.material,
                state=state,
                utilization=utilization,
                margin_of_safety=margin,
            )
            self._results.append(result)

        return self._results

    def get_critical_elements(self) -> list[StressResult]:
        """Get elements exceeding allowable stress."""
        return [r for r in self._results if r.state == StressState.CRITICAL]

    def get_warning_elements(self) -> list[StressResult]:
        """Get elements approaching allowable stress."""
        return [r for r in self._results if r.state == StressState.WARNING]

    def get_safe_elements(self) -> list[StressResult]:
        """Get elements within safe stress range."""
        return [r for r in self._results if r.state == StressState.SAFE]

    def get_top_stressed(self, n: int = 10) -> list[StressResult]:
        """Get n highest stressed elements by utilization."""
        return sorted(self._results, key=lambda x: x.utilization, reverse=True)[:n]

    def get_summary(self) -> dict:
        """
        Generate summary statistics of stress analysis.

        Returns:
            Dictionary with counts, max values, and statistics
        """
        if not self._results:
            return {}

        df = pd.DataFrame([r.to_dict() for r in self._results])

        summary = {
            "total_elements": len(self._results),
            "critical_count": len(self.get_critical_elements()),
            "warning_count": len(self.get_warning_elements()),
            "safe_count": len(self.get_safe_elements()),
            "max_von_mises": float(df["von_mises"].max()),
            "max_utilization": float(df["utilization"].max()),
            "min_margin_of_safety": float(df["margin_of_safety"].min()),
            "mean_utilization": float(df["utilization"].mean()),
            "material": self.material.name,
            "allowable_stress": self.material.allowable_stress,
        }

        return summary

    def to_dataframe(self) -> pd.DataFrame:
        """Convert results to pandas DataFrame."""
        return pd.DataFrame([r.to_dict() for r in self._results])

    def group_by_element_type(self) -> dict[str, list[StressResult]]:
        """Group results by element type."""
        groups: dict[str, list[StressResult]] = {}
        for result in self._results:
            etype = result.element.element_type
            if etype not in groups:
                groups[etype] = []
            groups[etype].append(result)
        return groups

    def group_by_subcase(self) -> dict[int, list[StressResult]]:
        """Group results by subcase."""
        groups: dict[int, list[StressResult]] = {}
        for result in self._results:
            sc = result.element.subcase_id
            if sc not in groups:
                groups[sc] = []
            groups[sc].append(result)
        return groups

    def filter_by_utilization(
        self,
        min_util: float = 0.0,
        max_util: float = float('inf')
    ) -> list[StressResult]:
        """Filter results by utilization range."""
        return [
            r for r in self._results
            if min_util <= r.utilization <= max_util
        ]

    def get_envelope(self) -> dict[int, ElementStress]:
        """
        Get stress envelope (maximum across all subcases per element).

        Returns:
            Dictionary mapping element_id to maximum stress values
        """
        envelope: dict[int, ElementStress] = {}

        for result in self._results:
            eid = result.element.element_id
            if eid not in envelope:
                envelope[eid] = result.element
            else:
                existing = envelope[eid]
                if result.element.von_mises > existing.von_mises:
                    envelope[eid] = result.element

        return envelope
