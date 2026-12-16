# Verification for the two-skill release

Recorded on 2026-12-15 for shared tools version 1.1.0.

| Check | Result |
| --- | --- |
| Data helper regressions | 33 tests passed |
| Diagram helper regressions | 8 tests passed |
| Shared clip processing | 13 tests passed |
| Distribution, isolated imports and backup-aware installation | 3 tests passed |
| MATLAB R2024b data helper | All 11 test groups passed |
| Skill metadata | Both skill entrypoints passed the skill-creator validator |
| Independent packages | Local resources resolve; each helper imports from its own extracted ZIP in an isolated Python process |

The Python environment was Python 3.10.6, Matplotlib 3.10.9 and NumPy 2.2.6.
Times New Roman and SimSun font files were available. A deliberate missing-font
fixture exercises fallback reporting; it does not indicate missing system fonts.

## Existing data output

A six-series synthetic Chinese figure, with mixed labels and a legend, was
rendered using the previous helper at commit `bf58e3a` and the new helper with
the same default configuration and environment. Both PNG SHA-256 hashes were
`19b79f50772271a9fcfdad5956728f41441c3e27d87d5dca998275c7aefaeaa8`.
The comparison driver is `tests/render_data_baseline.py`; provide the two helper
directories as separate runs. This checks the representative rendering and does
not replace regression tests for data, scales, limits and protected objects.

## Diagram forward test

An independent use of the skill drew a supplied five-node/five-edge acceptance
and retry graph. Explicit coordinates, block sizes, blue solid connections and
magenta dashed rejection/retry connections were retained. There were no extra
graph edges, no data-plot restyling, and no geometry/font warnings. SVG retained
nine editable text elements. PDF and PNG rendered at 600 dpi had matching
4920 × 2940 dimensions with a mean absolute RGB difference of 0.18/255, consistent
with minor renderer antialiasing differences in this sample.

The bundled topology and control-flow examples have Chinese and English SVG,
PNG and PDF outputs. They use synthetic content and do not assert real IEEE118
connectivity or a complete physical control model. PNGs were visually inspected;
Chinese prose and formulas use separate artists to avoid MathText CJK fallback
loss. The helper warns if the problematic same-line combination is supplied.

## SVG clipping controls

`skills/scientific-diagram/examples/svg_clip_demo.py` generates a clip comparison
using explicit toy geometry. Chrome/Chromium headless at 1.5 device scale renders
the raw and auto-normalized SVGs to identical pixels. The force-removal control
differs, confirming that the renderer honors the necessary clip. The machine-
readable result is in the example's `docs/svg-clips/validation.json`.

Independent review added regressions for inherited `unset` stroke widths,
definitions reused through `use`, marker shorthand, inline clip declarations,
and animated geometry. Auto mode conservatively preserves ambiguous cases.

## Limits

No Word, PowerPoint or Visio insertion/import test was performed for this release.
SVG font declarations and browser rendering do not establish Office acceptance.
Auto clipping deliberately skips stylesheets, transforms and geometry outside
the supported subset; ordinary Matplotlib SVGs with stylesheet rules may stay
unchanged. Electrical and algorithmic correctness require the supplied source
model; layout checks alone cannot prove them.

MATLAB continues to support data plotting. Its measured SVG writer outlines
text, so it only warns and preserves those exports; the Python diagram helper
does not claim MATLAB feature parity or reconstruct outlined text.

## Follow-up 1.2.0 scope

The earlier results above apply to 1.1.0 only. New selective SVG formula export has dedicated regression tests. Office/Visio insertion/import remains a manual acceptance step and is not claimed by automated tests.

## Word Joiner follow-up 1.2.1

`tests/test_svg_nowrap.py` adds four standard-library regression tests for plain and mixed labels, existing Word Joiners, protected/positioned/multiline/marked math, unsafe CSS, geometry attributes, non-destructive output and idempotence. The data and diagram export tests also cover the explicit default and forwarding. Local focused tests of the shared normalizer passed; structural checks on the previously supplied DSOGI-PLL and IEEE118 SVGs preserved all element attributes and text after ignoring U+2060 and were idempotent. No private source drawings are added to this public repository. The full repository regression and Windows Visio/Office insertion tests were not run for this change.

## Panel caption follow-up 1.4.0 (2026-12-16)

Eight new regression cases in `tests/test_panel_captions.py` pass: physical
Chinese/English caption placement, group/region anchors, shared legend,
mixed Chinese/MathText SVG export, explicit overrides, rejection of excessive
or insufficient margins, and export-time revalidation/failure reporting.
The shared root suite passes all 34 cases, including standalone ZIP verification,
isolated imports and backup-aware installation. The bilingual synthetic preview
was visually inspected using installed fallback fonts. The data and diagram
suites pass 33/34 and 7/8 cases respectively: both remaining cases expect the
unavailable Times New Roman and SimSun fonts in the execution environment.
MATLAB and actual Office/Visio rendering were not retested. The helper checks
registered caption bounds, not arbitrary manually placed text or scientific
meaning. Old 1.3.0 receipts are historical; obtain a new receipt by re-exporting.
