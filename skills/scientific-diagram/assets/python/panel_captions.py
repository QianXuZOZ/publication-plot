"""Language-aware panel captions for fixed-layout Matplotlib figures.

Register all panels together after arranging the axes. Caption placement uses
rendered bounds and physical points, not hard-coded fractions of an axes.
No data, axes limits, or publication dimensions are changed.
"""
from __future__ import annotations

import math
import re

from matplotlib.axes import Axes
from matplotlib.transforms import Bbox

POSITIONS = ("below-center", "above-left", "inside-left")
_TAG = re.compile(r"^\([a-z]+\)(?:\s|$)")
_MATH = re.compile(r"(?<!\\)\$")


def _bounds(fig, target, renderer):
    if isinstance(target, Bbox):
        if (not all(math.isfinite(v) for v in target.extents)
                or target.width <= 0 or target.height <= 0):
            raise ValueError("Schematic panel Bbox must have positive finite size")
        # Explicit figure-fraction rectangle enclosing a schematic group.
        frame = fig.transFigure.transform_bbox(target)
        return frame, frame
    axes = (target,) if isinstance(target, Axes) else tuple(target)
    if not axes or any(not isinstance(ax, Axes) or ax.figure is not fig
                       or not ax.get_visible() for ax in axes):
        raise ValueError("Panel must be a visible Axes, its group, or a figure-fraction Bbox")
    frames = [ax.get_window_extent(renderer) for ax in axes]
    decorations = [ax.get_tightbbox(renderer) for ax in axes]
    return Bbox.union(frames), Bbox.union(frames + [b for b in decorations if b is not None])


def _parts(value, math_mode):
    pieces = [value] if isinstance(value, str) else list(value)
    if (not pieces or any(not isinstance(s, str) or not s.strip() or "\n" in s
                          for s in pieces) or not _TAG.match(pieces[0])):
        raise ValueError("Supply a single-line caption starting with '(a) ', or '(a)'")
    for s in pieces:
        marks = list(_MATH.finditer(s))
        if marks and (len(marks) % 2 or len(marks) < 2):
            raise ValueError("Unbalanced MathText delimiters in panel caption")
        if math_mode == "path" and marks:
            if (len(marks) != 2 or marks[0].start() != 0 or marks[-1].end() != len(s)
                    or any(0x2E80 <= ord(ch) <= 0x9FFF or 0xF900 <= ord(ch) <= 0xFAFF
                           or 0x20000 <= ord(ch) <= 0x323AF for ch in s[1:-1])):
                raise ValueError("For math-only SVG paths, use separate plain text and pure $MathText$ parts")
    return pieces


def _overlap(a, b, tolerance=0):
    return (min(a.x1, b.x1) - max(a.x0, b.x0) > tolerance
            and min(a.y1, b.y1) - max(a.y0, b.y0) > tolerance)


def add_panel_captions(fig, panels, *, language="zh", position=None,
                       font_size=9, latin_font="Times New Roman", cjk_font="SimSun",
                       math_fontset="stix", svg_math_mode="path", fontweight="normal",
                       pad_pt=None, row_gap_in=(0.22, 0.30)):
    """Add a complete, uniform set of captions; return tuples of Text artists.

    panels: iterable of (Axes / iterable of Axes / figure-fraction Bbox, caption).
    caption: '(a) Description' or a sequence ['(a) Description', '$i_d$'].
    Call after layout and styling are final, with sufficient figure margins.
    For English, supply sentence-case prose and preserve scientific notation.
    Explicit position overrides the language default for the entire figure.
    Explicit row_gap_in overrides the Chinese lower-row gap range (None disables it).
    Use explicit Bbox regions for groups within a single schematic axes.

    Raises on inadequate margins or overlaps instead of moving other artists.
    Use remove_panel_captions and rebuild the set if the layout changes.
    """
    if language not in ("zh", "en"):
        raise ValueError("language must be zh or en")
    if position is None:
        position = "below-center" if language == "zh" else "above-left"
    if position not in POSITIONS:
        raise ValueError("position must be below-center, above-left or inside-left")
    if hasattr(fig, "_pubfig_panel_captions"):
        raise ValueError("Register all captions in one call; use remove_panel_captions to rebuild")
    pad = (0.18 * 72 if position == "below-center" else 4.5) if pad_pt is None else float(pad_pt)
    if not math.isfinite(pad) or not math.isfinite(font_size) or pad < 0 or font_size <= 0:
        raise ValueError("caption spacing and font size must be finite, with positive font size")
    if row_gap_in is not None:
        row_gap_in = tuple(float(gap) for gap in row_gap_in)
        if (len(row_gap_in) != 2 or not all(math.isfinite(g) for g in row_gap_in)
                or not 0 <= row_gap_in[0] <= row_gap_in[1]):
            raise ValueError("row_gap_in must be an ordered pair of nonnegative inch values or None")
    if svg_math_mode not in ("path", "text", "all_path"):
        raise ValueError("invalid svg_math_mode")
    specs = []
    tags = set()
    for target, caption in panels:
        if not isinstance(target, (Axes, Bbox)):
            target = tuple(target)
        pieces = _parts(caption, svg_math_mode)
        tag = _TAG.match(pieces[0]).group().strip()
        if tag in tags:
            raise ValueError(f"Duplicate panel label: {tag}")
        tags.add(tag)
        if position == "inside-left" and (len(pieces) != 1 or pieces[0].strip() != tag):
            raise ValueError("Compact inside-left mode accepts only a bare panel tag, e.g. (a)")
        specs.append((target, pieces))
    if not specs:
        raise ValueError("Provide at least one explicitly identified panel")

    fig.canvas.draw()
    renderer = fig.canvas.get_renderer()
    px = fig.dpi / 72
    inv = fig.transFigure.inverted()
    records = []
    artists = []
    try:
        for target, pieces in specs:
            frame, tight = _bounds(fig, target, renderer)
            group = []
            for part in pieces:
                text = fig.text(0, 0, part, ha="left", va="baseline",
                                fontsize=font_size, fontweight=fontweight,
                                fontfamily=[latin_font, cjk_font] if language == "zh" else [latin_font],
                                math_fontfamily=math_fontset, usetex=False,
                                in_layout=False, clip_on=False)
                text._pubfig_panel_caption = True
                artists.append(text)
                group.append(text)
            # Measure each independently rendered run, retaining a common baseline.
            boxes = [t.get_window_extent(renderer) for t in group]
            widths = [box.width for box in boxes]
            total = sum(widths) + (len(group) - 1) * 2 * px
            lo, hi = min(b.y0 for b in boxes), max(b.y1 for b in boxes)
            if position == "below-center":
                x = (frame.x0 + frame.x1 - total) / 2
                y = tight.y0 - pad * px - hi
            elif position == "above-left":
                x, y = frame.x0, frame.y1 + pad * px - lo
            else:
                x, y = frame.x0 + pad * px, frame.y1 - pad * px - hi
            # Bbox coordinates above are relative to the zero-position baseline.
            # Use actual figure origin even on a nonzero-origin canvas.
            _, origin_y = fig.transFigure.transform((0, 0))
            for text, width in zip(group, widths):
                if len(group) == 1 and position == "below-center":
                    text.set_ha("center")
                    text.set_position(inv.transform((x + width / 2, y + origin_y)))
                else:
                    text.set_position(inv.transform((x, y + origin_y)))
                x += width + 2 * px
            records.append((target, tuple(group)))
        fig._pubfig_panel_captions = (position, pad, row_gap_in, records)
        validate_panel_captions(fig)
    except Exception:
        for text in artists:
            text.remove()
        if hasattr(fig, "_pubfig_panel_captions"):
            del fig._pubfig_panel_captions
        raise
    return tuple(group for _, group in records)


def remove_panel_captions(fig):
    """Remove only captions registered by this helper before relayout."""
    if hasattr(fig, "_pubfig_panel_captions"):
        _, _, _, records = fig._pubfig_panel_captions
        for _, group in records:
            for text in group:
                if text in fig.texts:
                    text.remove()
        del fig._pubfig_panel_captions


def validate_panel_captions(fig):
    """Raise if registered captions overlap or no longer fit the final layout.

    Checks rendered bounding boxes at the current canvas DPI. Manually placed
    captions, internal schematic content and target-app rendering need review.
    """
    if not hasattr(fig, "_pubfig_panel_captions"):
        return {"status": "not_registered", "panels": 0}
    position, pad, row_gap_in, records = fig._pubfig_panel_captions
    fig.canvas.draw()
    renderer = fig.canvas.get_renderer()
    px = fig.dpi / 72
    tol = 0.75 * px  # raster text measurement tolerance, in physical points
    geometry = [_bounds(fig, target, renderer) for target, _ in records]
    captions = []
    for (target, group), (frame, tight) in zip(records, geometry):
        if any(t not in fig.texts or not t.get_visible() for t in group):
            raise ValueError("Registered panel caption is missing or hidden")
        box = Bbox.union([t.get_window_extent(renderer) for t in group])
        captions.append(box)
        tag = group[0].get_text()
        if (box.x0 < fig.bbox.x0 - tol or box.x1 > fig.bbox.x1 + tol
                or box.y0 < fig.bbox.y0 - tol or box.y1 > fig.bbox.y1 + tol):
            raise ValueError(f"{tag}: caption extends beyond figure; reserve more margin")
        if position == "below-center":
            gap = tight.y0 - box.y1
            if abs((box.x0 + box.x1 - frame.x0 - frame.x1) * 0.5) > tol:
                raise ValueError(f"{tag}: caption is not centered below its panel")
        elif position == "above-left":
            gap = box.y0 - frame.y1
            if abs(box.x0 - frame.x0) > tol or _overlap(box, tight, tol):
                raise ValueError(f"{tag}: caption is not left-aligned above a clear top frame")
        else:
            gap = frame.y1 - box.y1
            if (abs(box.x0 - frame.x0 - pad * px) > tol
                    or box.x1 > frame.x1 + tol or box.y0 < frame.y0 - tol):
                raise ValueError(f"{tag}: compact caption is outside its panel")
        if abs(gap - pad * px) > tol:
            raise ValueError(f"{tag}: caption gap changed; finalize layout and rebuild captions")
    registered = [t for _, group in records for t in group]
    other = [a for a in (*fig.texts, *fig.legends) if a not in registered and a.get_visible()]
    for i, box in enumerate(captions):
        for j, (frame, tight) in enumerate(geometry):
            if i != j and (_overlap(box, tight, tol) or _overlap(box, captions[j], tol)):
                raise ValueError("Panel captions collide with another panel or caption; increase spacing")
        if position == "below-center" and row_gap_in is not None:
            own_frame = geometry[i][0]
            lower_rows = [frame.y1 for j, (frame, _) in enumerate(geometry)
                          if i != j and frame.y1 <= box.y0
                          and min(own_frame.x1, frame.x1) > max(own_frame.x0, frame.x0)]
            if lower_rows:
                gap_inches = (box.y0 - max(lower_rows)) / fig.dpi
                low, high = row_gap_in
                if not low - tol / fig.dpi <= gap_inches <= high + tol / fig.dpi:
                    raise ValueError(f"Caption to next lower panel gap {gap_inches:.3f} in "
                                     f"is outside {low:.2f}–{high:.2f} in; adjust row spacing")
        for artist in other:
            b = artist.get_window_extent(renderer)
            if _overlap(box, b, tol):
                raise ValueError("Panel caption overlaps a figure text or shared legend")
    if position == "above-left":
        for legend in fig.legends:
            if legend.get_visible():
                b = legend.get_window_extent(renderer)
                # A shared legend in the top region must clear all top captions.
                if b.y1 > max(frame.y1 for frame, _ in geometry) and b.y0 < max(box.y1 for box in captions) + 4 * px - tol:
                    raise ValueError("Place the top shared legend above all panel captions with clear space")

    return {"status": "pass", "panels": len(records), "position": position,
            "pad_pt": pad, "row_gap_in": row_gap_in if position == "below-center" else None}
