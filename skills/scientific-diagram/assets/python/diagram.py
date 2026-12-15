"""Small, explicit Matplotlib helpers for scientific topology and flow diagrams.

The helpers only draw the geometry and labels supplied by the caller. They do
not infer electrical connections, control behavior, or scientific semantics.
"""
from __future__ import annotations

from dataclasses import dataclass
import math
from pathlib import Path
import re
from typing import Any, Iterable
import warnings

import matplotlib.pyplot as plt
from matplotlib import font_manager
from matplotlib import rc_context
from matplotlib.ft2font import FT2Font
from matplotlib.lines import Line2D
from matplotlib.patches import Circle, FancyArrowPatch, Rectangle, RegularPolygon
from matplotlib.text import Text


@dataclass
class DiagramConfig:
    """Rendering defaults. Coordinates and component sizes use data units."""

    kind: str = "diagram"
    language: str = "zh"
    width: float = 3.5
    height: float = 2.5
    font_size: float = 9
    line_width: float = 0.9
    resolution: int = 600
    svg_office_compatible: bool = True
    svg_clip_mode: str = "preserve"
    latin_font: str = "Times New Roman"
    cjk_font: str = "SimSun"
    power_color: str = "black"
    signal_color: str = "#1f77b4"
    math_fontset: str = "stix"
    svg_math_mode: str = "path"
    svg_visio_no_wrap: bool = False

    def __post_init__(self) -> None:
        if not isinstance(self.svg_visio_no_wrap, bool):
            raise ValueError("svg_visio_no_wrap must be a bool")
        if self.svg_math_mode not in {"text", "path", "all_path"}:
            raise ValueError("svg_math_mode must be text, path or all_path")
        if self.math_fontset not in {"custom", "stix", "stixsans", "dejavuserif", "dejavusans", "cm"}:
            raise ValueError("unsupported math_fontset")
        if self.kind not in {"diagram", "topology"}:
            raise ValueError("kind must be 'diagram' or 'topology'")
        if self.language not in {"zh", "en"}:
            raise ValueError("language must be 'zh' or 'en'")
        for name in ("width", "height", "font_size", "line_width"):
            value = getattr(self, name)
            if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value) or value <= 0:
                raise ValueError(f"{name} must be a positive finite number")
        if isinstance(self.resolution, bool) or not isinstance(self.resolution, int) or self.resolution < 72:
            raise ValueError("resolution must be an integer of at least 72 dpi")
        if self.svg_clip_mode not in {"preserve", "auto", "remove"}:
            raise ValueError("svg_clip_mode must be 'preserve', 'auto', or 'remove'")
        if not isinstance(self.svg_office_compatible, bool):
            raise ValueError("svg_office_compatible must be a bool")
        for name in ("latin_font", "cjk_font", "power_color", "signal_color"):
            if not isinstance(getattr(self, name), str) or not getattr(self, name).strip():
                raise ValueError(f"{name} must be a non-empty string")


_PORTS = {"east", "west", "north", "south", "center"}
_ROLES = {"power", "signal"}
_NODE_KINDS = {"generator", "renewable", "load", "transformer", "bus"}


def _pair(value: Any, name: str) -> tuple[float, float]:
    if isinstance(value, (str, bytes)):
        raise ValueError(f"{name} must be a pair of finite numbers")
    try:
        if len(value) != 2:
            raise ValueError(f"{name} must be a pair of finite numbers")
        pair = (float(value[0]), float(value[1]))
    except (TypeError, IndexError, ValueError) as error:
        if isinstance(error, ValueError) and str(error).startswith(name):
            raise
        raise ValueError(f"{name} must be a pair of finite numbers") from error
    if not all(math.isfinite(item) for item in pair):
        raise ValueError(f"{name} must be a pair of finite numbers")
    return pair


def _positive_pair(value: Any, name: str) -> tuple[float, float]:
    pair = _pair(value, name)
    if pair[0] <= 0 or pair[1] <= 0:
        raise ValueError(f"{name} values must be positive")
    return pair


def _role_color(role: str, cfg: DiagramConfig) -> str:
    if role not in _ROLES:
        raise ValueError("role must be 'power' or 'signal'")
    return cfg.power_color if role == "power" else cfg.signal_color


def _is_cjk_char(char: str) -> bool:
    code = ord(char)
    return (0x2E80 <= code <= 0x9FFF or 0xF900 <= code <= 0xFAFF
            or 0x20000 <= code <= 0x323AF or 0xFF00 <= code <= 0xFFEF)


def _mathtext_context(fig, cfg: DiagramConfig):
    """Use cfg fonts only for helper-created custom math text.

    Matplotlib stores ``math_fontfamily`` on each Text object, but the custom
    math font set itself comes from rcParams. Existing explicit custom math
    text therefore keeps its caller-owned rc configuration.
    """
    try:
        texts = fig.findobj(match=Text)
    except Exception:
        texts = []
    helper_custom = any(getattr(item, "_diagram_custom_mathfont", False) for item in texts)
    explicit_custom = any(item.get_math_fontfamily() == "custom"
                          and not getattr(item, "_diagram_custom_mathfont", False)
                          for item in texts)
    if not helper_custom or explicit_custom:
        return rc_context({})
    latin = cfg.latin_font
    settings = {
        "mathtext.fontset": "custom",
        "mathtext.rm": latin,
        "mathtext.it": f"{latin}:italic",
        "mathtext.bf": f"{latin}:bold",
        "mathtext.sf": latin,
        "mathtext.tt": latin,
        "mathtext.cal": f"{latin}:italic",
    }
    return rc_context(settings)


def _runtime_font_warnings(fig, cfg: DiagramConfig) -> list[str]:
    """Check configured font files and literal glyph coverage on this machine."""
    try:
        texts = fig.findobj(match=Text)
    except Exception:
        texts = []
    cache: dict[str, tuple[str | None, set[int]]] = {}
    messages: list[str] = []

    def load_font(family: str) -> tuple[str | None, set[int]]:
        if family not in cache:
            try:
                path = font_manager.findfont(font_manager.FontProperties(family=family),
                                             fallback_to_default=False)
                cache[family] = (path, set(FT2Font(path).get_charmap()))
            except Exception:
                cache[family] = (None, set())
        return cache[family]

    needs_cjk = cfg.language == "zh" or any(any(_is_cjk_char(ch) for ch in artist.get_text()) for artist in texts)
    for family in dict.fromkeys((cfg.latin_font, cfg.cjk_font) if needs_cjk else (cfg.latin_font,)):
        if load_font(family)[0] is None:
            messages.append(f"configured font {family!r} is not installed; Matplotlib may substitute a font")

    for artist in texts:
        value = artist.get_text()
        for line in value.splitlines() or [value]:
            has_cjk = any(_is_cjk_char(char) for char in line)
            has_math = len(re.findall(r"(?<!\\)\$", line)) >= 2
            if has_cjk and has_math:
                messages.append(
                    f"Text {value!r} mixes CJK prose and MathText on one line; use separate Text artists for prose and formulas"
                )
                break
        # MathText symbols use their configured math font mapping; literal text
        # outside dollar-delimited expressions is checked against real char maps.
        chunks = value.split("$")
        literal = "".join(chunks[::2])
        families = artist.get_fontfamily()
        missing: dict[str, set[int]] = {}
        for char in literal:
            if char.isspace():
                continue
            is_cjk = _is_cjk_char(char)
            preferred = cfg.cjk_font if is_cjk else cfg.latin_font
            candidates = list(dict.fromkeys([preferred, *families]))
            if not any(ord(char) in load_font(family)[1] for family in candidates):
                missing.setdefault(preferred, set()).add(ord(char))
        for family, codes in missing.items():
            sample = ", ".join(f"U+{code:04X}" for code in sorted(codes)[:5])
            messages.append(f"font fallback for {artist.get_text()!r}: {family!r} lacks glyph(s) {sample}")
    return list(dict.fromkeys(messages))


def _rect_bbox(center: tuple[float, float], size: tuple[float, float], angle: float = 0) -> tuple[float, float, float, float]:
    cx, cy = center
    width, height = size
    if angle % 360 == 0:
        return cx - width / 2, cy - height / 2, cx + width / 2, cy + height / 2
    theta = math.radians(angle)
    half_w = abs(width * math.cos(theta)) / 2 + abs(height * math.sin(theta)) / 2
    half_h = abs(width * math.sin(theta)) / 2 + abs(height * math.cos(theta)) / 2
    return cx - half_w, cy - half_h, cx + half_w, cy + half_h


def _bbox_contains(outer: tuple[float, float, float, float], inner: tuple[float, float, float, float], tol: float = 1e-9) -> bool:
    return (inner[0] >= outer[0] - tol and inner[1] >= outer[1] - tol
            and inner[2] <= outer[2] + tol and inner[3] <= outer[3] + tol)


def _bbox_overlap_area(first: tuple[float, float, float, float], second: tuple[float, float, float, float]) -> float:
    width = min(first[2], second[2]) - max(first[0], second[0])
    height = min(first[3], second[3]) - max(first[1], second[1])
    return max(0.0, width) * max(0.0, height)


class Diagram:
    """Draw a supplied graph model while retaining its explicit geometry.

    IDs are checked before artists are added. Positions are never derived from
    electrical or control-system conventions. An existing axes may be passed
    as ``ax``; its limits and other formatting are left alone.
    """

    def __init__(self, cfg: DiagramConfig | None = None, ax=None):
        self.cfg = cfg or DiagramConfig()
        if ax is None:
            self.fig, self.ax = plt.subplots(figsize=(self.cfg.width, self.cfg.height), dpi=self.cfg.resolution)
            self.ax.set_axis_off()
            self.ax.set_aspect("equal", adjustable="box")
            self._owns_axes = True
        else:
            self.ax = ax
            self.fig = ax.figure
            self._owns_axes = False
        self._components: dict[str, dict[str, Any]] = {}
        self._connections: list[dict[str, Any]] = []
        self._texts: list[dict[str, Any]] = []
        self._extents: list[tuple[float, float, float, float]] = []
        self._text_extents: list[tuple[float, float, float, float]] = []
        if self._owns_axes:
            self.ax.set_xlim(0, 1)
            self.ax.set_ylim(0, 1)

    def _check_new_id(self, identifier: Any) -> str:
        if not isinstance(identifier, str) or not identifier.strip():
            raise ValueError("component id must be a non-empty string")
        if identifier in self._components:
            raise ValueError(f"duplicate component id: {identifier!r}")
        return identifier

    def _font_kwargs(self, **overrides) -> dict[str, Any]:
        result = {"fontsize": self.cfg.font_size,
                  "fontfamily": ([self.cfg.latin_font, self.cfg.cjk_font]
                                  if self.cfg.language == "zh" else [self.cfg.latin_font]),
                  "math_fontfamily": self.cfg.math_fontset}
        result.update(overrides)
        return result

    def _draw_text(self, xy: tuple[float, float], value: str, *, color="black", fontsize=None,
                   ha="center", va="center", zorder=4, clip_on=True, **styles) -> Text:
        if not isinstance(value, str):
            raise TypeError("text and labels must be strings")
        if any(_is_cjk_char(ch) for ch in value) and "fontfamily" not in styles:
            styles["fontfamily"] = [self.cfg.latin_font, self.cfg.cjk_font]
        text = Text(x=float(xy[0]), y=float(xy[1]), text=value,
                    color=color, ha=ha, va=va, zorder=zorder, clip_on=clip_on,
                    **self._font_kwargs(fontsize=fontsize or self.cfg.font_size, **styles))
        if text.get_math_fontfamily() == "custom" and "math_fontfamily" not in styles:
            text._diagram_custom_mathfont = True
        return text

    def _add_component(self, identifier: str, *, center: tuple[float, float], bbox: tuple[float, float, float, float],
                       kind: str, artist=None, artists: Iterable[Any] = (), labels: Iterable[tuple[Text, tuple[float, float, float, float] | None]] = ()):
        all_artists = list(artists)
        if artist is not None:
            all_artists.insert(0, artist)
        # All artists and labels are fully constructed before any canvas change.
        for item in all_artists:
            if isinstance(item, Rectangle) or isinstance(item, Circle) or isinstance(item, RegularPolygon):
                self.ax.add_patch(item)
            else:
                self.ax.add_artist(item)
        for text, parent_bbox in labels:
            self.ax.add_artist(text)
            self._texts.append({"artist": text, "parent_bbox": parent_bbox,
                                "description": f"label on {identifier!r}"})
        self._components[identifier] = {"center": center, "bbox": bbox, "kind": kind,
                                        "artists": all_artists}
        self._extents.append(bbox)
        self._update_limits()
        return artist if artist is not None else (all_artists[0] if all_artists else None)

    def _update_limits(self) -> None:
        if not self._owns_axes or not self._extents:
            return
        # Include actual rendered text bounds so external labels remain visible.
        # A second pass accounts for the small data-unit change after autosizing.
        for _ in range(2):
            if self._texts:
                with _mathtext_context(self.fig, self.cfg):
                    self.fig.canvas.draw()
                inverse = self.ax.transData.inverted()
                renderer = self.fig.canvas.get_renderer()
                self._text_extents = []
                for item in self._texts:
                    box = inverse.transform_bbox(item["artist"].get_window_extent(renderer))
                    self._text_extents.append((box.x0, box.y0, box.x1, box.y1))
            all_extents = self._extents + self._text_extents
            x0 = min(box[0] for box in all_extents)
            y0 = min(box[1] for box in all_extents)
            x1 = max(box[2] for box in all_extents)
            y1 = max(box[3] for box in all_extents)
            span_x, span_y = max(x1 - x0, 0.25), max(y1 - y0, 0.25)
            padx, pady = max(0.08, span_x * 0.08), max(0.08, span_y * 0.08)
            self.ax.set_xlim(x0 - padx, x1 + padx)
            self.ax.set_ylim(y0 - pady, y1 + pady)

    def block(self, id: str, xy, size, label: str, **styles):
        """Add a labeled rectangular block centered at ``xy``."""
        identifier = self._check_new_id(id)
        center = _pair(xy, "xy")
        width, height = _positive_pair(size, "size")
        if not isinstance(label, str):
            raise TypeError("label must be a string")
        role = styles.pop("role", "power")
        default_color = _role_color(role, self.cfg)
        facecolor = styles.pop("facecolor", "white")
        edgecolor = styles.pop("edgecolor", styles.pop("color", default_color))
        linewidth = styles.pop("linewidth", styles.pop("lw", self.cfg.line_width))
        linestyle = styles.pop("linestyle", styles.pop("ls", "-"))
        alpha = styles.pop("alpha", None)
        zorder = styles.pop("zorder", 2)
        angle = styles.pop("angle", 0)
        if not isinstance(angle, (int, float)) or not math.isfinite(angle):
            raise ValueError("angle must be a finite number")
        text_color = styles.pop("label_color", styles.pop("textcolor", edgecolor))
        text_size = styles.pop("label_fontsize", styles.pop("font_size", self.cfg.font_size))
        text_weight = styles.pop("fontweight", "normal")
        rect = Rectangle((center[0] - width / 2, center[1] - height / 2), width, height,
                         angle=angle, rotation_point="center", facecolor=facecolor,
                         edgecolor=edgecolor, linewidth=linewidth, linestyle=linestyle,
                         alpha=alpha, zorder=zorder, **styles)
        bbox = _rect_bbox(center, (width, height), angle)
        label_artist = self._draw_text(center, label, color=text_color, fontsize=text_size,
                                       zorder=zorder + 0.1, fontweight=text_weight)
        return self._add_component(identifier, center=center, bbox=bbox, kind="block", artist=rect,
                                   labels=[(label_artist, bbox)])

    def node(self, id: str, xy, label: str, kind: str = "bus", **styles):
        """Add a generator, renewable source, load, transformer, or bus symbol."""
        identifier = self._check_new_id(id)
        center = _pair(xy, "xy")
        if not isinstance(label, str):
            raise TypeError("label must be a string")
        if kind not in _NODE_KINDS:
            raise ValueError(f"kind must be one of {sorted(_NODE_KINDS)}")
        role = styles.pop("role", "power")
        default_color = _role_color(role, self.cfg)
        shared_color = styles.pop("color", None)
        edgecolor = styles.pop("edgecolor", shared_color or default_color)
        facecolor = styles.pop("facecolor", "white")
        linewidth = styles.pop("linewidth", styles.pop("lw", self.cfg.line_width))
        linestyle = styles.pop("linestyle", styles.pop("ls", "-"))
        alpha = styles.pop("alpha", None)
        zorder = styles.pop("zorder", 3)
        text_color = styles.pop("label_color", styles.pop("textcolor", shared_color or edgecolor))
        text_size = styles.pop("label_fontsize", styles.pop("font_size", self.cfg.font_size))
        text_weight = styles.pop("fontweight", "normal")
        label_offset = _pair(styles.pop("label_offset", (0, 0)), "label_offset")
        size = styles.pop("size", 1.0)
        if isinstance(size, (int, float)):
            if not math.isfinite(size) or size <= 0:
                raise ValueError("node size must be positive")
            sx = sy = float(size)
        else:
            sx, sy = _positive_pair(size, "size")
            # A pair gives absolute width and height for the basic symbol.
            sx, sy = sx / 0.44, sy / 0.30
        common = {"edgecolor": edgecolor, "facecolor": facecolor, "linewidth": linewidth,
                  "linestyle": linestyle, "alpha": alpha, "zorder": zorder}
        text_kwargs = {"color": text_color, "fontsize": text_size, "fontweight": text_weight,
                       "zorder": zorder + 0.1}
        artists: list[Any] = []
        labels: list[tuple[Text, tuple[float, float, float, float] | None]] = []
        if kind == "generator":
            radius = 0.20 * sx
            main = Circle(center, radius=radius, **common, **styles)
            bbox = (center[0] - radius, center[1] - radius, center[0] + radius, center[1] + radius)
            label_xy = (center[0] + label_offset[0], center[1] + label_offset[1])
            labels.append((self._draw_text(label_xy, label, **text_kwargs), bbox if label_offset == (0, 0) else None))
        elif kind == "renewable":
            radius = 0.12 * min(sx, sy)
            ray_inner, ray_outer = 0.17 * min(sx, sy), 0.25 * min(sx, sy)
            main = Circle(center, radius=radius, **common, **styles)
            rays = []
            for index in range(8):
                theta = math.pi * index / 4
                rays.append(Line2D([center[0] + ray_inner * math.cos(theta), center[0] + ray_outer * math.cos(theta)],
                                   [center[1] + ray_inner * math.sin(theta), center[1] + ray_outer * math.sin(theta)],
                                   color=edgecolor, linewidth=linewidth, linestyle=linestyle,
                                   alpha=alpha, zorder=zorder))
            artists.extend(rays)
            radius = ray_outer
            bbox = (center[0] - radius, center[1] - radius, center[0] + radius, center[1] + radius)
            label_xy = (center[0] + label_offset[0], center[1] + 0.32 * sy + label_offset[1])
            labels.append((self._draw_text(label_xy, label, **text_kwargs), None))
        elif kind == "load":
            width, height = 0.44 * sx, 0.30 * sy
            main = Rectangle((center[0] - width / 2, center[1] - height / 2), width, height,
                             **common, **styles)
            bbox = _rect_bbox(center, (width, height))
            label_xy = (center[0] + label_offset[0], center[1] + label_offset[1])
            labels.append((self._draw_text(label_xy, label, **text_kwargs), bbox if label_offset == (0, 0) else None))
        elif kind == "transformer":
            radius = 0.14 * min(sx, sy)
            spacing = 0.13 * sx
            main = Circle((center[0] - spacing, center[1]), radius=radius, **common, **styles)
            artists.append(Circle((center[0] + spacing, center[1]), radius=radius,
                                  **common, **styles))
            extent = spacing + radius
            bbox = (center[0] - extent, center[1] - radius, center[0] + extent, center[1] + radius)
            label_xy = (center[0] + label_offset[0], center[1] - 0.28 * sy + label_offset[1])
            labels.append((self._draw_text(label_xy, label, **text_kwargs), None))
        else:  # bus
            length = 0.46 * sx
            main = Line2D([center[0] - length / 2, center[0] + length / 2], [center[1], center[1]],
                          color=edgecolor, linewidth=max(float(linewidth) * 3, 1.5),
                          linestyle=linestyle, alpha=alpha, zorder=zorder, **styles)
            bbox = (center[0] - length / 2, center[1] - 0.025 * sy,
                    center[0] + length / 2, center[1] + 0.025 * sy)
            label_xy = (center[0] + label_offset[0], center[1] - 0.24 * sy + label_offset[1])
            labels.append((self._draw_text(label_xy, label, **text_kwargs), None))
        return self._add_component(identifier, center=center, bbox=bbox, kind=kind, artist=main,
                                   artists=artists, labels=labels)

    def _parse_endpoint(self, reference: Any) -> tuple[str, str | None]:
        if isinstance(reference, tuple):
            if len(reference) != 2:
                raise ValueError("endpoint tuple must be (id, port)")
            identifier, port = reference
        else:
            identifier, port = reference, None
        if not isinstance(identifier, str) or identifier not in self._components:
            raise ValueError(f"unknown component id in connection endpoint: {identifier!r}")
        if port is not None:
            if not isinstance(port, str) or port not in _PORTS:
                raise ValueError(f"unknown port {port!r}; expected one of {sorted(_PORTS)}")
        return identifier, port

    def _port_point(self, identifier: str, port: str | None, toward: tuple[float, float]) -> tuple[float, float]:
        component = self._components[identifier]
        x0, y0, x1, y1 = component["bbox"]
        cx, cy = component["center"]
        if port is None:
            dx, dy = toward[0] - cx, toward[1] - cy
            span_x, span_y = max(x1 - x0, 1e-12), max(y1 - y0, 1e-12)
            if abs(dx) / span_x >= abs(dy) / span_y:
                port = "east" if dx >= 0 else "west"
            else:
                port = "north" if dy >= 0 else "south"
        if port == "center":
            return cx, cy
        if component["kind"] in {"generator", "renewable"}:
            radius = min(x1 - x0, y1 - y0) / 2
            vectors = {"east": (1, 0), "west": (-1, 0), "north": (0, 1), "south": (0, -1)}
            dx, dy = vectors[port]
            return cx + radius * dx, cy + radius * dy
        if port == "east":
            return x1, cy
        if port == "west":
            return x0, cy
        if port == "north":
            return cx, y1
        return cx, y0

    def connect(self, source, target, via=None, label: str | None = None, **styles):
        """Connect existing components; optional waypoints route the supplied path."""
        # Validate both IDs, both ports, waypoints, roles, and arrow syntax before
        # making any graphics changes.
        src_id, src_port = self._parse_endpoint(source)
        dst_id, dst_port = self._parse_endpoint(target)
        waypoints: list[tuple[float, float]] = []
        if via is not None:
            if isinstance(via, (str, bytes)):
                raise ValueError("via must be a sequence of (x, y) waypoint pairs")
            try:
                waypoints = [_pair(point, "via waypoint") for point in via]
            except TypeError as error:
                raise ValueError("via must be a sequence of (x, y) waypoint pairs") from error
        if label is not None and not isinstance(label, str):
            raise TypeError("connection label must be a string or None")
        role = styles.pop("role", "power")
        default_color = _role_color(role, self.cfg)
        color = styles.pop("color", default_color)
        arrowstyle = styles.pop("arrowstyle", "-")
        label_color = styles.pop("label_color", color)
        label_fontsize = styles.pop("label_fontsize", self.cfg.font_size)
        linewidth = styles.pop("linewidth", styles.pop("lw", self.cfg.line_width))
        linestyle = styles.pop("linestyle", styles.pop("ls", "-"))
        alpha = styles.pop("alpha", None)
        zorder = styles.pop("zorder", 1.5)
        mutation_scale = styles.pop("mutation_scale", max(self.cfg.font_size, 6))
        capstyle = styles.pop("capstyle", "round")
        if arrowstyle not in {"-", "<->", "<-", "->", "<|-", "-|>", "<|-|>", "simple", "fancy", "wedge"}:
            # Matplotlib accepts named styles too; instantiate below to provide
            # the canonical error while still keeping the canvas untouched.
            probe = FancyArrowPatch((0, 0), (1, 0), arrowstyle=arrowstyle,
                                    mutation_scale=mutation_scale)
        extras = dict(styles)
        unknown = set(extras) - {"joinstyle", "connectionstyle"}
        if unknown:
            raise TypeError(f"unsupported connection style(s): {sorted(unknown)}")
        target_center = self._components[dst_id]["center"]
        source_center = self._components[src_id]["center"]
        src_toward = waypoints[0] if waypoints else target_center
        dst_toward = waypoints[-1] if waypoints else source_center
        start = self._port_point(src_id, src_port, src_toward)
        finish = self._port_point(dst_id, dst_port, dst_toward)
        points = [start, *waypoints, finish]
        if len(points) < 2:
            raise ValueError("connection needs source and target points")
        line_artists: list[Any] = []
        for index, (p0, p1) in enumerate(zip(points[:-1], points[1:])):
            if p0 == p1:
                raise ValueError("connection contains a zero-length segment")
            line_styles = {"color": color, "linewidth": linewidth, "linestyle": linestyle,
                           "alpha": alpha, "zorder": zorder, "solid_capstyle": capstyle}
            if index == len(points) - 2 and arrowstyle != "-":
                line_styles.pop("solid_capstyle", None)
                line_artists.append(FancyArrowPatch(p0, p1, arrowstyle=arrowstyle,
                                                    mutation_scale=mutation_scale,
                                                    shrinkA=0, shrinkB=0, **line_styles, **extras))
            else:
                line_artists.append(Line2D([p0[0], p1[0]], [p0[1], p1[1]], **line_styles))
        label_artist = None
        if label:
            label_xy = self._path_midpoint(points)
            label_artist = self._draw_text(label_xy, label, color=label_color,
                                           fontsize=label_fontsize,
                                           zorder=zorder + 0.1,
                                           ha="center", va="bottom")
        # Artists are added only after all requested paths and labels validate.
        for artist in line_artists:
            self.ax.add_artist(artist)
        if label_artist is not None:
            self.ax.add_artist(label_artist)
            self._texts.append({"artist": label_artist, "parent_bbox": None,
                                "description": f"label on connection {src_id!r} to {dst_id!r}"})
        self._connections.append({"source": src_id, "target": dst_id,
                                  "start": start, "finish": finish, "points": points,
                                  "artists": line_artists})
        xs, ys = [point[0] for point in points], [point[1] for point in points]
        self._extents.append((min(xs), min(ys), max(xs), max(ys)))
        self._update_limits()
        return line_artists[-1]

    @staticmethod
    def _path_midpoint(points: Sequence[tuple[float, float]]) -> tuple[float, float]:
        lengths = [math.dist(p0, p1) for p0, p1 in zip(points[:-1], points[1:])]
        total = sum(lengths)
        halfway = total / 2
        walked = 0.0
        for p0, p1, length in zip(points[:-1], points[1:], lengths):
            if walked + length >= halfway:
                fraction = (halfway - walked) / length if length else 0
                return p0[0] + fraction * (p1[0] - p0[0]), p0[1] + fraction * (p1[1] - p0[1])
            walked += length
        return points[-1]

    def junction(self, xy, id: str | None = None, **styles):
        """Add an explicit filled dot for an intended connection junction."""
        center = _pair(xy, "xy")
        if id is not None:
            identifier = self._check_new_id(id)
        else:
            identifier = None
        role = styles.pop("role", "power")
        color = styles.pop("color", _role_color(role, self.cfg))
        radius = styles.pop("radius", 0.035)
        if not isinstance(radius, (int, float)) or not math.isfinite(radius) or radius <= 0:
            raise ValueError("junction radius must be positive")
        zorder = styles.pop("zorder", 4)
        label = styles.pop("label", None)
        label_offset = _pair(styles.pop("label_offset", (0.08, 0.08)), "label_offset")
        if styles:
            raise TypeError(f"unsupported junction style(s): {sorted(styles)}")
        dot = Circle(center, radius=radius, facecolor=color, edgecolor=color,
                     linewidth=0, zorder=zorder)
        label_artist = None
        if label is not None:
            label_artist = self._draw_text((center[0] + label_offset[0], center[1] + label_offset[1]),
                                           label, color=color, zorder=zorder + 0.1,
                                           ha="left", va="bottom")
        self.ax.add_patch(dot)
        if label_artist is not None:
            self.ax.add_artist(label_artist)
            self._texts.append({"artist": label_artist, "parent_bbox": None,
                                "description": f"label on junction {identifier!r}"})
        bbox = (center[0] - radius, center[1] - radius, center[0] + radius, center[1] + radius)
        self._extents.append(bbox)
        if identifier is not None:
            self._components[identifier] = {"center": center, "bbox": bbox, "kind": "junction",
                                             "artists": [dot]}
        self._update_limits()
        return dot

    def region(self, id: str, xy, size, label: str | None = None, **styles):
        """Add a lightly styled region; region overlap is treated as intentional containment."""
        identifier = self._check_new_id(id)
        center = _pair(xy, "xy")
        width, height = _positive_pair(size, "size")
        role = styles.pop("role", "signal")
        default_color = _role_color(role, self.cfg)
        facecolor = styles.pop("facecolor", "none")
        edgecolor = styles.pop("edgecolor", styles.pop("color", default_color))
        linewidth = styles.pop("linewidth", styles.pop("lw", self.cfg.line_width))
        linestyle = styles.pop("linestyle", styles.pop("ls", "--"))
        alpha = styles.pop("alpha", 0.8)
        zorder = styles.pop("zorder", 0.5)
        text_size = styles.pop("label_fontsize", self.cfg.font_size)
        rect = Rectangle((center[0] - width / 2, center[1] - height / 2), width, height,
                         facecolor=facecolor, edgecolor=edgecolor, linewidth=linewidth,
                         linestyle=linestyle, alpha=alpha, zorder=zorder, **styles)
        bbox = _rect_bbox(center, (width, height))
        labels = []
        if label:
            label_xy = (center[0], center[1] + height / 2 - 0.08)
            labels.append((self._draw_text(label_xy, label, color=edgecolor,
                                           fontsize=text_size, zorder=zorder + 0.1,
                                           va="top"), bbox))
        return self._add_component(identifier, center=center, bbox=bbox, kind="region", artist=rect,
                                   labels=labels)

    def text(self, xy, value: str, **styles):
        """Add free text in data coordinates, optionally registering an ID."""
        center = _pair(xy, "xy")
        identifier = styles.pop("id", None)
        if identifier is not None:
            identifier = self._check_new_id(identifier)
        color = styles.pop("color", "black")
        fontsize = styles.pop("fontsize", styles.pop("font_size", self.cfg.font_size))
        ha = styles.pop("ha", "center")
        va = styles.pop("va", "center")
        zorder = styles.pop("zorder", 5)
        clip_on = styles.pop("clip_on", True)
        text_artist = self._draw_text(center, value, color=color, fontsize=fontsize,
                                      ha=ha, va=va, zorder=zorder, clip_on=clip_on, **styles)
        self.ax.add_artist(text_artist)
        self._texts.append({"artist": text_artist, "parent_bbox": None,
                            "description": f"text {identifier!r}" if identifier else "free text"})
        extent = (center[0], center[1], center[0], center[1])
        if identifier is not None:
            self._components[identifier] = {"center": center, "bbox": extent, "kind": "text",
                                             "artists": [text_artist]}
        self._extents.append(extent)
        self._update_limits()
        return text_artist

    def validate(self) -> dict[str, Any]:
        """Return best-effort geometry warnings for the graph supplied by the caller.

        This checks only registered geometry and drawn text. It does not establish
        electrical, control, or scientific correctness.
        """
        warnings: list[str] = []
        view = (*self.ax.get_xlim(), *self.ax.get_ylim())
        x_min, x_max = sorted(view[:2])
        y_min, y_max = sorted(view[2:])
        components = [(identifier, item) for identifier, item in self._components.items()
                      if item["kind"] not in {"region", "junction", "text"}]
        for index, (first_id, first) in enumerate(components):
            for second_id, second in components[index + 1:]:
                overlap = _bbox_overlap_area(first["bbox"], second["bbox"])
                scale = max((first["bbox"][2] - first["bbox"][0]) *
                            (first["bbox"][3] - first["bbox"][1]), 1.0)
                if overlap > 1e-9 * scale and not _bbox_contains(first["bbox"], second["bbox"]) \
                        and not _bbox_contains(second["bbox"], first["bbox"]):
                    warnings.append(f"components {first_id!r} and {second_id!r} overlap geometrically")

        # Force a renderer to measure actual text positions and font metrics.
        try:
            with _mathtext_context(self.fig, self.cfg):
                self.fig.canvas.draw()
            renderer = self.fig.canvas.get_renderer()
            axes_box = self.ax.get_window_extent(renderer)
            inverse = self.ax.transData.inverted()
            for item in self._texts:
                artist = item["artist"]
                extent = artist.get_window_extent(renderer)
                data_extent = inverse.transform_bbox(extent)
                box = (data_extent.x0, data_extent.y0, data_extent.x1, data_extent.y1)
                if item["parent_bbox"] is not None and not _bbox_contains(item["parent_bbox"], box):
                    warnings.append(f"{item['description']} extends beyond its component bounds")
                if (extent.x0 < axes_box.x0 - 0.5 or extent.x1 > axes_box.x1 + 0.5
                        or extent.y0 < axes_box.y0 - 0.5 or extent.y1 > axes_box.y1 + 0.5):
                    warnings.append(f"{item['description']} may be clipped by the visible axes")
            for identifier, item in self._components.items():
                if item["kind"] in {"region", "text"}:
                    continue
                x0, y0, x1, y1 = item["bbox"]
                if x0 < x_min or x1 > x_max or y0 < y_min or y1 > y_max:
                    warnings.append(f"component {identifier!r} extends beyond the visible axes")
        except Exception as error:  # Renderer support varies by backend.
            warnings.append(f"text and clipping checks unavailable: {error}")

        for connection in self._connections:
            if connection["source"] not in self._components or connection["target"] not in self._components:
                warnings.append("connection has an endpoint that is no longer registered")
                continue
            xs = [point[0] for point in connection["points"]]
            ys = [point[1] for point in connection["points"]]
            if min(xs) < x_min or max(xs) > x_max or min(ys) < y_min or max(ys) > y_max:
                warnings.append(f"connection {connection['source']!r} to {connection['target']!r} extends beyond the visible axes")
        warnings.extend(_runtime_font_warnings(self.fig, self.cfg))
        # Keep deterministic order and avoid duplicate clipping warnings.
        warnings = list(dict.fromkeys(warnings))
        return {"ok": not warnings, "warnings": warnings,
                "checked": {"components": len(self._components),
                            "connections": len(self._connections), "texts": len(self._texts)}}

    def export(self, base, formats=("svg", "png", "pdf"), generator=None) -> list[Path]:
        """Export this figure without changing the artists or axes state."""
        return export_diagram(self.fig, base, self.cfg, formats=formats, generator=generator)


def export_diagram(fig, base, cfg: DiagramConfig | None = None, *,
                   formats=("svg", "png", "pdf"), generator=None) -> list[Path]:
    """Purely export a figure through the local shared file/SVG helper.

    Ordinary SVG text remains editable; MathText outlines follow svg_math_mode. It does not apply a plot style or change
    figure geometry, colors, markers, fonts, or limits.
    """
    cfg = cfg or DiagramConfig()
    # figure_io owns format validation, writes, font/clip normalization and the
    # portable README provenance record. It is copied beside this module.
    try:
        if __package__:
            from .figure_io import export_files
        else:
            from figure_io import export_files
    except ImportError as error:
        raise ImportError("diagram.py requires the sibling shared helper figure_io.py") from error
    export_rc = {"svg.fonttype": "none", "pdf.fonttype": 42, "ps.fonttype": 42,
                 "savefig.bbox": None}
    for message in _runtime_font_warnings(fig, cfg):
        warnings.warn(message, UserWarning, stacklevel=2)
    with _mathtext_context(fig, cfg), rc_context(export_rc):
        return export_files(fig, base, formats=formats, resolution=cfg.resolution,
                            generator=generator, facecolor=None,
                            svg_office_compatible=cfg.svg_office_compatible,
                            latin_font=cfg.latin_font, cjk_font=cfg.cjk_font,
                            svg_clip_mode=cfg.svg_clip_mode, svg_math_mode=cfg.svg_math_mode,
                            svg_visio_no_wrap=cfg.svg_visio_no_wrap,
                            math_fontset=cfg.math_fontset, vector_only=True, language=cfg.language)


__all__ = ["DiagramConfig", "Diagram", "export_diagram"]
