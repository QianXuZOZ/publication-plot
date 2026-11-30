# Runtime palette recommendations

The default categorical palette is **`ggsci-aaas`**. A request for a particular palette takes precedence. Before new plotting work, explain one concrete recommendation and the chosen palette in one short sentence; use existing chart information without blocking on another approval. If special characteristics justify a different palette, choose it and explain why. If no such information is available, use the default. When restyling existing results, preserve meaningful series colors and scalar maps unless recoloring is requested.

The following choices are workflow recommendations, not official journal requirements or universal rankings. They follow categorical/sequential/diverging/cyclic distinctions from [Matplotlib](https://matplotlib.org/stable/users/explain/colors/colormaps.html), [ColorBrewer](https://colorbrewer2.org/), and the [SciencePlots palette gallery](https://github.com/garrettj403/SciencePlots/wiki/Gallery).

| Chart characteristics | Primary recommendation | Reason / practical limit |
| --- | --- | --- |
| Ordinary line/scatter comparisons, no special constraints, up to 10 groups | `ggsci-aaas` | Default discrete palette; keep group identities fixed across panels |
| Grouped bars, up to 8 groups | `brewer-dark2` | Distinct categorical fills |
| Box/violin distributions with broad fills, up to 8 groups | `brewer-set2` | Softer fills support outlines and distribution detail |
| Color-vision accessibility prioritized | `tol-high-contrast` for 1–3; `tol-bright` for 4–7; `tol-muted` for 8–10 | Match category count; beyond ten use facets/extra encoding rather than claiming arbitrary CVD-safe colors |
| More than 10 categories, without a CVD-safe constraint | `colorcet-glasbey` | Up to 256 discrete colors; split dense displays and avoid relying on color alone |
| Grayscale categorical printing | `monochrome` | Four grays, with line styles, markers or facets as needed |
| Explicit dark categorical background | `tol-light` | Lighter colors; nine-color capacity; this changes palette selection, not the figure background automatically |
| User wants the uploaded four-color anchor family | `custom-glasbey` | Preserve the four anchors and append eight selected Glasbey colors |
| Ordered continuous magnitude (heatmap, surface, contour) | `crameri-batlow` | Sequential scalar map |
| Scalar deviation around a scientifically meaningful center | `crameri-vik` | Diverging scalar map; set normalization center only when justified |
| Phase/direction or periodic scalar quantity | `crameri-romao` | Cyclic scalar map |

Other catalog palettes remain available for explicit style preferences; [palettes.md](palettes.md) lists all 21 categorical palettes and eight continuous maps. Light colors may need thicker lines or filled areas. Do not claim AAAS/NPG/Glasbey are all colorblind-safe. Grayscale scalar printing needs a separately chosen explicit grayscale map; the categorical `monochrome` palette is not a continuous heatmap map.

## Python helper

```python
from pubfig import Config, recommend_palette, publication_style

choice = recommend_palette(chart_type="line", series_count=6)
print(choice["palette"], choice["reason"])  # ggsci-aaas
cfg = Config(palette=choice["palette"])

scalar = recommend_palette(chart_type="heatmap", scalar_kind="diverging")
# Use get_colormap(scalar['palette']) explicitly for that scalar mappable.
```

Arguments: `chart_type` (`line`, `bar`, `scatter`, `box`, `violin`, `categorical`, `heatmap`, `image`, `contour`, `surface`, `phase`), optional positive `series_count`, `scalar_kind` (`sequential`, `diverging`, `cyclic`), `colorblind_safe`, `monochrome`, `background` (`light`/`white` or `dark`/`black`), and `language` (`zh` default or `en`). Printing/CVD/background flags describe categorical recommendations. The helper reports capacity through `capacity` and `needs_extra_encoding`; it never changes data, limits, normalization or an existing figure. Select explicit user-requested palettes directly instead of overriding them with this helper.

MATLAB follows the same skill-level decision table. `pubfigConfig()` defaults to `ggsci-aaas`; pass a recommended categorical name explicitly when a different choice is appropriate. Scalar maps remain explicit `colormap(ax, pubfigColormap(name))` calls.
