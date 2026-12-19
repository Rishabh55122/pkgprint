"""
svg_dieline.py — SVG dieline artwork generator.

Renders the flat panel layout for RSC and tuck-mailer boxes as a
production-style SVG: solid cut lines, dashed crease lines, panel
labels with dimensions, an optional bleed outline and safe-area
insets on body panels, and overall flat-size annotations.

The drawing uses real millimetre coordinates (``viewBox`` in mm and
``width``/``height`` attributes in mm), so it opens at true size in
Illustrator, Inkscape, or a browser.

IMPORTANT: like :mod:`pkgprint.dieline`, the geometry uses simplified
planning formulas (35 mm glue flap, RSC flap depth = W/2, 25 mm mailer
tuck). Confirm against your printer's template before production.
"""

from __future__ import annotations

import os
from xml.sax.saxutils import escape

from .dieline import _RSC_GLUE_FLAP_MM, _validate_dims

_TUCK_MM = 25.0
_MARGIN_MM = 28.0  # canvas margin for title / dimension labels

# (column name, width key) — widths resolved per call
_BODY_COLUMNS = ("front", "right side", "back", "left side", "glue flap")


def _layout(length, width, height, style):
    """Return (cells, flat_w, flat_h).

    Each cell is (name, x, y, w, h, kind) where kind is
    "body", "flap", or "glue". Coordinates in mm, origin top-left
    of the flat sheet.
    """
    col_widths = [length, width, length, width, _RSC_GLUE_FLAP_MM]
    col_x = []
    x = 0.0
    for w in col_widths:
        col_x.append(x)
        x += w
    flat_w = x

    cells = []
    if style == "RSC":
        flap = width / 2
        rows = [("top flap", flap), ("body", height), ("bottom flap", flap)]
        flat_h = flap + height + flap
    else:  # Mailer
        rows = [("tuck", _TUCK_MM), ("body", height), ("tuck", _TUCK_MM)]
        flat_h = _TUCK_MM + height + _TUCK_MM

    y = 0.0
    for row_idx, (row_kind, row_h) in enumerate(rows):
        for col_idx, (col_name, col_w) in enumerate(zip(_BODY_COLUMNS, col_widths)):
            cx = col_x[col_idx]
            if row_kind == "body":
                kind = "glue" if col_name == "glue flap" else "body"
                cells.append((col_name, cx, y, col_w, row_h, kind))
            elif style == "RSC":
                if col_name == "glue flap":
                    continue
                cells.append((f"{row_kind} – {col_name}", cx, y, col_w, row_h, "flap"))
            else:  # Mailer tuck flaps: top on front, bottom on back
                if row_idx == 0 and col_name == "front":
                    cells.append(("top tuck flap", cx, y, col_w, row_h, "flap"))
                elif row_idx == 2 and col_name == "back":
                    cells.append(("bottom tuck flap", cx, y, col_w, row_h, "flap"))
        y += row_h
    return cells, flat_w, flat_h


def dieline_svg(
    length: float,
    width: float,
    height: float,
    style: str = "RSC",
    output: str | None = None,
    bleed_mm: float = 0.0,
    safe_mm: float = 0.0,
) -> str:
    """Generate an SVG dieline for a box and return it as a string.

    Args:
        length: Assembled box length in mm (> 0).
        width:  Assembled box width in mm (> 0).
        height: Assembled box height in mm (> 0).
        style:  ``"RSC"`` (default) or ``"Mailer"``.
        output: Optional file path; when given, the SVG is also
                written there (UTF-8).
        bleed_mm: When > 0, draw a dashed bleed outline this many mm
                outside the flat sheet.
        safe_mm: When > 0, draw dashed safe-area insets this many mm
                inside each body panel.

    Returns:
        The SVG document as a string, in true millimetre scale.

    Raises:
        TypeError:  If a dimension is not numeric or *style* is not a str.
        ValueError: If a dimension is not positive, *style* is
                    unsupported, or bleed/safe values are negative.

    Example:
        >>> svg = dieline_svg(300, 200, 150, style="RSC", output="box.svg")
        >>> svg.startswith("<svg")
        True
    """
    _validate_dims(length, width, height)
    if not isinstance(style, str):
        raise TypeError(f"style must be a string, got {type(style).__name__!r}")
    style_norm = style.strip()
    if style_norm not in ("RSC", "Mailer"):
        raise ValueError(
            f"style {style!r} is not supported. Supported styles: ('RSC', 'Mailer')."
        )
    for name, val in (("bleed_mm", bleed_mm), ("safe_mm", safe_mm)):
        if not isinstance(val, (int, float)):
            raise TypeError(f"{name!r} must be a number, got {type(val).__name__!r}")
        if val < 0:
            raise ValueError(f"{name!r} cannot be negative, got {val}")

    cells, flat_w, flat_h = _layout(length, width, height, style_norm)
    m = _MARGIN_MM
    canvas_w = flat_w + 2 * m
    canvas_h = flat_h + 2 * m + 14  # extra room for title/legend

    def fmt(v):
        return f"{v:g}"

    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" '
        f'width="{fmt(canvas_w)}mm" height="{fmt(canvas_h)}mm" '
        f'viewBox="0 0 {fmt(canvas_w)} {fmt(canvas_h)}" '
        f'font-family="Helvetica, Arial, sans-serif">',
        f"<title>{escape(style_norm)} dieline {fmt(length)}×{fmt(width)}×{fmt(height)} mm "
        f"— flat {fmt(flat_w)}×{fmt(flat_h)} mm (pkgprint)</title>",
        '<rect x="0" y="0" width="100%" height="100%" fill="#ffffff"/>',
        # Title
        f'<text x="{m}" y="{m - 12}" font-size="13" font-weight="bold" fill="#111827">'
        f"{escape(style_norm)} dieline — {fmt(length)} × {fmt(width)} × {fmt(height)} mm</text>",
        f'<text x="{m}" y="{m - 1}" font-size="8.5" fill="#6b7280">'
        f"Flat sheet {fmt(flat_w)} × {fmt(flat_h)} mm · planning geometry, "
        f"confirm with printer before production</text>",
        f'<g transform="translate({m},{m + 6})">',
    ]

    # Bleed outline
    if bleed_mm > 0:
        parts.append(
            f'<rect x="{fmt(-bleed_mm)}" y="{fmt(-bleed_mm)}" '
            f'width="{fmt(flat_w + 2 * bleed_mm)}" height="{fmt(flat_h + 2 * bleed_mm)}" '
            f'fill="none" stroke="#e11d9e" stroke-width="0.5" stroke-dasharray="4 2">'
            f"<title>Bleed {fmt(bleed_mm)} mm</title></rect>"
        )

    fills = {"body": "#eef4ff", "flap": "#fff7e6", "glue": "#f3f4f6"}
    for name, cx, cy, cw, ch, kind in cells:
        parts.append(
            f'<rect x="{fmt(cx)}" y="{fmt(cy)}" width="{fmt(cw)}" height="{fmt(ch)}" '
            f'fill="{fills[kind]}" stroke="#111827" stroke-width="0.7">'
            f"<title>{escape(name)} {fmt(cw)}×{fmt(ch)} mm</title></rect>"
        )
        if safe_mm > 0 and kind == "body" and cw > 2 * safe_mm and ch > 2 * safe_mm:
            parts.append(
                f'<rect x="{fmt(cx + safe_mm)}" y="{fmt(cy + safe_mm)}" '
                f'width="{fmt(cw - 2 * safe_mm)}" height="{fmt(ch - 2 * safe_mm)}" '
                f'fill="none" stroke="#059669" stroke-width="0.4" stroke-dasharray="3 2"/>'
            )

    # Crease lines: internal vertical/horizontal boundaries between cells
    creases = set()
    for name, cx, cy, cw, ch, kind in cells:
        if cx > 0:
            creases.add(("v", cx, cy, cy + ch))
        if cy > 0 and kind != "glue":
            creases.add(("h", cy, cx, cx + cw))
    for orient, pos, start, end in sorted(creases):
        if orient == "v":
            parts.append(
                f'<line x1="{fmt(pos)}" y1="{fmt(start)}" x2="{fmt(pos)}" y2="{fmt(end)}" '
                f'stroke="#2563eb" stroke-width="0.6" stroke-dasharray="5 3"/>'
            )
        else:
            parts.append(
                f'<line x1="{fmt(start)}" y1="{fmt(pos)}" x2="{fmt(end)}" y2="{fmt(pos)}" '
                f'stroke="#2563eb" stroke-width="0.6" stroke-dasharray="5 3"/>'
            )

    # Panel labels
    for name, cx, cy, cw, ch, kind in cells:
        if cw < 24 or ch < 13:
            continue
        if cw < 45:  # narrow panel (glue flap): rotated label
            parts.append(
                f'<text x="{fmt(cx + cw / 2)}" y="{fmt(cy + ch / 2)}" font-size="7.5" '
                f'font-weight="bold" fill="#1f2937" text-anchor="middle" '
                f'transform="rotate(-90 {fmt(cx + cw / 2)} {fmt(cy + ch / 2)})">'
                f"{escape(name)}</text>"
            )
            continue
        label = name.replace(" – ", "\n")
        lines = label.split("\n")
        font = 8.5 if cw >= 60 else 7
        ty = cy + ch / 2 - (len(lines) - 1) * 5
        for i, line in enumerate(lines):
            weight = ' font-weight="bold"' if i == 0 else ""
            parts.append(
                f'<text x="{fmt(cx + cw / 2)}" y="{fmt(ty + i * 10)}" font-size="{font}"{weight} '
                f'fill="#1f2937" text-anchor="middle">{escape(line)}</text>'
            )
        if ch >= 30:
            parts.append(
                f'<text x="{fmt(cx + cw / 2)}" y="{fmt(cy + ch / 2 + len(lines) * 10)}" '
                f'font-size="7" fill="#6b7280" text-anchor="middle">'
                f"{fmt(cw)} × {fmt(ch)} mm</text>"
            )

    # Overall dimension annotations
    dim_y = flat_h + 12
    parts += [
        f'<line x1="0" y1="{fmt(dim_y)}" x2="{fmt(flat_w)}" y2="{fmt(dim_y)}" '
        f'stroke="#374151" stroke-width="0.5"/>',
        f'<text x="{fmt(flat_w / 2)}" y="{fmt(dim_y + 10)}" font-size="9" '
        f'fill="#374151" text-anchor="middle">{fmt(flat_w)} mm</text>',
        f'<line x1="-12" y1="0" x2="-12" y2="{fmt(flat_h)}" stroke="#374151" stroke-width="0.5"/>',
        f'<text x="-16" y="{fmt(flat_h / 2)}" font-size="9" fill="#374151" '
        f'text-anchor="middle" transform="rotate(-90 -16 {fmt(flat_h / 2)})">'
        f"{fmt(flat_h)} mm</text>",
        "</g>",
        # Legend
        f'<g font-size="8.5" fill="#374151">'
        f'<line x1="{m}" y1="{fmt(canvas_h - 8)}" x2="{m + 22}" y2="{fmt(canvas_h - 8)}" '
        f'stroke="#111827" stroke-width="0.9"/>'
        f'<text x="{m + 26}" y="{fmt(canvas_h - 5)}">Cut</text>'
        f'<line x1="{m + 62}" y1="{fmt(canvas_h - 8)}" x2="{m + 84}" y2="{fmt(canvas_h - 8)}" '
        f'stroke="#2563eb" stroke-width="0.9" stroke-dasharray="5 3"/>'
        f'<text x="{m + 88}" y="{fmt(canvas_h - 5)}">Crease</text>'
    ]
    if bleed_mm > 0:
        parts.append(
            f'<line x1="{m + 140}" y1="{fmt(canvas_h - 8)}" x2="{m + 162}" y2="{fmt(canvas_h - 8)}" '
            f'stroke="#e11d9e" stroke-width="0.9" stroke-dasharray="4 2"/>'
            f'<text x="{m + 166}" y="{fmt(canvas_h - 5)}">Bleed {fmt(bleed_mm)} mm</text>'
        )
    if safe_mm > 0:
        parts.append(
            f'<line x1="{m + 228}" y1="{fmt(canvas_h - 8)}" x2="{m + 250}" y2="{fmt(canvas_h - 8)}" '
            f'stroke="#059669" stroke-width="0.9" stroke-dasharray="3 2"/>'
            f'<text x="{m + 254}" y="{fmt(canvas_h - 5)}">Safe {fmt(safe_mm)} mm</text>'
        )
    parts += ["</g>", "</svg>", ""]

    svg = "\n".join(parts)
    if output is not None:
        with open(os.fspath(output), "w", encoding="utf-8") as fh:
            fh.write(svg)
    return svg
