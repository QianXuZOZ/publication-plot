# Shared scientific figure tools

This directory is the maintained source for editable SVG font normalization,
conservative optional clip processing, export/provenance helpers, the frozen
palette catalog and its licenses. Do not edit materialized copies under either
skill's `assets/` or the legacy repository-root snapshot.

Run `python scripts/build_skills.py` from the repository root to synchronize and
build both standalone packages, or `python scripts/build_skills.py --check` to
check for drift. Each package includes its own runtime helpers and does not
import another installed skill or this directory.

The data plotting API remains in `skills/publication-plot`; the diagram API and
geometry/connection checks remain in `skills/scientific-diagram`. The common
export function performs no artist styling, geometry changes or canvas resizing.
Font processing remains SVG-only. Clip processing defaults to `preserve`.

`svg_math.py` supplies the optional math-only SVG renderer adapter and conservative marked legacy formula repair. The diagram defaults to STIX equations and math-only outlines; data plotting keeps its original math defaults.

`svg_nowrap.py` implements independent, opt-in SVG-only Word Joiner insertion for safe single-line editable labels. `svg_visio_no_wrap=False` is the default in both skills; apply it only on explicit request, after SVG fonts and clips. No source, PDF or PNG text is changed.

Version 1.3.0 adds `validate_svg.py` and `svg_gate_manifest.json`. `figure_io.export_validated_svg()` stages, normalizes, validates and publishes the SVG with its receipt; use it for the SVG stage of project-specific exporters. A failed check raises `SVGValidationError` and leaves a failure marker. Run `scripts/build_skills.py` after editing a shared helper to regenerate the hash manifest and synchronize both independently installable skills. The Python gate does not certify Office rendering or scientific correctness.

Version 1.4.0 adds `panel_captions.py` for explicit grouped panel captions and
language-dependent defaults. The exporter rechecks registered captions before
saving. The helper preserves axes geometry; it requires sufficient final margins
and does not infer panel membership or rewrite arbitrary existing titles. Copy
it with the core helper bundle, then regenerate the manifest using the build
script. Existing 1.3.0 receipts remain historical evidence; re-export to obtain
a current-version receipt.
