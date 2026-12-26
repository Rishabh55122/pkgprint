# Changelog

All notable changes to pkgprint are documented here.
The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and the project uses [Semantic Versioning](https://semver.org/).

## [0.4.2] - 2026-12-26

### Fixed
- **Duplicate batch page labels**: `impose_batch()` now raises
  `ValueError` ("duplicate page label ...: page labels must be
  unique") when two pages share a label, including an explicit
  label colliding with an automatic `Page N` name. Previously the
  label-keyed `spare_copies` dict silently kept only the last page,
  so `--labels Front,Front` at 101 sets reported
  `total_spare_copies` 1 instead of 2. The CLI surfaces the error
  and exits 2. (From Discussion #1 feedback on the 0.4.1 wheel.)

## [0.4.1] - 2026-12-26

### Fixed
- **Batch summary on odd runs**: `impose_batch(...).summary()` no
  longer reports an amortised "sheets per set" or bare "waste %"
  when the quantity does not divide evenly by copies per sheet.
  At 101 sets two-up it now reads `101 sets · 102 sheets total ·
  1 spare Puzzle and 1 spare Answers if printed full · full-sheet
  trim waste 0.0%`, so a quote shows the spare copies a shop can
  keep or leave blank. New `spare_copies` on each
  `BatchPageResult` and on the batch (label → count, plus
  `total_spare_copies`), included in CLI `--json` output.
  `sheets_for_one_set` is unchanged (sheets for one set printed on
  its own). (From Discussion #1 feedback on the 0.4.0 wheel.)

## [0.4.0] - 2026-12-25

### Added
- **Exact dimensions** (`dimensions` module): `Dimension` and `Size`
  types stored as exact `Fraction` points — arithmetic and comparison
  never round; rounding happens only in `format()` for display.
  `paper_dimensions(name)` returns exact standard sizes (US/ANSI exact
  in inches, ISO exact in ISO 216 mm). `paper_size()` is unchanged.
- **Imposition calculator** (`imposition` module): `impose(page, sheet,
  margin=, bleed=, gutter=, quantity=, grain=, unit=)` — copies per
  sheet, columns × rows, rotation, waste %, sheets needed, copy
  positions, grain warning, and `shortfall_points`: how much one more
  column/row missed by. Exact-fit cases are reported as fits — two
  Letter pages (612 pt each) on landscape Tabloid (1,224 pt) fit with
  zero gutter; a 1 pt gutter reports a 1 pt shortfall. (From a user's
  real layout feedback.)
- **Repeat-each-page batching**: `impose_batch(pages, sheet, quantity=)`
  repeats each page of a multi-page document on its own sheet (page 1
  twice on sheet 1, page 2 twice on sheet 2), so content that must
  stay separate — a puzzle and its answer key — never shares a sheet.
  `quantity` counts complete sets; per-page labels, mixed page sizes,
  sheet totals and weighted waste included. CLI:
  `pkgprint impose --pages Letter,Letter Tabloid --landscape
  --repeat-each --quantity 100`. (Suggested in Discussion #1, Issue #2.)
- **SVG imposition preview**: `imposition_svg(result)` renders the
  sheet, margin, bleed outlines and placed copies at true mm scale.
- **Paper cost estimator** (`cost` module): `estimate_cost()` with
  wastage allowance and exact `Decimal` money, currency-neutral.
- **CLI**: `pkgprint impose Letter Tabloid --landscape [--gutter 1
  --unit pt] [--quantity N --price-per-sheet P --svg layout.svg]`
  with `--json` output and exit codes (0 fits, 1 doesn't fit, 2 error).

### Changed
- Test count: 246 → 387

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
