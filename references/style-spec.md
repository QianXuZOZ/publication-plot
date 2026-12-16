# Publication figure style specification

## MATLAB public interfaces

```matlab
cfg = pubfigConfig(profile, palette, Name=Value)
pubfigApply(fig, cfg)
report = pubfigValidate(fig, cfg)
files = pubfigExport(fig, basePath, cfg, formats, generatorPath)
label = pubfigLabel(quantityName, unit, language)
[colors, canonicalName] = pubfigPalette(name)
[map, kind] = pubfigColormap(name, n)
```

`profile` accepts `ieee-column`, `ieee-wide`, `mdpi-column`, and `mdpi-wide`. Common aliases such as `ieee-single`, `ieee-double`, `mdpi-main`, and `mdpi-full` are normalized by `pubfigConfig`.

Supported overrides include `Language`, `Width`, `Height`, `AspectRatio`, `FontName`, `CjkFontName`, `Interpreter`, `StrictTimes`, `FontSize`, `TitleFontSize`, `XLabelFontSize`, `YLabelFontSize`, `ZLabelFontSize`, `LegendFontSize`, `ColorbarFontSize`, `LineWidth`, `AxesLineWidth`, `MarkerSize`, `AddMarkers`, `Resolution`, `BackgroundColor`, and `Grid`. The optional fifth export argument `generatorPath` records the plotting script in the output README; pass `mfilename('fullpath')` from that script. Without it, the export helper records its own path.

Default to Chinese (`zh`) and Python without asking. Explicit user choices override these defaults. Both backends' formatters default to `zh` and accept an explicit `en`, an already localized quantity name, and a known unit (or empty unit for dimensionless text). They never translate or infer scientific meaning. Examples: `时间/ms`, `电流/kA`; `Time (ms)`, `Current (kA)`.

Python equivalents are `Config`, `publication_style`, `format_label`, `apply_style`, `validate`, and `export_figure`; read [python-workflow.md](python-workflow.md). The profile widths and palettes below apply to both backends.

Interpret explicit `Width` and `Height` overrides in inches. Profile defaults perform their own centimeter-to-inch conversion. An empty width or height uses the selected profile default.

## Profiles

| Profile | Width | Default height | Purpose |
| --- | ---: | ---: | --- |
| `ieee-column` | 3.5 in | width x 0.62 | One IEEE column |
| `ieee-wide` | 7.16 in | width x 0.62 | Two IEEE columns |
| `mdpi-column` | 13.86 cm | width x 0.62 | Current MDPI main text width |
| `mdpi-wide` | 18.47 cm | width x 0.62 | Current MDPI full adjusted width |

Keep text at its configured point size when switching profiles. Do not scale rasterized text after export.

## Adjustable defaults

| Override | Default | Meaning |
| --- | ---: | --- |
| `Width` | profile width | Final figure width in inches |
| `Height` | width x 0.62 | Final figure height in inches |
| `Language` | `zh` | Chinese by default; explicit `en` selects English |
| `FontName` | `Times New Roman` | Latin letters, units, numerical ticks |
| `CjkFontName` | `SimSun` | Chinese glyphs in mixed-script titles, labels, legends, reference labels |
| `Interpreter` | `tex` | Enables MATLAB per-run mixed fonts; full LaTeX is opt-in |
| `FontSize` | 9 pt | Axes tick labels and generic text |
| `AxesLineWidth` | 0.75 pt | Axes border and ruler width |
| `TitleFontSize` | 10 pt | Axes title |
| `XLabelFontSize` | 9 pt | X-axis label |
| `YLabelFontSize` | 9 pt | Y-axis label |
| `ZLabelFontSize` | 9 pt | Z-axis label |
| `LegendFontSize` | 8 pt | Legend text |
| `ColorbarFontSize` | 9 pt | Colorbar ticks and label |
| `LineWidth` | 1.25 pt | Data-series line width |
| `MarkerSize` | 5 pt | Curve marker size when enabled |
| `AddMarkers` | `false` | Add sparse deterministic symbols to line-like curves |
| `Resolution` | 600 dpi | Raster export resolution |
| `Grid` | `off` | Axes grid state |

## Frozen palettes

The default categorical palette is `ggsci-aaas`. Before drawing, give a concrete palette recommendation using [palette-recommendations.md](palette-recommendations.md); preserve explicit choices and existing semantic colors.

The shared `assets/palette-catalog.json` is the source of truth for both backends: 21 categorical palettes and 8 continuous maps. [palettes.md](palettes.md) lists all names, counts, aliases, sources and API usage. For Python projects, copy `assets/python/pubfig.py`, `figure_io.py`, `svg_fonts.py`, and `svg_clips.py`, the JSON catalog, and `assets/palette-licenses/`; keep the catalog beside the helpers. The four original categorical palettes below are unchanged; `tol-muted` is separate from legacy `muted`. User-anchored `custom-glasbey` provides 12 colors. Continuous maps are explicitly applied to scalar data and are never installed automatically during style application.

- `colorblind`: `#0072B2 #D55E00 #009E73 #CC79A7 #E69F00 #56B4E9 #000000 #F0E442`
- `vivid`: `#0072BD #D95319 #EDB120 #7E2F8E #77AC30 #4DBEEE #A2142F`
- `muted`: `#4C72B0 #DD8452 #55A868 #C44E52 #8172B3 #937860 #DA8BC3 #8C8C8C`
- `monochrome`: `#000000 #383838 #686868 #989898`

Cycle line styles as `-`, `--`, `:`, `-.`. With `AddMarkers=true`, cycle curve symbols as `o`, `s`, `^`, `d`, `v`, `>`, `<`, `p`, and place at most eight symbols along long curves. Assign styles by graphics-object creation order and continue deterministically after the color list is exhausted. `AddMarkers=false` removes symbols from line, stair, errorbar, and stem curves without hiding scatter data.

## Typography and drawing defaults

- Chinese glyphs: SimSun (宋体); Latin glyphs, numbers and upright units: Times New Roman, including within mixed labels. Numerical ticks remain Times New Roman.
- MATLAB may list SimSun under the localized family name `宋体`; the config resolves that installed alias. This is the same preferred font family, not a substitution to another Chinese typeface.
- Interpreter: `tex` by default and under `StrictTimes=true`. Explicit LaTeX is opt-in; CJK text needs a mixed-font-capable interpreter instead. LaTeX formulas can override normal font choices, so verify exported appearance.
- Axes ticks and generic text: 9 pt; title: 10 pt; X/Y/Z labels: 9 pt; legend: 8 pt; colorbar: 9 pt.
- Title and X/Y/Z-label font sizes are forced to `FontSizeMode='manual'`; axes `LabelFontSizeMultiplier` and `TitleFontSizeMultiplier` therefore cannot overwrite configured sizes.
- Semantic text tagged `pubfig-preserve` is snapshotted and restored around axes/ruler styling, preventing indirect resets of its font size, mode, font, interpreter, weight, or color.
- CJK/Latin mixed text in titles, labels, legends, and reference-line labels uses per-run font switching under `tex`; ordinary Latin-only text keeps Times New Roman. Reapplying style must not duplicate font commands or change the label's semantic text.
- Data line: 1.25 pt; axes: 0.75 pt; marker: 5 pt when enabled.
- Background: white; axes box and top layer: enabled; grid: off unless overridden.
- Tick marks: inward for major and minor ticks; numerical tick labels stay outside. Apply this explicitly to existing axes as well as new ones. Python uses X/Y rc directions `in` plus `tick_params(axis='both', which='both', direction='in')`; MATLAB axes use `TickDir='in'`. Preserve tick visibility and the choice of tick sides.
- Reference lines: neutral gray, dashed, 0.9 pt.

Apply colors to line, stair, errorbar, scatter, bar, area, histogram, and stem objects. Style `yyaxis`, subplot, and tiled-layout axes independently. For surface, mesh, image, and heatmap charts, style typography, axes, colorbars, and export only; preserve the data colormap.

## Validation rules

MATLAB validation reapplies safe style settings and reports semantic warnings. Python validation reports warnings without changing scientific content; call `apply_style` first. Check installed fonts, missing labels/units, excess legend entries and layout crowding. Chinese slash-separated units count as present. Missing font names, missing-glyph warnings and clipped text must be reported. Never synthesize scientific labels or units. Check PDF font embedding and raster previews when possible rather than treating a configured font name as proof of the rendered glyph font.

## Export rules

- Default formats for each figure: SVG, PNG and PDF, in both backends. Explicit format selections override this default.
- PDF and EPS: request vector content with embedded fonts when supported by MATLAB.
- MATLAB may export CJK glyphs as vector outlines and map Times New Roman to PDF's Times-Roman. This can preserve appearance while losing editable Chinese text; inspect the actual font table before promising font embedding or text editability. Python's checked PDF route embeds SimSun and Times New Roman and is preferable when those editable font resources are required.
- PNG and TIFF: export at the configured resolution, 600 dpi by default.
- Set figure and paper dimensions before export and use a white background.
- If `exportgraphics` is unavailable, fall back to `print` with equivalent device and resolution settings.
- Python SVG keeps editable text and defaults to safe Office-oriented font-family declarations; recipients need the configured fonts. `Config(svg_office_compatible=False)` preserves raw matplotlib SVG. The postprocessor touches SVG only, leaves PNG/PDF/EPS/TIFF routes unchanged, and preserves unsafe or complex text structures with warnings. For the localized CJK family name and repair CLI, read [svg-office.md](svg-office.md). MATLAB SVG uses `print -dsvg -painters` for compatibility with releases where `exportgraphics` does not support SVG. Avoid tight export cropping that changes final physical dimensions.
- Immediately maintain a README provenance entry in every output image directory with output filename and generating code path, preserving manual content and avoiding duplicate entries. Include previews and regenerated outputs.

English descriptive axis and colorbar labels use sentence case: capitalize the initial letter, preserve the remaining supplied spelling, acronym/symbol case, and unit case. For example, `Time (ms)`, `Current (kA)`, `RMS current (kA)`.

## Multi-panel captions in MATLAB

Follow the same figure-level language rule as Python. For Chinese, measure the
axes/group rectangle and its rendered `TightInset` after `drawnow`; with
inches as the layout unit, position a separate caption text/annotation under
the lowest X-axis decoration, centered on the group. Keep 0.15–0.22 in to the
upper decoration and 0.22–0.30 in before the next panel's top frame. Reserve
space using the tiled layout/axes positions before adding caption annotations.
For English, place a left-aligned title/annotation above the outer upper-left
frame with 4–5 pt gap; use sentence case, and reserve the top row for the
shared legend. Use regular 9–9.5 pt text unless the requested hierarchy
specifies otherwise. Use the configured Chinese/Latin fonts with separate
text runs when necessary. Check rendered extents and export previews at
final figure size; the Python caption helper and its gate do not validate
MATLAB artists. Do not move existing titles in a read-only audit or silently
mix title positions.
