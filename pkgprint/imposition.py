"""
imposition.py — How many copies fit on a sheet, calculated exactly.

Imposition is the layout of repeated pages on a press sheet: given a
page (trim) size and a sheet size, work out columns × rows, waste,
sheets needed for a quantity, and — when one more column or row just
misses — by how much.

All fit math uses exact Fraction points (see
:mod:`pkgprint.dimensions`), so an exact fit is reported as a fit.
Two US Letter pages (612 pt wide each) on a landscape Tabloid sheet
(1,224 pt wide) fit with zero gutter; a 1 pt gutter drops that to one
copy and the shortfall is reported as exactly 1 pt. Rounded
millimetres would get both answers wrong.

Example:
    >>> result = impose("Letter", "Tabloid", sheet_orientation="landscape")
    >>> result.copies_per_sheet
    2
    >>> impose("Letter", "Tabloid", sheet_orientation="landscape",
    ...        gutter=1, unit="pt").shortfall_points
    1.0
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from fractions import Fraction
from xml.sax.saxutils import escape

from .dimensions import Dimension, Size, paper_dimensions

__all__ = [
    "ImpositionResult",
    "BatchPageResult",
    "BatchImpositionResult",
    "impose",
    "impose_batch",
    "imposition_svg",
]


@dataclass(frozen=True)
class ImpositionResult:
    """Result of an imposition calculation.

    Attributes:
        copies_per_sheet: Pages that fit on one sheet (columns × rows).
        columns: Copies across the sheet width.
        rows: Copies down the sheet height.
        rotated: True when pages are placed rotated 90°.
        waste_percent: Sheet area not covered by trim boxes, 0–100.
        sheets_needed: Sheets for the requested quantity, or None when
            no quantity was given or no copy fits.
        shortfall_points: How much the next column or row missed by,
            in points (the smaller of the two), or None when another
            copy is not the limiting factor. When no copy fits at all,
            this is how much the page overshoots the usable area.
        shortfall_x_points: Shortfall for one more column, in points.
        shortfall_y_points: Shortfall for one more row, in points.
        grain_warning: Warning text when the chosen layout puts the
            page's long edge across the stated sheet grain, else None.
        page_size: Trim size as placed (rotated when ``rotated``).
        sheet_size: Sheet size used.
        margin, bleed, gutter: The exact values used.
        quantity: Requested quantity, or None.
        positions: (x, y) Dimension pairs for each copy's trim-box
            top-left corner, measured from the sheet's top-left.
    """

    copies_per_sheet: int
    columns: int
    rows: int
    rotated: bool
    waste_percent: float
    sheets_needed: object  # int or None
    shortfall_points: object  # float or None
    shortfall_x_points: object  # float or None
    shortfall_y_points: object  # float or None
    grain_warning: object  # str or None
    page_size: Size
    sheet_size: Size
    margin: Dimension
    bleed: Dimension
    gutter: Dimension
    quantity: object  # int or None
    positions: tuple


def _coerce_size(value, unit, name):
    """Accept a name, Size, or (width, height) pair; return a Size."""
    if isinstance(value, Size):
        return value
    if isinstance(value, str):
        return paper_dimensions(value)
    if isinstance(value, (tuple, list)):
        if len(value) != 2:
            raise ValueError(
                f"{name} tuple must be (width, height), got {len(value)} values"
            )
        width, height = value
        if isinstance(width, Dimension) and isinstance(height, Dimension):
            return Size(width, height)
        if isinstance(width, Dimension) or isinstance(height, Dimension):
            raise TypeError(f"{name} tuple must be two numbers or two Dimensions")
        return Size.from_unit(width, height, unit)
    raise TypeError(
        f"{name} must be a paper-size name, a Size, or a (width, height) "
        f"tuple, got {type(value).__name__!r}"
    )


def _coerce_length(value, unit, name):
    """Accept a Dimension or a number in *unit*; validate non-negative."""
    if isinstance(value, Dimension):
        result = value
    else:
        result = Dimension.from_unit(value, unit)
    if result.exact_points < 0:
        raise ValueError(f"{name} cannot be negative, got {value!r}")
    return result


def _fit_count(usable, item, gutter):
    """How many *item* lengths fit in *usable* with *gutter* between.

    Exact Fraction math: n items need n*item + (n-1)*gutter <= usable,
    i.e. n <= (usable + gutter) / (item + gutter). An exact fit counts.
    """
    if item > usable:
        return 0
    return int((usable + gutter) // (item + gutter))


def _layout(page, sheet, margin, bleed, gutter, rotated):
    """Compute (columns, rows, shortfall_x, shortfall_y) in exact points."""
    placed = page.rotated() if rotated else page
    eff_w = placed.width.exact_points + 2 * bleed.exact_points
    eff_h = placed.height.exact_points + 2 * bleed.exact_points
    usable_w = sheet.width.exact_points - 2 * margin.exact_points
    usable_h = sheet.height.exact_points - 2 * margin.exact_points
    g = gutter.exact_points

    columns = _fit_count(usable_w, eff_w, g)
    rows = _fit_count(usable_h, eff_h, g)

    if columns == 0 or rows == 0:
        # No copy fits: shortfall is the overshoot against usable area.
        short_x = eff_w - usable_w if eff_w > usable_w else None
        short_y = eff_h - usable_h if eff_h > usable_h else None
        return columns, rows, short_x, short_y

    # What one more column / row would need, minus what is usable.
    need_x = (columns + 1) * eff_w + columns * g
    need_y = (rows + 1) * eff_h + rows * g
    short_x = need_x - usable_w
    short_y = need_y - usable_h
    return columns, rows, short_x, short_y


def impose(
    page,
    sheet,
    margin=0,
    bleed=0,
    gutter=0,
    quantity=None,
    allow_rotation=True,
    grain=None,
    unit="mm",
    sheet_orientation=None,
):
    """Calculate how many copies of *page* fit on *sheet*.

    Args:
        page: Trim size — a paper-size name (``"Letter"``), a
            :class:`~pkgprint.dimensions.Size`, or a ``(width, height)``
            tuple of numbers in *unit* (or of Dimensions).
        sheet: Sheet size, same forms as *page*.
        margin: Unusable border on all four sheet edges (number in
            *unit*, or a Dimension). Default 0.
        bleed: Bleed added on all four sides of each page; copies are
            spaced so bleed areas do not overlap. Default 0.
        gutter: Space between adjacent copies. Default 0.
        quantity: Total copies needed; sets ``sheets_needed``.
        allow_rotation: Try pages rotated 90° and keep the better
            layout. Ties prefer unrotated. Default True.
        grain: Sheet grain direction, ``"long"`` (grain runs along the
            sheet's long edge) or ``"short"``. When the winning layout
            puts the page's long edge across the grain, the result
            carries a ``grain_warning`` — folding across the grain can
            crack the stock.
        unit: Unit for numeric tuples and margin/bleed/gutter:
            ``"mm"`` (default), ``"cm"``, ``"in"`` or ``"pt"``.
        sheet_orientation: ``"landscape"`` or ``"portrait"`` to orient
            the sheet by its long/short edge, regardless of how it was
            given. Default None (use as given).

    Returns:
        An :class:`ImpositionResult`.

    Raises:
        TypeError: For wrong argument types.
        ValueError: For negative margin/bleed/gutter, a non-positive
            page/sheet, a margin that leaves no usable area, an
            invalid quantity/grain/orientation/unit.
        KeyError: For an unknown paper-size name.

    Example:
        >>> r = impose((612, 792), (1224, 792), unit="pt")
        >>> r.copies_per_sheet, r.columns, r.rows
        (2, 2, 1)
    """
    page_size = _coerce_size(page, unit, "page")
    sheet_size = _coerce_size(sheet, unit, "sheet")

    if sheet_orientation is not None:
        if not isinstance(sheet_orientation, str):
            raise TypeError("sheet_orientation must be a string or None")
        orient = sheet_orientation.strip().lower()
        if orient not in ("landscape", "portrait"):
            raise ValueError(
                f"sheet_orientation must be 'landscape' or 'portrait', "
                f"got {sheet_orientation!r}"
            )
        if orient == "landscape" and sheet_size.height > sheet_size.width:
            sheet_size = sheet_size.rotated()
        elif orient == "portrait" and sheet_size.width > sheet_size.height:
            sheet_size = sheet_size.rotated()

    for name, size in (("page", page_size), ("sheet", sheet_size)):
        if size.width.exact_points <= 0 or size.height.exact_points <= 0:
            raise ValueError(f"{name} dimensions must be positive, got {size}")

    margin_d = _coerce_length(margin, unit, "margin")
    bleed_d = _coerce_length(bleed, unit, "bleed")
    gutter_d = _coerce_length(gutter, unit, "gutter")

    if margin_d * 2 >= sheet_size.width or margin_d * 2 >= sheet_size.height:
        raise ValueError(
            f"margin {margin_d.format(unit)} on all sides leaves no usable "
            f"area on a {sheet_size.format(unit)} sheet"
        )

    if quantity is not None:
        if isinstance(quantity, bool) or not isinstance(quantity, int):
            raise TypeError(f"quantity must be an integer, got {type(quantity).__name__!r}")
        if quantity <= 0:
            raise ValueError(f"quantity must be positive, got {quantity}")

    if grain is not None:
        if not isinstance(grain, str):
            raise TypeError("grain must be a string or None")
        grain = grain.strip().lower()
        if grain not in ("long", "short"):
            raise ValueError(f"grain must be 'long' or 'short', got {grain!r}")

    # Try unrotated first; rotation must strictly win to be chosen.
    candidates = [(False,) + _layout(page_size, sheet_size, margin_d, bleed_d, gutter_d, False)]
    if allow_rotation and not page_size.is_square:
        candidates.append(
            (True,) + _layout(page_size, sheet_size, margin_d, bleed_d, gutter_d, True)
        )
    rotated, columns, rows, short_x, short_y = max(
        candidates, key=lambda c: c[1] * c[2]
    )
    copies = columns * rows
    placed = page_size.rotated() if rotated else page_size

    if copies == 0:
        # Report the overshoot so the caller can see by how much.
        overs = [s for s in (short_x, short_y) if s is not None]
        shortfall = float(max(overs)) if overs else None
    else:
        shortfall = float(min(short_x, short_y))

    waste = 100.0 * (1.0 - float(copies * page_size.area / sheet_size.area))

    sheets_needed = None
    if quantity is not None and copies > 0:
        sheets_needed = int(math.ceil(Fraction(quantity, copies)))

    # Grain check: page grain is assumed to run along its long edge.
    grain_warning = None
    if grain is not None and copies > 0 and not page_size.is_square \
            and not sheet_size.is_square:
        sheet_long_axis = "x" if sheet_size.width > sheet_size.height else "y"
        grain_axis = sheet_long_axis if grain == "long" else (
            "y" if sheet_long_axis == "x" else "x"
        )
        page_long_axis = "x" if placed.width > placed.height else "y"
        if page_long_axis != grain_axis:
            grain_warning = (
                f"Page long edge runs across the sheet grain ({grain}-grain "
                "stock): folding may crack. Rotate the layout or use "
                f"{'short' if grain == 'long' else 'long'}-grain stock."
            )

    # Trim-box top-left positions, exact Dimensions from sheet corner.
    positions = []
    step_x = placed.width + bleed_d * 2 + gutter_d
    step_y = placed.height + bleed_d * 2 + gutter_d
    origin_x = margin_d + bleed_d
    origin_y = margin_d + bleed_d
    for row in range(rows):
        for col in range(columns):
            positions.append((origin_x + step_x * col, origin_y + step_y * row))

    return ImpositionResult(
        copies_per_sheet=copies,
        columns=columns,
        rows=rows,
        rotated=rotated,
        waste_percent=waste,
        sheets_needed=sheets_needed,
        shortfall_points=shortfall,
        shortfall_x_points=None if short_x is None else float(short_x),
        shortfall_y_points=None if short_y is None else float(short_y),
        grain_warning=grain_warning,
        page_size=placed,
        sheet_size=sheet_size,
        margin=margin_d,
        bleed=bleed_d,
        gutter=gutter_d,
        quantity=quantity,
        positions=tuple(positions),
    )


# ---------------------------------------------------------------------------
# Repeat-each-page batching
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class BatchPageResult:
    """One page's layout inside a batch.

    Attributes:
        label: Page label (``"Page 1"`` etc. when not supplied).
        result: The page's :class:`ImpositionResult` on its own sheet.
        sheets_needed: Sheets for this page at the batch quantity
            (one set when no quantity was given), or None when the
            page does not fit.
    """

    label: str
    result: ImpositionResult
    sheets_needed: object  # int or None

    @property
    def copies_per_sheet(self):
        return self.result.copies_per_sheet

    @property
    def spare_copies(self):
        """Extra copies if every sheet is printed full, or None.

        ``sheets_needed * copies_per_sheet - quantity``: at 101 sets
        two-up, 51 sheets hold 102 copies, so 1 spare. Zero when the
        quantity divides evenly. None when the page does not fit (or
        no quantity is known). A shop can keep the spares as an extra
        set or leave the last slots blank.
        """
        quantity = self.result.quantity
        if self.sheets_needed is None or not self.copies_per_sheet \
                or quantity is None:
            return None
        return self.sheets_needed * self.copies_per_sheet - quantity


@dataclass(frozen=True)
class BatchImpositionResult:
    """Result of :func:`impose_batch` (repeat-each-page).

    Attributes:
        page_results: Tuple of :class:`BatchPageResult`, in page order.
        total_sheets: Sheets for the whole job at ``quantity`` sets
            (one set when quantity is None), or None when any page
            does not fit.
        sheets_for_one_set: Sheets to print one complete set on its
            own (each page on its own sheet, so one sheet per page),
            or None when any page does not fit. This is not the
            amortised sheets-per-set at ``quantity`` — at 101 sets
            two-up the job is 102 sheets with spares, not 2 per set.
        quantity: Complete sets requested, or None.
        waste_percent: Full-sheet trim waste (sheet area not covered
            by trim boxes on a full sheet), weighted by sheets used
            per page, 0–100. It does not count spare copies on the
            last sheet; see ``spare_copies``.
        fits: True when every page fits on the sheet.
    """

    page_results: tuple
    total_sheets: object  # int or None
    sheets_for_one_set: object  # int or None
    quantity: object  # int or None
    waste_percent: float
    fits: bool

    @property
    def spare_copies(self):
        """Spare copies per page label if printed full.

        Dict of label → spare count for every page (0 when the
        quantity divides evenly by copies per sheet), or None when
        any page does not fit. With no quantity, counts describe
        one set.
        """
        if not self.fits:
            return None
        return {p.label: p.spare_copies for p in self.page_results}

    @property
    def total_spare_copies(self):
        """Total spare copies across all pages, or None if no fit."""
        spares = self.spare_copies
        return None if spares is None else sum(spares.values())

    def _spare_text(self):
        spares = [(p.label, p.spare_copies) for p in self.page_results
                  if p.spare_copies]
        if not spares:
            return "no spare copies"
        parts = [f"{count} spare {label}" for label, count in spares]
        if len(parts) == 1:
            joined = parts[0]
        elif len(parts) == 2:
            joined = f"{parts[0]} and {parts[1]}"
        else:
            joined = ", ".join(parts[:-1]) + f" and {parts[-1]}"
        return f"{joined} if printed full"

    def summary(self):
        """Human-readable multi-line summary, e.g. for CLI output.

        The closing line states sets, total sheets, spare copies
        (when the quantity does not divide evenly) and full-sheet
        trim waste, e.g. ``101 sets · 102 sheets total · 1 spare
        Puzzle and 1 spare Answers if printed full · full-sheet
        trim waste 0.0%``.
        """
        lines = []
        for page in self.page_results:
            r = page.result
            if r.copies_per_sheet:
                line = (
                    f"{page.label}: {r.copies_per_sheet} copies/sheet "
                    f"({r.columns} × {r.rows}"
                    f"{', rotated' if r.rotated else ''}), "
                    f"trim waste {r.waste_percent:.1f}%"
                )
                if page.sheets_needed is not None:
                    noun = "sheet" if page.sheets_needed == 1 else "sheets"
                    line += f", {page.sheets_needed} {noun}"
                if page.spare_copies:
                    noun = "copy" if page.spare_copies == 1 else "copies"
                    line += (
                        f", {page.spare_copies} spare {noun} "
                        "if printed full"
                    )
            else:
                line = (
                    f"{page.label}: does not fit "
                    f"(overshoots by {r.shortfall_points:g} pt)"
                )
            lines.append(line)
        if self.fits:
            sets = self.quantity if self.quantity is not None else 1
            set_noun = "set" if sets == 1 else "sets"
            sheet_noun = "sheet" if self.total_sheets == 1 else "sheets"
            lines.append(
                f"{sets} {set_noun} · {self.total_sheets} {sheet_noun} "
                f"total · {self._spare_text()} · "
                f"full-sheet trim waste {self.waste_percent:.1f}%"
            )
        else:
            lines.append("Batch does not fit: at least one page is too large.")
        return "\n".join(lines)


def _split_label(item, index):
    """Return (label, spec) for a batch page item.

    A ``(label, spec)`` pair has a string first element and a spec
    that is not a bare number: ``("Puzzle", "Letter")``,
    ``("Puzzle", (612, 792))``. A plain ``(width, height)`` size has
    numbers (or Dimensions) first, so the two never collide.
    """
    if isinstance(item, (tuple, list)) and len(item) == 2 \
            and isinstance(item[0], str) \
            and not isinstance(item[1], (int, float)):
        label, spec = item
        if not label.strip():
            raise ValueError("page label cannot be empty")
        return label, spec
    return f"Page {index}", item


def impose_batch(
    pages,
    sheet,
    margin=0,
    bleed=0,
    gutter=0,
    quantity=None,
    allow_rotation=True,
    grain=None,
    unit="mm",
    sheet_orientation=None,
    repeat_each=True,
):
    """Impose a multi-page document, repeating each page on its own sheet.

    Each page gets its own sheet layout: page 1 repeated to fill
    sheet 1, page 2 repeated to fill sheet 2, and so on. Pages never
    share a sheet, which matters when content must stay separate —
    a puzzle page and its answer key, for example, where a plain
    two-up pairing would give the answers away.

    Args:
        pages: Sequence of page specs, each as accepted by
            :func:`impose` (name, Size, or (width, height) tuple), or
            a ``(label, spec)`` pair such as ``("Puzzle", "Letter")``
            or ``("Answers", (612, 792))``. Unlabelled pages are
            named ``"Page 1"``, ``"Page 2"``, ... Labels must be
            unique (after stripping whitespace), including against
            the automatic ``"Page N"`` names, because results such
            as ``spare_copies`` are keyed by label.
        sheet: Sheet size, as in :func:`impose`.
        margin, bleed, gutter, allow_rotation, grain, unit,
            sheet_orientation: As in :func:`impose`, applied to
            every page.
        quantity: Number of complete sets wanted. Each page needs
            ``quantity`` copies, so its sheets are
            ``ceil(quantity / copies_per_sheet)``. When None, sheet
            counts describe one set.
        repeat_each: Only True is supported. Collation layouts
            (pages sequenced across shared sheets) are not
            implemented; False raises ValueError rather than guessing
            at semantics.

    Returns:
        A :class:`BatchImpositionResult`. When a page does not fit,
        ``fits`` is False and sheet totals are None; the page's
        ``result.shortfall_points`` says by how much it overshoots.

    Raises:
        TypeError: For wrong argument types.
        ValueError: For empty pages, duplicate page labels,
            invalid quantity, or ``repeat_each=False``.
        KeyError: For an unknown paper-size name.

    Example:
        >>> batch = impose_batch(
        ...     [("Puzzle", "Letter"), ("Answers", "Letter")],
        ...     "Tabloid", sheet_orientation="landscape", quantity=100)
        >>> batch.total_sheets
        100
        >>> [p.sheets_needed for p in batch.page_results]
        [50, 50]
    """
    if repeat_each is not True:
        raise ValueError(
            "only repeat_each=True is supported: each page is repeated "
            "on its own sheet. Collation (pages sequenced across shared "
            "sheets) is not implemented."
        )
    if isinstance(pages, (str, Size)) or not hasattr(pages, "__iter__"):
        raise TypeError(
            "pages must be a sequence of page specs, "
            f"got {type(pages).__name__!r}"
        )
    items = list(pages)
    if not items:
        raise ValueError("pages cannot be empty")
    if quantity is not None:
        if isinstance(quantity, bool) or not isinstance(quantity, int):
            raise TypeError(
                f"quantity must be an integer, got {type(quantity).__name__!r}"
            )
        if quantity <= 0:
            raise ValueError(f"quantity must be positive, got {quantity}")

    # Labels key per-page results (spare_copies), so duplicates
    # would silently overwrite each other. Reject them up front,
    # including an explicit label colliding with an automatic
    # "Page N" name. Comparison ignores surrounding whitespace.
    labelled = [_split_label(item, index)
                for index, item in enumerate(items, start=1)]
    seen = set()
    for label, _spec in labelled:
        key = label.strip()
        if key in seen:
            raise ValueError(
                f"duplicate page label {key!r}: page labels must be "
                "unique, give each page its own label"
            )
        seen.add(key)

    sets = quantity if quantity is not None else 1
    page_results = []
    for label, spec in labelled:
        result = impose(
            spec,
            sheet,
            margin=margin,
            bleed=bleed,
            gutter=gutter,
            quantity=sets,
            allow_rotation=allow_rotation,
            grain=grain,
            unit=unit,
            sheet_orientation=sheet_orientation,
        )
        page_results.append(
            BatchPageResult(
                label=label, result=result, sheets_needed=result.sheets_needed
            )
        )

    fits = all(p.result.copies_per_sheet > 0 for p in page_results)
    if fits:
        sheets_for_one_set = len(page_results)
        total_sheets = sum(p.sheets_needed for p in page_results)
        weights = [p.sheets_needed for p in page_results]
    else:
        sheets_for_one_set = None
        total_sheets = None
        weights = [1] * len(page_results)

    # Sheet area is the same for every page, so weighting by sheets
    # used is weighting by sheet area.
    total_weight = sum(weights)
    waste = sum(
        w * p.result.waste_percent for w, p in zip(weights, page_results)
    ) / total_weight

    return BatchImpositionResult(
        page_results=tuple(page_results),
        total_sheets=total_sheets,
        sheets_for_one_set=sheets_for_one_set,
        quantity=quantity,
        waste_percent=waste,
        fits=fits,
    )


# ---------------------------------------------------------------------------
# SVG layout preview
# ---------------------------------------------------------------------------

def imposition_svg(result_or_page, sheet=None, title=None, **impose_kwargs):
    """Render an imposition layout as an SVG string, true millimetre scale.

    Accepts either an :class:`ImpositionResult` or the same arguments
    as :func:`impose`::

        svg = imposition_svg(result)
        svg = imposition_svg("Letter", "Tabloid",
                             sheet_orientation="landscape")

    Draws the sheet, the margin border (dashed), each placed copy with
    its bleed outline when bleed is set, copy labels, and a summary
    line. ``title`` overrides the heading text.
    """
    if isinstance(result_or_page, ImpositionResult):
        if sheet is not None or impose_kwargs:
            raise TypeError(
                "pass either an ImpositionResult or impose() arguments, not both"
            )
        result = result_or_page
    else:
        if sheet is None:
            raise TypeError("imposition_svg(page, sheet, ...) needs a sheet")
        result = impose(result_or_page, sheet, **impose_kwargs)

    sheet_w = result.sheet_size.width.mm
    sheet_h = result.sheet_size.height.mm
    margin_mm = result.margin.mm
    bleed_mm = result.bleed.mm
    page_w = result.page_size.width.mm
    page_h = result.page_size.height.mm

    canvas_margin = 28.0
    m = canvas_margin
    canvas_w = sheet_w + 2 * m
    canvas_h = sheet_h + 2 * m + 14

    def fmt(v):
        return f"{v:.3f}".rstrip("0").rstrip(".")

    heading = title if title is not None else (
        f"Imposition — {result.copies_per_sheet} copies "
        f"({result.columns} × {result.rows})"
        f"{', rotated' if result.rotated else ''}"
    )
    summary = (
        f"Page {result.page_size.format('mm')} on sheet "
        f"{result.sheet_size.format('mm')} · waste {result.waste_percent:.1f}%"
    )
    if result.sheets_needed is not None:
        summary += f" · {result.sheets_needed} sheets for {result.quantity}"

    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" '
        f'width="{fmt(canvas_w)}mm" height="{fmt(canvas_h)}mm" '
        f'viewBox="0 0 {fmt(canvas_w)} {fmt(canvas_h)}" '
        f'font-family="Helvetica, Arial, sans-serif">',
        f"<title>{escape(heading)} (pkgprint)</title>",
        '<rect x="0" y="0" width="100%" height="100%" fill="#ffffff"/>',
        f'<text x="{m}" y="{m - 12}" font-size="13" font-weight="bold" '
        f'fill="#111827">{escape(heading)}</text>',
        f'<text x="{m}" y="{m - 1}" font-size="8.5" fill="#6b7280">'
        f"{escape(summary)}</text>",
        f'<g transform="translate({m},{m + 6})">',
        # Sheet
        f'<rect class="sheet" x="0" y="0" width="{fmt(sheet_w)}" '
        f'height="{fmt(sheet_h)}" fill="#f9fafb" stroke="#111827" '
        f'stroke-width="0.7"><title>Sheet {fmt(sheet_w)}×{fmt(sheet_h)} mm</title></rect>',
    ]

    if margin_mm > 0:
        parts.append(
            f'<rect class="margin" x="{fmt(margin_mm)}" y="{fmt(margin_mm)}" '
            f'width="{fmt(sheet_w - 2 * margin_mm)}" '
            f'height="{fmt(sheet_h - 2 * margin_mm)}" fill="none" '
            f'stroke="#9ca3af" stroke-width="0.4" stroke-dasharray="4 2">'
            f"<title>Margin {fmt(margin_mm)} mm</title></rect>"
        )

    for index, (x_d, y_d) in enumerate(result.positions, start=1):
        x, y = x_d.mm, y_d.mm
        if bleed_mm > 0:
            parts.append(
                f'<rect class="bleed" x="{fmt(x - bleed_mm)}" '
                f'y="{fmt(y - bleed_mm)}" width="{fmt(page_w + 2 * bleed_mm)}" '
                f'height="{fmt(page_h + 2 * bleed_mm)}" fill="none" '
                f'stroke="#e11d9e" stroke-width="0.4" stroke-dasharray="4 2"/>'
            )
        parts.append(
            f'<rect class="copy" x="{fmt(x)}" y="{fmt(y)}" '
            f'width="{fmt(page_w)}" height="{fmt(page_h)}" fill="#eef4ff" '
            f'stroke="#2563eb" stroke-width="0.6">'
            f"<title>Copy {index}: {fmt(page_w)}×{fmt(page_h)} mm at "
            f"({fmt(x)}, {fmt(y)})</title></rect>"
        )
        if page_w >= 24 and page_h >= 13:
            parts.append(
                f'<text x="{fmt(x + page_w / 2)}" y="{fmt(y + page_h / 2)}" '
                f'font-size="8.5" fill="#1f2937" text-anchor="middle">'
                f"Copy {index}</text>"
            )

    if result.copies_per_sheet == 0:
        parts.append(
            f'<text x="{fmt(sheet_w / 2)}" y="{fmt(sheet_h / 2)}" font-size="11" '
            f'font-weight="bold" fill="#b91c1c" text-anchor="middle">'
            f"Page does not fit on this sheet</text>"
        )

    # Overall dimension annotations
    dim_y = sheet_h + 12
    parts += [
        f'<line x1="0" y1="{fmt(dim_y)}" x2="{fmt(sheet_w)}" y2="{fmt(dim_y)}" '
        f'stroke="#374151" stroke-width="0.5"/>',
        f'<text x="{fmt(sheet_w / 2)}" y="{fmt(dim_y + 10)}" font-size="9" '
        f'fill="#374151" text-anchor="middle">{fmt(sheet_w)} mm</text>',
        f'<line x1="-12" y1="0" x2="-12" y2="{fmt(sheet_h)}" '
        f'stroke="#374151" stroke-width="0.5"/>',
        f'<text x="-16" y="{fmt(sheet_h / 2)}" font-size="9" fill="#374151" '
        f'text-anchor="middle" transform="rotate(-90 -16 {fmt(sheet_h / 2)})">'
        f"{fmt(sheet_h)} mm</text>",
        "</g>",
        "</svg>",
        "",
    ]
    return "\n".join(parts)
