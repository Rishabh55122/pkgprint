"""Tests for pkgprint.accessibility — WCAG contrast checker."""

import pytest
from pkgprint.accessibility import (
    ContrastResult,
    relative_luminance,
    contrast_ratio,
    check_wcag_compliance,
    suggest_darker_or_lighter,
)


# ---------------------------------------------------------------------------
# relative_luminance
# ---------------------------------------------------------------------------

class TestRelativeLuminance:
    def test_white_is_1(self):
        assert relative_luminance(255, 255, 255) == pytest.approx(1.0)

    def test_black_is_0(self):
        assert relative_luminance(0, 0, 0) == pytest.approx(0.0)

    def test_red_luminance(self):
        # WCAG spec value: pure red = 0.2126
        assert relative_luminance(255, 0, 0) == pytest.approx(0.2126, rel=1e-3)

    def test_green_luminance(self):
        # Pure green = 0.7152
        assert relative_luminance(0, 255, 0) == pytest.approx(0.7152, rel=1e-3)

    def test_blue_luminance(self):
        # Pure blue = 0.0722
        assert relative_luminance(0, 0, 255) == pytest.approx(0.0722, rel=1e-3)

    def test_mid_grey(self):
        # 128,128,128 should be in (0, 1)
        l = relative_luminance(128, 128, 128)
        assert 0.0 < l < 1.0

    def test_result_in_range(self):
        for val in (0, 64, 128, 192, 255):
            l = relative_luminance(val, val, val)
            assert 0.0 <= l <= 1.0

    def test_type_error(self):
        with pytest.raises(TypeError):
            relative_luminance("255", 0, 0)

    def test_value_error_over_255(self):
        with pytest.raises(ValueError):
            relative_luminance(256, 0, 0)

    def test_value_error_negative(self):
        with pytest.raises(ValueError):
            relative_luminance(-1, 0, 0)


# ---------------------------------------------------------------------------
# contrast_ratio
# ---------------------------------------------------------------------------

class TestContrastRatio:
    def test_black_on_white_is_21(self):
        assert contrast_ratio((0, 0, 0), (255, 255, 255)) == pytest.approx(21.0)

    def test_white_on_black_is_21(self):
        # Order-independent
        assert contrast_ratio((255, 255, 255), (0, 0, 0)) == pytest.approx(21.0)

    def test_identical_colours_is_1(self):
        assert contrast_ratio((128, 64, 32), (128, 64, 32)) == pytest.approx(1.0)

    def test_result_is_at_least_1(self):
        assert contrast_ratio((200, 50, 100), (10, 200, 30)) >= 1.0

    def test_result_rounded_to_2dp(self):
        ratio = contrast_ratio((120, 120, 120), (255, 255, 255))
        assert ratio == round(ratio, 2)

    def test_type_error_not_tuple(self):
        with pytest.raises(TypeError):
            contrast_ratio([0, 0, 0], "white")

    def test_type_error_wrong_length(self):
        with pytest.raises(TypeError):
            contrast_ratio((0, 0), (255, 255, 255))

    def test_value_error_channel_out_of_range(self):
        with pytest.raises(ValueError):
            contrast_ratio((256, 0, 0), (0, 0, 0))


# ---------------------------------------------------------------------------
# check_wcag_compliance
# ---------------------------------------------------------------------------

class TestCheckWcagCompliance:
    def test_black_white_passes_all_levels(self):
        for level in ("AA", "AAA"):
            for size in ("normal", "large"):
                result = check_wcag_compliance((0, 0, 0), (255, 255, 255),
                                               level=level, text_size=size)
                assert result.passed is True

    def test_aa_normal_threshold_4_5(self):
        # (140,140,140) on white ≈ 3.37:1 — reliably fails AA normal (4.5)
        # Note: (118,118,118) gives 4.54 which just barely passes; use darker grey.
        result = check_wcag_compliance((140, 140, 140), (255, 255, 255),
                                       level="AA", text_size="normal")
        assert result.required_ratio == 4.5
        assert result.passed is False

    def test_aa_large_threshold_3_0(self):
        # Same grey might pass AA large (3.0) — check threshold is correct
        result = check_wcag_compliance((118, 118, 118), (255, 255, 255),
                                       level="AA", text_size="large")
        assert result.required_ratio == 3.0

    def test_aaa_normal_threshold_7_0(self):
        result = check_wcag_compliance((0, 0, 0), (255, 255, 255),
                                       level="AAA", text_size="normal")
        assert result.required_ratio == 7.0
        assert result.passed is True    # 21:1 passes AAA

    def test_aaa_large_threshold_4_5(self):
        result = check_wcag_compliance((0, 0, 0), (255, 255, 255),
                                       level="AAA", text_size="large")
        assert result.required_ratio == 4.5

    def test_returns_contrast_result(self):
        result = check_wcag_compliance((0, 0, 0), (255, 255, 255))
        assert isinstance(result, ContrastResult)
        assert hasattr(result, "ratio")
        assert hasattr(result, "message")

    def test_case_normalised(self):
        # Lowercase level/size accepted
        result = check_wcag_compliance((0, 0, 0), (255, 255, 255),
                                       level="aa", text_size="NORMAL")
        assert result.level == "AA"
        assert result.text_size == "normal"

    def test_invalid_level_raises(self):
        with pytest.raises(ValueError, match="level"):
            check_wcag_compliance((0, 0, 0), (255, 255, 255), level="A")

    def test_invalid_text_size_raises(self):
        with pytest.raises(ValueError, match="text_size"):
            check_wcag_compliance((0, 0, 0), (255, 255, 255), text_size="huge")

    def test_message_on_pass(self):
        result = check_wcag_compliance((0, 0, 0), (255, 255, 255))
        assert "meets" in result.message

    def test_message_on_fail(self):
        result = check_wcag_compliance((200, 200, 200), (255, 255, 255))
        assert "does NOT meet" in result.message or "NOT" in result.message


# ---------------------------------------------------------------------------
# suggest_darker_or_lighter
# ---------------------------------------------------------------------------

class TestSuggestDarkerOrLighter:
    def test_already_passing_returns_unchanged(self):
        # Black on white already passes any reasonable target
        original = (0, 0, 0)
        result = suggest_darker_or_lighter(original, (255, 255, 255), target_ratio=4.5)
        assert result == original

    def test_adjusted_colour_meets_target(self):
        # Mid-grey on white fails 4.5; adjusted version should pass
        adjusted = suggest_darker_or_lighter((120, 120, 120), (255, 255, 255),
                                             target_ratio=4.5)
        assert contrast_ratio(adjusted, (255, 255, 255)) >= 4.5

    def test_adjusted_colour_dark_background(self):
        # Light grey on black → should be lightened to meet 4.5
        adjusted = suggest_darker_or_lighter((140, 140, 140), (0, 0, 0),
                                             target_ratio=4.5)
        assert contrast_ratio(adjusted, (0, 0, 0)) >= 4.5

    def test_returns_tuple_of_ints(self):
        result = suggest_darker_or_lighter((120, 120, 120), (255, 255, 255))
        assert isinstance(result, tuple)
        assert len(result) == 3
        for ch in result:
            assert isinstance(ch, int)
            assert 0 <= ch <= 255

    def test_higher_target_ratio(self):
        # (100,100,100) on white ≈ 5.5:1 — fails 7.0 threshold
        adjusted = suggest_darker_or_lighter((100, 100, 100), (255, 255, 255),
                                             target_ratio=7.0)
        assert contrast_ratio(adjusted, (255, 255, 255)) >= 7.0

    def test_target_ratio_out_of_range_raises(self):
        with pytest.raises(ValueError):
            suggest_darker_or_lighter((120, 120, 120), (255, 255, 255),
                                      target_ratio=22.0)

    def test_target_ratio_type_error(self):
        with pytest.raises(TypeError):
            suggest_darker_or_lighter((120, 120, 120), (255, 255, 255),
                                      target_ratio="high")

    def test_type_error_text_colour(self):
        with pytest.raises(TypeError):
            suggest_darker_or_lighter("black", (255, 255, 255))

    def test_value_error_channel(self):
        with pytest.raises(ValueError):
            suggest_darker_or_lighter((300, 0, 0), (255, 255, 255))
