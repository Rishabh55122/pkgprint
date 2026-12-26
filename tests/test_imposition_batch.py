"""Tests for impose_batch (repeat-each-page batching)."""

import json

import pytest

from pkgprint import BatchImpositionResult, impose_batch
from pkgprint.cli import main


class TestBriansBatch:
    """Two Letter pages on landscape Tabloid, answers kept separate."""

    def test_hundred_sets(self):
        batch = impose_batch(
            [("Puzzle", "Letter"), ("Answers", "Letter")],
            "Tabloid",
            sheet_orientation="landscape",
            quantity=100,
        )
        assert isinstance(batch, BatchImpositionResult)
        assert batch.fits
        assert [p.label for p in batch.page_results] == ["Puzzle", "Answers"]
        assert [p.copies_per_sheet for p in batch.page_results] == [2, 2]
        assert [p.sheets_needed for p in batch.page_results] == [50, 50]
        assert batch.total_sheets == 100
        assert batch.sheets_for_one_set == 2
        assert batch.waste_percent == 0.0

    def test_one_pt_gutter(self):
        batch = impose_batch(
            ["Letter", "Letter"],
            "Tabloid",
            sheet_orientation="landscape",
            gutter=1,
            unit="pt",
            quantity=100,
        )
        assert [p.copies_per_sheet for p in batch.page_results] == [1, 1]
        assert [p.result.shortfall_points for p in batch.page_results] == [1.0, 1.0]
        assert batch.total_sheets == 200

    def test_quantity_rounds_up_per_page(self):
        batch = impose_batch(
            ["Letter", "Letter"], "Tabloid",
            sheet_orientation="landscape", quantity=101,
        )
        assert [p.sheets_needed for p in batch.page_results] == [51, 51]
        assert batch.total_sheets == 102

    def test_hundred_sets_no_spares(self):
        batch = impose_batch(
            [("Puzzle", "Letter"), ("Answers", "Letter")],
            "Tabloid", sheet_orientation="landscape", quantity=100,
        )
        assert [p.spare_copies for p in batch.page_results] == [0, 0]
        assert batch.spare_copies == {"Puzzle": 0, "Answers": 0}
        assert batch.total_spare_copies == 0
        text = batch.summary()
        assert "100 sets · 100 sheets total · no spare copies" in text
        assert "full-sheet trim waste 0.0%" in text

    def test_odd_run_reports_spares(self):
        # Brian's case: 101 sets two-up needs 51 + 51 sheets; printed
        # full that is one spare puzzle and one spare key. The old
        # summary said "2 sheets per set, waste 0.0%", which misreads
        # when quoting the job.
        batch = impose_batch(
            [("Puzzle", "Letter"), ("Answers", "Letter")],
            "Tabloid", sheet_orientation="landscape", quantity=101,
        )
        assert [p.spare_copies for p in batch.page_results] == [1, 1]
        assert batch.spare_copies == {"Puzzle": 1, "Answers": 1}
        assert batch.total_spare_copies == 2
        text = batch.summary()
        assert (
            "101 sets · 102 sheets total · 1 spare Puzzle and "
            "1 spare Answers if printed full · "
            "full-sheet trim waste 0.0%"
        ) in text
        assert "sheets per set" not in text
        assert "Puzzle: 2 copies/sheet (2 × 1), trim waste 0.0%, " \
            "51 sheets, 1 spare copy if printed full" in text

    def test_no_quantity_describes_one_set(self):
        batch = impose_batch(
            ["Letter", "Letter"], "Tabloid", sheet_orientation="landscape"
        )
        assert batch.quantity is None
        assert batch.sheets_for_one_set == 2
        assert batch.total_sheets == 2
        assert [p.sheets_needed for p in batch.page_results] == [1, 1]

    def test_summary(self):
        batch = impose_batch(
            [("Puzzle", "Letter"), ("Answers", "Letter")],
            "Tabloid", sheet_orientation="landscape", quantity=100,
        )
        text = batch.summary()
        assert "Puzzle: 2 copies/sheet" in text
        assert "100 sets · 100 sheets total" in text

    def test_no_quantity_summary_counts_one_set_spares(self):
        batch = impose_batch(
            [("Puzzle", "Letter"), ("Answers", "Letter")],
            "Tabloid", sheet_orientation="landscape",
        )
        assert batch.spare_copies == {"Puzzle": 1, "Answers": 1}
        text = batch.summary()
        assert "1 set · 2 sheets total" in text
        assert "1 spare Puzzle and 1 spare Answers if printed full" in text
        assert "1 sheet," in text  # singular, not "1 sheets"


class TestLabelsAndSpecs:
    def test_default_labels(self):
        batch = impose_batch(["A5", "A5"], "A3")
        assert [p.label for p in batch.page_results] == ["Page 1", "Page 2"]

    def test_labelled_tuple_spec(self):
        batch = impose_batch(
            [("Puzzle", (612, 792)), ("Answers", (612, 792))],
            (1224, 792), unit="pt", quantity=10,
        )
        assert batch.total_sheets == 10
        assert [p.label for p in batch.page_results] == ["Puzzle", "Answers"]

    def test_plain_tuple_spec_not_a_label(self):
        batch = impose_batch([(612, 792), (612, 792)], (1224, 792), unit="pt")
        assert [p.label for p in batch.page_results] == ["Page 1", "Page 2"]
        assert batch.fits

    def test_mixed_page_sizes(self):
        # A5 on A3 fits 4, A4 on A3 fits 2.
        batch = impose_batch(
            [("Small", "A5"), ("Large", "A4")], "A3", quantity=100
        )
        assert [p.copies_per_sheet for p in batch.page_results] == [4, 2]
        assert [p.sheets_needed for p in batch.page_results] == [25, 50]
        assert batch.total_sheets == 75
        assert 0 < batch.waste_percent < 5

    def test_spares_differ_per_page_size(self):
        # 101 sets: A5 four-up -> 26 sheets (104 slots, 3 spare);
        # A4 two-up -> 51 sheets (102 slots, 1 spare).
        batch = impose_batch(
            [("Small", "A5"), ("Large", "A4")], "A3", quantity=101
        )
        assert batch.spare_copies == {"Small": 3, "Large": 1}
        assert batch.total_spare_copies == 4
        assert "3 spare Small and 1 spare Large if printed full" \
            in batch.summary()


class TestNoFit:
    def test_page_too_large(self):
        batch = impose_batch(
            [("Puzzle", "Letter"), ("Poster", "A2")],
            "Tabloid", sheet_orientation="landscape", quantity=100,
        )
        assert not batch.fits
        assert batch.total_sheets is None
        assert batch.sheets_for_one_set is None
        assert batch.page_results[0].sheets_needed == 50
        assert batch.page_results[1].sheets_needed is None
        assert batch.page_results[1].result.copies_per_sheet == 0
        assert batch.page_results[1].result.shortfall_points > 0
        assert batch.page_results[1].spare_copies is None
        assert batch.spare_copies is None
        assert batch.total_spare_copies is None
        assert "does not fit" in batch.summary()


class TestErrors:
    def test_empty_pages(self):
        with pytest.raises(ValueError):
            impose_batch([], "A3")

    def test_pages_not_a_sequence(self):
        with pytest.raises(TypeError):
            impose_batch("Letter", "Tabloid")

    @pytest.mark.parametrize("quantity", [0, -5])
    def test_bad_quantity_value(self, quantity):
        with pytest.raises(ValueError):
            impose_batch(["Letter"], "Tabloid", quantity=quantity)

    def test_bad_quantity_type(self):
        with pytest.raises(TypeError):
            impose_batch(["Letter"], "Tabloid", quantity=2.5)

    def test_repeat_each_false_not_supported(self):
        with pytest.raises(ValueError, match="repeat_each"):
            impose_batch(["Letter", "Letter"], "Tabloid", repeat_each=False)

    def test_empty_label(self):
        with pytest.raises(ValueError):
            impose_batch([("", "Letter")], "Tabloid")

    def test_duplicate_labels_rejected(self):
        # Brian's case: Front,Front at 101 sets made
        # total_spare_copies report 1 instead of 2, because the
        # spare_copies dict is keyed by label.
        with pytest.raises(ValueError, match="duplicate page label 'Front'"):
            impose_batch(
                [("Front", "Letter"), ("Front", "Letter")],
                "Tabloid", sheet_orientation="landscape", quantity=101,
            )

    def test_duplicate_labels_whitespace_rejected(self):
        with pytest.raises(ValueError, match="duplicate page label"):
            impose_batch(
                [("Front", "Letter"), (" Front ", "Letter")], "Tabloid",
            )

    def test_explicit_label_colliding_with_auto_label_rejected(self):
        # Second page is unlabelled, so it becomes "Page 2".
        with pytest.raises(ValueError, match="duplicate page label 'Page 2'"):
            impose_batch([("Page 2", "Letter"), "Letter"], "Tabloid")

    def test_unique_labels_still_work(self):
        batch = impose_batch(
            [("Front", "Letter"), ("Back", "Letter")],
            "Tabloid", sheet_orientation="landscape", quantity=101,
        )
        assert batch.spare_copies == {"Front": 1, "Back": 1}
        assert batch.total_spare_copies == 2

    def test_unknown_page_name(self):
        with pytest.raises(KeyError):
            impose_batch(["Nope"], "Tabloid")


class TestCliBatch:
    def test_repeat_each_text(self, capsys):
        code = main([
            "impose", "--pages", "Letter,Letter", "Tabloid",
            "--landscape", "--repeat-each", "--quantity", "100",
            "--labels", "Puzzle,Answers",
        ])
        out = capsys.readouterr().out
        assert code == 0
        assert "Puzzle: 2 copies/sheet" in out
        assert "Answers: 2 copies/sheet" in out
        assert "100 sets · 100 sheets total · no spare copies" in out

    def test_repeat_each_odd_run_text(self, capsys):
        code = main([
            "impose", "--pages", "Letter,Letter", "Tabloid",
            "--landscape", "--repeat-each", "--quantity", "101",
            "--labels", "Puzzle,Answers",
        ])
        out = capsys.readouterr().out
        assert code == 0
        assert "101 sets · 102 sheets total" in out
        assert "1 spare Puzzle and 1 spare Answers if printed full" in out
        assert "full-sheet trim waste 0.0%" in out

    def test_repeat_each_json(self, capsys):
        code = main([
            "impose", "--pages", "Letter,Letter", "Tabloid",
            "--landscape", "--repeat-each", "--quantity", "100", "--json",
        ])
        payload = json.loads(capsys.readouterr().out)
        assert code == 0
        assert payload["fits"] is True
        assert payload["total_sheets"] == 100
        assert payload["sheets_for_one_set"] == 2
        assert [p["sheets_needed"] for p in payload["page_results"]] == [50, 50]
        assert payload["spare_copies"] == {"Page 1": 0, "Page 2": 0}
        assert payload["total_spare_copies"] == 0
        assert [p["spare_copies"] for p in payload["page_results"]] == [0, 0]

    def test_repeat_each_odd_run_json(self, capsys):
        code = main([
            "impose", "--pages", "Letter,Letter", "Tabloid",
            "--landscape", "--repeat-each", "--quantity", "101",
            "--labels", "Puzzle,Answers", "--json",
        ])
        payload = json.loads(capsys.readouterr().out)
        assert code == 0
        assert payload["total_sheets"] == 102
        assert payload["spare_copies"] == {"Puzzle": 1, "Answers": 1}
        assert payload["total_spare_copies"] == 2
        assert [p["spare_copies"] for p in payload["page_results"]] == [1, 1]

    def test_batch_gutter_pt(self, capsys):
        code = main([
            "impose", "--pages", "Letter,Letter", "Tabloid",
            "--landscape", "--repeat-each", "--quantity", "100",
            "--gutter", "1", "--unit", "pt",
        ])
        assert code == 0
        assert "200 sheets" in capsys.readouterr().out

    def test_batch_does_not_fit_exit_1(self, capsys):
        code = main([
            "impose", "--pages", "Letter,A2", "Tabloid",
            "--landscape", "--repeat-each",
        ])
        assert code == 1
        assert "does not fit" in capsys.readouterr().out

    def test_repeat_each_needs_pages_exit_2(self, capsys):
        code = main(["impose", "Letter", "Tabloid", "--repeat-each"])
        assert code == 2
        assert "--pages" in capsys.readouterr().err

    def test_duplicate_labels_exit_2(self, capsys):
        code = main([
            "impose", "--pages", "Letter,Letter", "Tabloid",
            "--landscape", "--repeat-each", "--quantity", "101",
            "--labels", "Front,Front", "--json",
        ])
        captured = capsys.readouterr()
        assert code == 2
        assert captured.out == ""
        assert "duplicate page label 'Front'" in captured.err

    def test_label_count_mismatch_exit_2(self, capsys):
        code = main([
            "impose", "--pages", "Letter,Letter", "Tabloid",
            "--repeat-each", "--labels", "Only",
        ])
        assert code == 2

    def test_single_page_cli_unchanged(self, capsys):
        code = main(["impose", "Letter", "Tabloid", "--landscape"])
        assert code == 0
        assert "2 copies/sheet" in capsys.readouterr().out
