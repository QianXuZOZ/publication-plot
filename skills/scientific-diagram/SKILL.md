---
name: scientific-diagram
description: Create, inspect, and revise scientific diagrams such as network, control, algorithm, phasor, and technical schematics. Use for connections, vector geometry, and layout; use publication-plot for data curves.
---

# Scientific Diagram

Use this skill for topology and network diagrams, control block diagrams, algorithm flows, 2D phasor diagrams, and technical or electrical schematics. It covers endpoint, branch, geometric head-to-tail accuracy, and event-layer checks. Use `publication-plot` for data curves and scalar fields when available; drawing a diagram does not require that skill.

## Defaults

- For a new diagram, use Python, Chinese labels (`language="zh"`), editable SVG, PNG at 600 dpi, and PDF. Honor an explicit language, backend, export format, or project convention.
- The default `3.5 × 2.5` figure size is in inches and is a useful starting point, not a universal journal requirement. Keep explicit project or publication dimensions and styles.
- Chinese diagrams and flowcharts: SimSun (宋体) for Chinese, Times New Roman for Latin text, numerals, and units. English diagrams and flowcharts: Times New Roman for ordinary text, with Chinese fallback only when explicitly retained. The SVG uses independent localized `宋体` and Times New Roman font declarations. Default math fontset is STIX, independent of ordinary text; default `svg_math_mode="path"` outlines only formulas. Explicit font overrides win; report missing fonts.
- Defaults for power and signal colors are black and `#1f77b4`. They are configurable; apply them only when those roles are present. Choose event highlights from supplied meaning and keep them configurable.
- Enable Visio text no-wrap only when the user explicitly requests 防换行 / no-wrap / preventing automatic line breaks. Keep `svg_visio_no_wrap=False` otherwise, even for an Office/Visio-compatible SVG. When explicitly requested set `svg_visio_no_wrap=True`; insert U+2060 Word Joiner only in safe editable single-line labels at SVG export, after font normalization. Do not insert invisible characters into source labels, PDF or PNG. Preserve marked equations, positioned text, explicit multiline labels and protected elements. Report skipped text and note that copy/search and target-app behavior can differ.
- Default SVG clip handling is `preserve`. `auto` is opt-in and checks only supported primitive geometry. `remove` is an explicit force operation that warns the appearance may change.

## Academic journal visual style (anti-infographic rule)

Default to a restrained, publication-grade engineering vector style suitable for IEEE Transactions, IET, *Automation of Electric Power Systems* (《电力系统自动化》), and *Proceedings of the CSEE* (《中国电机工程学报》) — looking handcrafted in TikZ/MATLAB/Matplotlib rather than generated as an AI infographic or PPT slide:

- **Pure white, unframed canvas**: use a pure white background (`facecolor="white"`). Do **not** add outer rounded canvas borders, tinted card backgrounds, card-style legend frames, decorative bold in-figure titles, colored conclusion/callout boxes, drop shadows, gradients, 3D effects, or large filled circles/containers unless the user explicitly asks for them.
- **Print-safe color + line-style pairing**: use low-saturation academic colors paired with distinct line styles so cases remain distinguishable in grayscale printing (e.g., black `#000000` solid for primary/shared quantities, deep blue `#28669A` solid for nominal/in-zone paths, dark red `#B34B47` dashed or contrasting solid for fault/out-of-zone/drifted paths, muted teal `#2A6F5B` dashed for a secondary control trajectory, gray-black `#404040` fine dash-dot for setting boundaries, `#595959` for auxiliary/dimension lines).
- **Engineering line weights, arrows, and markers**: keep primary phasors/branches at `1.2–1.5 pt` and auxiliary/dimension/projection lines at `0.5–0.8 pt`. Ensure exact head-to-tail arrow contact with zero floating gaps; on dashed vectors, draw a butt-capped dashed shaft with a **solid filled triangular tip** (`Polygon`) rather than letting `FancyArrowPatch` dash the arrowhead outline. Remove oversized decorative vertex markers; mark only explicitly named geometric points (e.g., $P$, $Q_0$) with a small solid black dot. Use fine CAD extension lines, standard dimension arrows, right-angle squares, and circular arcs instead of chunky colored brackets.
- **Geometry-first layout and borderless legends**: let the core schematic/phasor geometry occupy ~75%–80% of the canvas. Present legends and multi-case parameters as compact, column-aligned, borderless lists without background fill (size dashed legend swatches to an exact symmetric dash pattern). Move narrative explanations or schematic-scale notes into the manuscript figure caption rather than an embedded colored box.

Read [references/academic-vector-style.md](references/academic-vector-style.md) for the full drafting table, typography checks, and exact head-to-tail Matplotlib vector helper pattern.

## Panel labels / subfigure captions (子图标题)

For a new multi-panel figure or a requested caption-layout revision, resolve the
figure-level position from `language`. Explicit current-task position, font,
spacing and journal requirements win; do not silently change existing captions.

- **Chinese (`language="zh"`, default):** place each `(a) 子图说明` below its
  corresponding panel or panel group, horizontally centered (`ha="center"`).
  Put it **after** the X tick labels and X-axis title, not between them. Allow
  0.15–0.22 in of clear space below the X-axis title (or the lowest panel
  decoration when there is no X-axis title) and 0.22–0.30 in from the caption
  bottom to the next lower panel's top frame. Use the same text hierarchy,
  typically 9.0–9.5 pt, regular weight, SimSun + Times New Roman.
- **English (`language="en"`):** place each `(a) Fault location` above its
  panel, left-aligned at the outer upper-left frame, with 4–5 pt clearance.
  Use sentence case for descriptive prose; retain scientific symbols, acronym
  and unit case. Reserve a separate row above all top panel captions for any
  shared top legend. Only if compact placement is explicitly requested and
  the inner top-left is clear, use the bare `(a)` marker inside the panel.
- **Uniformity:** apply one placement convention throughout a figure unless
  mixed placement is explicitly requested. For a group, use the union of its
  member axes or the enclosing schematic region, not the whole figure.
  Never squeeze the space by overlapping labels, axes or neighboring groups;
  adjust margins, row heights or figure size within the user's constraints.
  When `svg_math_mode="path"` (diagram default), separate plain text (including
  Chinese and the panel marker) and pure MathText into independent Text
  artists, visually aligned as one caption. Avoid needless `$...$` in plain
  captions.

Use `assets/python/panel_captions.py` for new Matplotlib multi-panel captions.
Register all panels in one `add_panel_captions(fig, panels, language=cfg.language, ...)`
call after final styling and layout. The helper places measured text at 0.18 in
or 4.5 pt, checks alignment, margins, lower-row clearance (0.22–0.30 in) and conflicts;
the common exporter rechecks registered captions. Fix layout failures and
rebuild the caption set, rather than bypassing validation. For manual placement
(including MATLAB or other backends), check these same rules on the actual
final-size render; this geometry check is not automatic for arbitrary existing
text. See [the API reference](references/api-and-export.md) for usage, grouped panels, and explicit overrides.

## Identify the requested operation

Decide whether the user wants a read-only audit, a style change, a repair, or a new diagram. Preserve existing geometry, endpoints, branches, semantic colors, line widths, markers, and fonts unless the user asks to change a specific property. A style request may change only the requested appearance; a repair should stay local to the named defect and be checked against the supplied model or source. Never run an existing diagram through a data-plot styling routine.

Read [references/diagram-review.md](references/diagram-review.md) when checking scientific meaning or changing an existing diagram. Read [references/api-and-export.md](references/api-and-export.md) when using the Python helper or exporting a figure. Read [references/academic-vector-style.md](references/academic-vector-style.md) when drawing or restyling phasor diagrams, mechanism figures, or journal schematics.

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

## Mandatory SVG acceptance gate (shared version 1.4.0)

For every Python-generated SVG requested as a final deliverable, use the current, coherent helper bundle. Copy the entrypoint and all shared Python helpers together: `figure_io.py`, `svg_fonts.py`, `svg_clips.py`, `svg_math.py`, `svg_nowrap.py`, `validate_svg.py`, `panel_captions.py`, and `svg_gate_manifest.json`. Keep them in one directory. Run `python <helper-dir>/validate_svg.py --preflight <helper-dir>` before modifying a project's export code. If preflight fails, refresh the bundle; do not silently use old helpers.

Use the supplied export function, or call `figure_io.export_validated_svg` for the SVG stage of an existing project exporter; keep its other formats, metadata and caption logic. Do not deliver a raw `fig.savefig(..., format="svg")` result as a compliant SVG. The gate stages the SVG, records real Matplotlib text/math render events, applies the selected normalization, verifies the final XML and issues a matching SHA-256 receipt only on success. A failed attempt raises an exception, writes `<name>.svg.validation.failed.json` and does not overwrite an existing validated SVG. The failure marker blocks delivery until a successful re-export clears it.

Recheck every final SVG with `python <helper-dir>/validate_svg.py <image.svg> --profile PROFILE` (replace PROFILE as instructed below). Require exit code zero and status `pass`; retain `<image.svg>.validation.json` and the provenance README. Do not accept a missing, stale, modified, failed or policy-mismatched receipt. Fix the cause and re-export; do not delete a failure marker, alter a receipt, relax the policy or mark an unchecked file as compliant. Do not run the gate merely as an informational warning. For a user-requested nondefault policy, pass the corresponding explicit CLI flags (for example `--math-mode path --math-fontset stix`, `--no-wrap`, `--clip-mode auto` or `--raw-fonts`) and document why. A preexisting script setting alone is not user authorization for a less strict profile.

Read-only audits and legacy SVG repairs may produce a structural report but cannot create a render-event receipt for an already-rendered SVG. MATLAB/non-Matplotlib backends cannot obtain this Python renderer receipt unless the export workflow actually supports it. Preserve the requested backend, state this limitation, inspect the output, and do not claim gate PASS. If execution or a required check is unavailable, identify the blocker and do not deliver an unverified SVG as compliant.

A passing gate verifies renderer evidence, editable text/outlined math as selected, font declarations, vector policy, selected no-wrap policy and final file identity. It does not prove actual glyph installation, Office/Visio rendering, safe removal of every clip, geometry correctness or scientific correctness. Inspect previews and report unresolved warnings and target-application validation separately. U+2060 remains strictly opt-in.

Use `--profile diagram` for diagrams. The default acceptance policy is `svg_math_mode="path"`, `math_fontset="stix"`, Office font normalization enabled, vector-only SVG, `svg_clip_mode="preserve"`, and `svg_visio_no_wrap=False`. Separate math and prose into separate Text artists; mathematical glyphs must be outlined while ordinary labels remain editable. Never inherit `svg_math_mode="text"` from a project merely because it was present before. Only an explicit current-task user override may change this policy. The data-plot profile is not a substitute for passing the diagram profile.
