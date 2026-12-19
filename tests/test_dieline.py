"""Tests for pkgprint.dieline — flat panel layout calculator."""

import pytest
from pkgprint.dieline import Panel, rsc_flat_size, mailer_flat_size, panel_layout


# Test dimensions used throughout
L, W, H = 300.0, 200.0, 150.0


# ---------------------------------------------------------------------------
# rsc_flat_size
# ---------------------------------------------------------------------------

class TestRscFlatSize:
    def test_known_values(self):
        # flat_w = 2*(300+200) + 35 = 1035; flat_h = 150 + 200 = 350
        w, h = rsc_flat_size(300, 200, 150)
        assert w == pytest.approx(1035.0)
        assert h == pytest.approx(350.0)

    def test_returns_tuple_of_two_floats(self):
        result = rsc_flat_size(100, 100, 100)
        assert isinstance(result, tuple)
        assert len(result) == 2

    def test_glue_flap_included_in_width(self):
        # Without glue flap: 2*(L+W); with 35 mm glue flap it should be 35 more
        w_no_glue = 2 * (200 + 150)
        w, _ = rsc_flat_size(200, 150, 100)
        assert w == pytest.approx(w_no_glue + 35.0)

    def test_height_is_h_plus_w(self):
        # flat_h = H + W (top flaps W/2 + bottom flaps W/2 = W)
        _, h = rsc_flat_size(L, W, H)
        assert h == pytest.approx(H + W)

    def test_square_box(self):
        # L=W=H=100: flat_w = 2*(100+100)+35 = 435; flat_h = 100+100 = 200
        w, h = rsc_flat_size(100, 100, 100)
        assert w == pytest.approx(435.0)
        assert h == pytest.approx(200.0)

    def test_float_inputs(self):
        w, h = rsc_flat_size(210.5, 148.5, 30.0)
        assert isinstance(w, float)
        assert isinstance(h, float)

    def test_type_error_length(self):
        with pytest.raises(TypeError):
            rsc_flat_size("300", 200, 150)

    def test_type_error_width(self):
        with pytest.raises(TypeError):
            rsc_flat_size(300, None, 150)

    def test_zero_height_raises(self):
        with pytest.raises(ValueError):
            rsc_flat_size(300, 200, 0)

    def test_negative_length_raises(self):
        with pytest.raises(ValueError):
            rsc_flat_size(-100, 200, 150)


# ---------------------------------------------------------------------------
# mailer_flat_size
# ---------------------------------------------------------------------------

class TestMailerFlatSize:
    def test_known_values(self):
        # flat_w = 2*(200+100)+35 = 635
        # flat_h = 50 + 2*25 = 100 (body + top/bottom tuck)
        w, h = mailer_flat_size(200, 100, 50)
        assert w == pytest.approx(635.0)
        assert h == pytest.approx(100.0)

    def test_returns_tuple_of_two_floats(self):
        result = mailer_flat_size(100, 80, 60)
        assert isinstance(result, tuple)
        assert len(result) == 2

    def test_tuck_allowance_in_height(self):
        # height = H + 2*25 = H + 50
        _, h = mailer_flat_size(L, W, H)
        assert h == pytest.approx(H + 50.0)

    def test_glue_flap_in_width(self):
        w_no_glue = 2 * (L + W)
        w, _ = mailer_flat_size(L, W, H)
        assert w == pytest.approx(w_no_glue + 35.0)

    def test_type_error_height(self):
        with pytest.raises(TypeError):
            mailer_flat_size(200, 100, "50")

    def test_zero_width_raises(self):
        with pytest.raises(ValueError):
            mailer_flat_size(200, 0, 50)

    def test_negative_raises(self):
        with pytest.raises(ValueError):
            mailer_flat_size(200, 100, -10)


# ---------------------------------------------------------------------------
# panel_layout — RSC
# ---------------------------------------------------------------------------

class TestPanelLayoutRSC:
    def test_returns_13_panels(self):
        panels = panel_layout(L, W, H)
        assert len(panels) == 13

    def test_all_items_are_panel_instances(self):
        for p in panel_layout(L, W, H):
            assert isinstance(p, Panel)

    def test_front_panel_dimensions(self):
        panels = panel_layout(L, W, H)
        front = next(p for p in panels if p.name == "front")
        assert front.width_mm == L
        assert front.height_mm == H

    def test_side_panel_dimensions(self):
        panels = panel_layout(L, W, H)
        side = next(p for p in panels if "right side" in p.name and "flap" not in p.name)
        assert side.width_mm == W
        assert side.height_mm == H

    def test_top_flap_depth_is_half_width(self):
        panels = panel_layout(L, W, H)
        flap = next(p for p in panels if "top flap – front" in p.name)
        assert flap.height_mm == pytest.approx(W / 2)

    def test_glue_flap_present(self):
        panels = panel_layout(L, W, H)
        glue = next((p for p in panels if "glue" in p.name.lower()), None)
        assert glue is not None
        assert glue.width_mm == pytest.approx(35.0)
        assert glue.height_mm == H

    def test_style_case_sensitive(self):
        # "RSC" is the exact required string
        panels = panel_layout(L, W, H, style="RSC")
        assert len(panels) == 13

    def test_default_style_is_rsc(self):
        panels_default = panel_layout(L, W, H)
        panels_rsc = panel_layout(L, W, H, style="RSC")
        assert len(panels_default) == len(panels_rsc)

    def test_panel_names_present(self):
        panels = panel_layout(L, W, H)
        names = {p.name for p in panels}
        assert "front" in names
        assert "back" in names
        assert "glue flap" in names
        assert "top flap – front" in names
        assert "bottom flap – back" in names


# ---------------------------------------------------------------------------
# panel_layout — Mailer
# ---------------------------------------------------------------------------

class TestPanelLayoutMailer:
    def test_returns_7_panels(self):
        panels = panel_layout(L, W, H, style="Mailer")
        assert len(panels) == 7

    def test_tuck_flap_depth_is_25(self):
        panels = panel_layout(L, W, H, style="Mailer")
        tuck = next(p for p in panels if "tuck" in p.name)
        assert tuck.height_mm == pytest.approx(25.0)

    def test_mailer_body_panels(self):
        panels = panel_layout(L, W, H, style="Mailer")
        names = {p.name for p in panels}
        for expected in ("front", "back", "left side", "right side"):
            assert expected in names

    def test_mailer_glue_flap(self):
        panels = panel_layout(L, W, H, style="Mailer")
        glue = next(p for p in panels if "glue" in p.name.lower())
        assert glue.width_mm == pytest.approx(35.0)


# ---------------------------------------------------------------------------
# panel_layout — error cases
# ---------------------------------------------------------------------------

class TestPanelLayoutErrors:
    def test_unsupported_style_raises(self):
        with pytest.raises(ValueError, match="not supported"):
            panel_layout(L, W, H, style="AutoBottom")

    def test_style_type_error(self):
        with pytest.raises(TypeError):
            panel_layout(L, W, H, style=42)

    def test_zero_dimension_raises(self):
        with pytest.raises(ValueError):
            panel_layout(0, W, H)

    def test_negative_dimension_raises(self):
        with pytest.raises(ValueError):
            panel_layout(L, -10, H)

    def test_type_error_dimension(self):
        with pytest.raises(TypeError):
            panel_layout(L, W, "150")

    def test_error_message_mentions_supported_styles(self):
        with pytest.raises(ValueError, match="RSC"):
            panel_layout(L, W, H, style="SomeFutureStyle")
