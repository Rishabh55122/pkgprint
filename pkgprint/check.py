"""
check.py — Print-readiness file checker.

Inspects an image file and reports whether it meets the technical
requirements for commercial print production: resolution (DPI),
colour mode (CMYK/RGB/etc.), and physical dimensions.

Dependency: Pillow (PIL) >= 9.0

Each individual check returns a :class:`CheckResult` with:
  - ``passed``        – bool
  - ``actual``        – the measured value
  - ``expected``      – the target/threshold value
  - ``message``       – human-readable diagnostic string

:func:`full_report` collects all three checks into a single
:class:`PrintReport` without raising on individual failures.
"""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from typing import Any


# ---------------------------------------------------------------------------
# Result dataclasses
# ---------------------------------------------------------------------------

@dataclass
class CheckResult:
    """Result of a single print-readiness check."""

    passed: bool
    actual: Any
    expected: Any
    message: str


@dataclass
class PrintReport:
    """Aggregated result of all print-readiness checks."""

    dpi: CheckResult
    color_mode: CheckResult
    dimensions: CheckResult
    passed: bool = field(init=False)
    summary: str = field(init=False)

    def __post_init__(self) -> None:
        self.passed = self.dpi.passed and self.color_mode.passed and self.dimensions.passed
        lines = [
            f"DPI check:        {'PASS' if self.dpi.passed else 'FAIL'} — {self.dpi.message}",
            f"Colour mode:      {'PASS' if self.color_mode.passed else 'FAIL'} — {self.color_mode.message}",
            f"Dimensions check: {'PASS' if self.dimensions.passed else 'FAIL'} — {self.dimensions.message}",
            f"Overall:          {'READY FOR PRINT' if self.passed else 'NOT PRINT-READY'}",
        ]
        self.summary = "\n".join(lines)


# ---------------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------------

def _open_image(image_path: str):
    """Open *image_path* with Pillow and return the Image object.

    Raises:
        TypeError:       If *image_path* is not a string.
        FileNotFoundError: If the file does not exist.
        ValueError:      If the file exists but is not a readable image.
    """
    if not isinstance(image_path, str):
        raise TypeError(
            f"image_path must be a string, got {type(image_path).__name__!r}"
        )
    if not os.path.exists(image_path):
        raise FileNotFoundError(
            f"Image file not found: {image_path!r}"
        )
    try:
        from PIL import Image, UnidentifiedImageError  # type: ignore
        try:
            img = Image.open(image_path)
            img.load()          # force full decode so corrupt files are caught
            return img
        except UnidentifiedImageError:
            raise ValueError(
                f"File is not a recognised image format: {image_path!r}"
            )
        except Exception as exc:
            raise ValueError(
                f"Could not read image {image_path!r}: {exc}"
            ) from exc
    except ImportError:
        raise ImportError(
            "Pillow is required for pkgprint.check. "
            "Install it with: pip install 'pkgprint[check]'"
        )


def _native_dpi(img) -> tuple[float, float]:
    """Return the (x_dpi, y_dpi) embedded in the image metadata.

    Falls back to 72 DPI (screen default) if the image carries no DPI
    information, which is the Pillow convention for images without metadata.
    """
    dpi = img.info.get("dpi")
    if dpi and dpi[0] > 0 and dpi[1] > 0:
        return float(dpi[0]), float(dpi[1])
    return 72.0, 72.0


# ---------------------------------------------------------------------------
# Public check functions
# ---------------------------------------------------------------------------

def check_dpi(
    image_path: str,
    target_width_mm: float,
    target_height_mm: float,
    min_dpi: float = 300.0,
) -> CheckResult:
    """Calculate the image's effective DPI at the target print size.

    Effective DPI is calculated by dividing the pixel dimensions by the
    target physical size, independently of any embedded DPI metadata.
    This tells you whether the image has *enough pixels* for the intended
    print size — which is the figure that actually matters.

    Args:
        image_path:       Absolute or relative path to the image file.
        target_width_mm:  Intended print width in millimetres (must be > 0).
        target_height_mm: Intended print height in millimetres (must be > 0).
        min_dpi:          Minimum acceptable resolution. Default is 300 DPI,
                          the standard for commercial offset print.

    Returns:
        :class:`CheckResult` with:
          - ``actual``   – the lower of the effective x/y DPI (worst axis)
          - ``expected`` – *min_dpi*
          - ``passed``   – True if actual ≥ min_dpi on *both* axes

    Raises:
        TypeError:        If any argument is the wrong type.
        ValueError:       If any dimension or *min_dpi* is not positive,
                          or the file is not a readable image.
        FileNotFoundError: If *image_path* does not exist.

    Example:
        >>> result = check_dpi("artwork.tif", 210, 297, min_dpi=300)
        >>> result.passed
        True
        >>> result.actual   # effective DPI on the worst axis
        304.8
    """
    for name, val in (
        ("target_width_mm", target_width_mm),
        ("target_height_mm", target_height_mm),
        ("min_dpi", min_dpi),
    ):
        if not isinstance(val, (int, float)):
            raise TypeError(f"{name!r} must be a number, got {type(val).__name__!r}")
        if val <= 0:
            raise ValueError(f"{name!r} must be positive, got {val}")

    img = _open_image(image_path)
    px_w, px_h = img.size

    # Effective DPI = pixels ÷ target size in inches
    target_w_in = target_width_mm / 25.4
    target_h_in = target_height_mm / 25.4
    eff_x = px_w / target_w_in
    eff_y = px_h / target_h_in
    worst = min(eff_x, eff_y)
    passed = eff_x >= min_dpi and eff_y >= min_dpi

    if passed:
        msg = (
            f"Effective DPI {worst:.1f} ≥ {min_dpi} — resolution is sufficient "
            f"for {target_width_mm}×{target_height_mm} mm at {min_dpi} DPI."
        )
    else:
        msg = (
            f"Effective DPI {worst:.1f} < {min_dpi} — image is too low-resolution "
            f"for {target_width_mm}×{target_height_mm} mm at {min_dpi} DPI. "
            f"Pixel size required: {int(target_w_in * min_dpi)}×{int(target_h_in * min_dpi)} px; "
            f"actual: {px_w}×{px_h} px."
        )
    return CheckResult(passed=passed, actual=round(worst, 2), expected=min_dpi, message=msg)


def check_color_mode(
    image_path: str,
    required_mode: str = "CMYK",
) -> CheckResult:
    """Detect the image colour mode and flag mismatches against the required mode.

    Common Pillow mode strings: ``"RGB"``, ``"CMYK"``, ``"L"`` (greyscale),
    ``"RGBA"``, ``"P"`` (palette/indexed), ``"LAB"``.

    Args:
        image_path:     Absolute or relative path to the image file.
        required_mode:  Expected colour mode string. Default is ``"CMYK"``
                        (standard for commercial offset and digital print).
                        Case-insensitive.

    Returns:
        :class:`CheckResult` with:
          - ``actual``   – the image's actual mode string (e.g. ``"RGB"``)
          - ``expected`` – *required_mode* (normalised to uppercase)
          - ``passed``   – True if the modes match (case-insensitive)

    Raises:
        TypeError:        If *image_path* or *required_mode* is not a string.
        FileNotFoundError: If *image_path* does not exist.
        ValueError:       If the file is not a readable image.

    Example:
        >>> result = check_color_mode("artwork.tif", required_mode="CMYK")
        >>> result.passed
        True
        >>> result.actual
        'CMYK'
    """
    if not isinstance(required_mode, str):
        raise TypeError(
            f"required_mode must be a string, got {type(required_mode).__name__!r}"
        )

    img = _open_image(image_path)
    actual_mode = img.mode
    required_upper = required_mode.strip().upper()
    passed = actual_mode.upper() == required_upper

    if passed:
        msg = f"Colour mode is {actual_mode!r} — matches required mode {required_upper!r}."
    else:
        msg = (
            f"Colour mode is {actual_mode!r} but {required_upper!r} is required. "
            f"Convert the image to {required_upper} before sending to print."
        )
    return CheckResult(passed=passed, actual=actual_mode, expected=required_upper, message=msg)


def check_dimensions(
    image_path: str,
    target_width_mm: float,
    target_height_mm: float,
    tolerance_mm: float = 1.0,
) -> CheckResult:
    """Compare the image's physical size (at its native DPI) to the target.

    Physical size is derived from the image's embedded DPI metadata.  If no
    DPI metadata is present, 72 DPI is assumed (the Pillow / web default) and
    the result will almost certainly fail — which is the correct behaviour,
    since a file with no print DPI metadata is unlikely to be print-ready.

    Args:
        image_path:       Absolute or relative path to the image file.
        target_width_mm:  Intended print width in millimetres (must be > 0).
        target_height_mm: Intended print height in millimetres (must be > 0).
        tolerance_mm:     Acceptable size difference in mm per dimension.
                          Default is 1 mm (tight tolerance for commercial work).

    Returns:
        :class:`CheckResult` with:
          - ``actual``   – ``(actual_width_mm, actual_height_mm)`` rounded to 2 dp
          - ``expected`` – ``(target_width_mm, target_height_mm)``
          - ``passed``   – True if both dimensions are within *tolerance_mm*

    Raises:
        TypeError:        If any argument has the wrong type.
        ValueError:       If any dimension or tolerance is not positive,
                          or the file is not a readable image.
        FileNotFoundError: If *image_path* does not exist.

    Example:
        >>> result = check_dimensions("artwork.tif", 210, 297, tolerance_mm=1)
        >>> result.actual
        (210.0, 297.0)
        >>> result.passed
        True
    """
    for name, val in (
        ("target_width_mm", target_width_mm),
        ("target_height_mm", target_height_mm),
    ):
        if not isinstance(val, (int, float)):
            raise TypeError(f"{name!r} must be a number, got {type(val).__name__!r}")
        if val <= 0:
            raise ValueError(f"{name!r} must be positive, got {val}")
    if not isinstance(tolerance_mm, (int, float)):
        raise TypeError(f"'tolerance_mm' must be a number, got {type(tolerance_mm).__name__!r}")
    if tolerance_mm < 0:
        raise ValueError(f"'tolerance_mm' cannot be negative, got {tolerance_mm}")

    img = _open_image(image_path)
    px_w, px_h = img.size
    dpi_x, dpi_y = _native_dpi(img)

    # Physical size from embedded DPI: mm = pixels / DPI × 25.4
    actual_w = round((px_w / dpi_x) * 25.4, 2)
    actual_h = round((px_h / dpi_y) * 25.4, 2)

    w_ok = abs(actual_w - target_width_mm) <= tolerance_mm
    h_ok = abs(actual_h - target_height_mm) <= tolerance_mm
    passed = w_ok and h_ok

    if passed:
        msg = (
            f"Dimensions {actual_w}×{actual_h} mm match target "
            f"{target_width_mm}×{target_height_mm} mm within ±{tolerance_mm} mm."
        )
    else:
        msg = (
            f"Dimensions {actual_w}×{actual_h} mm do not match target "
            f"{target_width_mm}×{target_height_mm} mm (tolerance ±{tolerance_mm} mm). "
            f"Width diff: {abs(actual_w - target_width_mm):.2f} mm, "
            f"height diff: {abs(actual_h - target_height_mm):.2f} mm."
        )
    return CheckResult(
        passed=passed,
        actual=(actual_w, actual_h),
        expected=(target_width_mm, target_height_mm),
        message=msg,
    )


def full_report(
    image_path: str,
    target_width_mm: float,
    target_height_mm: float,
    min_dpi: float = 300.0,
    required_color_mode: str = "CMYK",
) -> PrintReport:
    """Run all three print-readiness checks and return a combined report.

    Unlike calling individual check functions, this function will *never*
    raise on a failing check — all results (pass or fail) are collected and
    returned together.  It will still raise early if the file cannot be
    opened at all (:exc:`FileNotFoundError` / :exc:`ValueError`).

    Args:
        image_path:          Absolute or relative path to the image file.
        target_width_mm:     Intended print width in mm (must be > 0).
        target_height_mm:    Intended print height in mm (must be > 0).
        min_dpi:             Minimum acceptable effective DPI. Default 300.
        required_color_mode: Expected colour mode string. Default ``"CMYK"``.

    Returns:
        :class:`PrintReport` with ``.dpi``, ``.color_mode``, ``.dimensions``
        check results, an overall ``.passed`` bool, and a ``.summary`` string.

    Raises:
        TypeError:        If any argument has the wrong type.
        ValueError:       If any numeric argument is not positive,
                          or the file is not a readable image.
        FileNotFoundError: If *image_path* does not exist.

    Example:
        >>> report = full_report("artwork.tif", 210, 297)
        >>> print(report.summary)
        DPI check:        PASS — ...
        Colour mode:      PASS — ...
        Dimensions check: PASS — ...
        Overall:          READY FOR PRINT
        >>> report.passed
        True
    """
    # Validate the file can be opened once up-front (raises if not)
    _open_image(image_path)

    dpi_result = check_dpi(image_path, target_width_mm, target_height_mm, min_dpi)
    color_result = check_color_mode(image_path, required_color_mode)
    dim_result = check_dimensions(image_path, target_width_mm, target_height_mm)

    return PrintReport(dpi=dpi_result, color_mode=color_result, dimensions=dim_result)
