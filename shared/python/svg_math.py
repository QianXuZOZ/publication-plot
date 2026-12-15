"""Math-only SVG outlines, keeping ordinary text editable.

The live exporter uses Matplotlib's SVG renderer at draw time, so equations
retain the exact layout chosen by the original Figure. Legacy repair is a
separate, deliberately narrow adapter for explicitly positioned MathText.
"""
from contextlib import contextmanager
from pathlib import Path
from threading import RLock
import re
import warnings
from xml.dom import Node, minidom

import matplotlib as mpl
from matplotlib.backends.backend_svg import RendererSVG
from matplotlib import font_manager
from matplotlib.ft2font import FT2Font
try:
    from matplotlib.ft2font import LoadFlags
    _NO_HINTING = LoadFlags.NO_HINTING
except ImportError:  # Matplotlib before 3.10
    from matplotlib.ft2font import LOAD_NO_HINTING as _NO_HINTING
from matplotlib.path import Path as MplPath
from matplotlib.transforms import Affine2D

MODES = {"text", "path", "all_path"}
_LOCK = RLock()
_SVG = "http://www.w3.org/2000/svg"
_MATH_FAMILIES = {"STIXGeneral", "STIXNonUnicode", "STIXSizeOneSym",
                  "STIXSizeTwoSym", "STIXSizeThreeSym", "STIXSizeFourSym",
                  "STIXSizeFiveSym", "DejaVu Math TeX Gyre"}


@contextmanager
def svg_math_export(mode="path"):
    """Select outlines only for math renderer calls; restore state on failure.

    Matplotlib has no public per-Text SVG fonttype switch. Scope the private
    renderer adapter to SVG saving, and retain its outer clip/link handling.
    A mixed plain/math Text is one math renderer call; use separate Text artists
    (or Diagram.rich_text) to retain its prose as editable text.
    """
    if mode not in MODES:
        raise ValueError("svg_math_mode must be text, path or all_path")
    with _LOCK, mpl.rc_context({"svg.fonttype": "path" if mode == "all_path" else "none"}):
        if mode != "path":
            yield
            return
        original = RendererSVG._draw_text_as_text
        def draw(renderer, gc, x, y, s, prop, angle, ismath, mtext=None):
            if ismath and (mtext is None or mtext.get_gid() != "pubfig-preserve"):
                return renderer._draw_text_as_path(gc, x, y, s, prop, angle, ismath, mtext)
            return original(renderer, gc, x, y, s, prop, angle, ismath, mtext)
        RendererSVG._draw_text_as_text = draw
        try:
            yield
        finally:
            RendererSVG._draw_text_as_text = original


def _direct(node, tag):
    return [n for n in node.childNodes if n.nodeType == Node.ELEMENT_NODE
            and n.localName == tag and n.namespaceURI == _SVG]


def _style(node):
    result = {}
    for part in node.getAttribute("style").split(";"):
        if part.strip():
            key, sep, value = part.partition(":")
            if not sep:
                raise ValueError("unsupported style syntax")
            result[key.strip()] = value.strip()
    for key in ("font-family", "font-size", "font-style", "font-weight", "fill", "fill-opacity", "opacity"):
        if node.hasAttribute(key) and key not in result:
            result[key] = node.getAttribute(key)
    return result


def _glyph_path(font, char, size, x, y):
    font.set_size(size, 72)
    if not font.get_char_index(ord(char)):
        raise ValueError(f"missing glyph U+{ord(char):04X}")
    font.load_char(ord(char), flags=_NO_HINTING)
    vertices, codes = font.get_path()
    if not len(vertices):
        return ""
    path = MplPath(vertices, codes).transformed(Affine2D().scale(1, -1).translate(x, y))
    pieces = []
    commands = {MplPath.MOVETO: "M", MplPath.LINETO: "L", MplPath.CURVE3: "Q",
                MplPath.CURVE4: "C", MplPath.CLOSEPOLY: "Z"}
    for values, code in path.iter_segments(curves=True, simplify=False):
        pieces.append(commands[code] + (" " + " ".join(f"{v:.8g}" for v in values)
                                       if code != MplPath.CLOSEPOLY else ""))
    return " ".join(pieces)


def outline_legacy_math(svg_path, *, math_families=(), warn=True):
    """Outline only marked, explicitly positioned Matplotlib math spans.

    Do not guess equations from arbitrary tspan trees. For mixed math/prose
    groups, only the distinct configured math families are eligible. Missing
    fonts or unsupported positioning leave the entire text object untouched.
    """
    import math
    import os
    import tempfile
    source = Path(svg_path)
    original = source.read_bytes()
    doc = minidom.parseString(original)
    if doc.documentElement.localName != "svg":
        raise ValueError("Input must be SVG")
    report = {"outlined_texts": 0, "outlined_glyphs": 0, "skipped_texts": 0, "warnings": []}
    families = {f.casefold() for f in (_MATH_FAMILIES | set(math_families))}
    fonts = {}
    def note(message):
        report["warnings"].append(message)
        if warn:
            warnings.warn(message, UserWarning, stacklevel=2)
    # The only supported internal CSS is Matplotlib's standard paint rule.
    for el in doc.getElementsByTagName("*"):
        tag = el.localName
        if tag in {"script", "animate", "animateTransform", "animateMotion", "set", "link"}:
            note("Dynamic/external styles require manual review")
            doc.unlink()
            return report
        if tag == "style":
            css = "".join(n.data for n in el.childNodes if n.nodeType in {Node.TEXT_NODE, Node.CDATA_SECTION_NODE})
            if re.sub(r"\s+", "", css) not in {"*{stroke-linejoin:round;stroke-linecap:butt}", "*{stroke-linejoin:round;stroke-linecap:butt;}"}:
                note("Unsupported stylesheet; leave legacy math unchanged")
                doc.unlink()
                return report
    if any(n.nodeType == Node.PROCESSING_INSTRUCTION_NODE and n.target.lower() == "xml-stylesheet" for n in doc.childNodes):
        note("External stylesheet; leave legacy math unchanged")
        doc.unlink()
        return report
    def protected(node):
        while node.nodeType == Node.ELEMENT_NODE:
            if node.getAttribute("id") == "pubfig-preserve":
                return True
            node = node.parentNode
        return False
    for group in list(doc.getElementsByTagNameNS(_SVG, "g")):
        if not re.fullmatch(r"text_\d+", group.getAttribute("id")) or protected(group):
            continue
        comments = [n.data.strip() for n in group.childNodes if n.nodeType == Node.COMMENT_NODE]
        marked = [s for s in comments if len(re.findall(r"(?<!\\)\$", s)) >= 2]
        if len(marked) != 1:
            continue
        pure = not re.sub(r"(?<!\\)\$.*?(?<!\\)\$", "", marked[0]).strip()
        for text in list(group.getElementsByTagNameNS(_SVG, "text")):
            spans = _direct(text, "tspan")
            if not spans or protected(text) or (text.parentNode.nodeType == Node.ELEMENT_NODE and
                             text.parentNode.hasAttribute("data-svg-math-outline")):
                continue
            plans = []
            try:
                if text.attributes.length or any(n.nodeType == Node.ELEMENT_NODE and n not in spans
                                                 for n in text.childNodes):
                    raise ValueError("complex parent text attributes/children")
                if any(n.nodeType == Node.TEXT_NODE and n.data.strip() for n in text.childNodes):
                    raise ValueError("mixed unpositioned parent text")
                for span in spans:
                    style = _style(span)
                    family = style.get("font-family", "").strip(" '\"")
                    if not pure and family.casefold() not in families:
                        plans.append((span, None))
                        continue
                    if protected(span) or any(n.nodeType == Node.ELEMENT_NODE for n in span.childNodes):
                        raise ValueError("protected or nested math span")
                    allowed = {"x", "y", "style", "font-family", "font-size", "font-style", "font-weight",
                               "fill", "fill-opacity", "opacity"}
                    if set(span.attributes.keys()) - allowed or set(style) - (allowed - {"x", "y", "style"}):
                        raise ValueError("unsupported math positioning/style")
                    if "," in family or not family:
                        raise ValueError("ambiguous math font")
                    value = "".join(n.data for n in span.childNodes if n.nodeType == Node.TEXT_NODE)
                    size_str = style.get("font-size", "")
                    if not re.fullmatch(r"(?:\d+(?:\.\d*)?|\.\d+)(?:px)?", size_str):
                        raise ValueError("unsupported font-size")
                    size = float(size_str.removesuffix("px"))
                    xs = [float(x) for x in re.split(r"[ ,]+", span.getAttribute("x").strip())]
                    ys = [float(y) for y in re.split(r"[ ,]+", span.getAttribute("y").strip())]
                    if len(xs) != len(value) or len(ys) not in {1, len(value)} or size <= 0 or not all(map(math.isfinite, [size, *xs, *ys])):
                        raise ValueError("math glyph positions are not explicit")
                    font_style = style.get("font-style", "normal")
                    weight = style.get("font-weight", "normal")
                    key = (family, font_style, weight)
                    if key not in fonts:
                        prop = font_manager.FontProperties(family=[family], style=font_style, weight=weight)
                        path = font_manager.findfont(prop, fallback_to_default=False)
                        fonts[key] = FT2Font(path)
                        if fonts[key].family_name.casefold() != family.casefold():
                            raise ValueError("requested math font not found exactly")
                    glyphs = [_glyph_path(fonts[key], ch, size, x, ys[0] if len(ys) == 1 else ys[i])
                              for i, (ch, x) in enumerate(zip(value, xs))]
                    if any(not d and not ch.isspace() for ch, d in zip(value, glyphs)):
                        raise ValueError("nonspace glyph has no outline")
                    paint = {k: v for k, v in style.items() if not k.startswith("font-")}
                    plans.append((span, (glyphs, paint)))
                if not any(item is not None for _, item in plans):
                    raise ValueError("no unambiguous math font spans; keep editable source")
            except (ValueError, RuntimeError, KeyError) as exc:
                report["skipped_texts"] += 1
                note(f"{group.getAttribute('id')}: {exc}")
                continue
            parent = text.parentNode
            wrapper = doc.createElementNS(_SVG, "g")
            wrapper.setAttribute("data-svg-math-outline", "legacy")
            for span, item in plans:
                if item is None:
                    editable = doc.createElementNS(_SVG, "text")
                    editable.appendChild(span.cloneNode(True))
                    wrapper.appendChild(editable)
                    continue
                glyphs, paint = item
                for d in glyphs:
                    if not d:
                        continue
                    path = doc.createElementNS(_SVG, "path")
                    path.setAttribute("d", d)
                    if paint:
                        path.setAttribute("style", "; ".join(f"{k}: {v}" for k, v in paint.items()))
                    wrapper.appendChild(path)
                    report["outlined_glyphs"] += 1
            parent.replaceChild(wrapper, text)
            report["outlined_texts"] += 1
    if report["outlined_texts"]:
        fd, name = tempfile.mkstemp(dir=source.parent, suffix=".svg")
        try:
            with os.fdopen(fd, "wb") as out:
                out.write(doc.toxml(encoding="utf-8"))
            os.replace(name, source)
        finally:
            if os.path.exists(name):
                os.unlink(name)
    doc.unlink()
    return report
