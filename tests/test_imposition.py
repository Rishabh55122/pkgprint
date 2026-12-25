"""Tests for pkgprint.imposition — exact imposition + SVG preview."""

import xml.etree.ElementTree as ET

import pytest

from pkgprint.dimensions import Dimension, Size
from pkgprint.imposition import impose, imposition_svg


class TestBriansCase:
    """Regression tests from a real user's layout (GitHub Discussion #1).

    A printable puzzle at US Letter size (612 × 792 pt) laid out twice
    on one landscape Tabloid sheet (1,224 × 792 pt). Rounded mm made
    two copies look 0.2 mm too wide; exact points fit exactly.
    """

    def test_two_letter_pages_fit_landscape_tabloid_exactly(self):
        result = impose("Letter", "Tabloid", sheet_orientation="landscape")
        assert result.copies_per_sheet == 2
        assert result.columns == 2
        assert result.rows == 1
        assert result.rotated is False
        assert result.waste_percent == 0.0

    def test_brians_case_from_pdf_points(self):
        # Page given as a PDF box, sheet as points.
        result = impose((612, 792), (1224, 792), unit="pt")
        assert result.copies_per_sheet == 2
        assert result.positions[1][0] == Dimension.from_points(612)

    def test_one_point_gutter_drops_to_one_with_1pt_shortfall(self):
        result = impose(
            "Letter", "Tabloid", sheet_orientation="landscape",
            gutter=1, unit="pt",
        )
        assert result.copies_per_sheet == 1
        assert result.shortfall_points == 1.0
        assert result.shortfall_x_points == 1.0

    def test_zero_gutter_shortfall_is_next_row(self):
        result = impose("Letter", "Tabloid", sheet_orientation="landscape")
        # A third column needs 1836 pt on a 1224 pt sheet: short 612.
        assert result.shortfall_x_points == 612.0
        # A second row needs 1584 pt on a 792 pt sheet: short 792.
        assert result.shortfall_y_points == 792.0
        assert result.shortfall_points == 612.0


class TestImposeBasics:
    def test_a5_on_a3(self):
        result = impose("A5", "A3")
        assert result.copies_per_sheet == 4
        assert (result.columns, result.rows) == (2, 2)

    def test_tuple_mm(self):
        result = impose((100, 100), (210, 297))  # mm by default
        assert result.copies_per_sheet == 4  # 2 × 2

    def test_size_objects(self):
        result = impose(Size.from_mm(50, 50), Size.from_mm(100, 100))
        assert result.copies_per_sheet == 4

    def test_dimension_tuple(self):
        page = (Dimension.from_mm(50), Dimension.from_mm(50))
        result = impose(page, "A4")
        assert result.copies_per_sheet == 20  # 4 × 5

    def test_quantity_sheets_needed_ceil(self):
        result = impose("A5", "A3", quantity=1001)
        assert result.sheets_needed == 251  # ceil(1001 / 4)

    def test_no_quantity_no_sheets(self):
        assert impose("A5", "A3").sheets_needed is None

    def test_waste_percent(self):
        result = impose((100, 100), (200, 200))
        assert result.waste_percent == 0.0
        result = impose((100, 100), (300, 100))
        assert result.copies_per_sheet == 3
        assert result.waste_percent == pytest.approx(0.0)
        result = impose((100, 100), (250, 100))
        assert result.copies_per_sheet == 2
        assert result.waste_percent == pytest.approx(20.0)

    def test_positions_grid(self):
        result = impose((50, 50), (100, 100))
        assert len(result.positions) == 4
        xs = sorted({x.mm for x, _ in result.positions})
        ys = sorted({y.mm for _, y in result.positions})
        assert xs == [0.0, 50.0]
        assert ys == [0.0, 50.0]

    def test_page_bigger_than_sheet(self):
        result = impose("A3", "A4", quantity=10)
        assert result.copies_per_sheet == 0
        assert result.sheets_needed is None
        assert result.waste_percent == 100.0
        assert result.shortfall_points > 0

    def test_sheet_orientation_portrait(self):
        result = impose("Letter", (1224, 792), unit="pt",
                        sheet_orientation="portrait")
        assert result.sheet_size.width.points == 792.0


class TestMarginBleedGutter:
    def test_margin_reduces_copies(self):
        # 100 mm pages on 210×297: 2 across without margin,
        # margin 6 mm leaves 198 mm usable -> 1 across.
        assert impose((100, 100), "A4").columns == 2
        assert impose((100, 100), "A4", margin=6).columns == 1

    def test_bleed_counts_in_spacing(self):
        # Business card US 3.5×2 in on Letter with 0.125 in bleed:
        # effective 3.75×2.25 in -> 2 across, 4 down unrotated.
        result = impose("Business Card US", "Letter", bleed=0.125, unit="in",
                        allow_rotation=False)
        assert (result.columns, result.rows) == (2, 4)

    def test_bleed_positions_offset(self):
        result = impose((100, 100), (300, 300), bleed=3)
        assert result.positions[0][0].mm == 3.0

    def test_gutter_between_copies_only(self):
        # 3 copies of 100 + 2 gutters of 5 = 310 exactly.
        result = impose((100, 100), (310, 100), gutter=5)
        assert result.columns == 3
        result = impose((100, 100), (309, 100), gutter=5)
        assert result.columns == 2
        assert result.shortfall_x_points == pytest.approx(1 * 72 / 25.4)

    def test_dimension_margin_accepted(self):
        result = impose("A5", "A3", margin=Dimension.from_mm(5))
        assert result.margin.mm == 5.0


class TestRotation:
    def test_rotation_wins_when_it_fits_more(self):
        # 60×100 page on 210×120 sheet: unrotated 3×1=3,
        # rotated 100×60 -> 2×2=4.
        result = impose((60, 100), (210, 120))
        assert result.rotated is True
        assert result.copies_per_sheet == 4

    def test_tie_prefers_unrotated(self):
        result = impose((100, 50), (200, 100))
        assert result.copies_per_sheet == 4
        assert result.rotated is False

    def test_allow_rotation_false(self):
        result = impose((60, 100), (210, 120), allow_rotation=False)
        assert result.rotated is False
        assert result.copies_per_sheet == 3

    def test_rotated_page_size_reported(self):
        result = impose((60, 100), (210, 120))
        assert result.page_size.width.mm == 100.0
        assert result.page_size.height.mm == 60.0


class TestGrain:
    def test_no_grain_no_warning(self):
        assert impose("Letter", "Tabloid").grain_warning is None

    def test_aligned_grain_no_warning(self):
        # Letter portrait on Tabloid portrait, long grain: page long
        # edge vertical, grain vertical -> aligned.
        result = impose("Letter", "Tabloid", grain="long",
                        allow_rotation=False)
        assert result.grain_warning is None

    def test_cross_grain_warns(self):
        # Same layout on short-grain stock: grain horizontal, page
        # long edge vertical -> warning.
        result = impose("Letter", "Tabloid", grain="short",
                        allow_rotation=False)
        assert result.grain_warning is not None
        assert "grain" in result.grain_warning

    def test_invalid_grain(self):
        with pytest.raises(ValueError):
            impose("A5", "A3", grain="diagonal")


class TestImposeErrors:
    def test_unknown_page_name(self):
        with pytest.raises(KeyError):
            impose("A99", "A3")

    def test_negative_gutter(self):
        with pytest.raises(ValueError):
            impose("A5", "A3", gutter=-1)

    def test_negative_margin(self):
        with pytest.raises(ValueError):
            impose("A5", "A3", margin=-5)

    def test_margin_leaves_no_area(self):
        with pytest.raises(ValueError, match="no usable area"):
            impose("A5", "A4", margin=200)

    def test_zero_page(self):
        with pytest.raises(ValueError):
            impose((0, 100), "A3")

    def test_bad_quantity(self):
        with pytest.raises(ValueError):
            impose("A5", "A3", quantity=0)
        with pytest.raises(TypeError):
            impose("A5", "A3", quantity=2.5)

    def test_bad_unit(self):
        with pytest.raises(ValueError):
            impose((100, 100), "A3", unit="yards")

    def test_bad_orientation(self):
        with pytest.raises(ValueError):
            impose("A5", "A3", sheet_orientation="diagonal")

    def test_bad_tuple_length(self):
        with pytest.raises(ValueError):
            impose((100, 100, 100), "A3")

    def test_bad_type(self):
        with pytest.raises(TypeError):
            impose(42, "A3")


class TestImpositionSvg:
    def test_svg_from_result_valid_xml(self):
        svg = imposition_svg(impose("Letter", "Tabloid",
                                    sheet_orientation="landscape"))
        assert svg.startswith("<svg")
        ET.fromstring(svg)

    def test_svg_copy_rects_and_labels(self):
        svg = imposition_svg("A5", "A3")
        assert svg.count('class="copy"') == 4
        assert "Copy 1" in svg and "Copy 4" in svg
        assert 'class="sheet"' in svg

    def test_svg_margin_and_bleed_drawn(self):
        svg = imposition_svg("A6", "A3", margin=5, bleed=3)
        assert 'class="margin"' in svg
        assert 'class="bleed"' in svg

    def test_svg_no_fit_message(self):
        svg = imposition_svg("A3", "A4")
        assert "does not fit" in svg
        assert 'class="copy"' not in svg

    def test_svg_title_escaped(self):
        svg = imposition_svg(impose("A5", "A3"), title="<script>x</script>")
        assert "<script>" not in svg
        assert "&lt;script&gt;" in svg
        ET.fromstring(svg)

    def test_svg_summary_line(self):
        svg = imposition_svg("A5", "A3", quantity=1000)
        assert "250 sheets for 1000" in svg

    def test_svg_result_and_args_conflict(self):
        with pytest.raises(TypeError):
            imposition_svg(impose("A5", "A3"), "A3")

    def test_svg_page_without_sheet(self):
        with pytest.raises(TypeError):
            imposition_svg("A5")
