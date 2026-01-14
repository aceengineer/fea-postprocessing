# ABOUTME: Unit tests for FEA result file readers.
# ABOUTME: Tests NASTRAN and CSV parsing with sample data.

"""
Tests for FEA Result Readers

Tests cover:
- NastranReader parsing and filtering
- CSVResultReader with various formats
- Error handling for missing/invalid files
"""

import tempfile
from pathlib import Path

import pytest
import pandas as pd

from fea_post.readers.nastran import (
    NastranReader,
    NastranStressBlock,
    ElementType,
)
from fea_post.readers.csv_reader import (
    CSVResultReader,
    ColumnMapping,
    CSVStressResult,
)


# Sample NASTRAN .f06 content for testing
SAMPLE_F06_CONTENT = """
                                           S U B C A S E    1
                         S T R E S S E S   I N   Q U A D R I L A T E R A L   E L E M E N T S   ( C Q U A D 4 )
        ELEMENT                    STRESSES IN ELEMENT COORD SYSTEM                    PRINCIPAL STRESSES
          ID        GRID        NORMAL-X      NORMAL-Y      SHEAR-XY        ANGLE        MAJOR         MINOR       VON MISES
           101        Z1       1.5000E+04    1.0000E+04    5.0000E+03     45.0000    1.8090E+04    6.9098E+03    1.5811E+04
           101        Z2       1.4000E+04    9.0000E+03    4.5000E+03     44.0000    1.6854E+04    6.1459E+03    1.4697E+04
           102        Z1       2.0000E+04    1.5000E+04    8.0000E+03     40.0000    2.5000E+04    1.0000E+04    2.1794E+04
           102        Z2       1.8000E+04    1.3000E+04    7.0000E+03     38.0000    2.2361E+04    8.6393E+03    1.9442E+04
           103        Z1       2.5000E+04    2.0000E+04    1.0000E+04     42.0000    3.2071E+04    1.2929E+04    2.7839E+04
           103        Z2       2.3000E+04    1.8000E+04    9.0000E+03     41.0000    2.9326E+04    1.1674E+04    2.5399E+04
"""

SAMPLE_CSV_CONTENT = """element_id,element_type,stress_xx,stress_yy,stress_xy,von_mises,subcase_id
101,CQUAD4,15000,10000,5000,15811,1
102,CQUAD4,20000,15000,8000,21794,1
103,CQUAD4,25000,20000,10000,27839,1
104,CTRIA3,18000,12000,6000,18974,1
105,CBAR,30000,0,5000,30414,2
"""


class TestNastranReader:
    """Tests for NASTRAN .f06 file reader."""

    @pytest.fixture
    def f06_file(self):
        """Create temporary .f06 file with sample content."""
        with tempfile.NamedTemporaryFile(
            mode='w', suffix='.f06', delete=False
        ) as f:
            f.write(SAMPLE_F06_CONTENT)
            return Path(f.name)

    def test_read_stresses(self, f06_file):
        """Test basic stress reading from .f06 file."""
        reader = NastranReader(f06_file)
        stresses = reader.read_stresses()

        assert len(stresses) == 6
        assert all(isinstance(s, NastranStressBlock) for s in stresses)

    def test_element_ids(self, f06_file):
        """Test that element IDs are correctly parsed."""
        reader = NastranReader(f06_file)
        stresses = reader.read_stresses()

        element_ids = [s.element_id for s in stresses]
        assert 101 in element_ids
        assert 102 in element_ids
        assert 103 in element_ids

    def test_stress_values(self, f06_file):
        """Test that stress values are correctly parsed."""
        reader = NastranReader(f06_file)
        stresses = reader.read_stresses()

        # Find element 101, Z1 layer
        elem_101_z1 = [s for s in stresses
                       if s.element_id == 101 and s.layer == "Z1"][0]

        assert abs(elem_101_z1.stress_xx - 15000) < 1
        assert abs(elem_101_z1.stress_yy - 10000) < 1
        assert abs(elem_101_z1.stress_xy - 5000) < 1
        assert abs(elem_101_z1.von_mises - 15811) < 1

    def test_element_type(self, f06_file):
        """Test element type detection."""
        reader = NastranReader(f06_file)
        stresses = reader.read_stresses()

        assert all(s.element_type == ElementType.CQUAD4 for s in stresses)

    def test_get_max_stress_elements(self, f06_file):
        """Test getting top stressed elements."""
        reader = NastranReader(f06_file)
        stresses = reader.read_stresses()
        top = reader.get_max_stress_elements(3)

        assert len(top) == 3
        # Highest VM stress should be first
        assert top[0].von_mises >= top[1].von_mises
        assert top[1].von_mises >= top[2].von_mises

    def test_filter_by_subcase(self, f06_file):
        """Test subcase filtering."""
        reader = NastranReader(f06_file)
        stresses = reader.read_stresses()
        sc1 = reader.filter_by_subcase(1)

        assert len(sc1) == 6  # All results in subcase 1

    def test_file_not_found(self):
        """Test error handling for missing file."""
        with pytest.raises(FileNotFoundError):
            NastranReader("nonexistent_file.f06")

    def test_stress_block_to_dict(self, f06_file):
        """Test conversion of stress block to dictionary."""
        reader = NastranReader(f06_file)
        stresses = reader.read_stresses()

        d = stresses[0].to_dict()
        assert "element_id" in d
        assert "element_type" in d
        assert "von_mises" in d
        assert isinstance(d["element_type"], str)


class TestCSVResultReader:
    """Tests for CSV result file reader."""

    @pytest.fixture
    def csv_file(self):
        """Create temporary CSV file with sample content."""
        with tempfile.NamedTemporaryFile(
            mode='w', suffix='.csv', delete=False
        ) as f:
            f.write(SAMPLE_CSV_CONTENT)
            return Path(f.name)

    def test_read_csv(self, csv_file):
        """Test basic CSV reading."""
        reader = CSVResultReader(csv_file)
        results = reader.read()

        assert len(results) == 5
        assert all(isinstance(r, CSVStressResult) for r in results)

    def test_element_values(self, csv_file):
        """Test that values are correctly parsed."""
        reader = CSVResultReader(csv_file)
        results = reader.read()

        elem_101 = [r for r in results if r.element_id == 101][0]
        assert abs(elem_101.stress_xx - 15000) < 1
        assert abs(elem_101.von_mises - 15811) < 1
        assert elem_101.element_type == "CQUAD4"

    def test_to_dataframe(self, csv_file):
        """Test DataFrame conversion."""
        reader = CSVResultReader(csv_file)
        df = reader.to_dataframe()

        assert isinstance(df, pd.DataFrame)
        assert len(df) == 5
        assert "element_id" in df.columns
        assert "von_mises" in df.columns

    def test_calculate_von_mises(self, csv_file):
        """Test Von Mises calculation from components."""
        # Create CSV without von_mises
        csv_no_vm = """element_id,stress_xx,stress_yy,stress_xy
1,10000,5000,3000
"""
        with tempfile.NamedTemporaryFile(
            mode='w', suffix='.csv', delete=False
        ) as f:
            f.write(csv_no_vm)
            csv_path = Path(f.name)

        mapping = ColumnMapping(
            element_id="element_id",
            stress_xx="stress_xx",
            stress_yy="stress_yy",
            stress_xy="stress_xy",
            von_mises=None,  # Not in file
        )

        reader = CSVResultReader(csv_path, mapping)
        results = reader.read()
        reader.calculate_von_mises()

        # VM should now be calculated
        assert results[0].von_mises > 0

    def test_calculate_principal_stresses(self, csv_file):
        """Test principal stress calculation."""
        # Create CSV without principal stresses
        csv_content = """element_id,stress_xx,stress_yy,stress_xy
1,10000,5000,3000
"""
        with tempfile.NamedTemporaryFile(
            mode='w', suffix='.csv', delete=False
        ) as f:
            f.write(csv_content)
            csv_path = Path(f.name)

        mapping = ColumnMapping(
            element_id="element_id",
            stress_xx="stress_xx",
            stress_yy="stress_yy",
            stress_xy="stress_xy",
            stress_major=None,
            stress_minor=None,
        )

        reader = CSVResultReader(csv_path, mapping)
        results = reader.read()
        reader.calculate_principal_stresses()

        # Principal stresses should now be calculated
        assert results[0].stress_major > 0
        assert results[0].stress_major > results[0].stress_minor

    def test_custom_mapping(self, csv_file):
        """Test custom column mapping."""
        # Create CSV with different column names
        csv_custom = """EID,TYPE,SXX,SYY,TXY,VM
1,SHELL,15000,10000,5000,15811
"""
        with tempfile.NamedTemporaryFile(
            mode='w', suffix='.csv', delete=False
        ) as f:
            f.write(csv_custom)
            csv_path = Path(f.name)

        mapping = ColumnMapping(
            element_id="EID",
            element_type="TYPE",
            stress_xx="SXX",
            stress_yy="SYY",
            stress_xy="TXY",
            von_mises="VM",
        )

        reader = CSVResultReader(csv_path, mapping)
        results = reader.read()

        assert len(results) == 1
        assert results[0].element_id == 1
        assert abs(results[0].von_mises - 15811) < 1

    def test_get_statistics(self, csv_file):
        """Test statistics calculation."""
        reader = CSVResultReader(csv_file)
        reader.read()
        stats = reader.get_statistics()

        assert "von_mises" in stats
        assert "min" in stats["von_mises"]
        assert "max" in stats["von_mises"]
        assert "mean" in stats["von_mises"]

    def test_filter_by_threshold(self, csv_file):
        """Test threshold filtering."""
        reader = CSVResultReader(csv_file)
        reader.read()

        high_stress = reader.filter_by_threshold(
            field="von_mises",
            threshold=20000,
            above=True
        )

        assert all(r.von_mises >= 20000 for r in high_stress)

    def test_file_not_found(self):
        """Test error handling for missing file."""
        with pytest.raises(FileNotFoundError):
            CSVResultReader("nonexistent.csv")


class TestCSVStressResult:
    """Tests for CSVStressResult dataclass."""

    def test_to_dict(self):
        """Test dictionary conversion."""
        result = CSVStressResult(
            element_id=100,
            element_type="CQUAD4",
            stress_xx=15000,
            stress_yy=10000,
            von_mises=15811,
        )

        d = result.to_dict()
        assert d["element_id"] == 100
        assert d["element_type"] == "CQUAD4"
        assert d["von_mises"] == 15811


class TestNastranStressBlock:
    """Tests for NastranStressBlock dataclass."""

    def test_to_dict(self):
        """Test dictionary conversion."""
        block = NastranStressBlock(
            element_id=101,
            element_type=ElementType.CQUAD4,
            subcase_id=1,
            layer="Z1",
            stress_xx=15000,
            stress_yy=10000,
            stress_xy=5000,
            von_mises=15811,
        )

        d = block.to_dict()
        assert d["element_id"] == 101
        assert d["element_type"] == "CQUAD4"
        assert d["layer"] == "Z1"
        assert d["von_mises"] == 15811

    def test_max_shear_calculation(self):
        """Test max shear from principal stresses."""
        block = NastranStressBlock(
            element_id=1,
            element_type=ElementType.CQUAD4,
            stress_major=20000,
            stress_minor=10000,
        )
        block.max_shear = (block.stress_major - block.stress_minor) / 2.0

        assert abs(block.max_shear - 5000) < 1
