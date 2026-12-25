"""Tests for pkgprint.dimensions — exact Dimension/Size/paper_dimensions."""

from fractions import Fraction

import pytest

from pkgprint.dimensions import Dimension, Size, paper_dimensions
from pkgprint.paper import list_paper_sizes, paper_size


class TestDimensionConstructors:
    def test_from_points(self):
        assert Dimension.from_points(612).points == 612.0

    def test_from_inches_exact(self):
        assert Dimension.from_inches(8.5).exact_points == Fraction(612)

    def test_from_mm_exact(self):
        # 25.4 mm == 1 inch == 72 pt exactly
        assert Dimension.from_mm(25.4).exact_points == Fraction(72)

    def test_from_cm(self):
        assert Dimension.from_cm(2.54).exact_points == Fraction(72)

    def test_float_means_decimal_written(self):
        # 215.9 must mean 2159/10 mm, not the binary float approximation
        assert Dimension.from_mm(215.9).exact_mm == Fraction(2159, 10)

    def test_string_number_accepted(self):
        assert Dimension.from_inches("7.25").exact_points == Fraction(522)

    def test_bad_string_raises(self):
        with pytest.raises(ValueError):
            Dimension.from_mm("wide")

    def test_bool_rejected(self):
        with pytest.raises(TypeError):
            Dimension.from_mm(True)

    def test_type_error(self):
        with pytest.raises(TypeError):
            Dimension.from_mm(None)


class TestDimensionValues:
    def test_letter_width_mm_exactly_215_9(self):
        width = paper_dimensions("Letter").width
        assert width.exact_mm == Fraction(2159, 10)
        assert width.mm == 215.9

    def test_inches_property(self):
        assert Dimension.from_points(612).inches == 8.5

    def test_cm_property(self):
        assert Dimension.from_mm(210).cm == 21.0

    def test_to_unit(self):
        assert Dimension.from_inches(1).to("pt") == 72.0
        assert Dimension.from_inches(1).to("mm") == 25.4

    def test_to_unknown_unit(self):
        with pytest.raises(ValueError):
            Dimension.from_mm(10).to("furlongs")

    def test_format_rounds_only_for_display(self):
        d = paper_dimensions("Letter").width
        assert d.format("mm", 0) == "216 mm"   # display rounds...
        assert d.format("mm", 1) == "215.9 mm"
        assert d.exact_mm == Fraction(2159, 10)  # ...value unchanged

    def test_format_points(self):
        assert Dimension.from_points(612).format("pt", 0) == "612 pt"

    def test_format_bad_decimals(self):
        with pytest.raises(ValueError):
            Dimension.from_mm(10).format("mm", -1)


class TestDimensionArithmetic:
    def test_add_sub_exact(self):
        a = Dimension.from_inches(8.5)
        assert (a + a).exact_points == Fraction(1224)
        assert (a - Dimension.from_inches(0.5)).inches == 8.0

    def test_scalar_mul_div(self):
        assert (Dimension.from_mm(10) * 3).mm == 30.0
        assert (3 * Dimension.from_mm(10)).mm == 30.0
        assert (Dimension.from_mm(30) / 3).mm == 10.0

    def test_dimension_ratio_is_exact_fraction(self):
        ratio = Dimension.from_inches(17) / Dimension.from_inches(8.5)
        assert ratio == Fraction(2)

    def test_neg_abs(self):
        assert (-Dimension.from_mm(5)).mm == -5.0
        assert abs(Dimension.from_mm(-5)).mm == 5.0

    def test_division_by_zero(self):
        with pytest.raises(ZeroDivisionError):
            Dimension.from_mm(10) / 0
        with pytest.raises(ZeroDivisionError):
            Dimension.from_mm(10) / Dimension.from_mm(0)

    def test_add_number_not_supported(self):
        with pytest.raises(TypeError):
            Dimension.from_mm(10) + 5

    def test_comparisons_exact(self):
        # 216 mm (rounded display) is NOT the Letter width
        assert paper_dimensions("Letter").width < Dimension.from_mm(216)
        assert Dimension.from_inches(1) == Dimension.from_mm(25.4)
        assert Dimension.from_mm(10) <= Dimension.from_mm(10)
        assert Dimension.from_mm(11) > Dimension.from_mm(10)

    def test_hash_and_eq(self):
        assert hash(Dimension.from_inches(1)) == hash(Dimension.from_points(72))
        assert Dimension.from_mm(10) != 10


class TestSize:
    def test_from_mm_and_iter(self):
        size = Size.from_mm(210, 297)
        assert [d.mm for d in size] == [210.0, 297.0]

    def test_rotated(self):
        size = Size.from_inches(8.5, 11).rotated()
        assert size.width.inches == 11.0
        assert size.height.inches == 8.5
        assert size.is_landscape

    def test_square(self):
        assert Size.from_mm(100, 100).is_square

    def test_area_exact(self):
        assert Size.from_points(612, 792).area == Fraction(612 * 792)

    def test_format(self):
        assert Size.from_inches(8.5, 11).format("mm", 1) == "215.9 × 279.4 mm"

    def test_requires_dimensions(self):
        with pytest.raises(TypeError):
            Size(210, 297)


class TestPaperDimensions:
    def test_letter_exact_points(self):
        size = paper_dimensions("Letter")
        assert size.width.exact_points == Fraction(612)
        assert size.height.exact_points == Fraction(792)

    def test_two_letter_widths_equal_tabloid_long_edge(self):
        # The exactness Brian's layout depends on.
        letter_w = paper_dimensions("Letter").width
        tabloid = paper_dimensions("Tabloid")
        assert letter_w * 2 == tabloid.height
        assert letter_w * 2 == tabloid.rotated().width

    def test_tabloid_exact(self):
        size = paper_dimensions("Tabloid")
        assert (size.width.inches, size.height.inches) == (11.0, 17.0)

    def test_executive_exact(self):
        size = paper_dimensions("Executive")
        assert (size.width.inches, size.height.inches) == (7.25, 10.5)

    def test_ansi_series_exact_inches(self):
        assert paper_dimensions("ANSI C").width.inches == 17.0
        assert paper_dimensions("ANSI E").height.inches == 44.0

    def test_business_card_us_exact(self):
        size = paper_dimensions("Business Card US")
        assert (size.width.inches, size.height.inches) == (3.5, 2.0)

    def test_iso_sizes_exact_mm(self):
        assert paper_dimensions("A4").width.exact_mm == Fraction(210)
        assert paper_dimensions("A4").height.exact_mm == Fraction(297)
        assert paper_dimensions("B5").width.mm == 176.0
        assert paper_dimensions("C6").height.mm == 162.0

    def test_case_insensitive(self):
        assert paper_dimensions(" letter ") == paper_dimensions("Letter")

    def test_unknown_raises(self):
        with pytest.raises(KeyError):
            paper_dimensions("A99")

    def test_type_error(self):
        with pytest.raises(TypeError):
            paper_dimensions(42)

    def test_every_listed_size_has_exact_dimensions(self):
        for name in list_paper_sizes():
            size = paper_dimensions(name)
            assert size.width.exact_points > 0
            assert size.height.exact_points > 0

    def test_paper_size_unchanged_rounded_mm(self):
        # Backward compatibility: paper_size still returns rounded mm.
        assert paper_size("Letter") == (216, 279)
        assert paper_size("A4") == (210, 297)
