"""Tests for pkgprint.print_specs — bleed, margin, and trim size calculations."""

import pytest
from pkgprint.print_specs import add_bleed, safe_margin, trim_size


# ---------------------------------------------------------------------------
# add_bleed
# ---------------------------------------------------------------------------

class TestAddBleed:
    def test_business_card_default_bleed(self):
        # 89 + 6 = 95, 51 + 6 = 57
        assert add_bleed(89, 51) == (95, 57)

    def test_a4_default_bleed(self):
        # 210 + 6 = 216, 297 + 6 = 303
        assert add_bleed(210, 297) == (216, 303)

    def test_custom_bleed(self):
        assert add_bleed(210, 297, bleed_mm=5) == (220, 307)

    def test_zero_bleed(self):
        assert add_bleed(100, 200, bleed_mm=0) == (100, 200)

    def test_float_dimensions(self):
        w, h = add_bleed(88.9, 50.8, bleed_mm=3)
        assert w == pytest.approx(94.9)
        assert h == pytest.approx(56.8)

    def test_symmetric(self):
        """Bleed must be added equally to both sides of each axis."""
        w, h = add_bleed(100, 200, bleed_mm=4)
        assert w == 108
        assert h == 208

    def test_zero_width_raises(self):
        with pytest.raises(ValueError):
            add_bleed(0, 100)

    def test_negative_width_raises(self):
        with pytest.raises(ValueError):
            add_bleed(-10, 100)

    def test_negative_bleed_raises(self):
        with pytest.raises(ValueError):
            add_bleed(100, 100, bleed_mm=-1)

    def test_type_error_width(self):
        with pytest.raises(TypeError):
            add_bleed("100", 200)

    def test_type_error_bleed(self):
        with pytest.raises(TypeError):
            add_bleed(100, 200, bleed_mm="3mm")


# ---------------------------------------------------------------------------
# safe_margin
# ---------------------------------------------------------------------------

class TestSafeMargin:
    def test_a4_default_margin(self):
        # 210 - 10 = 200, 297 - 10 = 287
        assert safe_margin(210, 297) == (200, 287)

    def test_business_card(self):
        # 89 - 6 = 83, 51 - 6 = 45
        assert safe_margin(89, 51, margin_mm=3) == (83, 45)

    def test_zero_margin(self):
        assert safe_margin(210, 297, margin_mm=0) == (210, 297)

    def test_symmetric(self):
        """Margin must be removed from both sides of each axis."""
        w, h = safe_margin(100, 200, margin_mm=10)
        assert w == 80
        assert h == 180

    def test_margin_too_large_width_raises(self):
        with pytest.raises(ValueError, match="too large"):
            safe_margin(10, 100, margin_mm=6)  # 10 - 12 < 0

    def test_margin_too_large_height_raises(self):
        with pytest.raises(ValueError, match="too large"):
            safe_margin(100, 10, margin_mm=6)

    def test_zero_width_raises(self):
        with pytest.raises(ValueError):
            safe_margin(0, 100)

    def test_negative_margin_raises(self):
        with pytest.raises(ValueError):
            safe_margin(100, 200, margin_mm=-5)

    def test_type_error(self):
        with pytest.raises(TypeError):
            safe_margin("210", 297)


# ---------------------------------------------------------------------------
# trim_size
# ---------------------------------------------------------------------------

class TestTrimSize:
    def test_business_card_reverse(self):
        # 95 - 6 = 89, 57 - 6 = 51
        assert trim_size(95, 57) == (89, 51)

    def test_a4_with_5mm_bleed(self):
        # 220 - 10 = 210, 307 - 10 = 297
        assert trim_size(220, 307, bleed_mm=5) == (210, 297)

    def test_zero_bleed(self):
        assert trim_size(210, 297, bleed_mm=0) == (210, 297)

    def test_roundtrip_with_add_bleed(self):
        """trim_size(add_bleed(w, h, b), b) should return (w, h)."""
        w, h, b = 210, 297, 3
        bleed_w, bleed_h = add_bleed(w, h, bleed_mm=b)
        assert trim_size(bleed_w, bleed_h, bleed_mm=b) == (w, h)

    def test_bleed_too_large_raises(self):
        with pytest.raises(ValueError, match="too large"):
            trim_size(5, 10, bleed_mm=4)  # width fails (5 - 8 < 0)

    def test_bleed_too_large_height_raises(self):
        with pytest.raises(ValueError, match="too large"):
            trim_size(10, 5, bleed_mm=4)  # width passes (10 - 8 = 2), height fails (5 - 8 < 0)

    def test_negative_bleed_raises(self):
        with pytest.raises(ValueError):
            trim_size(100, 100, bleed_mm=-1)

    def test_type_error(self):
        with pytest.raises(TypeError):
            trim_size(95, "57")
