"""Tests for the v0.3.0 CLI and SVG dieline generator."""

import json
import xml.etree.ElementTree as ET

import pytest
from PIL import Image

import pkgprint
from pkgprint.cli import main
from pkgprint.svg_dieline import dieline_svg


# ---------------------------------------------------------------------------
# SVG dieline
# ---------------------------------------------------------------------------

class TestDielineSvg:
    def test_rsc_returns_valid_svg(self):
        svg = dieline_svg(300, 200, 150)
        assert svg.startswith("<svg")
        ET.fromstring(svg)  # parses as XML

    def test_rsc_flat_size_annotated(self):
        svg = dieline_svg(300, 200, 150)
        assert "1035" in svg and "350" in svg

    def test_mailer_flat_size_matches_function(self):
        svg = dieline_svg(200, 100, 50, style="Mailer")
        w, h = pkgprint.mailer_flat_size(200, 100, 50)
        assert f"{w:g}" in svg and f"{h:g}" in svg

    def test_panel_labels_present(self):
        svg = dieline_svg(300, 200, 150)
        for label in ("front", "back", "glue flap", "top flap", "bottom flap"):
            assert label in svg

    def test_cut_and_crease_legend(self):
        svg = dieline_svg(300, 200, 150)
        assert "Cut" in svg and "Crease" in svg
        assert "stroke-dasharray" in svg  # crease lines are dashed

    def test_bleed_and_safe_outlines(self):
        svg = dieline_svg(300, 200, 150, bleed_mm=3, safe_mm=5)
        assert "Bleed 3 mm" in svg
        assert "Safe 5 mm" in svg

    def test_no_bleed_by_default(self):
        assert "Bleed" not in dieline_svg(300, 200, 150)

    def test_writes_output_file(self, tmp_path):
        out = tmp_path / "box.svg"
        svg = dieline_svg(300, 200, 150, output=str(out))
        assert out.read_text(encoding="utf-8") == svg

    def test_true_mm_scale(self):
        svg = dieline_svg(300, 200, 150)
        assert 'width="' in svg and 'mm"' in svg

    def test_invalid_style_raises(self):
        with pytest.raises(ValueError):
            dieline_svg(300, 200, 150, style="CrashLock")

    def test_negative_dimension_raises(self):
        with pytest.raises(ValueError):
            dieline_svg(-300, 200, 150)

    def test_negative_bleed_raises(self):
        with pytest.raises(ValueError):
            dieline_svg(300, 200, 150, bleed_mm=-1)

    def test_exported_at_top_level(self):
        assert pkgprint.dieline_svg is dieline_svg


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

@pytest.fixture
def cmyk_a4(tmp_path):
    """2481x3508 px CMYK image with 300 DPI metadata (≈ A4 at 300 DPI)."""
    path = tmp_path / "artwork.tif"
    Image.new("CMYK", (2481, 3508)).save(path, dpi=(300, 300))
    return str(path)


@pytest.fixture
def rgb_small(tmp_path):
    path = tmp_path / "small.png"
    Image.new("RGB", (800, 600)).save(path)
    return str(path)


class TestCliCheck:
    def test_check_pass_exit_0(self, cmyk_a4, capsys):
        assert main(["check", cmyk_a4, "--size", "A4"]) == 0
        assert "READY FOR PRINT" in capsys.readouterr().out

    def test_check_fail_exit_1(self, rgb_small, capsys):
        assert main(["check", rgb_small, "--size", "A4"]) == 1
        assert "NOT PRINT-READY" in capsys.readouterr().out

    def test_check_json_output(self, cmyk_a4, capsys):
        assert main(["check", cmyk_a4, "--size", "A4", "--json"]) == 0
        data = json.loads(capsys.readouterr().out)
        assert data["passed"] is True
        assert data["target_mm"] == [210, 297]
        assert data["checks"]["dpi"]["passed"] is True

    def test_check_width_height(self, rgb_small):
        code = main(["check", rgb_small, "--width", "89", "--height", "51",
                     "--mode", "RGB", "--dpi", "72"])
        assert code in (0, 1)  # dimensions check may fail; must not error

    def test_check_missing_file_exit_2(self, capsys):
        assert main(["check", "nope.tif", "--size", "A4"]) == 2
        assert "error" in capsys.readouterr().err

    def test_check_unknown_size_exit_2(self, rgb_small):
        assert main(["check", rgb_small, "--size", "Z9"]) == 2

    def test_check_no_size_exit_2(self, rgb_small):
        assert main(["check", rgb_small]) == 2


class TestCliDieline:
    def test_dieline_writes_svg(self, tmp_path, capsys):
        out = tmp_path / "box.svg"
        assert main(["dieline", "300", "200", "150", "-o", str(out)]) == 0
        assert out.read_text(encoding="utf-8").startswith("<svg")
        assert "1035" in capsys.readouterr().out

    def test_dieline_mailer_with_bleed_safe(self, tmp_path):
        out = tmp_path / "mailer.svg"
        code = main(["dieline", "200", "100", "50", "--style", "Mailer",
                     "--bleed", "3", "--safe", "5", "-o", str(out)])
        assert code == 0
        assert "Bleed 3 mm" in out.read_text(encoding="utf-8")

    def test_dieline_stdout(self, capsys):
        assert main(["dieline", "300", "200", "150", "-o", "-"]) == 0
        assert capsys.readouterr().out.startswith("<svg")

    def test_dieline_negative_exit_2(self, tmp_path):
        assert main(["dieline", "-1", "200", "150", "-o", str(tmp_path / "x.svg")]) == 2


class TestCliSize:
    def test_size_a4(self, capsys):
        assert main(["size", "A4"]) == 0
        assert "210" in capsys.readouterr().out

    def test_size_unknown_exit_2(self):
        assert main(["size", "Z9"]) == 2
