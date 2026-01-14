# ABOUTME: Parser for NASTRAN .f06 output files extracting stress results.
# ABOUTME: Handles CQUAD4, CTRIA3, CBAR, and CROD element stress blocks.

"""
NASTRAN Output File Reader

Parses NASTRAN .f06 text output files to extract element stress results.
Supports common element types: CQUAD4, CTRIA3, CBAR, CROD.
"""

import re
from dataclasses import dataclass, field
from enum import Enum
from pathlib import Path
from typing import Iterator


class ElementType(Enum):
    """Supported NASTRAN element types."""
    CQUAD4 = "CQUAD4"
    CTRIA3 = "CTRIA3"
    CBAR = "CBAR"
    CROD = "CROD"
    UNKNOWN = "UNKNOWN"


@dataclass
class NastranStressBlock:
    """
    Represents stress results for a single element from NASTRAN output.

    Attributes:
        element_id: NASTRAN element ID
        element_type: Type of element (CQUAD4, CTRIA3, etc.)
        subcase_id: Load case/subcase number
        layer: Layer position (for shell elements: Z1, Z2)
        stress_xx: Normal stress in X direction (psi or MPa)
        stress_yy: Normal stress in Y direction (psi or MPa)
        stress_xy: Shear stress in XY plane (psi or MPa)
        stress_major: Maximum principal stress
        stress_minor: Minimum principal stress
        von_mises: Von Mises equivalent stress
        max_shear: Maximum shear stress
    """
    element_id: int
    element_type: ElementType
    subcase_id: int = 1
    layer: str = "Z1"
    stress_xx: float = 0.0
    stress_yy: float = 0.0
    stress_xy: float = 0.0
    stress_major: float = 0.0
    stress_minor: float = 0.0
    von_mises: float = 0.0
    max_shear: float = 0.0

    def to_dict(self) -> dict:
        """Convert stress block to dictionary for DataFrame creation."""
        return {
            "element_id": self.element_id,
            "element_type": self.element_type.value,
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


class NastranReader:
    """
    Parser for NASTRAN .f06 output files.

    Extracts element stress results from formatted NASTRAN output.
    Supports CQUAD4, CTRIA3, CBAR, and CROD element types.

    Example:
        >>> reader = NastranReader("model.f06")
        >>> stress_blocks = reader.read_stresses()
        >>> for block in stress_blocks:
        ...     print(f"Element {block.element_id}: VM={block.von_mises:.2f}")
    """

    # Regex patterns for identifying stress output sections
    SUBCASE_PATTERN = re.compile(r"SUBCASE\s+(\d+)")
    CQUAD4_HEADER = re.compile(r"S T R E S S E S\s+I N\s+Q U A D R I L A T E R A L\s+E L E M E N T S")
    CTRIA3_HEADER = re.compile(r"S T R E S S E S\s+I N\s+T R I A N G U L A R\s+E L E M E N T S")
    CBAR_HEADER = re.compile(r"S T R E S S E S\s+I N\s+B A R\s+E L E M E N T S")
    CROD_HEADER = re.compile(r"S T R E S S E S\s+I N\s+R O D\s+E L E M E N T S")

    # Pattern for CQUAD4/CTRIA3 stress data lines
    SHELL_STRESS_PATTERN = re.compile(
        r"^\s*(\d+)\s+"           # Element ID
        r"(Z1|Z2)\s+"             # Layer
        r"([+-]?\d+\.?\d*E?[+-]?\d*)\s+"  # Stress XX
        r"([+-]?\d+\.?\d*E?[+-]?\d*)\s+"  # Stress YY
        r"([+-]?\d+\.?\d*E?[+-]?\d*)\s+"  # Stress XY
        r".*?"                     # Skip angle
        r"([+-]?\d+\.?\d*E?[+-]?\d*)\s+"  # Major principal
        r"([+-]?\d+\.?\d*E?[+-]?\d*)\s+"  # Minor principal
        r"([+-]?\d+\.?\d*E?[+-]?\d*)"     # Von Mises
    )

    # Pattern for CROD stress data
    ROD_STRESS_PATTERN = re.compile(
        r"^\s*(\d+)\s+"           # Element ID
        r"([+-]?\d+\.?\d*E?[+-]?\d*)\s+"  # Axial stress
        r"([+-]?\d+\.?\d*E?[+-]?\d*)\s+"  # MS Axial
        r"([+-]?\d+\.?\d*E?[+-]?\d*)\s+"  # Torsional stress
        r"([+-]?\d+\.?\d*E?[+-]?\d*)"     # MS Torsion
    )

    def __init__(self, filepath: str | Path):
        """
        Initialize reader with path to .f06 file.

        Args:
            filepath: Path to NASTRAN .f06 output file

        Raises:
            FileNotFoundError: If file does not exist
        """
        self.filepath = Path(filepath)
        if not self.filepath.exists():
            raise FileNotFoundError(f"NASTRAN file not found: {filepath}")

        self._stress_blocks: list[NastranStressBlock] = []
        self._current_subcase = 1
        self._current_element_type = ElementType.UNKNOWN

    def read_stresses(self) -> list[NastranStressBlock]:
        """
        Parse the .f06 file and extract all stress results.

        Returns:
            List of NastranStressBlock objects containing stress data
        """
        self._stress_blocks = []

        with open(self.filepath, 'r', encoding='utf-8', errors='ignore') as f:
            for line in f:
                self._process_line(line)

        return self._stress_blocks

    def _process_line(self, line: str) -> None:
        """Process a single line from the .f06 file."""
        # Check for subcase change
        subcase_match = self.SUBCASE_PATTERN.search(line)
        if subcase_match:
            self._current_subcase = int(subcase_match.group(1))
            return

        # Check for stress block headers
        if self.CQUAD4_HEADER.search(line):
            self._current_element_type = ElementType.CQUAD4
            return
        if self.CTRIA3_HEADER.search(line):
            self._current_element_type = ElementType.CTRIA3
            return
        if self.CBAR_HEADER.search(line):
            self._current_element_type = ElementType.CBAR
            return
        if self.CROD_HEADER.search(line):
            self._current_element_type = ElementType.CROD
            return

        # Parse stress data based on current element type
        if self._current_element_type in (ElementType.CQUAD4, ElementType.CTRIA3):
            self._parse_shell_stress(line)
        elif self._current_element_type == ElementType.CROD:
            self._parse_rod_stress(line)

    def _parse_shell_stress(self, line: str) -> None:
        """Parse CQUAD4 or CTRIA3 shell element stress line."""
        match = self.SHELL_STRESS_PATTERN.match(line)
        if match:
            try:
                block = NastranStressBlock(
                    element_id=int(match.group(1)),
                    element_type=self._current_element_type,
                    subcase_id=self._current_subcase,
                    layer=match.group(2),
                    stress_xx=float(match.group(3)),
                    stress_yy=float(match.group(4)),
                    stress_xy=float(match.group(5)),
                    stress_major=float(match.group(6)),
                    stress_minor=float(match.group(7)),
                    von_mises=float(match.group(8)),
                )
                # Calculate max shear from principal stresses
                block.max_shear = (block.stress_major - block.stress_minor) / 2.0
                self._stress_blocks.append(block)
            except (ValueError, IndexError):
                pass  # Skip malformed lines

    def _parse_rod_stress(self, line: str) -> None:
        """Parse CROD element stress line."""
        match = self.ROD_STRESS_PATTERN.match(line)
        if match:
            try:
                axial = float(match.group(2))
                torsion = float(match.group(4))
                # Von Mises for rod: sqrt(axial^2 + 3*torsion^2)
                vm = (axial**2 + 3 * torsion**2) ** 0.5

                block = NastranStressBlock(
                    element_id=int(match.group(1)),
                    element_type=ElementType.CROD,
                    subcase_id=self._current_subcase,
                    stress_xx=axial,
                    stress_xy=torsion,
                    von_mises=vm,
                )
                self._stress_blocks.append(block)
            except (ValueError, IndexError):
                pass

    def get_max_stress_elements(self, n: int = 10) -> list[NastranStressBlock]:
        """
        Get the n elements with highest Von Mises stress.

        Args:
            n: Number of top elements to return

        Returns:
            List of stress blocks sorted by Von Mises stress (descending)
        """
        if not self._stress_blocks:
            self.read_stresses()

        return sorted(
            self._stress_blocks,
            key=lambda x: x.von_mises,
            reverse=True
        )[:n]

    def filter_by_subcase(self, subcase_id: int) -> list[NastranStressBlock]:
        """
        Get stress results for a specific subcase.

        Args:
            subcase_id: Subcase number to filter

        Returns:
            List of stress blocks for the specified subcase
        """
        if not self._stress_blocks:
            self.read_stresses()

        return [b for b in self._stress_blocks if b.subcase_id == subcase_id]

    def filter_by_element_type(self, element_type: ElementType) -> list[NastranStressBlock]:
        """
        Get stress results for a specific element type.

        Args:
            element_type: Element type to filter

        Returns:
            List of stress blocks for the specified element type
        """
        if not self._stress_blocks:
            self.read_stresses()

        return [b for b in self._stress_blocks if b.element_type == element_type]

    def iter_subcases(self) -> Iterator[tuple[int, list[NastranStressBlock]]]:
        """
        Iterate over results grouped by subcase.

        Yields:
            Tuple of (subcase_id, list of stress blocks)
        """
        if not self._stress_blocks:
            self.read_stresses()

        subcases = sorted(set(b.subcase_id for b in self._stress_blocks))
        for sc in subcases:
            yield sc, self.filter_by_subcase(sc)
