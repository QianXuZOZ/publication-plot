# Python / matplotlib workflow

The bundled `assets/python/pubfig.py` uses matplotlib and its existing numpy dependency, plus the standard library. Copy `assets/palette-catalog.json` alongside the helper and retain the palette license notices; third-party palette packages are not needed at runtime. Use an existing project environment when possible. Python is the default backend; figures default to Chinese (`zh`) without a language question. Export SVG, PNG and PDF for each figure unless the user explicitly requests other formats.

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

## Fonts and math

The family stack is `["Times New Roman", "SimSun"]`: matplotlib uses the Latin font where glyphs exist and the Chinese font for CJK glyphs. Use the same stack for labels, legend text, and annotations; do not set an entire mixed label to SimSun. Normal unit strings remain upright. Mathtext uses Times Roman/Italic/Bold through custom font settings; write units inside formula text as `\mathrm{...}`. Full external LaTeX is disabled by default. Colorbar labels use `format_label` too.

`validate` reports missing configured fonts and basic bounding-box clipping. Do not suppress missing-glyph warnings. After drawing, visually inspect PDF/PNG for unsupported symbols and mixed-script layout; a configured family name alone does not establish which font was rendered. `Config()` and `format_label` default to `zh`; an explicit language must be `zh` or `en`. Do not ask for language when the default is sufficient.

## Styling and export boundaries

`publication_style` uses a temporary rc context, setting the profile, typography, and color cycle before artists are created. `apply_style` adjusts existing axes/text and ordinary Line2D curves; it leaves data arrays, limits, scales, positions, images, collections, bar colors, scalar colormaps, and statistical quantities untouched. Style complex chart series explicitly at creation using `cfg.colors` where scientifically appropriate. Mark semantic text/artists/axes with `gid="pubfig-preserve"` to retain their local style. Legend handles inherit source curve styles.

Call `export_figure` within the context. It defaults to SVG, PNG, PDF and also supports EPS and TIF/TIFF. It embeds TrueType fonts in PDF/PS where supported and preserves text nodes in SVG. SVG text requires the fonts on the recipient's system. Exports keep the exact configured canvas size (`bbox_inches=None`); fix crowded layouts before export rather than using tight cropping to change publication dimensions. Use constrained layout or explicit margins. The helper writes provenance to README immediately after each export and replaces its own matching entry on regeneration.

Config defaults mirror MATLAB: 3.5 in × 0.62 aspect, 9 pt axes/labels, 10 pt title, 8 pt legend, 9 pt colorbar, 1.25 pt data lines, 0.75 pt axes, 5 pt enabled markers, grid off. All these controls are configurable with snake_case fields. Supported profile widths and frozen palette colors are shared in the style specification.

Tick marks point inward. The rc context sets both X/Y tick directions to `in`; `apply_style` also sets `direction="in"` with `which="both"` on existing axes, including minor ticks. Tick numbers remain outside. Tick visibility, extra sides, and whether minor ticks are enabled remain unchanged.

English descriptive axis and colorbar labels use sentence case: capitalize the initial letter, preserve the remaining supplied spelling, acronym/symbol case, and unit case. For example, `Time (ms)`, `Current (kA)`, `RMS current (kA)`.
