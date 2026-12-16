# Python API and export

The diagram helper is Python-first and uses Matplotlib for editable vector primitives. It is independent of the publication-plot skill. Another explicitly requested vector backend may be used if available, but do not claim it has the same API or feature coverage.

## Helper files

Copy files from the installed skill's `assets/python/` into the target project as needed:

- `diagram.py` for diagram components, routing, validation, and export.
- `figure_io.py` for export and image provenance support.
- `svg_fonts.py`, `svg_clips.py`, `svg_math.py`, and `svg_nowrap.py` for SVG normalization and math-only outlines used by export.
- `panel_captions.py` for language-aware panel captions and geometry checks.
- `validate_svg.py` and `svg_gate_manifest.json` for the mandatory delivery gate and version/hash preflight.

Keep these files together in the project helper directory; do not import from another installed skill or from the monorepo's `shared/` source tree. If using colors from the shared palette catalog, also copy the catalog and its license notices into the project. A palette is optional and not a prerequisite for drawing diagrams.

## Config and methods

`DiagramConfig` defaults are:

```python
DiagramConfig(
    kind="diagram", language="zh", width=3.5, height=2.5,  # inches
    font_size=9, line_width=0.9, resolution=600,
    svg_office_compatible=True, svg_clip_mode="preserve",
    latin_font="Times New Roman", cjk_font="SimSun",
    math_fontset="stix", svg_math_mode="path", svg_visio_no_wrap=False,
    power_color="black", signal_color="#1f77b4",
)
```

Set `kind="topology"` for a topology diagram. `Diagram(cfg=None, ax=None)` creates axis-off, equal-aspect axes when none are supplied; with a supplied axis, it leaves that axis's limits alone. The API includes:

- `block(id, xy, size, label, **styles)` and `node(id, xy, label, kind="bus", **styles)`; node kinds are `bus`, `generator`, `renewable`, `load`, or `transformer`
- `connect(source, target, via=None, label=None, **styles)`, where endpoints may be component IDs or `(id, port)` pairs; ports are `east`, `west`, `north`, `south`, or `center`
- `junction(xy, id=None, **styles)`, `region(id, xy, size, label=None, **styles)`, and `text(xy, value, **styles)`
- `validate()`, which returns `{ok, warnings, checked}` with counts for components, connections, and texts. Its checks are best-effort geometry checks only.
- `export(base, formats=("svg", "png", "pdf"), generator=None)`, which returns output paths.

`export_diagram(fig, base, cfg=None, formats=("svg", "png", "pdf"), generator=None)` exports an existing figure without applying diagram style. Use it when a figure has already been drawn and should be preserved.

```python
from diagram import Diagram, DiagramConfig

diagram = Diagram(cfg=DiagramConfig(kind="topology", language="zh"))
diagram.node("bus", (0.3, 0.5), "母线", kind="bus")
diagram.node("load", (0.8, 0.5), "负荷", kind="load")
diagram.connect(("bus", "east"), ("load", "west"), label="支路")
report = diagram.validate()
paths = diagram.export("figures/network")
```

Figure `width` and `height` are in inches. All `xy` values are centers in data coordinates. `block` and `region` sizes use data units; node positions are centers, and an optional node `size` scales its symbol geometry. `via` is a sequence of `(x, y)` waypoints in the same coordinates. A bare endpoint ID attaches to the visible boundary toward the other endpoint; an explicit port selects that side or center. Component styles accept Matplotlib patch or line properties such as `facecolor`, `edgecolor`, `color`, `linewidth`, `linestyle`, `alpha`, and `zorder`; explicit values win. Labels are drawn exactly as supplied; the helper does not translate or infer their meaning.

Follow the source model and keep an explicit layout; do not rearrange an existing graph unless asked. Use supplied labels and connections rather than deriving unprovided topology from the helper's geometry.

## SVG clipping and fonts

- `svg_clip_mode="preserve"` is the default and leaves clip paths unchanged.
- `"auto"` is opt-in. It removes only a clip reference proven redundant for supported primitive geometry and simple user-space rectangle clips. Curves, text, images, groups, transforms, complex definitions, external stylesheets, unsupported CSS, and uncertain stroke bounds are left unchanged with a reason or warning.
- `"remove"` force-removes parseable clip-path URL references in element attributes and inline CSS. It warns that appearance may change. Use it only when explicitly requested and inspect the affected figure.
- Office-compatible SVG font normalization changes safe font-family declarations for Office-oriented use. It does not embed fonts or convert text to paths. The target computer still needs the chosen fonts.

No general Office or Visio compatibility claim follows from exporting a valid SVG. Check the actual SVG in the target application when interoperability matters.

Keep Chinese prose and MathText formulas in separate `Text` artists when they
would otherwise share a line. Matplotlib's math parser can bypass the ordinary
CJK font fallback for a string containing `$...$`; this is a rendering issue
before SVG normalization, so changing SVG family names cannot recover a missing
glyph. The helper warns about this input. The control example composes prose and formulas as separate artists. SVG export defaults to outlining only MathText; ordinary text remains editable. Set svg_math_mode="text" for legacy editable math, or "all_path" for all outlines. The math fontset is independent of the Latin font.

For clip behavior and the same-renderer positive/negative control, run
`python examples/svg_clip_demo.py` from the skill directory and inspect
`docs/svg-clips/`. Optional Chrome/Chromium produces the comparison previews;
the normalizer itself has no browser dependency. Auto mode deliberately keeps
stylesheet-bearing SVGs, including ordinary Matplotlib exports, when the CSS
cascade makes bounds uncertain. Use selective source-level `clip_on=False`
only for objects whose full geometry is known to belong in the figure.

The supported new-drawing path is Python. If MATLAB is explicitly requested, work only from the user's existing MATLAB artifact and data; do not fabricate data or claim feature parity with the Python diagram API.

## Output checks

Export requested formats from the same source figure. Inspect the SVG text and vector structure as well as a PNG preview at final size; check endpoints, crossings, junction dots, labels, line visibility, and clipping. Compare PDF and PNG appearance when both are requested. Keep existing fonts, sizes, and styles unless the task specifies a change.

Image generation requires a `README.md` beside the output images that maps the generating code path to each output filename. The bundled export helper maintains this provenance entry; check that it names the actual generator and does not duplicate existing entries. An SVG and a raster preview cannot prove that the diagram matches a physical or algorithmic model: compare with the user-supplied source and report any remaining ambiguity.

## Font defaults and equation portability

Chinese flowcharts/schematics: SimSun plus Times New Roman. English ordinary labels: Times New Roman alone. STIX is the independent default math fontset; `math_fontset="custom"` restores the configured Latin math mapping. The SVG Chinese family is `宋体`. An optional STIXGeneral Latin font must be installed and recognized by Office. Math-only outlining is scoped to SVG, not PDF or PNG. Mixed prose/math in a single MathText artist is outlined as a whole; separate artists keep prose editable. Matplotlib's private SVG renderer interface is used and must be regression tested against its installed version.

## Opt-in Visio no-wrap

Set `DiagramConfig(svg_visio_no_wrap=True)` **only on an explicit request** to prevent automatic line breaks. The default is False, including when Office SVG compatibility is enabled. After font and clip handling, `svg_nowrap.py` inserts U+2060 Word Joiner between characters of safe single-line Latin/Han labels, including unpositioned inline tspan font-run boundaries. It preserves coordinates, paths, font attributes, marked equations, explicit multiline text, protected subtrees, and complex text it cannot prove safe; it reports skipped objects and is idempotent. The option does not change source artists, PDF, PNG, or other formats. All-path SVG does not need this pass. Invisible characters can affect copy, search, ligatures or text measurement; inspect the target application.

Existing SVG: `python assets/python/svg_nowrap.py input.svg --output output_nowrap.svg`. Use `--in-place` only when explicitly replacing the input. The library API `normalize_svg_nowrap(svg_path, output_path=...)` returns inserted joiner and skipped-object counts. This is a compatibility workaround, not a guarantee for all Visio versions.

### SVG delivery gate

For the SVG phase of a custom exporter, call `figure_io.export_validated_svg(fig, svg_path, generator=__file__, language=cfg.language, resolution=cfg.resolution, latin_font=cfg.latin_font, cjk_font=cfg.cjk_font, math_fontset=cfg.math_fontset, svg_math_mode=cfg.svg_math_mode, svg_office_compatible=cfg.svg_office_compatible, svg_clip_mode=cfg.svg_clip_mode, svg_visio_no_wrap=cfg.svg_visio_no_wrap, vector_only=True)` in the same rendering context. The normal diagram export does this automatically. Recheck `python assets/python/validate_svg.py figure.svg --profile diagram`. Use explicit nondefault CLI flags only for authorized overrides. Keep the matching JSON receipt, and do not claim PASS for a raw or legacy SVG or after a failed export. Visual, Office/Visio and scientific checks remain separate.


## Panel captions (multi-panel figures)

After styling and arranging all axes, register all captions together using the
shared helper. Reserve sufficient physical margins and row spacing first; do
not rely on a fixed negative fraction of the axes height or on tight cropping.
If using constrained/tight layout, draw and finalize it before adding captions
(e.g. `fig.canvas.draw(); fig.set_layout_engine(None)`); do not rerun it afterward.

```python
from panel_captions import add_panel_captions, validate_panel_captions

# ax_a and ax_b are already laid out and styled on fig.
panels = [(ax_a, "(a) 故障位置"), (ax_b, "(b) 电流响应")]
# For language="en" instead supply "(a) Fault location", "(b) Current response".
add_panel_captions(fig, panels, language=cfg.language,
                   font_size=cfg.font_size, latin_font=cfg.latin_font,
                   cjk_font=cfg.cjk_font, math_fontset=cfg.math_fontset,
                   svg_math_mode=cfg.svg_math_mode)
validate_panel_captions(fig)
```

- Default `zh`: below-center, 0.18 in below the lowest X decoration. Allow
  0.22–0.30 in between the caption bottom and the next frame (helper enforces
  the range; set `row_gap_in` only for explicit spacing overrides).
- Default `en`: above-left, 4.5 pt above the frame. Leave any shared top legend
  above all top-row captions with adequate clearance.
- One explicit `position="below-center"` or `"above-left"` overrides the
  language throughout this figure. `position="inside-left"` is allowed only
  for an explicitly requested compact layout with clear internal space and
  bare markers; `pad_pt`, `font_size`, and `fontweight` are explicit overrides.
  For different explicit positions within one figure or other unusual
  requirements, place manually and inspect rather than forcing the helper.
- Group several axes as `([ax_a, ax_b], "(a) Group description")`. For a
  topology region inside a single axes, pass an explicit figure-fraction
  `matplotlib.transforms.Bbox.from_extents(x0, y0, x1, y1)` covering the complete
  region including decorations. The group is centered/aligned using that box.
- For path-mode math, supply separate pieces such as
  `(ax_a, ["(a) 正序电流", r"$i_d$"])`. The helper builds independent text
  artists on a common baseline, preserving ordinary text editability. Use
  one normal string for a plain caption without math.
- The helper uses an Agg-compatible renderer and measures the finished layout;
  it deliberately does not resize the canvas or move axes. If space is
  insufficient, it raises and removes the attempted captions. Use
  `remove_panel_captions(fig)`, adjust layout, and register again.
  The shared export flow revalidates registered captions (including SVG gate
  failure reporting); for a custom exporter call `validate_panel_captions(fig)`
  before saving. It checks rendered bounding boxes, not every arbitrary
  annotation or internal schematic artist. Inspect final PNG/PDF/SVG previews,
  especially an inner marker's clearance and custom manually placed captions.
