"""
cost.py — Print paper cost estimation.

Given how many sheets a job needs (from
:func:`pkgprint.imposition.impose`) and a price per sheet, work out
the paper cost including a wastage allowance for makeready and
spoils. Money is handled with :class:`decimal.Decimal` so totals are
exact to the cent/paise; the currency label is caller-supplied and
never assumed.

Example:
    >>> from pkgprint import impose, estimate_cost
    >>> layout = impose("A5", "A3", quantity=1000)
    >>> estimate_cost(layout, price_per_sheet="12.50", wastage_percent=5)
    CostEstimate(...)
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
from fractions import Fraction

from .imposition import ImpositionResult

__all__ = ["CostEstimate", "estimate_cost"]

_CENT = Decimal("0.01")


@dataclass(frozen=True)
class CostEstimate:
    """Paper cost estimate for a print job.

    Attributes:
        sheets_needed: Sheets for the job before wastage.
        sheets_with_wastage: Sheets to order, wastage included (ceil).
        wastage_sheets: Extra sheets added for wastage.
        price_per_sheet: Price per sheet as a Decimal.
        paper_cost: Total paper cost (sheets_with_wastage × price),
            rounded half-up to two decimal places.
        cost_per_copy: Paper cost per finished copy, or None when the
            copy quantity is unknown.
        quantity: Finished copies, or None when unknown.
        currency: Currency label as supplied ("" when not given).
    """

    sheets_needed: int
    sheets_with_wastage: int
    wastage_sheets: int
    price_per_sheet: Decimal
    paper_cost: Decimal
    cost_per_copy: object  # Decimal or None
    quantity: object  # int or None
    currency: str

    def summary(self):
        """One-line human summary, e.g. for CLI output."""
        cur = f"{self.currency} " if self.currency else ""
        text = (
            f"{self.sheets_with_wastage} sheets "
            f"({self.sheets_needed} + {self.wastage_sheets} wastage) "
            f"× {cur}{self.price_per_sheet} = {cur}{self.paper_cost}"
        )
        if self.cost_per_copy is not None:
            text += f" ({cur}{self.cost_per_copy} per copy)"
        return text


def _to_decimal(value, name):
    if isinstance(value, bool):
        raise TypeError(f"{name} must be a number, got bool")
    if isinstance(value, Decimal):
        return value
    if isinstance(value, (int, float)):
        return Decimal(str(value))
    if isinstance(value, str):
        try:
            return Decimal(value.strip())
        except InvalidOperation:
            raise ValueError(f"{name} is not a valid number: {value!r}") from None
    raise TypeError(f"{name} must be a number, got {type(value).__name__!r}")


def estimate_cost(
    sheets_or_result,
    price_per_sheet,
    wastage_percent=0,
    currency="",
    quantity=None,
):
    """Estimate paper cost for a job.

    Args:
        sheets_or_result: Either the number of sheets needed (int), or
            an :class:`~pkgprint.imposition.ImpositionResult` (its
            ``sheets_needed`` is used; pass *quantity* here if the
            layout was calculated without one).
        price_per_sheet: Price per sheet (number or numeric string).
        wastage_percent: Extra allowance for makeready/spoils, as a
            percentage of sheets needed. Sheets to order are rounded
            up. Default 0.
        currency: Label used in summaries, e.g. ``"₹"``, ``"$"`` or
            ``"INR"``. Default "" (currency-neutral).
        quantity: Finished copies, for cost-per-copy. Taken from the
            imposition result when not given.

    Returns:
        A :class:`CostEstimate`.

    Raises:
        TypeError: For wrong argument types.
        ValueError: For non-positive sheets, negative price/wastage,
            or an imposition result with no copies per sheet / no
            quantity to derive sheets from.

    Example:
        >>> est = estimate_cost(100, price_per_sheet=10, wastage_percent=5)
        >>> est.sheets_with_wastage, str(est.paper_cost)
        (105, '1050.00')
    """
    copies_per_sheet = None
    if isinstance(sheets_or_result, ImpositionResult):
        result = sheets_or_result
        copies_per_sheet = result.copies_per_sheet
        if quantity is None:
            quantity = result.quantity
        if result.sheets_needed is not None and quantity == result.quantity:
            sheets_needed = result.sheets_needed
        elif copies_per_sheet > 0 and quantity is not None:
            sheets_needed = int(math.ceil(Fraction(quantity, copies_per_sheet)))
        elif copies_per_sheet == 0:
            raise ValueError(
                "imposition result has 0 copies per sheet; "
                "the page does not fit, so there is no sheet count to cost"
            )
        else:
            raise ValueError(
                "imposition result has no quantity; pass quantity=... "
                "so sheets needed can be derived"
            )
    elif isinstance(sheets_or_result, bool) or not isinstance(sheets_or_result, int):
        raise TypeError(
            "sheets_or_result must be an int sheet count or an "
            f"ImpositionResult, got {type(sheets_or_result).__name__!r}"
        )
    else:
        sheets_needed = sheets_or_result

    if sheets_needed <= 0:
        raise ValueError(f"sheets_needed must be positive, got {sheets_needed}")

    if quantity is not None:
        if isinstance(quantity, bool) or not isinstance(quantity, int):
            raise TypeError(
                f"quantity must be an integer, got {type(quantity).__name__!r}"
            )
        if quantity <= 0:
            raise ValueError(f"quantity must be positive, got {quantity}")
    elif copies_per_sheet:
        quantity = sheets_needed * copies_per_sheet

    price = _to_decimal(price_per_sheet, "price_per_sheet")
    if price < 0:
        raise ValueError(f"price_per_sheet cannot be negative, got {price_per_sheet!r}")

    wastage = _to_decimal(wastage_percent, "wastage_percent")
    if wastage < 0:
        raise ValueError(
            f"wastage_percent cannot be negative, got {wastage_percent!r}"
        )

    if not isinstance(currency, str):
        raise TypeError(f"currency must be a string, got {type(currency).__name__!r}")

    # Exact sheet count with wastage: ceil(sheets * (100 + w) / 100).
    exact = Fraction(sheets_needed) * (100 + Fraction(wastage)) / 100
    sheets_with_wastage = int(math.ceil(exact))

    paper_cost = (price * sheets_with_wastage).quantize(
        _CENT, rounding=ROUND_HALF_UP
    )
    cost_per_copy = None
    if quantity:
        cost_per_copy = (paper_cost / quantity).quantize(
            _CENT, rounding=ROUND_HALF_UP
        )

    return CostEstimate(
        sheets_needed=sheets_needed,
        sheets_with_wastage=sheets_with_wastage,
        wastage_sheets=sheets_with_wastage - sheets_needed,
        price_per_sheet=price,
        paper_cost=paper_cost,
        cost_per_copy=cost_per_copy,
        quantity=quantity,
        currency=currency,
    )
