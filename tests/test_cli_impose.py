"""Tests for the `pkgprint impose` CLI subcommand (v0.4.0)."""

import json

import pytest

from pkgprint.cli import main


class TestCliImpose:
    def test_brians_case(self, capsys):
        code = main(["impose", "Letter", "Tabloid", "--landscape"])
        out = capsys.readouterr().out
        assert code == 0
        assert "2 copies/sheet" in out
        assert "2 × 1" in out

    def test_one_point_gutter_shortfall(self, capsys):
        code = main(["impose", "Letter", "Tabloid", "--landscape",
                     "--gutter", "1", "--unit", "pt"])
        out = capsys.readouterr().out
        assert code == 0
        assert "1 copies/sheet" in out
        assert "misses by 1 pt" in out

    def test_wxh_sizes(self, capsys):
        code = main(["impose", "612x792", "1224x792", "--unit", "pt"])
        assert code == 0
        assert "2 copies/sheet" in capsys.readouterr().out

    def test_quantity_and_cost(self, capsys):
        code = main(["impose", "A5", "A3", "--quantity", "1000",
                     "--price-per-sheet", "12.50", "--wastage", "5",
                     "--currency", "₹"])
        out = capsys.readouterr().out
        assert code == 0
        assert "1000 copies need 250 sheets" in out
        assert "3287.50" in out

    def test_json_output(self, capsys):
        code = main(["impose", "Letter", "Tabloid", "--landscape",
                     "--gutter", "1", "--unit", "pt", "--json"])
        payload = json.loads(capsys.readouterr().out)
        assert code == 0
        assert payload["copies_per_sheet"] == 1
        assert payload["shortfall_points"] == 1.0

    def test_svg_written(self, capsys, tmp_path):
        path = tmp_path / "layout.svg"
        code = main(["impose", "A5", "A3", "--svg", str(path)])
        assert code == 0
        svg = path.read_text(encoding="utf-8")
        assert svg.startswith("<svg")
        assert svg.count('class="copy"') == 4

    def test_svg_stdout(self, capsys):
        code = main(["impose", "A5", "A3", "--svg", "-"])
        out = capsys.readouterr().out
        assert code == 0
        assert out.startswith("<svg")

    def test_no_fit_exit_1(self, capsys):
        code = main(["impose", "A3", "A4"])
        assert code == 1
        assert "does not fit" in capsys.readouterr().out

    def test_unknown_size_exit_2(self, capsys):
        code = main(["impose", "A99", "A3"])
        assert code == 2
        assert "error" in capsys.readouterr().err

    def test_price_without_quantity_exit_2(self, capsys):
        code = main(["impose", "A5", "A3", "--price-per-sheet", "10"])
        assert code == 2

    def test_grain_warning_shown(self, capsys):
        code = main(["impose", "Letter", "Tabloid", "--grain", "short",
                     "--no-rotation"])
        assert code == 0
        assert "Warning" in capsys.readouterr().out

    def test_version_is_0_4_0(self, capsys):
        with pytest.raises(SystemExit) as exc:
            main(["--version"])
        assert exc.value.code == 0
        assert "0.4.0" in capsys.readouterr().out
