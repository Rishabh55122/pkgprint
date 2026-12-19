"""
dieline.py — Flat panel layout calculator for common box styles.

Calculates the flat sheet dimensions and named panel sizes needed for
Regular Slotted Container (RSC) and tuck-mailer box styles, so designers
know how large their artwork canvas needs to be before work starts.

IMPORTANT — SIMPLIFIED FORMULAS:
    The formulas used here are industry-standard approximations for
    preliminary layout planning.  They do NOT account for:
      - Material thickness / caliper (adds ~1–2 mm per fold for heavy board)
      - Flute direction for corrugated (affects usable panel dimensions)
      - Tuck flap geometry (depth varies by supplier specification)
      - Glue flap width (assumed 35 mm for RSC; adjust to spec)

    For production-ready dielines, always confirm dimensions with your
    structural packaging engineer or printer's dieline template.

Styles supported in v0.2.0:
    - ``"RSC"``    – Regular Slotted Container (common shipping box)
    - ``"Mailer"`` – Simple tuck-end mailer (folding carton)

More styles (crash-lock, auto-bottom, five-panel, etc.) are planned
for a future version.

Terminology:
    L = length (longest base dimension, mm)
    W = width  (shortest base dimension, mm)
    H = height (depth of the box, mm)
"""

from __future__ import annotations

from dataclasses import dataclass


# ---------------------------------------------------------------------------
# Supported styles
# ---------------------------------------------------------------------------

_SUPPORTED_STYLES = ("RSC", "Mailer")
_RSC_GLUE_FLAP_MM = 35.0   # standard glue flap allowance; adjust to spec


# ---------------------------------------------------------------------------
# Result dataclass
# ---------------------------------------------------------------------------

@dataclass
class Panel:
    """A single named panel in a flat dieline layout."""

    name: str
    width_mm: float
    height_mm: float


# ---------------------------------------------------------------------------
# Validation helper
# ---------------------------------------------------------------------------

def _validate_dims(length: float, width: float, height: float) -> None:
    """Raise TypeError/ValueError for invalid box dimensions."""
    for name, val in (("length", length), ("width", width), ("height", height)):
        if not isinstance(val, (int, float)):
            raise TypeError(f"{name!r} must be a number, got {type(val).__name__!r}")
        if val <= 0:
            raise ValueError(f"{name!r} must be positive, got {val}")


# ---------------------------------------------------------------------------
# Public functions
# ---------------------------------------------------------------------------

def rsc_flat_size(
    length: float,
    width: float,
    height: float,
) -> tuple[float, float]:
    """Return the flat sheet size needed for a Regular Slotted Container (RSC).

    An RSC has four body panels (front, back, left, right) and four pairs of
    top/bottom flaps.  When flattened:
      - Flat width  = 2 × (L + W) + glue flap (35 mm standard)
      - Flat height = H + 2 × (W / 2)  =  H + W
                    (top flaps + body + bottom flaps; each flap = W/2)

    .. note::
        This is a simplified formula for preliminary planning.  It assumes:
        - Flap depth = W / 2 (the standard RSC assumption for square flaps).
        - Glue flap width = 35 mm (typical for corrugated; adjust to spec).
        - No material thickness correction.
        See module docstring for full caveats.

    Args:
        length: Assembled box length in mm (longest base dimension, > 0).
        width:  Assembled box width in mm (shortest base dimension, > 0).
        height: Assembled box height in mm (> 0).

    Returns:
        ``(flat_width_mm, flat_height_mm)`` as a tuple of floats, both
        rounded to 2 decimal places.

    Raises:
        TypeError:  If any argument is not a numeric type.
        ValueError: If any argument is not positive.

    Example:
        >>> rsc_flat_size(300, 200, 150)
        (1035.0, 350.0)
    """
    _validate_dims(length, width, height)
    flat_w = 2 * (length + width) + _RSC_GLUE_FLAP_MM
    flat_h = height + width          # H + W (top flaps W/2 + bottom flaps W/2)
    return round(flat_w, 2), round(flat_h, 2)


def mailer_flat_size(
    length: float,
    width: float,
    height: float,
) -> tuple[float, float]:
    """Return the flat sheet size needed for a simple tuck-end mailer box.

    A tuck mailer has four body panels and two tuck flaps (top and bottom).
    When flattened:
      - Flat width  = 2 × (L + W) + glue flap (35 mm standard)
      - Flat height = H + tuck allowance (25 mm per tuck flap, top + bottom)

    .. note::
        This is a simplified formula for preliminary planning.  Tuck flap
        depth in a real dieline is typically (L/2 − 3 mm) to (L/2 + 3 mm)
        depending on the supplier template; 25 mm is used here as a
        conservative minimum for planning purposes only.  See module docstring.

    Args:
        length: Assembled box length in mm (> 0).
        width:  Assembled box width in mm (> 0).
        height: Assembled box height in mm (> 0).

    Returns:
        ``(flat_width_mm, flat_height_mm)`` as a tuple of floats, both
        rounded to 2 decimal places.

    Raises:
        TypeError:  If any argument is not a numeric type.
        ValueError: If any argument is not positive.

    Example:
        >>> mailer_flat_size(200, 100, 50)
        (635.0, 100.0)
    """
    _RSC_TUCK_ALLOWANCE_MM = 25.0   # 25 mm per tuck flap (planning estimate)
    _validate_dims(length, width, height)
    flat_w = 2 * (length + width) + _RSC_GLUE_FLAP_MM
    flat_h = height + 2 * _RSC_TUCK_ALLOWANCE_MM
    return round(flat_w, 2), round(flat_h, 2)


def panel_layout(
    length: float,
    width: float,
    height: float,
    style: str = "RSC",
) -> list[Panel]:
    """Return a list of named panels with individual dimensions for a box style.

    Each :class:`Panel` in the returned list describes one flat panel of the
    dieline: its name (e.g. ``"front"``, ``"top flap – left"``), its width,
    and its height in mm.

    Supported styles
    ----------------
    ``"RSC"`` (Regular Slotted Container):
        - 4 body panels: front, back, left side, right side
        - 4 top flaps: one per body panel (depth = W / 2)
        - 4 bottom flaps: one per body panel (depth = W / 2)
        - 1 glue flap (35 mm wide × H mm tall)
        Total panels returned: 13

    ``"Mailer"`` (Tuck-end mailer):
        - 4 body panels: front, back, left side, right side
        - 1 top tuck flap (depth = 25 mm planning estimate)
        - 1 bottom tuck flap (depth = 25 mm planning estimate)
        - 1 glue flap (35 mm wide × H mm tall)
        Total panels returned: 7

    .. note::
        Panel dimensions do not include bleed or safe-zone margins.
        Use :func:`pkgprint.add_bleed` to add bleed allowances per panel.

    Args:
        length: Assembled box length in mm (> 0).
        width:  Assembled box width in mm (> 0).
        height: Assembled box height in mm (> 0).
        style:  Box style — ``"RSC"`` (default) or ``"Mailer"``.
                More styles planned for a future version.

    Returns:
        List of :class:`Panel` objects, each with ``.name``, ``.width_mm``,
        and ``.height_mm`` attributes.

    Raises:
        TypeError:  If any dimension argument is not numeric, or *style*
                    is not a string.
        ValueError: If any dimension is not positive, or *style* is not
                    ``"RSC"`` or ``"Mailer"``.

    Example:
        >>> panels = panel_layout(300, 200, 150, style="RSC")
        >>> len(panels)
        13
        >>> panels[0]
        Panel(name='front', width_mm=300, height_mm=150)
    """
    _validate_dims(length, width, height)
    if not isinstance(style, str):
        raise TypeError(f"style must be a string, got {type(style).__name__!r}")
    style_norm = style.strip()
    if style_norm not in _SUPPORTED_STYLES:
        raise ValueError(
            f"style {style!r} is not supported. "
            f"Supported styles: {_SUPPORTED_STYLES}. "
            f"Additional styles (crash-lock, auto-bottom, five-panel, etc.) "
            f"are planned for a future version."
        )

    flap_depth = round(width / 2, 2)
    tuck_depth = 25.0   # mm — planning estimate; see module docstring
    glue_w = _RSC_GLUE_FLAP_MM

    if style_norm == "RSC":
        panels = [
            # Body panels
            Panel("front",      length, height),
            Panel("right side", width,  height),
            Panel("back",       length, height),
            Panel("left side",  width,  height),
            # Top flaps
            Panel("top flap – front",      length, flap_depth),
            Panel("top flap – right side", width,  flap_depth),
            Panel("top flap – back",       length, flap_depth),
            Panel("top flap – left side",  width,  flap_depth),
            # Bottom flaps
            Panel("bottom flap – front",      length, flap_depth),
            Panel("bottom flap – right side", width,  flap_depth),
            Panel("bottom flap – back",       length, flap_depth),
            Panel("bottom flap – left side",  width,  flap_depth),
            # Glue flap
            Panel("glue flap", glue_w, height),
        ]
    else:  # Mailer
        panels = [
            # Body panels
            Panel("front",      length, height),
            Panel("right side", width,  height),
            Panel("back",       length, height),
            Panel("left side",  width,  height),
            # Tuck flaps
            Panel("top tuck flap",    length, tuck_depth),
            Panel("bottom tuck flap", length, tuck_depth),
            # Glue flap
            Panel("glue flap", glue_w, height),
        ]

    return panels
