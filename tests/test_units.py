"""Tests for pkgprint.units — measurement conversions."""

import pytest
from pkgprint.units import (
    mm_to_inches,
    inches_to_mm,
    mm_to_points,
    points_to_mm,
    dpi_to_ppi,
    ppi_to_dpi,
)


# ---------------------------------------------------------------------------
# mm_to_inches
# ---------------------------------------------------------------------------

class TestMmToInches:
    def test_known_value(self):
        assert mm_to_inches(25.4) == pytest.approx(1.0)

    def test_a4_width(self):
        assert mm_to_inches(210) == pytest.approx(8.2677, rel=1e-4)

    def test_zero(self):
        assert mm_to_inches(0) == 0.0

    def test_negative(self):
        # Negative mm is geometrically odd but mathematically valid
        assert mm_to_inches(-25.4) == pytest.approx(-1.0)

    def test_type_error(self):
        with pytest.raises(TypeError):
            mm_to_inches("210")


# ---------------------------------------------------------------------------
# inches_to_mm
# ---------------------------------------------------------------------------

class TestInchesToMm:
    def test_known_value(self):
        assert inches_to_mm(1.0) == pytest.approx(25.4)

    def test_letter_width(self):
        assert inches_to_mm(8.5) == pytest.approx(215.9)

    def test_zero(self):
        assert inches_to_mm(0) == 0.0

    def test_roundtrip(self):
        original = 297
        assert mm_to_inches(inches_to_mm(original)) == pytest.approx(original)

    def test_type_error(self):
        with pytest.raises(TypeError):
            inches_to_mm(None)


# ---------------------------------------------------------------------------
# mm_to_points
# ---------------------------------------------------------------------------

class TestMmToPoints:
    def test_one_inch_in_mm_gives_72_points(self):
        # 25.4 mm = 1 inch = 72 pt
        assert mm_to_points(25.4) == pytest.approx(72.0, rel=1e-6)

    def test_a4_width(self):
        # A4 width = 210 mm ≈ 595.28 pt (standard InDesign value)
        assert mm_to_points(210) == pytest.approx(595.28, rel=1e-4)

    def test_zero(self):
        assert mm_to_points(0) == 0.0

    def test_type_error(self):
        with pytest.raises(TypeError):
            mm_to_points("10mm")


# ---------------------------------------------------------------------------
# points_to_mm
# ---------------------------------------------------------------------------

class TestPointsToMm:
    def test_72_points_is_one_inch(self):
        assert points_to_mm(72) == pytest.approx(25.4, rel=1e-6)

    def test_roundtrip(self):
        mm = 148  # A5 width
        assert points_to_mm(mm_to_points(mm)) == pytest.approx(mm, rel=1e-9)

    def test_zero(self):
        assert points_to_mm(0) == 0.0

    def test_type_error(self):
        with pytest.raises(TypeError):
            points_to_mm([72])


# ---------------------------------------------------------------------------
# dpi_to_ppi
# ---------------------------------------------------------------------------

class TestDpiToPpi:
    def test_passthrough(self):
        assert dpi_to_ppi(300) == 300

    def test_float(self):
        assert dpi_to_ppi(72.5) == 72.5

    def test_zero(self):
        assert dpi_to_ppi(0) == 0

    def test_negative_raises(self):
        with pytest.raises(ValueError):
            dpi_to_ppi(-1)

    def test_type_error(self):
        with pytest.raises(TypeError):
            dpi_to_ppi("300dpi")


# ---------------------------------------------------------------------------
# ppi_to_dpi
# ---------------------------------------------------------------------------

class TestPpiToDpi:
    def test_passthrough(self):
        assert ppi_to_dpi(96) == 96

    def test_float(self):
        assert ppi_to_dpi(144.0) == 144.0

    def test_zero(self):
        assert ppi_to_dpi(0) == 0

    def test_negative_raises(self):
        with pytest.raises(ValueError):
            ppi_to_dpi(-50)

    def test_type_error(self):
        with pytest.raises(TypeError):
            ppi_to_dpi("96ppi")  # string should raise TypeError
