"""
dimensions.py — Exact print dimensions that never round mid-calculation.

The rest of pkgprint works in rounded millimetres, which is fine for
display but wrong for fit calculations. US Letter is 215.9 mm wide;
``paper_size("Letter")`` returns 216 mm, and doubling that makes two
Letter pages look 0.2 mm too wide for a landscape Tabloid sheet
(431.8 mm) that they fit exactly.

:class:`Dimension` stores its value internally as an exact
:class:`fractions.Fraction` of PostScript points (1 pt = 1/72 inch,
1 inch = 25.4 mm exactly). Arithmetic and comparisons are exact;
rounding happens only when you ask for a display string via
:meth:`Dimension.format`.

Example:
    >>> letter = paper_dimensions("Letter")
    >>> letter.width.mm
    215.9
    >>> letter.width * 2 == paper_dimensions("Tabloid").height
    True
"""

from __future__ import annotations

from decimal import Decimal
from fractions import Fraction

__all__ = ["Dimension", "Size", "paper_dimensions"]

# Exact conversion constants.
_POINTS_PER_INCH = Fraction(72)
_MM_PER_INCH = Fraction(254, 10)  # 25.4 mm, exact by definition
_POINTS_PER_MM = _POINTS_PER_INCH / _MM_PER_INCH  # 360/127

_UNIT_ALIASES = {
    "pt": "pt",
    "point": "pt",
    "points": "pt",
    "mm": "mm",
    "millimetre": "mm",
    "millimetres": "mm",
    "millimeter": "mm",
    "millimeters": "mm",
    "cm": "cm",
    "centimetre": "cm",
    "centimetres": "cm",
    "centimeter": "cm",
    "centimeters": "cm",
    "in": "in",
    "inch": "in",
    "inches": "in",
}

# Points per one unit, exact.
_POINTS_PER_UNIT = {
    "pt": Fraction(1),
    "mm": _POINTS_PER_MM,
    "cm": _POINTS_PER_MM * 10,
    "in": _POINTS_PER_INCH,
}


def _normalise_unit(unit):
    if not isinstance(unit, str):
        raise TypeError(f"unit must be a string, got {type(unit).__name__!r}")
    key = unit.strip().lower()
    if key not in _UNIT_ALIASES:
        raise ValueError(
            f"Unknown unit {unit!r}. Supported units: 'pt', 'mm', 'cm', 'in'."
        )
    return _UNIT_ALIASES[key]


def _to_fraction(value, name="value"):
    """Convert a number to an exact Fraction.

    Floats and Decimals are converted through their decimal string form,
    so ``8.5`` means exactly 17/2 and ``215.9`` means exactly 2159/10 —
    the value the caller wrote, not the binary float approximation.
    """
    if isinstance(value, bool):
        raise TypeError(f"{name} must be a number, got bool")
    if isinstance(value, Fraction):
        return value
    if isinstance(value, int):
        return Fraction(value)
    if isinstance(value, (float, Decimal)):
        return Fraction(str(value))
    if isinstance(value, str):
        try:
            return Fraction(value.strip())
        except (ValueError, ZeroDivisionError):
            raise ValueError(f"{name} is not a valid number: {value!r}") from None
    raise TypeError(f"{name} must be a number, got {type(value).__name__!r}")


class Dimension:
    """An exact length, stored as a Fraction of PostScript points.

    Construct with :meth:`from_points`, :meth:`from_mm`,
    :meth:`from_cm` or :meth:`from_inches`. ``Dimension(value)`` is
    shorthand for ``Dimension.from_points(value)``.

    Arithmetic: ``+``/``-`` between Dimensions, ``*``/``/`` by a scalar,
    and ``Dimension / Dimension`` returning the exact ratio as a
    Fraction. Comparisons between Dimensions are exact.
    """

    __slots__ = ("_points",)

    def __init__(self, points=0):
        self._points = _to_fraction(points, "points")

    # -- constructors ---------------------------------------------------
    @classmethod
    def from_points(cls, value):
        """Create a Dimension from PostScript points (1/72 inch)."""
        return cls(_to_fraction(value, "points"))

    @classmethod
    def from_mm(cls, value):
        """Create a Dimension from millimetres."""
        return cls(_to_fraction(value, "mm") * _POINTS_PER_MM)

    @classmethod
    def from_cm(cls, value):
        """Create a Dimension from centimetres."""
        return cls(_to_fraction(value, "cm") * _POINTS_PER_MM * 10)

    @classmethod
    def from_inches(cls, value):
        """Create a Dimension from inches."""
        return cls(_to_fraction(value, "inches") * _POINTS_PER_INCH)

    @classmethod
    def from_unit(cls, value, unit):
        """Create a Dimension from *value* in *unit* ('pt','mm','cm','in')."""
        return cls(_to_fraction(value, "value") * _POINTS_PER_UNIT[_normalise_unit(unit)])

    # -- exact values ---------------------------------------------------
    @property
    def exact_points(self):
        """The exact value in points, as a Fraction."""
        return self._points

    @property
    def exact_mm(self):
        """The exact value in millimetres, as a Fraction."""
        return self._points / _POINTS_PER_MM

    @property
    def exact_inches(self):
        """The exact value in inches, as a Fraction."""
        return self._points / _POINTS_PER_INCH

    # -- float values (for display / interop) ----------------------------
    @property
    def points(self):
        """Value in points as a float."""
        return float(self._points)

    @property
    def mm(self):
        """Value in millimetres as a float."""
        return float(self.exact_mm)

    @property
    def cm(self):
        """Value in centimetres as a float."""
        return float(self.exact_mm) / 10.0

    @property
    def inches(self):
        """Value in inches as a float."""
        return float(self.exact_inches)

    def to(self, unit):
        """Return the value in *unit* as a float."""
        return float(self._points / _POINTS_PER_UNIT[_normalise_unit(unit)])

    def format(self, unit="mm", decimals=1):
        """Display string rounded to *decimals* places, e.g. ``"215.9 mm"``.

        This is the only place rounding happens; the stored value is
        never changed.
        """
        unit = _normalise_unit(unit)
        if isinstance(decimals, bool) or not isinstance(decimals, int):
            raise TypeError("decimals must be an integer")
        if decimals < 0:
            raise ValueError(f"decimals cannot be negative, got {decimals}")
        return f"{self.to(unit):.{decimals}f} {unit}"

    # -- arithmetic ------------------------------------------------------
    def __add__(self, other):
        if isinstance(other, Dimension):
            return Dimension(self._points + other._points)
        return NotImplemented

    def __sub__(self, other):
        if isinstance(other, Dimension):
            return Dimension(self._points - other._points)
        return NotImplemented

    def __neg__(self):
        return Dimension(-self._points)

    def __pos__(self):
        return Dimension(self._points)

    def __abs__(self):
        return Dimension(abs(self._points))

    def __mul__(self, scalar):
        if isinstance(scalar, Dimension):
            return NotImplemented
        return Dimension(self._points * _to_fraction(scalar, "scalar"))

    __rmul__ = __mul__

    def __truediv__(self, other):
        if isinstance(other, Dimension):
            if other._points == 0:
                raise ZeroDivisionError("division by a zero Dimension")
            return self._points / other._points
        divisor = _to_fraction(other, "scalar")
        if divisor == 0:
            raise ZeroDivisionError("division of Dimension by zero")
        return Dimension(self._points / divisor)

    # -- comparison ------------------------------------------------------
    def __eq__(self, other):
        if isinstance(other, Dimension):
            return self._points == other._points
        return NotImplemented

    def __lt__(self, other):
        if isinstance(other, Dimension):
            return self._points < other._points
        return NotImplemented

    def __le__(self, other):
        if isinstance(other, Dimension):
            return self._points <= other._points
        return NotImplemented

    def __gt__(self, other):
        if isinstance(other, Dimension):
            return self._points > other._points
        return NotImplemented

    def __ge__(self, other):
        if isinstance(other, Dimension):
            return self._points >= other._points
        return NotImplemented

    def __hash__(self):
        return hash(self._points)

    def __bool__(self):
        return self._points != 0

    def __repr__(self):
        return f"Dimension.from_points({self._points!s})"

    def __str__(self):
        return self.format("mm", 1)


class Size:
    """A width × height pair of exact Dimensions.

    Example:
        >>> Size.from_inches(8.5, 11).rotated().width.inches
        11.0
    """

    __slots__ = ("width", "height")

    def __init__(self, width, height):
        if not isinstance(width, Dimension):
            raise TypeError(
                f"width must be a Dimension, got {type(width).__name__!r}; "
                "use Size.from_mm/from_inches/from_points for numbers"
            )
        if not isinstance(height, Dimension):
            raise TypeError(
                f"height must be a Dimension, got {type(height).__name__!r}; "
                "use Size.from_mm/from_inches/from_points for numbers"
            )
        self.width = width
        self.height = height

    @classmethod
    def from_points(cls, width, height):
        """Create a Size from width/height in points."""
        return cls(Dimension.from_points(width), Dimension.from_points(height))

    @classmethod
    def from_mm(cls, width, height):
        """Create a Size from width/height in millimetres."""
        return cls(Dimension.from_mm(width), Dimension.from_mm(height))

    @classmethod
    def from_cm(cls, width, height):
        """Create a Size from width/height in centimetres."""
        return cls(Dimension.from_cm(width), Dimension.from_cm(height))

    @classmethod
    def from_inches(cls, width, height):
        """Create a Size from width/height in inches."""
        return cls(Dimension.from_inches(width), Dimension.from_inches(height))

    @classmethod
    def from_unit(cls, width, height, unit):
        """Create a Size from width/height in *unit* ('pt','mm','cm','in')."""
        return cls(
            Dimension.from_unit(width, unit), Dimension.from_unit(height, unit)
        )

    def rotated(self):
        """Return the size with width and height swapped (90° rotation)."""
        return Size(self.height, self.width)

    @property
    def is_landscape(self):
        """True when width exceeds height."""
        return self.width > self.height

    @property
    def is_square(self):
        """True when width equals height exactly."""
        return self.width == self.height

    @property
    def area(self):
        """Exact area in square points, as a Fraction."""
        return self.width.exact_points * self.height.exact_points

    def format(self, unit="mm", decimals=1):
        """Display string such as ``"215.9 × 279.4 mm"`` (rounded)."""
        unit = _normalise_unit(unit)
        return (
            f"{self.width.to(unit):.{decimals}f} × "
            f"{self.height.to(unit):.{decimals}f} {unit}"
        )

    def __iter__(self):
        yield self.width
        yield self.height

    def __eq__(self, other):
        if isinstance(other, Size):
            return self.width == other.width and self.height == other.height
        return NotImplemented

    def __hash__(self):
        return hash((self.width, self.height))

    def __repr__(self):
        return f"Size({self.width!r}, {self.height!r})"

    def __str__(self):
        return self.format("mm", 1)


# ---------------------------------------------------------------------------
# Exact standard sizes.
#
# US/ANSI sizes are defined in inches, so they are stored exactly in
# inches (Letter 8.5×11 in = 612×792 pt). ISO A/B/C sizes are defined
# in millimetres by ISO 216 with the standard rounded values
# (A4 210×297 mm), and those values ARE the standard.
# ---------------------------------------------------------------------------

def _inches(w, h):
    return Size.from_inches(w, h)


def _mm(w, h):
    return Size.from_mm(w, h)


_EXACT_SIZES = {
    # ISO A-series (mm, ISO 216)
    "A0": _mm(841, 1189),
    "A1": _mm(594, 841),
    "A2": _mm(420, 594),
    "A3": _mm(297, 420),
    "A4": _mm(210, 297),
    "A5": _mm(148, 210),
    "A6": _mm(105, 148),
    "A7": _mm(74, 105),
    "A8": _mm(52, 74),
    # ISO B-series (mm, ISO 216)
    "B0": _mm(1000, 1414),
    "B1": _mm(707, 1000),
    "B2": _mm(500, 707),
    "B3": _mm(353, 500),
    "B4": _mm(250, 353),
    "B5": _mm(176, 250),
    "B6": _mm(125, 176),
    # ISO C-series envelopes (mm, ISO 216)
    "C4": _mm(229, 324),
    "C5": _mm(162, 229),
    "C6": _mm(114, 162),
    # US / ANSI sizes (exact inches, ANSI/ASME Y14.1)
    "Letter": _inches("8.5", 11),
    "Legal": _inches("8.5", 14),
    "Tabloid": _inches(11, 17),
    "Executive": _inches("7.25", "10.5"),
    "ANSI A": _inches("8.5", 11),
    "ANSI B": _inches(11, 17),
    "ANSI C": _inches(17, 22),
    "ANSI D": _inches(22, 34),
    "ANSI E": _inches(34, 44),
    # Business cards
    "Business Card ISO": _mm(85, 55),
    "Business Card US": _inches("3.5", 2),
    # Postcard / square (mm)
    "Postcard": _mm(148, 105),
    "Square Small": _mm(130, 130),
    "Square Large": _mm(210, 210),
}


def paper_dimensions(name):
    """Return the exact :class:`Size` for a named standard paper size.

    Unlike :func:`pkgprint.paper_size`, which returns rounded whole
    millimetres for display, this returns exact Dimensions: US sizes
    are exact in inches (Letter is 612 × 792 pt, 215.9 mm wide), ISO
    sizes are exact in the standard ISO 216 millimetre values.

    Lookup is case-insensitive and ignores surrounding whitespace.
    Portrait orientation; call ``.rotated()`` for landscape.

    Raises:
        TypeError: If *name* is not a string.
        KeyError: If *name* is not a recognised paper size.

    Example:
        >>> paper_dimensions("Letter").width.points
        612.0
        >>> paper_dimensions("A4").width.mm
        210.0
    """
    if not isinstance(name, str):
        raise TypeError(f"name must be a string, got {type(name).__name__!r}")
    normalised = name.strip().lower()
    for key, size in _EXACT_SIZES.items():
        if key.lower() == normalised:
            return size
    available = ", ".join(sorted(_EXACT_SIZES))
    raise KeyError(
        f"Unknown paper size {name!r}. "
        f"Call list_paper_sizes() to see all options.\nAvailable: {available}"
    )
