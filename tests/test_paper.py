"""Tests for pkgprint.paper — standard paper and box sizes."""

import pytest
from pkgprint.paper import paper_size, list_paper_sizes, box_size


# ---------------------------------------------------------------------------
# paper_size
# ---------------------------------------------------------------------------

class TestPaperSize:
    def test_a4(self):
        assert paper_size("A4") == (210, 297)

    def test_a3(self):
        assert paper_size("A3") == (297, 420)

    def test_letter(self):
        assert paper_size("Letter") == (216, 279)

    def test_legal(self):
        assert paper_size("Legal") == (216, 356)

    def test_case_insensitive_lower(self):
        assert paper_size("a4") == (210, 297)

    def test_case_insensitive_upper(self):
        assert paper_size("LETTER") == (216, 279)

    def test_business_card_iso(self):
        assert paper_size("Business Card ISO") == (85, 55)

    def test_business_card_us(self):
        assert paper_size("Business Card US") == (89, 51)

    def test_unknown_raises_key_error(self):
        with pytest.raises(KeyError, match="Unknown paper size"):
            paper_size("A99")

    def test_type_error(self):
        with pytest.raises(TypeError):
            paper_size(4)

    def test_returns_tuple(self):
        result = paper_size("A4")
        assert isinstance(result, tuple)
        assert len(result) == 2


# ---------------------------------------------------------------------------
# list_paper_sizes
# ---------------------------------------------------------------------------

class TestListPaperSizes:
    def test_returns_list(self):
        assert isinstance(list_paper_sizes(), list)

    def test_contains_standard_sizes(self):
        names = list_paper_sizes()
        for size in ("A4", "A3", "A5", "Letter", "Legal", "Tabloid"):
            assert size in names

    def test_is_sorted(self):
        names = list_paper_sizes()
        assert names == sorted(names)

    def test_non_empty(self):
        assert len(list_paper_sizes()) > 0


# ---------------------------------------------------------------------------
# box_size
# ---------------------------------------------------------------------------

class TestBoxSize:
    def test_rsc_medium(self):
        assert box_size("RSC Medium") == (305, 229, 152)

    def test_mailer_a4(self):
        assert box_size("Mailer A4") == (320, 230, 30)

    def test_gift_large(self):
        assert box_size("Gift Large") == (300, 220, 110)

    def test_case_insensitive(self):
        assert box_size("rsc medium") == (305, 229, 152)
        assert box_size("MAILER A4") == (320, 230, 30)

    def test_returns_three_tuple(self):
        result = box_size("RSC Small")
        assert isinstance(result, tuple)
        assert len(result) == 3

    def test_unknown_raises_key_error(self):
        with pytest.raises(KeyError, match="Unknown box style"):
            box_size("Giant Cube")

    def test_type_error(self):
        with pytest.raises(TypeError):
            box_size(42)
