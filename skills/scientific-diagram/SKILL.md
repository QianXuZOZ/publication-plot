---
name: scientific-diagram
description: Create, inspect, and revise scientific diagrams such as network, control, algorithm, and technical schematics. Use for connections and layout; use publication-plot for data curves.
---

# Scientific Diagram

Use this skill for topology and network diagrams, control block diagrams, algorithm flows, and technical or electrical schematics. It covers endpoint, branch, and event-layer checks. Use `publication-plot` for data curves and scalar fields when available; drawing a diagram does not require that skill.

## Defaults

- For a new diagram, use Python, Chinese labels (`language="zh"`), editable SVG, PNG at 600 dpi, and PDF. Honor an explicit language, backend, export format, or project convention.
- The default `3.5 × 2.5` figure size is in inches and is a useful starting point, not a universal journal requirement. Keep explicit project or publication dimensions and styles.
- Chinese diagrams and flowcharts: SimSun (宋体) for Chinese, Times New Roman for Latin text, numerals, and units. English diagrams and flowcharts: Times New Roman for ordinary text, with Chinese fallback only when explicitly retained. The SVG uses independent localized `宋体` and Times New Roman font declarations. Default math fontset is STIX, independent of ordinary text; default `svg_math_mode="path"` outlines only formulas. Explicit font overrides win; report missing fonts.
- Defaults for power and signal colors are black and `#1f77b4`. They are configurable; apply them only when those roles are present. Choose event highlights from supplied meaning and keep them configurable.
- Enable Visio text no-wrap only when the user explicitly requests 防换行 / no-wrap / preventing automatic line breaks. Keep `svg_visio_no_wrap=False` otherwise, even for an Office/Visio-compatible SVG. When explicitly requested set `svg_visio_no_wrap=True`; insert U+2060 Word Joiner only in safe editable single-line labels at SVG export, after font normalization. Do not insert invisible characters into source labels, PDF or PNG. Preserve marked equations, positioned text, explicit multiline labels and protected elements. Report skipped text and note that copy/search and target-app behavior can differ.
- Default SVG clip handling is `preserve`. `auto` is opt-in and checks only supported primitive geometry. `remove` is an explicit force operation that warns the appearance may change.

## Identify the requested operation

Decide whether the user wants a read-only audit, a style change, a repair, or a new diagram. Preserve existing geometry, endpoints, branches, semantic colors, line widths, markers, and fonts unless the user asks to change a specific property. A style request may change only the requested appearance; a repair should stay local to the named defect and be checked against the supplied model or source. Never run an existing diagram through a data-plot styling routine.

Read [references/diagram-review.md](references/diagram-review.md) when checking scientific meaning or changing an existing diagram. Read [references/api-and-export.md](references/api-and-export.md) when using the Python helper or exporting a figure.

## Python helper

The diagram API supports blocks, nodes, connections, explicit junctions, regions, and text. A connection can refer to component IDs or named ports. Start with the smallest source representation that preserves the supplied model; do not infer absent physics, connections, states, or equations.

Compose Chinese prose and MathText formulas as separate text artists when they
would share a line. Mixed-script plain labels remain supported. A warning about
math parsing or missing glyphs needs a visible fix or an explicit limitation;
SVG font rewriting cannot repair glyphs already lost during rendering.

```python
from diagram import Diagram, DiagramConfig

cfg = DiagramConfig(kind="topology", language="zh")
diagram = Diagram(cfg=cfg)
diagram.node("source", (0.15, 0.5), "电源", kind="generator")
diagram.node("load", (0.85, 0.5), "负荷", kind="load")
diagram.connect(("source", "east"), ("load", "west"))
report = diagram.validate()
paths = diagram.export("figures/topology")
```

Validation is best-effort geometry checking. It can flag issues such as unresolved endpoints or branches, but it cannot establish that a diagram matches a physical model or algorithm. See the references for the review and export limits.

When integrating the helper into a project, copy the needed files from this installed skill's `assets/python/` directory. Keep the helper self-contained in the project; do not import another installed skill or the monorepo's `shared/` tree. Copy palette catalog and license files only if the diagram actually uses a palette from that catalog.

## Review and delivery

- Compare a scientific diagram with the author-supplied model, notes, or source graph. A raster preview or SVG alone cannot prove scientific correctness.
- Inspect the exported SVG structure and the PNG preview at final size. Export SVG, PNG, and PDF from the same source figure when all three are requested.
- Record each generated image in a `README.md` beside the image, mapping the generating code path to the output filename.
- State what was audited or changed, output paths, unresolved semantic questions, and whether visual and target-application checks were performed. Do not describe case-specific Visio reports as general proof. The bundled examples have not been verified in Office or Visio.
