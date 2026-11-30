# Integrated palette catalog

Both backends use `assets/palette-catalog.json` (schema 1). Runtime needs no network, SciencePlots, R, cmcrameri or Colorcet installation. Copy the JSON alongside project helpers and retain `assets/palette-licenses/` notices. Rebuild intentionally with `scripts/build_palette_catalog.py` and its build-only dependencies; cached source inputs, hashes and package versions record numeric provenance.

## Categorical palettes: independent curves and groups

| Family | Canonical names (color count) | Source |
| --- | --- | --- |
| Existing, unchanged | `colorblind` (8), `vivid` (7), `muted` (8), `monochrome` (4) | Existing skill |
| Paul Tol | `tol-bright` (7), `tol-vibrant` (7), `tol-muted` (10), `tol-high-contrast` (3), `tol-light` (9) | [SciencePlots](https://github.com/garrettj403/SciencePlots/tree/master/src/scienceplots/styles/color) |
| Journal-inspired | `ggsci-npg` (10), `ggsci-aaas` (10), `ggsci-nejm` (8), `ggsci-lancet` (9), `ggsci-jama` (7) | [ggsci](https://github.com/nanxstats/ggsci) |
| ColorBrewer | `brewer-dark2` (8), `brewer-set1` (9), `brewer-set2` (8), `brewer-paired` (12), `brewer-accent` (8) | [ColorBrewer data](https://github.com/axismaps/colorbrewer/blob/master/export/colorbrewer.json) |
| Many categories | `colorcet-glasbey` (256) | [Colorcet](https://colorcet.holoviz.org/user_guide/Categorical.html) |
| User reference + Glasbey | `custom-glasbey` (12) | User image anchors plus selected colors from the frozen Glasbey pool |

Glasbey freezes the white-background variant `glasbey_bw_minc_20_maxl_70`; use the first N colors, not interpolation. Hundreds of available colors do not imply hundreds of overlaid curves are readable. Light colors need sufficient area/contrast against white; do not claim every palette here is colorblind-safe. ggsci palettes are inspired by journal figures, not official journal requirements.

`custom-glasbey` (alias `reference-glasbey`) keeps the uploaded image's first four colors exactly, in order: `#0005E6`, `#FEA500`, `#F60507`, `#38A464`. The remaining eight colors are selected from the frozen Colorcet Glasbey pool to improve separation from the colors already chosen; they are not interpolated mixtures. `assets/custom-palettes.json` records the selection rules and source indices; `scripts/extend_reference_palette.py` reproduces them. The main catalog builder merges this manifest on every rebuild, so the extension is retained. This seeded palette is not claimed to be colorblind-safe, especially given its red/green anchors. The default categorical palette is `ggsci-aaas`; use `custom-glasbey` when the task requests its fixed anchors.

For bilingual comparison galleries, keep datasets and limits identical between languages and honor the requested number of curves; localize titles, legends, quantity names and unit separators. If the requested curve count exceeds a palette's capacity, explicitly note color cycling and distinguish repeated colors with line styles rather than pretending extra unique colors were added to that palette.

**`muted` and `tol-muted` differ.** Legacy aliases stay compatible: `bright` → `vivid`, `journal` → `muted`, `mono`/`grayscale`/`greyscale` → `monochrome`, `okabe-ito`/`color-blind` → `colorblind`. New aliases: `npg`, `aaas`, `nejm`, `lancet`, `jama`, `glasbey`. Use prefixed canonical names in new scripts. Names are case-insensitive; underscores normalize to hyphens.

## Continuous maps: scalar data

| Kind | Canonical names | Meaning |
| --- | --- | --- |
| Sequential | `crameri-batlow`, `colorcet-fire`, `brewer-blues` | Ordered magnitude |
| Diverging | `crameri-vik`, `colorcet-coolwarm`, `brewer-rdbu` | Deviations around a meaningful center |
| Cyclic | `crameri-romao`, `colorcet-colorwheel` | Phase/direction with equivalent endpoints |

Sources: [cmcrameri / Scientific colour maps](https://github.com/callumrollo/cmcrameri), [Colorcet](https://github.com/holoviz/colorcet), and ColorBrewer. Tables are frozen at 256 RGB samples, rounded to nine decimal places. ColorBrewer maps interpolate the original 9/11-class anchors linearly in RGB. Crameri/Colorcet maps are sampled from the pinned package versions in the catalog.

Append `-r` to reverse a continuous map (`_r` is accepted too). `batlow`, `vik`, `romao` alias their Crameri names. Resampling interpolates frozen RGB rows; size 1 returns the first sample. Category APIs reject continuous names, and continuous APIs reject category names. Normalization limits and scientific data are never changed. Center a diverging scale only when the scientific meaning supports that center.

## Runtime recommendation

Use [palette-recommendations.md](palette-recommendations.md) to recommend a named palette from chart type, group count, background, accessibility and printing needs before new plotting. Explicit user choices take precedence.

## Python

```python
from pubfig import Config, get_palette, get_colormap
cfg = Config(palette="tol-bright")  # default is ggsci-aaas
colors = get_palette("ggsci-npg", n=4)
image = ax.imshow(existing_matrix, cmap=get_colormap("crameri-batlow"))
```

`PALETTES` maps category names to hex tuples; `COLORMAPS` exposes continuous metadata including `kind`. `get_palette` returns all colors or the first N and rejects requests beyond capacity. Configure ordinary curve colors through `Config`. For separate semantic per-series colors, tag artists with `gid='pubfig-preserve'` so a later `apply_style` does not overwrite them. Pass a continuous map explicitly to `imshow`, `pcolormesh`, `contourf`, `scatter`, or `set_cmap`; styling preserves it.

## MATLAB

```matlab
cfg = pubfigConfig('ieee-column', 'tol-bright');
[colors, canonicalName] = pubfigPalette('ggsci-npg');
h = plot(time_ms, current_ka, 'Color', colors(1,:));
set(h, 'Tag', 'pubfig-preserve'); % preserve a semantic per-series color
[map, kind] = pubfigColormap('crameri-vik-r', 256);
colormap(ax, map); % apply explicitly to the intended scalar-data axes
```

`pubfigPalette` returns the full categorical RGB matrix; slice rows for fewer groups. `pubfigColormap` defaults to 256 rows and returns `kind` too. Both load the catalog from the helper directory first, then its parent for the installed skill layout. `pubfigApply` never installs a new scalar colormap.
