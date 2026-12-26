"""
cli.py — Command-line interface for pkgprint.

Installed as the ``pkgprint`` console script::

    pkgprint check artwork.tif --size A4 --dpi 300
    pkgprint check artwork.png --width 89 --height 51 --mode RGB --json
    pkgprint dieline 300 200 150 --style RSC -o box.svg --bleed 3 --safe 5
    pkgprint size A4
    pkgprint impose Letter Tabloid --landscape --gutter 1 --unit pt
    pkgprint impose A5 A3 --quantity 1000 --price-per-sheet 12.50 --svg layout.svg
    pkgprint impose --pages Letter,Letter Tabloid --landscape --repeat-each --quantity 100

Exit codes: 0 = success / print-ready, 1 = check failed,
2 = usage or file error. The exit code makes ``pkgprint check``
usable as a preflight gate in scripts and CI pipelines.
"""

from __future__ import annotations

import argparse
import json
import sys

from . import __version__
from .check import full_report
from .cost import estimate_cost
from .imposition import impose, impose_batch, imposition_svg
from .dieline import mailer_flat_size, rsc_flat_size
from .paper import paper_size
from .svg_dieline import dieline_svg


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="pkgprint",
        description="Print & packaging math utilities — preflight checks and dielines.",
    )
    parser.add_argument("--version", action="version", version=f"pkgprint {__version__}")
    sub = parser.add_subparsers(dest="command", required=True)

    p_check = sub.add_parser(
        "check", help="Check an image file for print readiness (DPI, colour mode, dimensions)."
    )
    p_check.add_argument("file", help="Image file to check (TIFF, PNG, JPEG, ...)")
    p_check.add_argument("--size", help='Standard paper size name, e.g. "A4" or "Business Card US"')
    p_check.add_argument("--width", type=float, help="Target print width in mm")
    p_check.add_argument("--height", type=float, help="Target print height in mm")
    p_check.add_argument("--dpi", type=float, default=300.0, help="Minimum DPI (default 300)")
    p_check.add_argument("--mode", default="CMYK", help="Required colour mode (default CMYK)")
    p_check.add_argument("--json", action="store_true", help="Output machine-readable JSON")

    p_die = sub.add_parser("dieline", help="Generate an SVG box dieline.")
    p_die.add_argument("length", type=float, help="Box length in mm")
    p_die.add_argument("width", type=float, help="Box width in mm")
    p_die.add_argument("height", type=float, help="Box height in mm")
    p_die.add_argument("--style", default="RSC", choices=["RSC", "Mailer"],
                       help="Box style (default RSC)")
    p_die.add_argument("-o", "--output", default="dieline.svg",
                       help="Output SVG path (default dieline.svg; use - for stdout)")
    p_die.add_argument("--bleed", type=float, default=0.0, help="Bleed outline in mm")
    p_die.add_argument("--safe", type=float, default=0.0, help="Safe-area inset in mm")

    p_size = sub.add_parser("size", help="Look up a standard paper size.")
    p_size.add_argument("name", help='Paper size name, e.g. "A4"')

    p_imp = sub.add_parser(
        "impose", help="Calculate how many pages fit on a sheet (exact math)."
    )
    p_imp.add_argument("page", nargs="?",
                       help='Page size name ("Letter") or WxH, e.g. 612x792. '
                            "With --pages, give only the sheet here.")
    p_imp.add_argument("sheet", nargs="?",
                       help='Sheet size name ("Tabloid") or WxH')
    p_imp.add_argument("--pages",
                       help="Comma-separated page sizes for a batch, "
                            'e.g. "Letter,Letter" (each page on its own sheet)')
    p_imp.add_argument("--labels",
                       help='Comma-separated page labels for --pages, '
                            'e.g. "Puzzle,Answers"')
    p_imp.add_argument("--repeat-each", action="store_true",
                       help="Repeat each page on its own sheet (batch mode; "
                            "needs --pages)")
    p_imp.add_argument("--margin", type=float, default=0.0,
                       help="Unusable border on all sheet edges (default 0)")
    p_imp.add_argument("--bleed", type=float, default=0.0,
                       help="Bleed on all page sides (default 0)")
    p_imp.add_argument("--gutter", type=float, default=0.0,
                       help="Space between copies (default 0)")
    p_imp.add_argument("--quantity", type=int,
                       help="Total copies needed (reports sheets needed)")
    p_imp.add_argument("--unit", default="mm", choices=["mm", "cm", "in", "pt"],
                       help="Unit for WxH sizes and margin/bleed/gutter (default mm)")
    p_imp.add_argument("--landscape", action="store_true",
                       help="Orient the sheet landscape (long edge horizontal)")
    p_imp.add_argument("--no-rotation", action="store_true",
                       help="Do not try rotating pages 90 degrees")
    p_imp.add_argument("--grain", choices=["long", "short"],
                       help="Sheet grain direction, for grain warnings")
    p_imp.add_argument("--svg", metavar="PATH",
                       help="Also write an SVG layout preview to PATH (- for stdout)")
    p_imp.add_argument("--price-per-sheet", type=float,
                       help="Paper price per sheet (needs --quantity)")
    p_imp.add_argument("--wastage", type=float, default=0.0,
                       help="Wastage allowance percent for cost estimate")
    p_imp.add_argument("--currency", default="",
                       help="Currency label for cost estimate, e.g. ₹ or $")
    p_imp.add_argument("--json", action="store_true",
                       help="Output machine-readable JSON")

    return parser


def _cmd_check(args) -> int:
    if args.size:
        try:
            width, height = paper_size(args.size)
        except (KeyError, ValueError) as exc:
            print(f"error: unknown paper size {args.size!r}: {exc}", file=sys.stderr)
            return 2
    elif args.width and args.height:
        width, height = args.width, args.height
    else:
        print("error: give --size NAME or both --width and --height (mm)", file=sys.stderr)
        return 2

    try:
        report = full_report(args.file, width, height,
                             min_dpi=args.dpi, required_color_mode=args.mode)
    except (FileNotFoundError, ValueError, TypeError, ImportError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2

    if args.json:
        def dump(result):
            actual = list(result.actual) if isinstance(result.actual, tuple) else result.actual
            expected = list(result.expected) if isinstance(result.expected, tuple) else result.expected
            return {"passed": result.passed, "actual": actual,
                    "expected": expected, "message": result.message}

        print(json.dumps({
            "file": args.file,
            "target_mm": [width, height],
            "passed": report.passed,
            "checks": {
                "dpi": dump(report.dpi),
                "color_mode": dump(report.color_mode),
                "dimensions": dump(report.dimensions),
            },
        }, indent=2))
    else:
        print(report.summary)
    return 0 if report.passed else 1


def _cmd_dieline(args) -> int:
    try:
        svg = dieline_svg(args.length, args.width, args.height, style=args.style,
                          bleed_mm=args.bleed, safe_mm=args.safe)
        flat = (rsc_flat_size if args.style == "RSC" else mailer_flat_size)(
            args.length, args.width, args.height)
    except (TypeError, ValueError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2

    if args.output == "-":
        sys.stdout.write(svg)
    else:
        try:
            with open(args.output, "w", encoding="utf-8") as fh:
                fh.write(svg)
        except OSError as exc:
            print(f"error: could not write {args.output!r}: {exc}", file=sys.stderr)
            return 2
        print(f"{args.style} dieline {args.length:g}×{args.width:g}×{args.height:g} mm "
              f"→ flat sheet {flat[0]:g}×{flat[1]:g} mm, written to {args.output}")
    return 0


def _cmd_size(args) -> int:
    try:
        width, height = paper_size(args.name)
    except (KeyError, ValueError) as exc:
        print(f"error: unknown paper size {args.name!r}: {exc}", file=sys.stderr)
        return 2
    print(f"{args.name}: {width:g} × {height:g} mm")
    return 0


def _parse_size_arg(text, unit):
    """'Letter' stays a name; '612x792' becomes a (w, h) tuple."""
    parts = text.lower().replace("×", "x").split("x")
    if len(parts) == 2:
        try:
            return (float(parts[0]), float(parts[1]))
        except ValueError:
            pass
    return text


def _cmd_impose_batch(args) -> int:
    # With --pages, the single positional is the sheet.
    sheet_arg = args.sheet if args.sheet is not None else args.page
    if sheet_arg is None:
        print("error: give a sheet size, e.g. "
              "pkgprint impose --pages Letter,Letter Tabloid --repeat-each",
              file=sys.stderr)
        return 2
    if args.sheet is not None:
        print("error: with --pages, give only the sheet as positional",
              file=sys.stderr)
        return 2
    if args.svg:
        print("error: --svg is not supported for batch imposition",
              file=sys.stderr)
        return 2

    page_args = [p.strip() for p in args.pages.split(",") if p.strip()]
    if not page_args:
        print("error: --pages needs at least one page size", file=sys.stderr)
        return 2
    labels = None
    if args.labels:
        labels = [label.strip() for label in args.labels.split(",")]
        if len(labels) != len(page_args):
            print(f"error: --labels has {len(labels)} labels for "
                  f"{len(page_args)} pages", file=sys.stderr)
            return 2
    pages = [
        (labels[i], _parse_size_arg(page_args[i], args.unit))
        if labels else _parse_size_arg(page_args[i], args.unit)
        for i in range(len(page_args))
    ]

    try:
        batch = impose_batch(
            pages,
            _parse_size_arg(sheet_arg, args.unit),
            margin=args.margin,
            bleed=args.bleed,
            gutter=args.gutter,
            quantity=args.quantity,
            allow_rotation=not args.no_rotation,
            grain=args.grain,
            unit=args.unit,
            sheet_orientation="landscape" if args.landscape else None,
            repeat_each=True,
        )
    except (KeyError, TypeError, ValueError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2

    cost = None
    if args.price_per_sheet is not None:
        if args.quantity is None:
            print("error: --price-per-sheet needs --quantity", file=sys.stderr)
            return 2
        if not batch.fits:
            print("error: cannot price a batch that does not fit",
                  file=sys.stderr)
            return 2
        try:
            cost = estimate_cost(
                batch.total_sheets,
                price_per_sheet=args.price_per_sheet,
                wastage_percent=args.wastage,
                currency=args.currency,
            )
        except (TypeError, ValueError) as exc:
            print(f"error: {exc}", file=sys.stderr)
            return 2

    if args.json:
        payload = {
            "pages": page_args,
            "sheet": sheet_arg,
            "repeat_each": True,
            "fits": batch.fits,
            "quantity": batch.quantity,
            "total_sheets": batch.total_sheets,
            "sheets_for_one_set": batch.sheets_for_one_set,
            "spare_copies": batch.spare_copies,
            "total_spare_copies": batch.total_spare_copies,
            "waste_percent": round(batch.waste_percent, 2),
            "page_results": [
                {
                    "label": page.label,
                    "copies_per_sheet": page.result.copies_per_sheet,
                    "columns": page.result.columns,
                    "rows": page.result.rows,
                    "rotated": page.result.rotated,
                    "waste_percent": round(page.result.waste_percent, 2),
                    "shortfall_points": page.result.shortfall_points,
                    "sheets_needed": page.sheets_needed,
                    "spare_copies": page.spare_copies,
                    "grain_warning": page.result.grain_warning,
                }
                for page in batch.page_results
            ],
        }
        if cost is not None:
            payload["cost"] = {
                "sheets_with_wastage": cost.sheets_with_wastage,
                "paper_cost": str(cost.paper_cost),
                "currency": cost.currency,
            }
        print(json.dumps(payload, indent=2))
        return 0 if batch.fits else 1

    print(batch.summary())
    for page in batch.page_results:
        if page.result.grain_warning:
            print(f"Warning ({page.label}): {page.result.grain_warning}")
    if cost is not None:
        print(f"Paper cost: {cost.summary()}")
    return 0 if batch.fits else 1


def _cmd_impose(args) -> int:
    if args.pages or args.repeat_each:
        if not args.pages:
            print("error: --repeat-each needs --pages, e.g. "
                  "--pages Letter,Letter", file=sys.stderr)
            return 2
        return _cmd_impose_batch(args)
    if args.page is None or args.sheet is None:
        print("error: give page and sheet, e.g. pkgprint impose Letter Tabloid",
              file=sys.stderr)
        return 2
    try:
        result = impose(
            _parse_size_arg(args.page, args.unit),
            _parse_size_arg(args.sheet, args.unit),
            margin=args.margin,
            bleed=args.bleed,
            gutter=args.gutter,
            quantity=args.quantity,
            allow_rotation=not args.no_rotation,
            grain=args.grain,
            unit=args.unit,
            sheet_orientation="landscape" if args.landscape else None,
        )
    except (KeyError, TypeError, ValueError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2

    cost = None
    if args.price_per_sheet is not None:
        if args.quantity is None:
            print("error: --price-per-sheet needs --quantity", file=sys.stderr)
            return 2
        try:
            cost = estimate_cost(
                result,
                price_per_sheet=args.price_per_sheet,
                wastage_percent=args.wastage,
                currency=args.currency,
            )
        except (TypeError, ValueError) as exc:
            print(f"error: {exc}", file=sys.stderr)
            return 2

    if args.svg:
        svg = imposition_svg(result)
        if args.svg == "-":
            sys.stdout.write(svg)
            return 0 if result.copies_per_sheet else 1
        try:
            with open(args.svg, "w", encoding="utf-8") as fh:
                fh.write(svg)
        except OSError as exc:
            print(f"error: could not write {args.svg!r}: {exc}", file=sys.stderr)
            return 2

    if args.json:
        payload = {
            "page": args.page,
            "sheet": args.sheet,
            "copies_per_sheet": result.copies_per_sheet,
            "columns": result.columns,
            "rows": result.rows,
            "rotated": result.rotated,
            "waste_percent": round(result.waste_percent, 2),
            "shortfall_points": result.shortfall_points,
            "sheets_needed": result.sheets_needed,
            "quantity": result.quantity,
            "grain_warning": result.grain_warning,
        }
        if cost is not None:
            payload["cost"] = {
                "sheets_with_wastage": cost.sheets_with_wastage,
                "paper_cost": str(cost.paper_cost),
                "cost_per_copy": (
                    None if cost.cost_per_copy is None else str(cost.cost_per_copy)
                ),
                "currency": cost.currency,
            }
        print(json.dumps(payload, indent=2))
        return 0 if result.copies_per_sheet else 1

    print(
        f"{args.page} on {args.sheet}: {result.copies_per_sheet} copies/sheet "
        f"({result.columns} × {result.rows}"
        f"{', rotated' if result.rotated else ''}), "
        f"waste {result.waste_percent:.1f}%"
    )
    if result.copies_per_sheet == 0:
        print(
            f"Page does not fit: overshoots the usable area by "
            f"{result.shortfall_points:g} pt"
        )
    elif result.shortfall_points is not None:
        print(
            f"One more column/row misses by {result.shortfall_points:g} pt "
            f"(column shortfall {result.shortfall_x_points:g} pt, "
            f"row shortfall {result.shortfall_y_points:g} pt)"
        )
    if result.sheets_needed is not None:
        print(f"{result.quantity} copies need {result.sheets_needed} sheets")
    if cost is not None:
        print(f"Paper cost: {cost.summary()}")
    if result.grain_warning:
        print(f"Warning: {result.grain_warning}")
    if args.svg:
        print(f"Layout preview written to {args.svg}")
    return 0 if result.copies_per_sheet else 1


def main(argv=None) -> int:
    """Entry point for the ``pkgprint`` console script."""
    args = _build_parser().parse_args(argv)
    handler = {"check": _cmd_check, "dieline": _cmd_dieline, "size": _cmd_size,
               "impose": _cmd_impose}[args.command]
    return handler(args)


if __name__ == "__main__":
    raise SystemExit(main())
