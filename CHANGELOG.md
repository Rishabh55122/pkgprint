# Changelog

All notable changes to pkgprint are documented here.
The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and the project uses [Semantic Versioning](https://semver.org/).

## [0.3.0] - 2026-12-19

### Added
- **CLI**: installing pkgprint now installs a `pkgprint` command
  - `pkgprint check <file> --size A4 --dpi 300` — print-readiness preflight
    with exit codes (0 ready, 1 failed, 2 error) and `--json` output,
    usable as a gate in scripts and CI
  - `pkgprint dieline 300 200 150 -o box.svg` — SVG dieline generation
  - `pkgprint size A4` — standard paper-size lookup
  - `python -m pkgprint` works as an alias
- **SVG dieline generator**: `pkgprint.dieline_svg(length, width, height,
  style="RSC", bleed_mm=3, safe_mm=5, output="box.svg")` renders cut lines,
  dashed crease lines, labelled panels with dimensions, bleed outline and
  safe-area insets, in true millimetre scale
- GitHub Actions CI running the test suite on Python 3.9–3.13
- Downloads badge

### Changed
- Pillow is now an optional extra: `pip install "pkgprint[check]"`.
  The core package and CLI dieline/size commands are zero-dependency,
  as originally claimed.
- Test count: 220 → 246

### Fixed
- `mailer_flat_size` flat height: was `H + L + 50`, now `H + 50`
  (body height + top/bottom 25 mm tuck flaps), consistent with
  `panel_layout`. Example: `mailer_flat_size(200, 100, 50)` now
  returns `(635.0, 100.0)` instead of `(635.0, 300.0)`.

## [0.2.1] - 2026-07-13

### Fixed
- Packaging/metadata fixes for the 0.2.0 release.

## [0.2.0] - 2026-07-13

### Added
- `check` module: print-readiness file checking (effective DPI,
  colour mode, dimensions) with `full_report()`
- `accessibility` module: WCAG 2.1 contrast ratio checking and
  colour adjustment suggestions
- `dieline` module: flat sheet size and named panel layout for
  RSC and tuck-mailer box styles

## [0.1.0] - 2026-07-05

### Added
- Initial release: `units`, `color`, `paper`, and `print_specs` modules
  (unit conversions, CMYK/RGB/hex conversions, standard paper and box
  sizes, bleed/safe-margin/trim calculations)
