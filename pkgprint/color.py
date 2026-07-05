"""
color.py — Color model conversions for print and screen workflows.

Conversion references:
  - CMYK → RGB:  standard ICC-style formula using key (K) channel.
  - RGB → CMYK:  inverse of the above (approximate, device-independent).
  - Hex ↔ RGB:   CSS hex notation, 6-digit only (with optional '#' prefix).

CMYK inputs are accepted in **both** 0–100 and 0–1 ranges and are
auto-detected: values > 1 are treated as percentage (0–100).
"""

from __future__ import annotations


def _normalise_cmyk(c: float, m: float, y: float, k: float) -> tuple[float, float, float, float]:
    """Return CMYK values normalised to the 0–1 range."""
    values = (c, m, y, k)
    if any(v > 1 for v in values):
        # Assume 0–100 percentage input
        c, m, y, k = c / 100, m / 100, y / 100, k / 100
    return c, m, y, k


def cmyk_to_rgb(c: float, m: float, y: float, k: float) -> tuple[int, int, int]:
    """Convert CMYK colour values to RGB.

    Inputs are accepted in either 0–100 (percentage) or 0–1 range.
    If any value exceeds 1, all four are treated as percentages.

    Formula (ICC standard):
        R = 255 × (1 − C) × (1 − K)
        G = 255 × (1 − M) × (1 − K)
        B = 255 × (1 − Y) × (1 − K)

    Args:
        c: Cyan   component (0–100 or 0–1).
        m: Magenta component (0–100 or 0–1).
        y: Yellow component (0–100 or 0–1).
        k: Key (Black) component (0–100 or 0–1).

    Returns:
        Tuple of (R, G, B) integers in the range 0–255.

    Raises:
        ValueError: If any normalised value falls outside 0–1.

    Example:
        >>> cmyk_to_rgb(0, 100, 100, 0)   # pure red in CMYK
        (255, 0, 0)
        >>> cmyk_to_rgb(0, 0, 0, 0)       # white
        (255, 255, 255)
        >>> cmyk_to_rgb(0, 0, 0, 100)     # black
        (0, 0, 0)
    """
    for name, val in zip(("c", "m", "y", "k"), (c, m, y, k)):
        if not isinstance(val, (int, float)):
            raise TypeError(f"{name!r} must be a number, got {type(val).__name__!r}")

    c, m, y, k = _normalise_cmyk(c, m, y, k)

    for name, val in zip(("c", "m", "y", "k"), (c, m, y, k)):
        if not (0.0 <= val <= 1.0):
            raise ValueError(f"{name!r} must be in range 0–1 (or 0–100), got {val}")

    r = round(255 * (1 - c) * (1 - k))
    g = round(255 * (1 - m) * (1 - k))
    b = round(255 * (1 - y) * (1 - k))
    return (r, g, b)


def rgb_to_cmyk(r: int, g: int, b: int) -> tuple[float, float, float, float]:
    """Convert RGB colour values to approximate CMYK.

    This is a device-independent approximation (no ICC profile).
    Output values are in the 0–100 percentage range, rounded to 2 dp.

    Formula:
        K = 1 − max(R, G, B) / 255
        C = (1 − R/255 − K) / (1 − K)   [0 when K=1]
        M = (1 − G/255 − K) / (1 − K)
        Y = (1 − B/255 − K) / (1 − K)

    Args:
        r: Red   channel (0–255).
        g: Green channel (0–255).
        b: Blue  channel (0–255).

    Returns:
        Tuple of (C, M, Y, K) floats in the range 0.0–100.0.

    Raises:
        ValueError: If any channel is outside 0–255.

    Example:
        >>> rgb_to_cmyk(255, 0, 0)    # red
        (0.0, 100.0, 100.0, 0.0)
        >>> rgb_to_cmyk(0, 0, 0)      # black
        (0.0, 0.0, 0.0, 100.0)
        >>> rgb_to_cmyk(255, 255, 255)  # white
        (0.0, 0.0, 0.0, 0.0)
    """
    for name, val in zip(("r", "g", "b"), (r, g, b)):
        if not isinstance(val, (int, float)):
            raise TypeError(f"{name!r} must be a number, got {type(val).__name__!r}")
        if not (0 <= val <= 255):
            raise ValueError(f"{name!r} must be in range 0–255, got {val}")

    r_, g_, b_ = r / 255, g / 255, b / 255
    k = 1 - max(r_, g_, b_)

    if k == 1.0:
        # Pure black — avoid division by zero
        return (0.0, 0.0, 0.0, 100.0)

    c = (1 - r_ - k) / (1 - k)
    m = (1 - g_ - k) / (1 - k)
    y = (1 - b_ - k) / (1 - k)

    return (
        round(c * 100, 2),
        round(m * 100, 2),
        round(y * 100, 2),
        round(k * 100, 2),
    )


def hex_to_rgb(hex_code: str) -> tuple[int, int, int]:
    """Convert a CSS hex colour string to an RGB tuple.

    Accepts 6-digit hex strings with or without a leading '#'.
    3-digit shorthand (e.g. ``#fff``) is also supported and expanded.

    Args:
        hex_code: Hex colour string, e.g. ``"#FF5733"`` or ``"ff5733"``.

    Returns:
        Tuple of (R, G, B) integers in the range 0–255.

    Raises:
        ValueError: If *hex_code* is not a valid 3- or 6-digit hex colour.

    Example:
        >>> hex_to_rgb("#FF5733")
        (255, 87, 51)
        >>> hex_to_rgb("ffffff")
        (255, 255, 255)
        >>> hex_to_rgb("#000")
        (0, 0, 0)
    """
    if not isinstance(hex_code, str):
        raise TypeError(f"hex_code must be a string, got {type(hex_code).__name__!r}")

    code = hex_code.strip().lstrip("#")

    if len(code) == 3:
        code = "".join(ch * 2 for ch in code)

    if len(code) != 6:
        raise ValueError(
            f"Invalid hex colour {hex_code!r}: expected 3 or 6 hex digits (with optional '#')."
        )

    try:
        r = int(code[0:2], 16)
        g = int(code[2:4], 16)
        b = int(code[4:6], 16)
    except ValueError:
        raise ValueError(f"Invalid hex colour {hex_code!r}: contains non-hex characters.")

    return (r, g, b)


def rgb_to_hex(r: int, g: int, b: int) -> str:
    """Convert RGB integers to a CSS hex colour string (uppercase, with '#').

    Args:
        r: Red   channel (0–255).
        g: Green channel (0–255).
        b: Blue  channel (0–255).

    Returns:
        Uppercase hex string, e.g. ``"#FF5733"``.

    Raises:
        ValueError: If any channel is outside 0–255.

    Example:
        >>> rgb_to_hex(255, 87, 51)
        '#FF5733'
        >>> rgb_to_hex(0, 0, 0)
        '#000000'
    """
    for name, val in zip(("r", "g", "b"), (r, g, b)):
        if not isinstance(val, (int, float)):
            raise TypeError(f"{name!r} must be a number, got {type(val).__name__!r}")
        if not (0 <= val <= 255):
            raise ValueError(f"{name!r} must be in range 0–255, got {val}")

    return "#{:02X}{:02X}{:02X}".format(int(r), int(g), int(b))
