"""Tests for pkgprint.cost — paper cost estimation."""

from decimal import Decimal

import pytest

from pkgprint.cost import estimate_cost
from pkgprint.imposition import impose


class TestEstimateCost:
    def test_basic(self):
        est = estimate_cost(100, price_per_sheet=10)
        assert est.sheets_needed == 100
        assert est.sheets_with_wastage == 100
        assert est.wastage_sheets == 0
        assert est.paper_cost == Decimal("1000.00")

    def test_wastage_ceil(self):
        est = estimate_cost(250, price_per_sheet="12.50", wastage_percent=5)
        assert est.sheets_with_wastage == 263  # ceil(262.5)
        assert est.wastage_sheets == 13
        assert est.paper_cost == Decimal("3287.50")

    def test_from_imposition_result(self):
        layout = impose("A5", "A3", quantity=1000)
        est = estimate_cost(layout, price_per_sheet="12.50", wastage_percent=5)
        assert est.sheets_needed == 250
        assert est.quantity == 1000
        assert est.cost_per_copy == Decimal("3.29")

    def test_result_without_quantity_needs_quantity(self):
        layout = impose("A5", "A3")
        with pytest.raises(ValueError, match="quantity"):
            estimate_cost(layout, price_per_sheet=10)
        est = estimate_cost(layout, price_per_sheet=10, quantity=400)
        assert est.sheets_needed == 100

    def test_result_no_fit_raises(self):
        layout = impose("A3", "A4", quantity=10)
        with pytest.raises(ValueError, match="does not fit"):
            estimate_cost(layout, price_per_sheet=10)

    def test_cost_per_copy_none_without_quantity(self):
        est = estimate_cost(100, price_per_sheet=10)
        assert est.cost_per_copy is None
        assert est.quantity is None

    def test_cost_per_copy_with_quantity(self):
        est = estimate_cost(100, price_per_sheet=10, quantity=400)
        assert est.cost_per_copy == Decimal("2.50")

    def test_currency_neutral_default_and_label(self):
        assert estimate_cost(10, price_per_sheet=5).currency == ""
        est = estimate_cost(10, price_per_sheet=5, currency="₹")
        assert "₹" in est.summary()

    def test_summary_text(self):
        est = estimate_cost(100, price_per_sheet=10, wastage_percent=10,
                            quantity=400, currency="$")
        summary = est.summary()
        assert "110 sheets" in summary
        assert "$ 1100.00" in summary

    def test_money_rounds_half_up(self):
        est = estimate_cost(1, price_per_sheet="10.005")
        assert est.paper_cost == Decimal("10.01")

    def test_zero_price_allowed(self):
        assert estimate_cost(100, price_per_sheet=0).paper_cost == Decimal("0.00")


class TestEstimateCostErrors:
    def test_zero_sheets(self):
        with pytest.raises(ValueError):
            estimate_cost(0, price_per_sheet=10)

    def test_negative_price(self):
        with pytest.raises(ValueError):
            estimate_cost(100, price_per_sheet=-1)

    def test_negative_wastage(self):
        with pytest.raises(ValueError):
            estimate_cost(100, price_per_sheet=10, wastage_percent=-5)

    def test_bad_price_string(self):
        with pytest.raises(ValueError):
            estimate_cost(100, price_per_sheet="free")

    def test_bad_sheets_type(self):
        with pytest.raises(TypeError):
            estimate_cost("100", price_per_sheet=10)
