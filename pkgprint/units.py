"""
units.py — Measurement unit conversions for print and packaging.

Conversion references:
  - 1 inch  = 25.4 mm            (ISO 1)
  - 1 point = 1/72 inch          (PostScript / CSS pt)
  - DPI/PPI are numerically equivalent for these conversions;
    the functions are provided as semantic aliases for clarity.
"""


def mm_to_inches(mm: float) -> float:
    """Convert millimetres to inches.

    Args:
        mm: Length in millimetres.

    Returns:
        Equivalent length in inches.

    Raises:
        TypeError: If *mm* is not a numeric type.

    Example:
        >>> mm_to_inches(25.4)
        1.0
        >>> mm_to_inches(210)   # A4 width
        8.267716535433071
    """
    if not isinstance(mm, (int, float)):
        raise TypeError(f"mm must be a number, got {type(mm).__name__!r}")
    return mm / 25.4


def inches_to_mm(inches: float) -> float:
    """Convert inches to millimetres.

    Args:
        inches: Length in inches.

    Returns:
        Equivalent length in millimetres.

    Raises:
        TypeError: If *inches* is not a numeric type.

    Example:
        >>> inches_to_mm(1.0)
        25.4
        >>> inches_to_mm(8.5)   # US Letter width
        215.9
    """
    if not isinstance(inches, (int, float)):
        raise TypeError(f"inches must be a number, got {type(inches).__name__!r}")
    return inches * 25.4


def mm_to_points(mm: float) -> float:
    """Convert millimetres to typographic points (PostScript / CSS pt).

    1 pt = 1/72 inch = 25.4/72 mm ≈ 0.35278 mm

    Args:
        mm: Length in millimetres.

    Returns:
        Equivalent length in points.

    Raises:
        TypeError: If *mm* is not a numeric type.

    Example:
        >>> round(mm_to_points(25.4), 4)
        72.0
        >>> round(mm_to_points(210), 2)   # A4 width
        595.28
    """
    if not isinstance(mm, (int, float)):
        raise TypeError(f"mm must be a number, got {type(mm).__name__!r}")
    return mm * (72 / 25.4)


def points_to_mm(points: float) -> float:
    """Convert typographic points to millimetres.

    Args:
        points: Length in points (PostScript / CSS pt, 1 pt = 1/72 inch).

    Returns:
        Equivalent length in millimetres.

    Raises:
        TypeError: If *points* is not a numeric type.

    Example:
        >>> round(points_to_mm(72), 4)
        25.4
        >>> round(points_to_mm(595.28), 2)
        210.0
    """
    if not isinstance(points, (int, float)):
        raise TypeError(f"points must be a number, got {type(points).__name__!r}")
    return points * (25.4 / 72)


def dpi_to_ppi(dpi: float) -> float:
    """Convert print DPI (dots per inch) to screen PPI (pixels per inch).

    DPI and PPI share the same unit (measurements per linear inch), so this
    function is a semantic alias that returns the value unchanged.  It exists
    to make intent explicit when bridging print and screen workflows.

    Args:
        dpi: Resolution in dots per inch.

    Returns:
        Equivalent resolution in pixels per inch.

    Raises:
        TypeError:  If *dpi* is not a numeric type.
        ValueError: If *dpi* is negative.

    Example:
        >>> dpi_to_ppi(300)
        300
        >>> dpi_to_ppi(72.0)
        72.0
    """
    if not isinstance(dpi, (int, float)):
        raise TypeError(f"dpi must be a number, got {type(dpi).__name__!r}")
    if dpi < 0:
        raise ValueError(f"dpi cannot be negative, got {dpi}")
    return dpi


def ppi_to_dpi(ppi: float) -> float:
    """Convert screen PPI (pixels per inch) to print DPI (dots per inch).

    PPI and DPI share the same unit, so this function is a semantic alias
    that returns the value unchanged.  It exists to make intent explicit when
    bridging screen and print workflows.

    Args:
        ppi: Resolution in pixels per inch.

    Returns:
        Equivalent resolution in dots per inch.

    Raises:
        TypeError:  If *ppi* is not a numeric type.
        ValueError: If *ppi* is negative.

    Example:
        >>> ppi_to_dpi(96)
        96
        >>> ppi_to_dpi(144.0)
        144.0
    """
    if not isinstance(ppi, (int, float)):
        raise TypeError(f"ppi must be a number, got {type(ppi).__name__!r}")
    if ppi < 0:
        raise ValueError(f"ppi cannot be negative, got {ppi}")
    return ppi
