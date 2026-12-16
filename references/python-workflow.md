# Python / matplotlib workflow

The bundled Python helpers use matplotlib and NumPy, plus the standard library. Copy `assets/python/pubfig.py`, `figure_io.py`, `svg_fonts.py`, `svg_clips.py`, `svg_math.py`, `svg_nowrap.py`, `validate_svg.py`, `panel_captions.py`, and `svg_gate_manifest.json`, plus `assets/palette-catalog.json` and the `assets/palette-licenses/` notices into the project helper directory; preserve local customizations. Put the catalog alongside the helpers. Third-party palette packages are not needed at runtime. Use an existing project environment when possible. Python is the default backend; figures default to Chinese (`zh`) without a language question. Export SVG, PNG and PDF for each figure unless the user explicitly requests other formats.

## Integration

```python
from pathlib import Path
import matplotlib.pyplot as plt
from pubfig import Config, publication_style, format_label, apply_style, validate, export_figure

cfg = Config(profile="ieee-column", palette="ggsci-aaas",
             latin_font="Times New Roman", cjk_font="SimSun",
             font_size=9, xlabel_size=9, ylabel_size=9,
             line_width=1.25, add_markers=False, resolution=600)

with publication_style(cfg):
    fig, ax = plt.subplots(layout="constrained")
    ax.plot(time_ms, current_ka)  # existing data and calculations stay unchanged
    ax.set_xlabel(format_label("时间", "ms", cfg.language))
    ax.set_ylabel(format_label("电流", "kA", cfg.language))
    apply_style(fig, cfg)
    report = validate(fig, cfg)
    paths = export_figure(fig, Path("figures/current"), cfg,
                          generator=Path(__file__).resolve())
```

For English use `language="en"`, `format_label("time", "ms", "en")`, and `format_label("current", "kA", "en")`. The formatter produces plain text and does not translate names. It preserves the supplied unit string; when a compound unit contains its own slash, consider supplying an explicit grouped unit or an equivalent negative-exponent form to avoid an ambiguous sequence of slashes.

For added curves use `Config(palette="tol-bright")` or another categorical name from [palettes.md](palettes.md). `get_palette("ggsci-npg", n=4)` returns a discrete subset; `get_colormap("crameri-vik-r", n=256)` returns a reversed continuous map. These APIs reject cross-kind use. An explicit scalar map, its normalization and data remain unchanged by `apply_style`.

## Office-compatible SVG export

`Config(svg_office_compatible=True)` is the default. `export_figure` post-processes SVG only; PNG, PDF, EPS and TIFF rendering is unchanged. Matplotlib keeps its internal font stack (`Times New Roman`, `SimSun`), while the Office-facing SVG can request the localized CJK family name `宋体` and a single family name per safe run.

Plain mixed-script text is divided into contiguous CJK and Latin `tspan` runs without changing characters. The helper does not add `xml:lang`, force bold weight, or convert text to paths. It respects custom family names and `gid='pubfig-preserve'`; complex math and existing `tspan` structures are retained when they cannot be changed safely, with a warning when applicable.

Run `python examples/svg_office_demo.py` to generate a same-figure raw/normalized comparison and typography probe. The PNG is the matplotlib reference. This example has not been checked in Word or PowerPoint; see [svg-office.md](svg-office.md) for manual insertion steps and the existing-file repair CLI.
## Fonts and math

The family stack is `["Times New Roman", "SimSun"]`: matplotlib uses the Latin font where glyphs exist and the Chinese font for CJK glyphs. Use the same stack for labels, legend text, and annotations; do not set an entire mixed label to SimSun. Normal unit strings remain upright. Mathtext uses Times Roman/Italic/Bold through custom font settings; write units inside formula text as `\mathrm{...}`. Full external LaTeX is disabled by default. Colorbar labels use `format_label` too.

`validate` reports missing configured fonts and basic bounding-box clipping. Do not suppress missing-glyph warnings. After drawing, visually inspect PDF/PNG for unsupported symbols and mixed-script layout; a configured family name alone does not establish which font was rendered. `Config()` and `format_label` default to `zh`; an explicit language must be `zh` or `en`. Do not ask for language when the default is sufficient.

## Styling and export boundaries

For an existing figure whose geometry and styling must remain intact, use
`export_figure(fig, base_path, cfg, restyle=False)`. This skips artist styling,
canvas resizing, background replacement and typography resets; it only applies
export renderer settings and explicitly configured SVG compatibility. Ordinary
calls retain `restyle=True` and their established data-plot behavior. Use the
separate `scientific-diagram` package to construct topology or control diagrams.

`Config(svg_clip_mode="preserve")` keeps clipping by default. `auto` and `remove`
are explicit options; unknown geometry stays unchanged in `auto`, and `remove`
warns about possible overflow. The standalone `svg_clips.py` CLI is also copied
with the helpers and supports existing SVGs. Never remove data-plot clips merely
to make an Office import look different.

`publication_style` uses a temporary rc context, setting the profile, typography, and color cycle before artists are created. `apply_style` adjusts existing axes/text and ordinary Line2D curves; it leaves data arrays, limits, scales, positions, images, collections, bar colors, scalar colormaps, and statistical quantities untouched. Style complex chart series explicitly at creation using `cfg.colors` where scientifically appropriate. Mark semantic text/artists/axes with `gid="pubfig-preserve"` to retain their local style. Legend handles inherit source curve styles.

Call `export_figure` within the context. It defaults to SVG, PNG, PDF and also supports EPS and TIF/TIFF. It embeds TrueType fonts in PDF/PS where supported and preserves text nodes in SVG. The default Office option adjusts safe font-family declarations in SVG only; recipients still need the requested fonts installed. Exports keep the exact configured canvas size (`bbox_inches=None`); fix crowded layouts before export rather than using tight cropping to change publication dimensions. Use constrained layout or explicit margins. The helper writes provenance to README immediately after each export and replaces its own matching entry on regeneration.

Config defaults mirror MATLAB: 3.5 in × 0.62 aspect, 9 pt axes/labels, 10 pt title, 8 pt legend, 9 pt colorbar, 1.25 pt data lines, 0.75 pt axes, 5 pt enabled markers, grid off. All these controls are configurable with snake_case fields. Supported profile widths and frozen palette colors are shared in the style specification.

Tick marks point inward. The rc context sets both X/Y tick directions to `in`; `apply_style` also sets `direction="in"` with `which="both"` on existing axes, including minor ticks. Tick numbers remain outside. Tick visibility, extra sides, and whether minor ticks are enabled remain unchanged.

English descriptive axis and colorbar labels use sentence case: capitalize the initial letter, preserve the remaining supplied spelling, acronym/symbol case, and unit case. For example, `Time (ms)`, `Current (kA)`, `RMS current (kA)`.

Set `Config(svg_math_mode="path", math_fontset="stix")` for Office-portable formulas. The default data-plot appearance remains unchanged.

For explicitly requested Visio no-wrap only, set `Config(svg_visio_no_wrap=True)`. The default is False. See [Office SVG reference](svg-office.md) for the Word Joiner implementation and limits.

### SVG delivery gate

Copy the complete helper bundle. `export_figure()` automatically requires a valid SVG receipt; a structural failure raises `SVGValidationError`. Recheck with `python assets/python/validate_svg.py figure.svg --profile data` and explicit policy flags for authorized overrides. Retain the receipt and the provenance README. For a custom exporter call `figure_io.export_validated_svg(fig, path, vector_only=False, svg_math_mode=cfg.svg_math_mode, math_fontset=cfg.math_fontset, svg_office_compatible=cfg.svg_office_compatible, latin_font=cfg.latin_font, cjk_font=cfg.cjk_font, svg_clip_mode=cfg.svg_clip_mode, svg_visio_no_wrap=cfg.svg_visio_no_wrap, resolution=cfg.resolution, language=cfg.language, generator=__file__)` inside the existing Matplotlib style context. Do not bypass with raw savefig. A gate pass is not an Office rendering test.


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
