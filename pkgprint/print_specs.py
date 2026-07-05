"""
print_specs.py — Print production math: bleed, safe margin, and trim size.

All dimensions are in millimetres (mm).

Terminology:
  - Bleed:       Extra artwork beyond the trim edge, cut away during finishing.
                 Ensures colour/image reaches the physical edge with no white gaps.
                 Industry default: 3 mm on each side (ISO / offset litho).
  - Trim size:   The finished dimensions after cutting.
  - Safe margin: Inner padding inside the trim where critical content should stay,
                 to avoid it being accidentally cut or visually too close to the edge.
                 Typical recommendation: 3–5 mm inside the trim line.

Reference: FOGRA / ISO 12647-2 for offset print bleed conventions.
"""

from __future__ import annotations


def _validate_dimension(value: float, name: str) -> None:
    """Raise TypeError/ValueError for invalid dimension values."""
    if not isinstance(value, (int, float)):
        raise TypeError(f"{name!r} must be a number, got {type(value).__name__!r}")
    if value <= 0:
        raise ValueError(f"{name!r} must be positive, got {value}")


def _validate_offset(value: float, name: str) -> None:
    """Raise TypeError/ValueError for invalid offset/margin values."""
    if not isinstance(value, (int, float)):
        raise TypeError(f"{name!r} must be a number, got {type(value).__name__!r}")
    if value < 0:
        raise ValueError(f"{name!r} cannot be negative, got {value}")


def add_bleed(
    width: float,
    height: float,
    bleed_mm: float = 3.0,
) -> tuple[float, float]:
    """Return artwork dimensions with bleed added to all four sides.

    Bleed is added symmetrically: ``bleed_mm`` is added to **each** side,
    so the total increase per axis is ``2 × bleed_mm``.

    Args:
        width:    Trim width in mm (must be positive).
        height:   Trim height in mm (must be positive).
        bleed_mm: Bleed amount per side in mm. Default is 3 mm (industry standard).

    Returns:
        Tuple of (bleed_width, bleed_height) in mm.

    Raises:
        TypeError:  If any argument is not numeric.
        ValueError: If *width* or *height* is not positive, or *bleed_mm* is negative.

    Example:
        >>> add_bleed(89, 51)            # business card with 3 mm bleed
        (95, 57)
        >>> add_bleed(210, 297, bleed_mm=5)  # A4 with 5 mm bleed
        (220, 307)
        >>> add_bleed(210, 297, bleed_mm=0)  # no bleed
        (210, 297)
    """
    _validate_dimension(width, "width")
    _validate_dimension(height, "height")
    _validate_offset(bleed_mm, "bleed_mm")

    bleed_width = width + 2 * bleed_mm
    bleed_height = height + 2 * bleed_mm
    # Return int if values are whole numbers, otherwise float
    bleed_width = int(bleed_width) if bleed_width == int(bleed_width) else bleed_width
    bleed_height = int(bleed_height) if bleed_height == int(bleed_height) else bleed_height
    return (bleed_width, bleed_height)


def safe_margin(
    width: float,
    height: float,
    margin_mm: float = 5.0,
) -> tuple[float, float]:
    """Return the safe content area after subtracting margins from all sides.

    The safe area is the inner region where critical content (text, logos)
    should be placed.  ``margin_mm`` is subtracted from **each** side, so the
    total reduction per axis is ``2 × margin_mm``.

    Args:
        width:     Trim width in mm (must be positive).
        height:    Trim height in mm (must be positive).
        margin_mm: Margin per side in mm. Default is 5 mm.

    Returns:
        Tuple of (safe_width, safe_height) in mm.

    Raises:
        TypeError:  If any argument is not numeric.
        ValueError: If *width* or *height* is not positive, *margin_mm* is
                    negative, or the margin exceeds half the dimension.

    Example:
        >>> safe_margin(210, 297)              # A4 with 5 mm margins
        (200, 287)
        >>> safe_margin(89, 51, margin_mm=3)   # business card with 3 mm margins
        (83, 45)
    """
    _validate_dimension(width, "width")
    _validate_dimension(height, "height")
    _validate_offset(margin_mm, "margin_mm")

    safe_w = width - 2 * margin_mm
    safe_h = height - 2 * margin_mm

    if safe_w <= 0:
        raise ValueError(
            f"margin_mm={margin_mm} is too large for width={width}: "
            f"safe width would be {safe_w} mm."
        )
    if safe_h <= 0:
        raise ValueError(
            f"margin_mm={margin_mm} is too large for height={height}: "
            f"safe height would be {safe_h} mm."
        )

    safe_w = int(safe_w) if safe_w == int(safe_w) else safe_w
    safe_h = int(safe_h) if safe_h == int(safe_h) else safe_h
    return (safe_w, safe_h)


def trim_size(
    width: float,
    height: float,
    bleed_mm: float = 3.0,
) -> tuple[float, float]:
    """Reverse-calculate trim size from artwork dimensions that include bleed.

    The inverse of :func:`add_bleed`.  Given a canvas/file size that already
    has bleed, return the final trim (finished) dimensions.

    Args:
        width:    Artwork width including bleed, in mm (must be positive).
        height:   Artwork height including bleed, in mm (must be positive).
        bleed_mm: Bleed amount per side in mm. Default is 3 mm.

    Returns:
        Tuple of (trim_width, trim_height) in mm.

    Raises:
        TypeError:  If any argument is not numeric.
        ValueError: If *width* or *height* is not positive, *bleed_mm* is
                    negative, or the bleed exceeds the available dimension.

    Example:
        >>> trim_size(95, 57)             # back-calc from business card with bleed
        (89, 51)
        >>> trim_size(220, 307, bleed_mm=5)
        (210, 297)
    """
    _validate_dimension(width, "width")
    _validate_dimension(height, "height")
    _validate_offset(bleed_mm, "bleed_mm")

    trim_w = width - 2 * bleed_mm
    trim_h = height - 2 * bleed_mm

    if trim_w <= 0:
        raise ValueError(
            f"bleed_mm={bleed_mm} is too large for width={width}: "
            f"trim width would be {trim_w} mm."
        )
    if trim_h <= 0:
        raise ValueError(
            f"bleed_mm={bleed_mm} is too large for height={height}: "
            f"trim height would be {trim_h} mm."
        )

    trim_w = int(trim_w) if trim_w == int(trim_w) else trim_w
    trim_h = int(trim_h) if trim_h == int(trim_h) else trim_h
    return (trim_w, trim_h)
