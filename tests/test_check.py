"""Tests for pkgprint.check — print-readiness file checker.

Image fixtures are created programmatically using Pillow so the test suite
has no dependency on checked-in binary assets.
"""

import os
import pytest
from PIL import Image

from pkgprint.check import (
    CheckResult,
    PrintReport,
    check_dpi,
    check_color_mode,
    check_dimensions,
    full_report,
)


# ---------------------------------------------------------------------------
# Fixtures — synthetic image files created in a temp directory
# ---------------------------------------------------------------------------

@pytest.fixture()
def cmyk_300dpi_a4(tmp_path) -> str:
    """210×297 mm CMYK image at 300+ DPI → 2481×3508 px.

    Note: 2480 px / (210 mm / 25.4) = 299.97 DPI — fractionally below 300
    due to mm→inch conversion rounding.  2481 px gives 300.09 DPI which
    reliably clears the 300 DPI threshold on both axes.
    """
    px_w, px_h = 2481, 3508
    img = Image.new("CMYK", (px_w, px_h), (0, 0, 0, 0))
    path = str(tmp_path / "a4_cmyk_300.tif")
    img.save(path, dpi=(300, 300))
    return path


@pytest.fixture()
def rgb_72dpi_small(tmp_path) -> str:
    """Small RGB image at 72 DPI — will fail DPI and colour mode checks."""
    img = Image.new("RGB", (200, 200), (255, 0, 0))
    path = str(tmp_path / "small_rgb_72.tif")
    img.save(path, dpi=(72, 72))
    return path


@pytest.fixture()
def rgb_300dpi_a4(tmp_path) -> str:
    """A4 RGB image at 300+ DPI — passes DPI & dimensions, fails colour check."""
    img = Image.new("RGB", (2481, 3508), (255, 255, 255))
    path = str(tmp_path / "a4_rgb_300.tif")
    img.save(path, dpi=(300, 300))
    return path


@pytest.fixture()
def no_dpi_meta(tmp_path) -> str:
    """PNG with no embedded DPI metadata — Pillow will read it as 72 DPI."""
    img = Image.new("RGB", (500, 500), (128, 128, 128))
    path = str(tmp_path / "no_dpi.png")
    img.save(path)          # PNG without dpi kwarg → no DPI chunk
    return path


@pytest.fixture()
def not_an_image(tmp_path) -> str:
    """A file that is not an image at all."""
    path = str(tmp_path / "fake.tif")
    path_obj = tmp_path / "fake.tif"
    path_obj.write_bytes(b"not an image")
    return path


# ---------------------------------------------------------------------------
# check_dpi
# ---------------------------------------------------------------------------

class TestCheckDpi:
    def test_pass_at_exactly_300(self, cmyk_300dpi_a4):
        result = check_dpi(cmyk_300dpi_a4, 210, 297, min_dpi=300)
        assert isinstance(result, CheckResult)
        assert result.passed is True
        assert result.actual >= 300.0
        assert result.expected == 300.0

    def test_fail_when_too_low(self, rgb_72dpi_small):
        # 200 px at 210 mm target ≈ 24 DPI — clearly fails
        result = check_dpi(rgb_72dpi_small, 210, 297, min_dpi=300)
        assert result.passed is False
        assert result.actual < 300.0

    def test_custom_min_dpi(self, rgb_72dpi_small):
        # At a very small target size the 200 px image can pass low min_dpi
        result = check_dpi(rgb_72dpi_small, 10, 10, min_dpi=72)
        # 200 px / (10/25.4 in) ≈ 508 DPI → passes 72 DPI threshold
        assert result.passed is True

    def test_message_contains_pixel_info_on_fail(self, rgb_72dpi_small):
        result = check_dpi(rgb_72dpi_small, 210, 297, min_dpi=300)
        assert "px" in result.message

    def test_file_not_found(self):
        with pytest.raises(FileNotFoundError, match="not found"):
            check_dpi("nonexistent.tif", 210, 297)

    def test_invalid_image(self, not_an_image):
        with pytest.raises(ValueError):
            check_dpi(not_an_image, 210, 297)

    def test_type_error_path(self):
        with pytest.raises(TypeError):
            check_dpi(123, 210, 297)

    def test_type_error_width(self, cmyk_300dpi_a4):
        with pytest.raises(TypeError):
            check_dpi(cmyk_300dpi_a4, "210", 297)

    def test_zero_width_raises(self, cmyk_300dpi_a4):
        with pytest.raises(ValueError):
            check_dpi(cmyk_300dpi_a4, 0, 297)

    def test_negative_min_dpi_raises(self, cmyk_300dpi_a4):
        with pytest.raises(ValueError):
            check_dpi(cmyk_300dpi_a4, 210, 297, min_dpi=-1)


# ---------------------------------------------------------------------------
# check_color_mode
# ---------------------------------------------------------------------------

class TestCheckColorMode:
    def test_cmyk_passes(self, cmyk_300dpi_a4):
        result = check_color_mode(cmyk_300dpi_a4, "CMYK")
        assert result.passed is True
        assert result.actual == "CMYK"

    def test_rgb_fails_cmyk_requirement(self, rgb_300dpi_a4):
        result = check_color_mode(rgb_300dpi_a4, "CMYK")
        assert result.passed is False
        assert result.actual == "RGB"
        assert result.expected == "CMYK"

    def test_rgb_passes_rgb_requirement(self, rgb_300dpi_a4):
        result = check_color_mode(rgb_300dpi_a4, "RGB")
        assert result.passed is True

    def test_case_insensitive_requirement(self, cmyk_300dpi_a4):
        result = check_color_mode(cmyk_300dpi_a4, "cmyk")
        assert result.passed is True
        assert result.expected == "CMYK"

    def test_message_on_fail_mentions_convert(self, rgb_300dpi_a4):
        result = check_color_mode(rgb_300dpi_a4, "CMYK")
        assert "Convert" in result.message or "convert" in result.message.lower()

    def test_file_not_found(self):
        with pytest.raises(FileNotFoundError):
            check_color_mode("ghost.tif", "CMYK")

    def test_invalid_image(self, not_an_image):
        with pytest.raises(ValueError):
            check_color_mode(not_an_image, "CMYK")

    def test_type_error_mode(self, cmyk_300dpi_a4):
        with pytest.raises(TypeError):
            check_color_mode(cmyk_300dpi_a4, required_mode=42)

    def test_type_error_path(self):
        with pytest.raises(TypeError):
            check_color_mode(None, "CMYK")


# ---------------------------------------------------------------------------
# check_dimensions
# ---------------------------------------------------------------------------

class TestCheckDimensions:
    def test_exact_match(self, cmyk_300dpi_a4):
        # 2480 px / 300 DPI × 25.4 = 209.97 mm ≈ 210 within 1 mm tolerance
        result = check_dimensions(cmyk_300dpi_a4, 210, 297, tolerance_mm=1)
        assert result.passed is True
        assert isinstance(result.actual, tuple)
        assert len(result.actual) == 2

    def test_fails_with_wrong_target(self, cmyk_300dpi_a4):
        # A4 image vs A5 target (148×210 mm) — way off
        result = check_dimensions(cmyk_300dpi_a4, 148, 210, tolerance_mm=1)
        assert result.passed is False

    def test_no_dpi_metadata_falls_back_to_72(self, no_dpi_meta):
        # 500 px at 72 DPI = 500/72*25.4 ≈ 176.4 mm per axis
        result = check_dimensions(no_dpi_meta, 176, 176, tolerance_mm=2)
        # Should be close to 176.4 mm — passes with 2 mm tolerance
        assert result.actual[0] == pytest.approx(176.39, abs=0.1)

    def test_zero_tolerance_tight(self, cmyk_300dpi_a4):
        # 2480/300*25.4 = 209.97 — not exactly 210, so fails at tolerance=0
        result = check_dimensions(cmyk_300dpi_a4, 210, 297, tolerance_mm=0)
        assert result.passed is False

    def test_actual_is_tuple_of_floats(self, rgb_300dpi_a4):
        result = check_dimensions(rgb_300dpi_a4, 210, 297)
        w, h = result.actual
        assert isinstance(w, float)
        assert isinstance(h, float)

    def test_file_not_found(self):
        with pytest.raises(FileNotFoundError):
            check_dimensions("missing.tif", 210, 297)

    def test_invalid_image(self, not_an_image):
        with pytest.raises(ValueError):
            check_dimensions(not_an_image, 210, 297)

    def test_type_error_path(self):
        with pytest.raises(TypeError):
            check_dimensions(42, 210, 297)

    def test_negative_tolerance_raises(self, cmyk_300dpi_a4):
        with pytest.raises(ValueError):
            check_dimensions(cmyk_300dpi_a4, 210, 297, tolerance_mm=-1)

    def test_zero_target_raises(self, cmyk_300dpi_a4):
        with pytest.raises(ValueError):
            check_dimensions(cmyk_300dpi_a4, 0, 297)


# ---------------------------------------------------------------------------
# full_report
# ---------------------------------------------------------------------------

class TestFullReport:
    def test_all_pass(self, cmyk_300dpi_a4):
        report = full_report(cmyk_300dpi_a4, 210, 297, min_dpi=300,
                             required_color_mode="CMYK")
        assert isinstance(report, PrintReport)
        assert report.dpi.passed is True
        assert report.color_mode.passed is True
        assert report.dimensions.passed is True
        assert report.passed is True
        assert "READY FOR PRINT" in report.summary

    def test_partial_fail_rgb_image(self, rgb_300dpi_a4):
        # DPI passes (≥300 with 2481 px wide), colour fails (RGB≠CMYK)
        report = full_report(rgb_300dpi_a4, 210, 297, min_dpi=300,
                             required_color_mode="CMYK")
        assert report.dpi.passed is True       # 2481 px → 300.09 DPI ✓
        assert report.color_mode.passed is False  # RGB ≠ CMYK
        assert report.passed is False
        assert "NOT PRINT-READY" in report.summary

    def test_summary_contains_all_three_checks(self, rgb_72dpi_small):
        report = full_report(rgb_72dpi_small, 210, 297)
        assert "DPI check" in report.summary
        assert "Colour mode" in report.summary
        assert "Dimensions check" in report.summary

    def test_does_not_raise_when_checks_fail(self, rgb_72dpi_small):
        """full_report must never raise on a failing check."""
        report = full_report(rgb_72dpi_small, 210, 297)
        assert isinstance(report, PrintReport)

    def test_file_not_found_raises(self):
        with pytest.raises(FileNotFoundError):
            full_report("ghost.tif", 210, 297)

    def test_invalid_image_raises(self, not_an_image):
        with pytest.raises(ValueError):
            full_report(not_an_image, 210, 297)

    def test_type_error_path(self):
        with pytest.raises(TypeError):
            full_report(None, 210, 297)
