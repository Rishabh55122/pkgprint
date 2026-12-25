"""
pkgprint — Print & packaging math utilities for developers.

Provides unit conversions, color model conversions, standard paper/box sizes,
bleed/margin calculations, print-readiness file checking, color accessibility
checking, dieline panel calculations, exact dimensions, imposition
layout, and paper cost estimation.

Example:
    >>> import pkgprint
    >>> pkgprint.mm_to_inches(210)
    8.267716535433071
    >>> pkgprint.paper_size("A4")
    (210, 297)
"""

from .units import mm_to_inches, inches_to_mm, mm_to_points, points_to_mm, dpi_to_ppi, ppi_to_dpi
from .color import cmyk_to_rgb, rgb_to_cmyk, hex_to_rgb, rgb_to_hex
from .paper import paper_size, list_paper_sizes, box_size
from .print_specs import add_bleed, safe_margin, trim_size
from .check import CheckResult, PrintReport, check_dpi, check_color_mode, check_dimensions, full_report
from .accessibility import ContrastResult, relative_luminance, contrast_ratio, check_wcag_compliance, suggest_darker_or_lighter
from .dieline import Panel, rsc_flat_size, mailer_flat_size, panel_layout
from .svg_dieline import dieline_svg
from .dimensions import Dimension, Size, paper_dimensions
from .imposition import (
    BatchImpositionResult,
    BatchPageResult,
    ImpositionResult,
    impose,
    impose_batch,
    imposition_svg,
)
from .cost import CostEstimate, estimate_cost

__version__ = "0.4.0"
__all__ = [
    # units
    "mm_to_inches",
    "inches_to_mm",
    "mm_to_points",
    "points_to_mm",
    "dpi_to_ppi",
    "ppi_to_dpi",
    # color
    "cmyk_to_rgb",
    "rgb_to_cmyk",
    "hex_to_rgb",
    "rgb_to_hex",
    # paper
    "paper_size",
    "list_paper_sizes",
    "box_size",
    # print specs
    "add_bleed",
    "safe_margin",
    "trim_size",
    # check (print-readiness)
    "CheckResult",
    "PrintReport",
    "check_dpi",
    "check_color_mode",
    "check_dimensions",
    "full_report",
    # accessibility (WCAG contrast)
    "ContrastResult",
    "relative_luminance",
    "contrast_ratio",
    "check_wcag_compliance",
    "suggest_darker_or_lighter",
    # dieline (box panel layout)
    "Panel",
    "rsc_flat_size",
    "mailer_flat_size",
    "panel_layout",
    "dieline_svg",
    # dimensions (exact sizes)
    "Dimension",
    "Size",
    "paper_dimensions",
    # imposition
    "ImpositionResult",
    "BatchPageResult",
    "BatchImpositionResult",
    "impose",
    "impose_batch",
    "imposition_svg",
    # cost
    "CostEstimate",
    "estimate_cost",
]
