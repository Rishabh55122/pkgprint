"""
cli.py — Command-line interface for pkgprint.

Installed as the ``pkgprint`` console script::

    pkgprint check artwork.tif --size A4 --dpi 300
    pkgprint check artwork.png --width 89 --height 51 --mode RGB --json
    pkgprint dieline 300 200 150 --style RSC -o box.svg --bleed 3 --safe 5
    pkgprint size A4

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


def main(argv=None) -> int:
    """Entry point for the ``pkgprint`` console script."""
    args = _build_parser().parse_args(argv)
    handler = {"check": _cmd_check, "dieline": _cmd_dieline, "size": _cmd_size}[args.command]
    return handler(args)


if __name__ == "__main__":
    raise SystemExit(main())
