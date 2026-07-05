"""Tests for pkgprint.color — color model conversions."""

import pytest
from pkgprint.color import cmyk_to_rgb, rgb_to_cmyk, hex_to_rgb, rgb_to_hex


# ---------------------------------------------------------------------------
# cmyk_to_rgb
# ---------------------------------------------------------------------------

class TestCmykToRgb:
    # --- 0–100 range ---
    def test_pure_red_percentage(self):
        assert cmyk_to_rgb(0, 100, 100, 0) == (255, 0, 0)

    def test_pure_green_percentage(self):
        assert cmyk_to_rgb(100, 0, 100, 0) == (0, 255, 0)

    def test_pure_blue_percentage(self):
        assert cmyk_to_rgb(100, 100, 0, 0) == (0, 0, 255)

    def test_white_percentage(self):
        assert cmyk_to_rgb(0, 0, 0, 0) == (255, 255, 255)

    def test_black_percentage(self):
        assert cmyk_to_rgb(0, 0, 0, 100) == (0, 0, 0)

    # --- 0–1 range ---
    def test_pure_red_fraction(self):
        assert cmyk_to_rgb(0, 1, 1, 0) == (255, 0, 0)

    def test_white_fraction(self):
        assert cmyk_to_rgb(0.0, 0.0, 0.0, 0.0) == (255, 255, 255)

    # --- edge / error cases ---
    def test_out_of_range_raises(self):
        with pytest.raises(ValueError):
            cmyk_to_rgb(0, 0, 0, 101)  # >100 but also >1, treated as percent then out of range

    def test_type_error(self):
        with pytest.raises(TypeError):
            cmyk_to_rgb("0", 0, 0, 0)


# ---------------------------------------------------------------------------
# rgb_to_cmyk
# ---------------------------------------------------------------------------

class TestRgbToCmyk:
    def test_red(self):
        assert rgb_to_cmyk(255, 0, 0) == (0.0, 100.0, 100.0, 0.0)

    def test_green(self):
        assert rgb_to_cmyk(0, 255, 0) == (100.0, 0.0, 100.0, 0.0)

    def test_blue(self):
        assert rgb_to_cmyk(0, 0, 255) == (100.0, 100.0, 0.0, 0.0)

    def test_black(self):
        assert rgb_to_cmyk(0, 0, 0) == (0.0, 0.0, 0.0, 100.0)

    def test_white(self):
        assert rgb_to_cmyk(255, 255, 255) == (0.0, 0.0, 0.0, 0.0)

    def test_roundtrip(self):
        """RGB → CMYK → RGB should be approximately equal."""
        original = (128, 64, 192)
        c, m, y, k = rgb_to_cmyk(*original)
        recovered = cmyk_to_rgb(c, m, y, k)
        for orig, rec in zip(original, recovered):
            assert abs(orig - rec) <= 1  # allow ±1 rounding error

    def test_out_of_range_raises(self):
        with pytest.raises(ValueError):
            rgb_to_cmyk(256, 0, 0)

    def test_type_error(self):
        with pytest.raises(TypeError):
            rgb_to_cmyk(255, "0", 0)


# ---------------------------------------------------------------------------
# hex_to_rgb
# ---------------------------------------------------------------------------

class TestHexToRgb:
    def test_with_hash(self):
        assert hex_to_rgb("#FF5733") == (255, 87, 51)

    def test_without_hash(self):
        assert hex_to_rgb("ff5733") == (255, 87, 51)

    def test_uppercase(self):
        assert hex_to_rgb("FFFFFF") == (255, 255, 255)

    def test_black(self):
        assert hex_to_rgb("#000000") == (0, 0, 0)

    def test_shorthand_three_digit(self):
        assert hex_to_rgb("#fff") == (255, 255, 255)
        assert hex_to_rgb("#000") == (0, 0, 0)
        assert hex_to_rgb("#f00") == (255, 0, 0)

    def test_invalid_length_raises(self):
        with pytest.raises(ValueError):
            hex_to_rgb("#FF573")  # 5 digits

    def test_invalid_characters_raises(self):
        with pytest.raises(ValueError):
            hex_to_rgb("#ZZZZZZ")

    def test_type_error(self):
        with pytest.raises(TypeError):
            hex_to_rgb(0xFF5733)


# ---------------------------------------------------------------------------
# rgb_to_hex
# ---------------------------------------------------------------------------

class TestRgbToHex:
    def test_known_color(self):
        assert rgb_to_hex(255, 87, 51) == "#FF5733"

    def test_black(self):
        assert rgb_to_hex(0, 0, 0) == "#000000"

    def test_white(self):
        assert rgb_to_hex(255, 255, 255) == "#FFFFFF"

    def test_roundtrip(self):
        original = "#1A2B3C"
        r, g, b = hex_to_rgb(original)
        assert rgb_to_hex(r, g, b) == original

    def test_out_of_range_raises(self):
        with pytest.raises(ValueError):
            rgb_to_hex(256, 0, 0)

    def test_negative_raises(self):
        with pytest.raises(ValueError):
            rgb_to_hex(-1, 0, 0)

    def test_type_error(self):
        with pytest.raises(TypeError):
            rgb_to_hex("ff", 0, 0)
