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
