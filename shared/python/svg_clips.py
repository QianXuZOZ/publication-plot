"""Conservative, opt-in SVG clip-path cleanup.

The default mode preserves the input bytes.  ``auto`` only removes a clip
reference when a small, explicitly supported geometry subset proves that the
painted bounds are inside a single axis-aligned user-space rectangle.  The
``remove`` mode is an explicit force operation and can change appearance.
This module uses only the Python standard library and never expands geometry,
changes coordinates, or removes clipPath definitions.
"""
from __future__ import annotations

import argparse
import json
import math
import os
from pathlib import Path
import re
import tempfile
import warnings
from xml.dom import Node, minidom

SVG_NS = "http://www.w3.org/2000/svg"
_NUMBER = r"[+-]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][+-]?\d+)?"
_LENGTH = re.compile(rf"^\s*({_NUMBER})(px|pt|pc|mm|cm|in)?\s*$", re.I)
_URL = re.compile(r"url\(\s*(?:['\"]\s*)?([^'\"\s)]+)(?:\s*['\"])?\s*\)", re.I)
_LOCAL_URL = re.compile(r"^#([A-Za-z_][\w.:-]*)$")
_SHAPES = {"line", "polyline", "polygon", "rect", "circle", "ellipse", "path"}
_DYNAMIC = {"animate", "animateColor", "animateMotion", "animateTransform", "script", "set"}
_INHERITED = {"stroke", "stroke-width", "stroke-linecap", "stroke-linejoin",
              "stroke-miterlimit", "vector-effect", "marker-start", "marker-mid",
              "marker-end"}


class SVGClipWarning(UserWarning):
    """A clip reference could not be safely removed or was force-removed."""


def _local(node):
    return node.localName or node.nodeName.split(":")[-1]


def _svg(node, names):
    return (node.nodeType == Node.ELEMENT_NODE and _local(node) in names
            and node.namespaceURI in (None, SVG_NS))


def _ancestors(node):
    chain = []
    while node is not None and node.nodeType == Node.ELEMENT_NODE:
        chain.append(node)
        node = node.parentNode
    return list(reversed(chain))


def _css_parts(value, separator=";"):
    """Split a CSS value on top-level separators and retain source spans."""
    parts, start, quote, escaped, depth, comment = [], 0, None, False, 0, False
    index = 0
    while index < len(value):
        char = value[index]
        nxt = value[index + 1] if index + 1 < len(value) else ""
        if comment:
            if char == "*" and nxt == "/":
                comment = False
                index += 2
                continue
            index += 1
            continue
        if escaped:
            escaped = False
        elif quote:
            if char == "\\":
                escaped = True
            elif char == quote:
                quote = None
        elif char == "/" and nxt == "*":
            comment = True
            index += 2
            continue
        elif char in "\"'":
            quote = char
        elif char == "\\":
            escaped = True
        elif char == "(":
            depth += 1
        elif char == ")":
            depth -= 1
            if depth < 0:
                raise ValueError("unbalanced CSS function")
        elif char == separator and depth == 0:
            parts.append((value[start:index], start, index, index + 1))
            start = index + 1
        index += 1
    if quote or depth or comment or escaped:
        raise ValueError("unbalanced CSS declaration")
    parts.append((value[start:], start, len(value), len(value)))
    return parts


def _declarations(value):
    result = []
    for text, start, end, after in _css_parts(value):
        if not text.strip():
            continue
        if ":" not in text:
            raise ValueError("invalid CSS declaration")
        name, val = text.split(":", 1)
        name = name.strip().lower()
        if not re.fullmatch(r"--[\w-]+|[a-z_-][\w-]*", name):
            raise ValueError("unsupported CSS property name")
        result.append((name, val.strip(), start, end, after))
    return result


def _drop_segment(value, start, end, after):
    """Remove one declaration while retaining every other source character."""
    if after > end:  # Prefer consuming its following separator.
        return value[:start] + value[after:]
    previous = value.rfind(";", 0, start)
    if previous >= 0:
        return value[:previous] + value[end:]
    return value[:start] + value[end:]


def _references(value):
    return list(_URL.finditer(value))


def _style_value(element, name):
    """Return a single inline declaration or raise for ambiguous CSS."""
    if not element.hasAttribute("style"):
        return None
    declarations = _declarations(element.getAttribute("style"))
    matches = [item for item in declarations if item[0] == name]
    if len(matches) > 1:
        raise ValueError(f"multiple inline {name} declarations")
    return matches[0] if matches else None


def _length(value, *, physical_units=True):
    match = _LENGTH.fullmatch(value or "")
    if not match:
        raise ValueError("length is not a simple absolute numeric value")
    number, unit = float(match.group(1)), (match.group(2) or "").lower()
    if unit and not physical_units:
        raise ValueError("physical unit in a viewBox coordinate system")
    factor = {"": 1.0, "px": 1.0, "pt": 96.0 / 72.0, "pc": 16.0,
              "mm": 96.0 / 25.4, "cm": 96.0 / 2.54, "in": 96.0}.get(unit)
    if factor is None:
        raise ValueError("unsupported absolute unit")
    result = number * factor
    if not math.isfinite(result):
        raise ValueError("length is not finite")
    return result


def _attr_or_style(element, name, default=None):
    declaration = _style_value(element, name)
    if declaration is not None:
        value = declaration[1]
        if re.search(r"\s*!important\s*$", value, re.I):
            value = re.sub(r"\s*!important\s*$", "", value, flags=re.I).strip()
        if "var(" in value.lower():
            raise ValueError(f"CSS variable in {name}")
        return value
    return element.getAttribute(name) if element.hasAttribute(name) else default


def _inherited(element, name, default):
    value = default
    for ancestor in _ancestors(element):
        if name not in _INHERITED:
            if ancestor is element:
                specified = _attr_or_style(ancestor, name)
                if specified is not None:
                    value = specified
            continue
        specified = _attr_or_style(ancestor, name)
        if specified is not None:
            lowered = specified.strip().lower()
            if lowered == "inherit":
                continue
            if lowered == "unset":
                # All properties consumed here are inherited SVG paint values.
                continue
            if lowered in {"revert", "revert-layer"}:
                raise ValueError(f"CSS {lowered} in inherited {name} is unsupported")
            if lowered == "initial":
                value = default
            else:
                value = specified.strip()
    return value


def _numbers(value, *, physical_units=True):
    """Parse a comma/space separated SVG coordinate list."""
    token_re = re.compile(rf"({_NUMBER})", re.I)
    matches = list(token_re.finditer(value))
    if not matches or value[:matches[0].start()].strip():
        raise ValueError("coordinate list contains unsupported syntax")
    output = [float(match.group(1)) for match in matches]
    for previous, current in zip(matches, matches[1:]):
        separator = value[previous.end():current.start()]
        if not re.fullmatch(r"\s*(?:,\s*)?", separator) or not separator:
            raise ValueError("coordinate list separator is unsupported")
    if value[matches[-1].end():].strip():
        raise ValueError("coordinate list contains unsupported syntax")
    if not all(math.isfinite(number) for number in output):
        raise ValueError("coordinate list contains a non-finite value")
    return output


def _path_points(data, *, physical_units=True):
    token_re = re.compile(rf"[MmLlHhVvZz]|{_NUMBER}", re.I)
    tokens, matches, position = [], [], 0
    for match in token_re.finditer(data):
        gap = data[position:match.start()]
        tokens.append(match.group(0))
        matches.append(match)
        position = match.end()
    if not tokens or data[:matches[0].start()].strip() or data[position:].strip():
        raise ValueError("path contains unsupported command or syntax")
    for previous, current in zip(matches, matches[1:]):
        left, right = previous.group(0), current.group(0)
        separator = data[previous.end():current.start()]
        if right[0].isalpha() or left[0].isalpha():
            if separator.strip():
                raise ValueError("path command separator is unsupported")
        elif not (re.fullmatch(r"\s+|\s*,\s*", separator)
                  or (not separator and right[0] in "+-")):
            raise ValueError("path coordinate separator is unsupported")
    points, x, y, start_x, start_y = [], 0.0, 0.0, 0.0, 0.0
    command, index, has_move = None, 0, False
    while index < len(tokens):
        if tokens[index][0].isalpha():
            command = tokens[index]
            index += 1
            if command.lower() == "z":
                if not has_move:
                    raise ValueError("path close command has no subpath")
                x, y = start_x, start_y
                points.append((x, y))
                command = None
                continue
            if index >= len(tokens) or tokens[index][0].isalpha():
                raise ValueError("incomplete path command")
        if command is None:
            raise ValueError("path coordinate has no command")
        lower, relative = command.lower(), command.islower()
        arity = 2 if lower in {"m", "l"} else 1
        if index + arity > len(tokens) or any(t[0].isalpha() for t in tokens[index:index + arity]):
            raise ValueError("incomplete path command")
        values = [_length(tokens[index + offset], physical_units=physical_units)
                  for offset in range(arity)]
        index += arity
        if lower in {"m", "l"}:
            nx = x + values[0] if relative else values[0]
            ny = y + values[1] if relative else values[1]
            x, y = nx, ny
            if lower == "m":
                start_x, start_y = x, y
                has_move = True
                command = "l" if relative else "L"
        elif lower == "h":
            x = x + values[0] if relative else values[0]
        else:
            y = y + values[0] if relative else values[0]
        points.append((x, y))
    if not points:
        raise ValueError("path has no drawable points")
    return points


def _shape_bounds(element, *, physical_units):
    tag = _local(element)
    if tag == "rect":
        x = _length(_attr_or_style(element, "x", "0"), physical_units=physical_units)
        y = _length(_attr_or_style(element, "y", "0"), physical_units=physical_units)
        width = _length(_attr_or_style(element, "width", "0"), physical_units=physical_units)
        height = _length(_attr_or_style(element, "height", "0"), physical_units=physical_units)
        if width < 0 or height < 0:
            raise ValueError("negative rectangle dimension")
        return x, y, x + width, y + height
    if tag in {"circle", "ellipse"}:
        cx = _length(_attr_or_style(element, "cx", "0"), physical_units=physical_units)
        cy = _length(_attr_or_style(element, "cy", "0"), physical_units=physical_units)
        if tag == "circle":
            rx = ry = _length(_attr_or_style(element, "r", "0"), physical_units=physical_units)
        else:
            rx = _length(_attr_or_style(element, "rx", "0"), physical_units=physical_units)
            ry = _length(_attr_or_style(element, "ry", "0"), physical_units=physical_units)
        if min(rx, ry) < 0:
            raise ValueError("negative circle/ellipse radius")
        return cx - rx, cy - ry, cx + rx, cy + ry
    if tag == "line":
        points = [(_length(_attr_or_style(element, "x1", "0"), physical_units=physical_units),
                   _length(_attr_or_style(element, "y1", "0"), physical_units=physical_units)),
                  (_length(_attr_or_style(element, "x2", "0"), physical_units=physical_units),
                   _length(_attr_or_style(element, "y2", "0"), physical_units=physical_units))]
    elif tag in {"polyline", "polygon"}:
        values = _numbers(_attr_or_style(element, "points", ""), physical_units=physical_units)
        if len(values) < 2 or len(values) % 2:
            raise ValueError("points must contain coordinate pairs")
        points = list(zip(values[0::2], values[1::2]))
    elif tag == "path":
        points = _path_points(_attr_or_style(element, "d", ""), physical_units=physical_units)
    else:
        raise ValueError("unsupported geometry element")
    xs, ys = [p[0] for p in points], [p[1] for p in points]
    return min(xs), min(ys), max(xs), max(ys)


def _clip_rect(document, clip_id, *, physical_units):
    matches = [node for node in document.getElementsByTagName("*")
               if node.getAttribute("id") == clip_id]
    if len(matches) != 1 or not _svg(matches[0], {"clipPath"}):
        raise ValueError("reference does not identify one local clipPath")
    clip = matches[0]
    for ancestor in _ancestors(clip)[:-1]:
        tag = _local(ancestor)
        allowed = ({"xmlns", "id", "version", "width", "height", "viewBox", "preserveAspectRatio"}
                   if tag == "svg" else {"id"} if tag == "defs" else set())
        if tag not in {"svg", "defs"} or any(
                name not in allowed and not name.startswith("xmlns")
                for name in ancestor.attributes.keys()):
            raise ValueError("clipPath has a transformed or styled ancestor")
    units = clip.getAttribute("clipPathUnits")
    if units not in {"", "userSpaceOnUse"}:
        raise ValueError("clipPath does not use userSpaceOnUse coordinates")
    if any(clip.hasAttribute(name) for name in clip.attributes.keys()
           if name not in {"id", "clipPathUnits"}):
        raise ValueError("clipPath transform/style is unsupported")
    children = [node for node in clip.childNodes if node.nodeType == Node.ELEMENT_NODE]
    if len(children) != 1 or not _svg(children[0], {"rect"}):
        raise ValueError("clipPath must contain exactly one simple rect")
    rect = children[0]
    if any(node.nodeType == Node.ELEMENT_NODE for node in rect.childNodes):
        raise ValueError("clip rectangle contains nested elements")
    if any(rect.hasAttribute(name) for name in rect.attributes.keys()
           if name not in {"id", "x", "y", "width", "height"}):
        raise ValueError("clip rectangle style/effect is unsupported")
    x = _length(rect.getAttribute("x") or "0", physical_units=physical_units)
    y = _length(rect.getAttribute("y") or "0", physical_units=physical_units)
    width = _length(rect.getAttribute("width") or "0", physical_units=physical_units)
    height = _length(rect.getAttribute("height") or "0", physical_units=physical_units)
    if width < 0 or height < 0:
        raise ValueError("clip rectangle has negative dimensions")
    if width == 0 or height == 0:
        raise ValueError("clip rectangle has empty area")
    return x, y, x + width, y + height


def _stroke_margin(element, *, physical_units):
    chain = _ancestors(element)
    for ancestor in chain:
        if _attr_or_style(ancestor, "transform"):
            raise ValueError("element or ancestor transform is unsupported")
        for name in ("filter", "mask"):
            value = _attr_or_style(ancestor, name, "none")
            if value and value.strip().lower() != "none":
                raise ValueError(f"{name} effect makes visible bounds uncertain")
        for name in ("marker-start", "marker-mid", "marker-end"):
            value = _attr_or_style(ancestor, name)
            if value and value.strip().lower() != "none":
                raise ValueError("markers make visible bounds uncertain")
        marker = _attr_or_style(ancestor, "marker")
        if marker and marker.strip().lower() != "none":
            raise ValueError("marker shorthand makes visible bounds uncertain")
        alignment = _attr_or_style(ancestor, "stroke-alignment", "center")
        if alignment.strip().lower() != "center":
            raise ValueError("non-centered stroke alignment is unsupported")
        vector_effect = _attr_or_style(ancestor, "vector-effect", "none")
        if vector_effect.strip().lower() not in {"", "none"}:
            raise ValueError("vector-effect makes stroke bounds uncertain")
    stroke = _inherited(element, "stroke", "none").strip().lower()
    if stroke == "none":
        return 0.0
    width = _length(_inherited(element, "stroke-width", "1"), physical_units=physical_units)
    if width < 0:
        raise ValueError("negative stroke width")
    half = width / 2.0
    cap = _inherited(element, "stroke-linecap", "butt").strip().lower()
    join = _inherited(element, "stroke-linejoin", "miter").strip().lower()
    if cap not in {"butt", "round", "square"}:
        raise ValueError("unsupported stroke line cap")
    if join not in {"miter", "miter-clip", "round", "bevel"}:
        raise ValueError("unsupported stroke line join")
    if join in {"miter", "miter-clip"}:
        limit = float(_inherited(element, "stroke-miterlimit", "4"))
        if not math.isfinite(limit) or limit < 1:
            raise ValueError("stroke miter limit below 1")
        return half * limit
    return half


def _protected(element, preserve_ids):
    return any(node.getAttribute("id") in preserve_ids for node in _ancestors(element))


def _external_stylesheet(document):
    if any(node.nodeType == Node.PROCESSING_INSTRUCTION_NODE
           and node.target.lower() == "xml-stylesheet" for node in document.childNodes):
        return True
    for element in document.getElementsByTagName("*"):
        if _local(element).lower() == "link" and "stylesheet" in element.getAttribute("rel").lower().split():
            return True
        if _local(element) == "style":
            return True
    return False


def _has_external_stylesheet(document):
    if any(node.nodeType == Node.PROCESSING_INSTRUCTION_NODE
           and node.target.lower() == "xml-stylesheet" for node in document.childNodes):
        return True
    return any(_local(element).lower() == "link"
               and "stylesheet" in element.getAttribute("rel").lower().split()
               for element in document.getElementsByTagName("*"))


def _clip_declaration(element):
    style = _style_value(element, "clip-path")
    present = element.hasAttribute("clip-path")
    if style is not None and present:
        raise ValueError("both clip-path attribute and inline style are present")
    if style is not None:
        return "style", style[1]
    if present:
        return "attribute", element.getAttribute("clip-path")
    return None, None


def _safe_auto(element, document, *, physical_units, stylesheet, preserve_ids):
    if not _svg(element, _SHAPES):
        raise ValueError("clip target is not a supported primitive shape")
    if _protected(element, preserve_ids):
        raise ValueError("pubfig-preserve element or ancestor is protected")
    if stylesheet:
        raise ValueError("stylesheet rules may change the clip or geometry cascade")
    if any(_local(node) not in {"svg", "g", "a"} for node in _ancestors(element)[:-1]):
        raise ValueError("unsupported ancestor element")
    # Even an otherwise empty group can apply inherited paint styles; its
    # transforms/effects are checked below and supported stroke styles inherit.
    bounds = _shape_bounds(element, physical_units=physical_units)
    clip_kind, clip_value = _clip_declaration(element)
    if clip_kind is None:
        raise ValueError("clip reference is not on this element")
    urls = _references(clip_value)
    if len(urls) != 1:
        raise ValueError("clip-path must be one simple local URL")
    local = _LOCAL_URL.fullmatch(urls[0].group(1))
    if not local or clip_value[:urls[0].start()].strip() or clip_value[urls[0].end():].strip():
        raise ValueError("clip-path URL is external or combined with unsupported syntax")
    clip_bounds = _clip_rect(document, local.group(1), physical_units=physical_units)
    margin = _stroke_margin(element, physical_units=physical_units)
    min_x, min_y, max_x, max_y = bounds
    min_x -= margin
    min_y -= margin
    max_x += margin
    max_y += margin
    tolerance = 1e-9 * max(1.0, *(abs(v) for v in (*bounds, *clip_bounds)))
    cmin_x, cmin_y, cmax_x, cmax_y = clip_bounds
    if (min_x < cmin_x + tolerance or min_y < cmin_y + tolerance
            or max_x > cmax_x - tolerance or max_y > cmax_y - tolerance):
        raise ValueError("painted bounds are not wholly inside the clip rectangle")
    return clip_kind, clip_value, urls


def _remove_attr_clip(element):
    value = element.getAttribute("clip-path")
    urls = _references(value)
    if not urls:
        return 0, None
    element.removeAttribute("clip-path")
    return len(urls), "clip-path attribute"


def _remove_inline_clip(element):
    if not element.hasAttribute("style"):
        return 0, None
    value = element.getAttribute("style")
    try:
        declarations = _declarations(value)
    except ValueError as error:
        if "clip-path" in value.lower() and _references(value):
            return 0, f"inline CSS left unchanged: {error}"
        return 0, None
    matches = [item for item in declarations if item[0] == "clip-path" and _references(item[1])]
    if not matches:
        return 0, None
    references = 0
    rewritten = value
    for name, clip_value, start, end, after in reversed(matches):
        references += len(_references(clip_value))
        rewritten = _drop_segment(rewritten, start, end, after)
    element.setAttribute("style", rewritten)
    if not element.getAttribute("style").strip():
        element.removeAttribute("style")
    return references, "inline CSS clip-path"


def _stylesheet_rules(value):
    """Parse flat selector blocks, rejecting nested rules and at-rules."""
    rules, start, quote, escaped, depth, comment = [], 0, None, False, 0, False
    selector_start = 0
    block_start = None
    index = 0
    while index < len(value):
        char = value[index]
        nxt = value[index + 1] if index + 1 < len(value) else ""
        if comment:
            if char == "*" and nxt == "/":
                comment = False
                index += 2
                continue
            index += 1
            continue
        if escaped:
            escaped = False
        elif quote:
            if char == "\\":
                escaped = True
            elif char == quote:
                quote = None
        elif char == "/" and nxt == "*":
            comment = True
            index += 2
            continue
        elif char in "\"'":
            quote = char
        elif char == "{":
            if depth:
                raise ValueError("nested stylesheet rules are unsupported")
            selector = value[selector_start:index].strip()
            if not selector or selector.startswith("@"):
                raise ValueError("stylesheet at-rule is unsupported")
            depth = 1
            block_start = index + 1
        elif char == "}":
            if depth != 1:
                raise ValueError("unbalanced stylesheet rule")
            rules.append((selector, block_start, index, index + 1))
            depth = 0
            selector_start = index + 1
        index += 1
    if quote or comment or depth or value[selector_start:].strip():
        raise ValueError("incomplete stylesheet rule")
    return rules


def _selector_preserves(selector, protected_scope_ids):
    """Allow stylesheet rewriting only when protected nodes cannot match."""
    if not protected_scope_ids:
        return False
    try:
        selectors = [part.strip() for part, _, _, _ in _css_parts(selector, ",")]
    except ValueError:
        return True
    # Only an exact, unrelated ID selector is provably disjoint from a
    # protected element and its subtree. Every broader selector is uncertain.
    return any(not re.fullmatch(r"#[A-Za-z_][\w.:-]*", item)
               or item[1:] in protected_scope_ids for item in selectors)


def _remove_stylesheet_clips(document, preserve_ids):
    removed, warnings_out, changed = 0, [], False
    protected_nodes = [element for element in document.getElementsByTagName("*")
                       if any(node.getAttribute("id") in preserve_ids for node in _ancestors(element))]
    protected_scope_ids = set()
    for element in protected_nodes:
        protected_scope_ids.update(node.getAttribute("id") for node in _ancestors(element)
                                   if node.getAttribute("id"))
    for style in (node for node in document.getElementsByTagName("*") if _local(node) == "style"):
        text_nodes = [node for node in style.childNodes
                      if node.nodeType in {Node.TEXT_NODE, Node.CDATA_SECTION_NODE}]
        if not text_nodes:
            continue
        if _protected(style, preserve_ids):
            warnings_out.append("stylesheet clip references were left unchanged: style element is protected")
            continue
        if len(text_nodes) != 1 or any(node.nodeType == Node.ELEMENT_NODE for node in style.childNodes):
            warnings_out.append("stylesheet clip references were left unchanged: complex style element")
            continue
        original = text_nodes[0].data
        try:
            rules = _stylesheet_rules(original)
            rewritten = original
            changes = []
            change_count = 0
            for selector, block_start, block_end, after in rules:
                if protected_nodes and _selector_preserves(selector, protected_scope_ids):
                    if "clip-path" in original[block_start:block_end].lower():
                        warnings_out.append("stylesheet clip reference was left unchanged: selector may affect pubfig-preserve content")
                    continue
                declarations = _declarations(original[block_start:block_end])
                matches = [item for item in declarations
                           if item[0] == "clip-path" and _references(item[1])]
                for name, value, start, end, decl_after in reversed(matches):
                    changes.append((block_start + start, block_start + end,
                                    block_start + decl_after, len(_references(value))))
                    change_count += len(_references(value))
            for start, end, decl_after, count in sorted(changes, reverse=True):
                rewritten = _drop_segment(rewritten, start, end, decl_after)
            if rewritten != original:
                text_nodes[0].data = rewritten
                changed = True
                removed += change_count
        except ValueError as error:
            warnings_out.append(f"stylesheet clip references were left unchanged: {error}")
    return removed, warnings_out, changed


def _record_normalization(output, source):
    readme = output.parent / "README.md"
    marker = f"<!-- svg-clips:{output.name} -->"
    suffix = "SVG clip normalization: `shared/python/svg_clips.py`"
    lines = readme.read_text(encoding="utf-8").splitlines() if readme.exists() else ["# Figure provenance"]
    matches = [index for index, line in enumerate(lines) if line.startswith(marker)]
    if matches:
        index = matches[0]
        if suffix not in lines[index]:
            lines[index] += "; " + suffix
        for duplicate in reversed(matches[1:]):
            del lines[duplicate]
    else:
        lines.extend(["", f"{marker} `{output.name}` — generating code: `shared/python/svg_clips.py`; source: `{source.name}`"])
    _atomic_write(readme, ("\n".join(lines) + "\n").encode("utf-8"))


def _atomic_write(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    descriptor, temporary = tempfile.mkstemp(prefix=".svg-clips-", suffix=".tmp", dir=path.parent)
    try:
        with os.fdopen(descriptor, "wb") as stream:
            stream.write(data)
        if path.exists():
            os.chmod(temporary, path.stat().st_mode)
        os.replace(temporary, path)
    finally:
        if os.path.exists(temporary):
            os.unlink(temporary)


def normalize_svg_clips(svg_path, *, output_path=None, mode="preserve", warn=True,
                        preserve_ids=("pubfig-preserve",)):
    """Normalize clip references and return a report.

    ``preserve`` is a byte-identical no-op.  ``auto`` removes only proven
    redundant clip-path references for supported primitives.  ``remove`` is
    explicit and removes parseable URL-valued clip-path attributes and inline
    CSS declarations, so rendered appearance may change.  ClipPath definitions
    are retained in every mode.  Malformed XML raises before any write.
    """
    if mode not in {"preserve", "auto", "remove"}:
        raise ValueError("mode must be 'preserve', 'auto', or 'remove'")
    source = Path(svg_path)
    output = Path(output_path) if output_path is not None else source
    original = source.read_bytes()
    document = minidom.parseString(original)
    if not _svg(document.documentElement, {"svg"}):
        raise ValueError("Input document root must be SVG")
    report = {"path": str(output), "mode": mode, "changed": False,
              "removed_references": 0, "skipped_elements": 0, "warnings": []}

    def note(message):
        report["warnings"].append(message)
        if warn:
            warnings.warn(message, SVGClipWarning, stacklevel=3)

    if mode == "preserve":
        result = original
    else:
        protected = {preserve_ids} if isinstance(preserve_ids, str) else set(preserve_ids)
        stylesheet = _external_stylesheet(document)
        physical_units = not document.documentElement.hasAttribute("viewBox")
        changed = False
        # In auto mode style sheets are opaque; force mode leaves stylesheet
        # text untouched as selectors can target protected pubfig-preserve text.
        if mode == "auto":
            dynamic = [el for el in document.getElementsByTagName("*") if _local(el) in _DYNAMIC]
            candidates = [el for el in document.getElementsByTagName("*")
                          if el.hasAttribute("clip-path") or "clip-path" in el.getAttribute("style").lower()]
            if dynamic:
                report["skipped_elements"] += 1
                note("SVG contains animation or script; auto mode cannot prove static geometry")
                candidates = []
            for element in candidates:
                label = element.getAttribute("id") or _local(element)
                try:
                    if _protected(element, protected):
                        raise ValueError("pubfig-preserve element or ancestor is protected")
                    # Shape geometry uses the current user coordinate system;
                    # absolute unit suffixes are safe only without a viewBox.
                    kind, value, urls = _safe_auto(element, document, physical_units=physical_units,
                                                   stylesheet=stylesheet, preserve_ids=protected)
                    if kind == "attribute":
                        element.removeAttribute("clip-path")
                    else:
                        style_value = element.getAttribute("style")
                        decl = _style_value(element, "clip-path")
                        element.setAttribute("style", _drop_segment(style_value, decl[2], decl[3], decl[4]))
                        if not element.getAttribute("style").strip():
                            element.removeAttribute("style")
                    report["removed_references"] += len(urls)
                    changed = True
                except ValueError as error:
                    report["skipped_elements"] += 1
                    note(f"{label}: {error}")
            if stylesheet and not candidates:
                report["skipped_elements"] += 1
                note("stylesheet or external CSS may define clip-path references that auto mode cannot prove")
        else:  # explicit force removal
            candidates = [el for el in document.getElementsByTagName("*")
                          if el.hasAttribute("clip-path") or "clip-path" in el.getAttribute("style").lower()]
            for element in candidates:
                label = element.getAttribute("id") or _local(element)
                if _protected(element, protected):
                    report["skipped_elements"] += 1
                    note(f"{label}: pubfig-preserve element or ancestor is protected")
                    continue
                removed, description = _remove_attr_clip(element)
                inline_removed, inline_description = _remove_inline_clip(element)
                if inline_description and inline_removed == 0:
                    report["skipped_elements"] += 1
                    note(f"{label}: {inline_description}")
                if removed or inline_removed:
                    report["removed_references"] += removed + inline_removed
                    changed = True
            stylesheet_removed, stylesheet_warnings, stylesheet_changed = _remove_stylesheet_clips(
                document, protected)
            report["removed_references"] += stylesheet_removed
            changed = changed or stylesheet_changed
            for message in stylesheet_warnings:
                report["skipped_elements"] += 1
                note(message)
            if _has_external_stylesheet(document):
                report["skipped_elements"] += 1
                note("external stylesheet clip references were left unchanged")
            if changed:
                note("remove mode stripped clip references; rendered appearance may change")
        report["changed"] = changed
        result = document.toxml(encoding="utf-8") if changed else original
    if report["changed"] or output.resolve() != source.resolve():
        _atomic_write(output, result)
        _record_normalization(output, source)
    document.unlink()
    return report


def main(argv=None):
    parser = argparse.ArgumentParser(description="Conservatively clean SVG clip-path references.")
    parser.add_argument("inputs", nargs="+", type=Path, help="SVG files or directories")
    mode_group = parser.add_mutually_exclusive_group(required=True)
    mode_group.add_argument("--in-place", action="store_true", help="Write changes to input SVG files")
    mode_group.add_argument("--output-dir", type=Path, help="Write outputs, preserving relative paths")
    parser.add_argument("--mode", choices=("preserve", "auto", "remove"), default="preserve")
    parser.add_argument("--recursive", action="store_true", help="Find SVG files recursively in input directories")
    args = parser.parse_args(argv)
    files, destinations, seen = [], set(), set()
    for entry in args.inputs:
        candidates = sorted(entry.rglob("*.svg") if args.recursive else entry.glob("*.svg")) if entry.is_dir() else [entry]
        for candidate in candidates:
            if candidate.resolve() in seen:
                continue
            seen.add(candidate.resolve())
            if not candidate.is_file() or candidate.suffix.lower() != ".svg":
                parser.error(f"Not an SVG file: {candidate}")
            destination = candidate if args.in_place else args.output_dir / (candidate.relative_to(entry) if entry.is_dir() else candidate.name)
            if destination.resolve() in destinations:
                parser.error("Output filename collision; process these inputs separately")
            destinations.add(destination.resolve())
            files.append((candidate, destination))
    if not files:
        parser.error("No SVG files found")
    failures = 0
    for source, destination in files:
        try:
            report = normalize_svg_clips(source, output_path=destination, mode=args.mode)
            print(json.dumps(report, ensure_ascii=False))
        except Exception as error:
            failures += 1
            print(json.dumps({"path": str(source), "error": str(error)}, ensure_ascii=False))
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
