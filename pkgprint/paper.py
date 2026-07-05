"""
paper.py — Standard paper and packaging box sizes.

All dimensions are in millimetres (mm).

Paper size references:
  - ISO 216 A-series: https://www.iso.org/standard/36631.html
  - ISO 216 B-series: same standard.
  - ANSI paper sizes: ANSI/ASME Y14.1
  - US common sizes (Letter, Legal, Tabloid): industry convention.

Box size references:
  - RSC (Regular Slotted Container): TAPPI T 802
  - Mailer / literature mailer: common postal sizing conventions.
"""

from __future__ import annotations

# ---------------------------------------------------------------------------
# Paper sizes (width × height) in mm — portrait orientation
# ---------------------------------------------------------------------------

_PAPER_SIZES: dict[str, tuple[int, int]] = {
    # ISO A-series
    "A0": (841, 1189),
    "A1": (594, 841),
    "A2": (420, 594),
    "A3": (297, 420),
    "A4": (210, 297),
    "A5": (148, 210),
    "A6": (105, 148),
    "A7": (74, 105),
    "A8": (52, 74),
    # ISO B-series
    "B0": (1000, 1414),
    "B1": (707, 1000),
    "B2": (500, 707),
    "B3": (353, 500),
    "B4": (250, 353),
    "B5": (176, 250),
    "B6": (125, 176),
    # ISO C-series (envelope)
    "C4": (229, 324),
    "C5": (162, 229),
    "C6": (114, 162),
    # US / ANSI sizes
    "Letter": (216, 279),
    "Legal": (216, 356),
    "Tabloid": (279, 432),
    "Executive": (184, 267),
    "ANSI A": (216, 279),
    "ANSI B": (279, 432),
    "ANSI C": (432, 559),
    "ANSI D": (559, 864),
    "ANSI E": (864, 1118),
    # Business card sizes — two regional standards exist:
    "Business Card ISO": (85, 55),  # ISO 7810 ID-1 / European standard (85×55mm)
    "Business Card US":  (89, 51),  # North American standard (3.5"×2" = 88.9×50.8mm, rounded)
    # Postcard
    "Postcard": (148, 105),
    # Square social-media-friendly
    "Square Small": (130, 130),
    "Square Large": (210, 210),
}

# ---------------------------------------------------------------------------
# Packaging / box sizes (length × width × height) in mm
# ---------------------------------------------------------------------------

_BOX_SIZES: dict[str, tuple[int, int, int]] = {
    # RSC (Regular Slotted Container) — common e-commerce shipping boxes
    "RSC Small":  (200, 150, 100),   # ~6L mailer
    "RSC Medium": (305, 229, 152),   # ~10L standard shipper
    "RSC Large":  (406, 305, 203),   # ~25L large shipper
    # Literature / document mailers
    "Mailer A4":  (320, 230, 30),    # fits A4 flat
    "Mailer A5":  (230, 160, 20),    # fits A5 flat
    # Gift / retail boxes
    "Gift Small":  (150, 100, 50),
    "Gift Medium": (220, 170, 80),
    "Gift Large":  (300, 220, 110),
    # Pizza-style tuck-top (common for cosmetics / pharma)
    "Tuck Small":  (80, 50, 20),
    "Tuck Medium": (120, 80, 35),
    "Tuck Large":  (170, 110, 50),
}


def paper_size(name: str) -> tuple[int, int]:
    """Return the (width, height) in mm for a named standard paper size.

    Lookup is **case-insensitive** and ignores leading/trailing whitespace.

    Args:
        name: Paper size name, e.g. ``"A4"``, ``"letter"``, ``"Legal"``.

    Returns:
        Tuple of (width, height) in millimetres (portrait orientation).

    Raises:
        KeyError: If *name* is not a recognised paper size.

    Example:
        >>> paper_size("A4")
        (210, 297)
        >>> paper_size("letter")
        (216, 279)
    """
    if not isinstance(name, str):
        raise TypeError(f"name must be a string, got {type(name).__name__!r}")

    # Case-insensitive lookup
    normalised = name.strip()
    for key, dims in _PAPER_SIZES.items():
        if key.lower() == normalised.lower():
            return dims

    available = ", ".join(sorted(_PAPER_SIZES))
    raise KeyError(
        f"Unknown paper size {name!r}. "
        f"Call list_paper_sizes() to see all options.\nAvailable: {available}"
    )


def list_paper_sizes() -> list[str]:
    """Return a sorted list of all supported paper size names.

    Returns:
        Alphabetically sorted list of size name strings.

    Example:
        >>> names = list_paper_sizes()
        >>> "A4" in names
        True
        >>> "Letter" in names
        True
    """
    return sorted(_PAPER_SIZES.keys())


def box_size(style: str) -> tuple[int, int, int]:
    """Return standard packaging box dimensions (L × W × H) in mm.

    Lookup is **case-insensitive** and ignores leading/trailing whitespace.

    Args:
        style: Box style name, e.g. ``"RSC Medium"``, ``"Mailer A4"``,
               ``"Gift Large"``.

    Returns:
        Tuple of (length, width, height) in millimetres.

    Raises:
        KeyError: If *style* is not a recognised box style.

    Example:
        >>> box_size("RSC Medium")
        (305, 229, 152)
        >>> box_size("mailer a4")
        (320, 230, 30)
    """
    if not isinstance(style, str):
        raise TypeError(f"style must be a string, got {type(style).__name__!r}")

    normalised = style.strip()
    for key, dims in _BOX_SIZES.items():
        if key.lower() == normalised.lower():
            return dims

    available = ", ".join(sorted(_BOX_SIZES))
    raise KeyError(
        f"Unknown box style {style!r}. "
        f"Available styles: {available}"
    )
