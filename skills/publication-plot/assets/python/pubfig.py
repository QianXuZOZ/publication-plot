"""Plotting-only publication helpers; requires matplotlib >= 3.6 for font fallback."""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
import json
from numbers import Integral
import re

import matplotlib as mpl
from cycler import cycler
from matplotlib import font_manager
from matplotlib.text import Text
from matplotlib.colors import ListedColormap
import numpy as np
if __package__:
    from .svg_fonts import SVGFontWarning, normalize_svg_fonts
    from .figure_io import export_files, record_provenance as _record_provenance
else:
    from svg_fonts import SVGFontWarning, normalize_svg_fonts
    from figure_io import export_files, record_provenance as _record_provenance


WIDTHS = {"ieee-column": 3.5, "ieee-wide": 7.16,
          "mdpi-column": 13.86 / 2.54, "mdpi-wide": 18.47 / 2.54}
def _load_catalog():
    for path in (Path(__file__).with_name("palette-catalog.json"),
                 Path(__file__).resolve().parent.parent / "palette-catalog.json"):
        if path.is_file():
            catalog = json.loads(path.read_text(encoding="utf-8"))
            if catalog.get("schema_version") != 1:
                raise ValueError("Unsupported publication-plot palette catalog schema")
            return catalog
    raise FileNotFoundError("Copy palette-catalog.json alongside pubfig.py")


CATALOG = _load_catalog()
PALETTES = {entry["name"]: tuple(entry["colors"]) for entry in CATALOG["categorical"]}
COLORMAPS = {entry["name"]: entry for entry in CATALOG["continuous"]}
ALIASES = {entry["alias"]: entry["name"] for entry in CATALOG["aliases"]}
DEFAULT_PALETTE = "ggsci-aaas"


def _canonical(name):
    key = str(name).strip().lower().replace("_", "-")
    return ALIASES.get(key, key)


def get_palette(name=DEFAULT_PALETTE, n=None):
    """Return categorical hex colors; never interpolate category identities."""
    key = _canonical(name)
    if key in COLORMAPS:
        raise ValueError(f"{name!r} is continuous; use get_colormap instead")
    if key not in PALETTES:
        raise ValueError(f"Unknown categorical palette: {name}")
    colors = PALETTES[key]
    if n is None:
        return colors
    if isinstance(n, bool) or not isinstance(n, Integral) or not 1 <= n <= len(colors):
        raise ValueError(f"n must be an integer from 1 to {len(colors)}")
    return colors[:n]


def get_colormap(name, n=256):
    """Build an explicit continuous map; '-r' reverses the frozen table."""
    key = str(name).strip().lower().replace("_", "-")
    reverse = key.endswith("-r")
    key = _canonical(key[:-2] if reverse else key)
    if key in PALETTES:
        raise ValueError(f"{name!r} is categorical; use get_palette instead")
    if key not in COLORMAPS:
        raise ValueError(f"Unknown continuous colormap: {name}")
    if isinstance(n, bool) or not isinstance(n, Integral) or n < 1:
        raise ValueError("n must be a positive integer")
    table = np.asarray(COLORMAPS[key]["rgb"], dtype=float)
    if reverse:
        table = table[::-1]
    positions = np.linspace(0, 1, n)
    source = np.linspace(0, 1, len(table))
    rgb = np.column_stack([np.interp(positions, source, table[:, channel]) for channel in range(3)])
    return ListedColormap(rgb, name=key + ("-r" if reverse else ""))


def recommend_palette(chart_type="line", series_count=None, *, scalar_kind=None,
                      colorblind_safe=False, monochrome=False, background="light",
                      language="zh"):
    """Recommend from explicit chart requirements; do not mutate a figure.

    User-selected palettes take precedence at the calling workflow. Printing,
    colorblind and dark-background flags describe categorical plots. Scalar
    maps are selected by meaning, not by sampling a category palette.
    """
    _language(language)
    if series_count is not None and (isinstance(series_count, bool)
            or not isinstance(series_count, Integral) or series_count < 1):
        raise ValueError("series_count must be a positive integer or None")
    chart = str(chart_type).strip().lower().replace("_", "-")
    supported = {"line", "bar", "scatter", "box", "violin", "categorical",
                 "heatmap", "image", "contour", "surface", "phase"}
    if chart not in supported:
        raise ValueError(f"Unsupported chart type: {chart_type}")
    background = {"white": "light", "black": "dark"}.get(background, background)
    if background not in ("light", "dark"):
        raise ValueError("background must be light/white or dark/black")
    scalar = chart in {"heatmap", "image", "contour", "surface", "phase"}
    if scalar:
        if monochrome:
            raise ValueError("Choose an explicit grayscale scalar map for monochrome scalar data")
        kind = scalar_kind or ("cyclic" if chart == "phase" else "sequential")
        options = {
            "sequential": ("crameri-batlow", "连续数值大小适合顺序色图。", "Ordered scalar magnitudes need a sequential map."),
            "diverging": ("crameri-vik", "围绕有意义中心的正负偏差适合发散色图。", "Deviations around a meaningful center need a diverging map."),
            "cyclic": ("crameri-romao", "相位或方向首尾相接，适合循环色图。", "Phase or direction wraps around and needs a cyclic map."),
        }
        if kind not in options:
            raise ValueError("scalar_kind must be sequential, diverging or cyclic")
        name, zh, en = options[kind]
        return {"palette": name, "kind": kind, "reason": zh if language == "zh" else en,
                "capacity": None, "needs_extra_encoding": False}
    if scalar_kind is not None:
        raise ValueError("scalar_kind applies only to scalar chart types")
    count = series_count or 1
    if monochrome:
        name, zh, en = "monochrome", "灰阶打印使用黑白灰，并配合线型区分。", "Grayscale printing uses monochrome colors plus line styles."
    elif colorblind_safe:
        if count <= 3:
            name = "tol-high-contrast"
        elif count <= 7:
            name = "tol-bright"
        else:
            name = "tol-muted"
        zh, en = "色觉友好优先，按组数选择Tol色板。", "Prioritize color-vision accessibility with a Tol palette sized for the groups."
    elif background == "dark":
        name, zh, en = "tol-light", "深色背景优先较亮的分类颜色。", "A dark background calls for lighter categorical colors."
    elif count > 10:
        name, zh, en = "colorcet-glasbey", "组数超过AAAS的10色，使用更多离散类别颜色。", "More than ten groups exceed AAAS capacity; use a larger categorical palette."
    elif chart in {"box", "violin"} and count <= 8:
        name, zh, en = "brewer-set2", "箱线或小提琴图的大面积填充适合柔和分类颜色。", "Box and violin fills benefit from softer categorical colors."
    elif chart == "bar" and count <= 8:
        name, zh, en = "brewer-dark2", "分组柱状图使用清晰的分类色块。", "Grouped bars benefit from clear categorical fills."
    else:
        name, zh, en = DEFAULT_PALETTE, "常规少量曲线或类别使用默认AAAS配色。", "Use the default AAAS palette for ordinary small categorical comparisons."
    capacity = len(PALETTES[name])
    extra = series_count is not None and series_count > capacity
    reason = zh if language == "zh" else en
    if extra:
        reason += (f" 当前有{series_count}组，色板仅{capacity}色，需结合分面、线型或直接标注。" if language == "zh" else
                   f" There are {series_count} groups but only {capacity} colors; use facets, line styles or direct labels.")
    return {"palette": name, "kind": "categorical", "reason": reason,
            "capacity": capacity, "needs_extra_encoding": extra}


LINESTYLES = ("-", "--", ":", "-.")
MARKERS = ("o", "s", "^", "d", "v", ">", "<", "p")


def _language(language: str) -> str:
    if language not in ("zh", "en"):
        raise ValueError("language must be 'zh' or 'en'")
    return language


def format_label(name: str, unit: str | None, language: str = "zh") -> str:
    """Format localized labels; sentence-case English prose, preserve symbols."""
    _language(language)
    name = name.strip()
    if not name:
        raise ValueError("quantity name must not be empty")
    if (language == "en" and re.match(r"^[a-z]", name)
            and not re.fullmatch(r"[A-Za-z](?:[_^].+)?", name)):
        name = name[0].upper() + name[1:]
    unit = (unit or "").strip()
    if not unit:
        return name
    return f"{name}/{unit}" if language == "zh" else f"{name} ({unit})"


@dataclass(frozen=True)
class Config:
    language: str = "zh"
    profile: str = "ieee-column"
    palette: str = DEFAULT_PALETTE
    width: float | None = None
    height: float | None = None
    aspect_ratio: float = 0.62
    latin_font: str = "Times New Roman"
    cjk_font: str = "SimSun"
    font_size: float = 9
    title_size: float = 10
    xlabel_size: float = 9
    ylabel_size: float = 9
    zlabel_size: float = 9
    legend_size: float = 8
    colorbar_size: float = 9
    line_width: float = 1.25
    axes_line_width: float = 0.75
    marker_size: float = 5
    add_markers: bool = False
    resolution: int = 600
    grid: bool = False
    svg_office_compatible: bool = True
    svg_clip_mode: str = "preserve"
    svg_math_mode: str = "text"
    math_fontset: str = "custom"
    svg_visio_no_wrap: bool = False

    def __post_init__(self):
        _language(self.language)
        if not isinstance(self.svg_visio_no_wrap, bool):
            raise ValueError("svg_visio_no_wrap must be a bool")
        if self.svg_math_mode not in {"text", "path", "all_path"}:
            raise ValueError("svg_math_mode must be text, path or all_path")
        if self.math_fontset not in {"custom", "stix", "stixsans", "dejavuserif", "dejavusans", "cm"}:
            raise ValueError("unsupported math_fontset")
        if not isinstance(self.svg_office_compatible, bool):
            raise ValueError("svg_office_compatible must be a bool")
        if self.svg_clip_mode not in {"preserve", "auto", "remove"}:
            raise ValueError("svg_clip_mode must be preserve, auto or remove")
        if self.profile not in WIDTHS:
            raise ValueError("unknown publication profile")
        get_palette(self.palette)
        for name in ("aspect_ratio", "font_size", "title_size", "xlabel_size", "ylabel_size",
                     "zlabel_size", "legend_size", "colorbar_size", "line_width", "axes_line_width", "marker_size"):
            if getattr(self, name) <= 0:
                raise ValueError(f"{name} must be positive")
        if any(value is not None and value <= 0 for value in (self.width, self.height)):
            raise ValueError("width and height must be positive")
        if self.resolution < 72:
            raise ValueError("resolution must be at least 72 dpi")

    @property
    def size(self):
        width = self.width if self.width is not None else WIDTHS[self.profile]
        return width, self.height if self.height is not None else width * self.aspect_ratio

    @property
    def colors(self):
        return get_palette(self.palette)

    @property
    def families(self):
        return [self.latin_font, self.cjk_font]


def publication_style(cfg: Config):
    """Temporary rc context; enter before creating artists and exporting."""
    return mpl.rc_context({
        "figure.figsize": cfg.size, "figure.facecolor": "white", "axes.facecolor": "white",
        "font.family": cfg.families, "font.size": cfg.font_size,
        "axes.titlesize": cfg.title_size, "axes.labelsize": cfg.xlabel_size,
        "xtick.labelsize": cfg.font_size, "ytick.labelsize": cfg.font_size,
        "xtick.direction": "in", "ytick.direction": "in",
        "legend.fontsize": cfg.legend_size, "legend.frameon": False,
        "axes.linewidth": cfg.axes_line_width, "axes.grid": cfg.grid,
        "axes.prop_cycle": cycler(color=cfg.colors), "lines.linewidth": cfg.line_width,
        "lines.markersize": cfg.marker_size, "text.usetex": False,
        "mathtext.fontset": cfg.math_fontset, "mathtext.rm": cfg.latin_font,
        "mathtext.it": cfg.latin_font + ":italic", "mathtext.bf": cfg.latin_font + ":bold",
        "pdf.fonttype": 42, "ps.fonttype": 42, "svg.fonttype": "none",
        "savefig.dpi": cfg.resolution, "savefig.bbox": None,
    })


def _preserved(artist):
    return getattr(artist, "_pubfig_panel_caption", False) or artist.get_gid() == "pubfig-preserve" or (
        getattr(artist, "axes", None) is not None
        and artist.axes.get_gid() == "pubfig-preserve")


def _style_text(text, cfg, size=None):
    if not _preserved(text):
        text.set_fontfamily(cfg.families)
        text.set_usetex(False)
        if size is not None:
            text.set_fontsize(size)


def apply_style(fig, cfg: Config):
    """Style existing artists without changing data, limits, scales or colormaps."""
    fig.set_size_inches(*cfg.size, forward=False)
    fig.set_facecolor("white")
    protected = {id(child) for artist in fig.findobj()
                 if artist.get_gid() == "pubfig-preserve" for child in artist.findobj()}
    # Materialize tick artists so the family stack covers numeric ticks too.
    for ax in fig.axes:
        if not _preserved(ax):
            ax.get_xticklabels()
            ax.get_yticklabels()
    for text in fig.findobj(match=Text):
        if id(text) not in protected:
            _style_text(text, cfg)
    for ax in fig.axes:
        if _preserved(ax):
            continue
        is_colorbar = getattr(ax, "_colorbar", None) is not None
        size = cfg.colorbar_size if is_colorbar else cfg.font_size
        ax.set_facecolor("white")
        ax.grid(cfg.grid)
        ax.tick_params(axis="both", which="both", direction="in",
                       width=cfg.axes_line_width, labelsize=size)
        for tick in (*ax.get_xticklabels(), *ax.get_yticklabels()):
            _style_text(tick, cfg, size)
        for spine in ax.spines.values():
            if not _preserved(spine):
                spine.set_linewidth(cfg.axes_line_width)
        _style_text(ax.title, cfg, cfg.title_size)
        _style_text(ax.xaxis.label, cfg, cfg.colorbar_size if is_colorbar else cfg.xlabel_size)
        _style_text(ax.yaxis.label, cfg, cfg.colorbar_size if is_colorbar else cfg.ylabel_size)
        if hasattr(ax, "zaxis"):
            _style_text(ax.zaxis.label, cfg, cfg.zlabel_size)
            for tick in ax.get_zticklabels():
                _style_text(tick, cfg, cfg.font_size)
        index = 0
        for line in ax.lines:
            if _preserved(line):
                continue
            # Reference lines (axes-coordinate transforms) retain semantic styling.
            if line.get_transform() != ax.transData:
                continue
            line.set_color(cfg.colors[index % len(cfg.colors)])
            line.set_linestyle(LINESTYLES[index % len(LINESTYLES)])
            line.set_linewidth(cfg.line_width)
            line.set_marker(MARKERS[index % len(MARKERS)] if cfg.add_markers else "None")
            if cfg.add_markers:
                line.set_markersize(cfg.marker_size)
                line.set_markevery(max(1, (len(line.get_xdata()) + 7) // 8))
            index += 1
        legend = ax.get_legend()
        if legend is not None and not _preserved(legend):
            legend.set_frame_on(False)
            for text in (*legend.get_texts(), legend.get_title()):
                _style_text(text, cfg, cfg.legend_size)
            # Update stale legend proxies when legend was created before styling.
            sources, labels = ax.get_legend_handles_labels()
            by_label = dict(zip(labels, sources))
            for proxy, text in zip(legend.legend_handles, legend.get_texts()):
                source = by_label.get(text.get_text())
                if source in ax.lines and hasattr(proxy, "set_color") and not _preserved(proxy):
                    proxy.set_color(source.get_color())
                    proxy.set_linestyle(source.get_linestyle())
                    proxy.set_linewidth(source.get_linewidth())
                    proxy.set_marker(source.get_marker())
    return fig


def _may_omit_unit(label):
    dimensionless = ("index", "count", "probability", "ratio", "fraction", "normalized",
                     "per unit", "p.u.", "pu", "索引", "序号", "数量", "概率", "比值", "归一化")
    return (bool(label) and "/" not in label and not re.search(r"\([^()]+\)|\[[^\[\]]+\]", label)
            and not any(word in label.lower() for word in dimensionless))


def validate(fig, cfg: Config):
    """Report style/content warnings; never invent labels or units."""
    messages = []
    for family in cfg.families:
        properties = font_manager.FontProperties(family=[family])
        try:
            font_manager.findfont(properties, fallback_to_default=False)
        except ValueError:
            fallback = font_manager.findfont(properties)
            messages.append(f"Missing font {family!r}; matplotlib fallback: {fallback}")
    fig.canvas.draw()
    renderer = fig.canvas.get_renderer() if hasattr(fig.canvas, "get_renderer") else None
    for i, ax in enumerate(fig.axes, 1):
        if _preserved(ax) or getattr(ax, "_colorbar", None) is not None:
            continue
        for axis, label in (("x", ax.get_xlabel()), ("y", ax.get_ylabel())):
            if not label:
                messages.append(f"Axes {i}: missing {axis}-axis label")
            elif _may_omit_unit(label):
                messages.append(f"Axes {i}: {axis}-axis label may omit units; verify scientific intent")
        legend = ax.get_legend()
        if legend is not None and len(legend.get_texts()) > 8:
            messages.append(f"Axes {i}: legend has more than eight entries")
    if renderer is not None:
        bounds = fig.bbox
        # Axes tight bounds include only the ticks actually drawn within limits;
        # findobj(Text) also includes unused locator ticks outside the view.
        for artist in (*fig.axes, *fig.texts, *fig.legends):
            if not artist.get_visible():
                continue
            box = artist.get_tightbbox(renderer)
            if box is None:
                continue
            if box.x0 < bounds.x0 - 1 or box.y0 < bounds.y0 - 1 or box.x1 > bounds.x1 + 1 or box.y1 > bounds.y1 + 1:
                messages.append("Axes decorations or figure text may be clipped")
    return {"profile": cfg.profile, "language": cfg.language, "warnings": messages}


def export_figure(fig, base_path, cfg: Config, formats=("svg", "png", "pdf"), *, generator=None, restyle=True):
    """Export with legacy data styling, or preserve an existing figure entirely.

    ``restyle=False`` skips style application, canvas resizing, font changes and
    background replacement. Only renderer options and SVG compatibility apply.
    """
    if not isinstance(restyle, bool):
        raise ValueError("restyle must be a bool")
    if restyle:
        apply_style(fig, cfg)
    context = publication_style(cfg) if restyle else mpl.rc_context({
        "svg.fonttype": "none", "pdf.fonttype": 42, "ps.fonttype": 42,
        "savefig.bbox": None,
    })
    with context:
        return export_files(fig, base_path, formats, resolution=cfg.resolution,
                            generator=generator or __file__, facecolor="white" if restyle else None,
                            svg_office_compatible=cfg.svg_office_compatible,
                            latin_font=cfg.latin_font, cjk_font=cfg.cjk_font,
                            svg_clip_mode=cfg.svg_clip_mode, svg_math_mode=cfg.svg_math_mode,
                            svg_visio_no_wrap=cfg.svg_visio_no_wrap,
                            math_fontset=cfg.math_fontset, vector_only=False, language=cfg.language)
