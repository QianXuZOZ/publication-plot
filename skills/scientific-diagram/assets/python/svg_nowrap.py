"""Opt-in Word Joiner (U+2060) normalization for editable Visio SVG labels.

Do not alter source artists, geometry, fonts, explicit multiline text, or
positioned math glyphs. XML character references and literal U+2060 are
semantically equivalent. No third-party dependencies are needed.
"""
from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import re
import tempfile
import unicodedata
import warnings
from xml.dom import Node, minidom

SVG_NS = "http://www.w3.org/2000/svg"
WORD_JOINER = "\u2060"
_NUMBER = r"[+-]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][+-]?\d+)?"
_SCALAR = re.compile(rf"\s*{_NUMBER}(?:px|pt|pc|mm|cm|in|em|ex|%)?\s*", re.I)
_LAYOUT_CSS = re.compile(r"(?:^|;)\s*(?:x|y|dx|dy|rotate|text-length|length-adjust|"
                         r"writing-mode|direction|unicode-bidi|white-space|inline-size|"
                         r"shape-inside|shape-subtract|line-height|font-variant-ligatures)\s*:", re.I)
_MATH = re.compile(r"(?<!\\)\$.*?(?<!\\)\$|\\\(.*?\\\)|\\\[.*?\\\]", re.S)
_PAINT_CSS = {"*{stroke-linejoin:round;stroke-linecap:butt}",
              "*{stroke-linejoin:round;stroke-linecap:butt;}"}


class SVGNoWrapWarning(UserWarning):
    """An SVG text object could not safely receive Word Joiners."""


def _tag(node):
    return node.localName or node.nodeName.split(":")[-1]


def _svg(node, tags):
    return (node.nodeType == Node.ELEMENT_NODE and _tag(node) in tags
            and node.namespaceURI in (None, SVG_NS))


def _ancestors(node):
    while node.nodeType == Node.ELEMENT_NODE:
        yield node
        node = node.parentNode


def _children(node):
    """Collect text nodes in logical document order, including inline tspans."""
    for child in node.childNodes:
        if child.nodeType in {Node.TEXT_NODE, Node.CDATA_SECTION_NODE}:
            yield child
        elif _svg(child, {"tspan"}):
            yield from _children(child)


def _ordinary(char):
    """Support plain Latin/Han labels; leave combining/complex scripts alone."""
    code = ord(char)
    if char == WORD_JOINER or 0x20 <= code <= 0x7E:
        return True
    if 0xA1 <= code <= 0x024F:
        return unicodedata.category(char)[0] in "LNP"
    if (0x2E80 <= code <= 0x303F or 0x3400 <= code <= 0x9FFF
            or 0xF900 <= code <= 0xFAFF or 0x20000 <= code <= 0x323AF
            or 0xFF00 <= code <= 0xFFEF or 0x2000 <= code <= 0x206F):
        return unicodedata.category(char)[0] in "LNP"
    return False


def _math_or_multiline(root):
    # Matplotlib keeps source text in comments inside text_<n> groups.
    # A multiline group may contain multiple independently positioned roots.
    for ancestor in _ancestors(root):
        if ancestor.hasAttribute("data-svg-math-outline"):
            return "math outline group"
        if not _svg(ancestor, {"g", "text", "tspan"}):
            continue
        comments = [n.data for n in ancestor.childNodes if n.nodeType == Node.COMMENT_NODE]
        if any(_MATH.search(comment) for comment in comments):
            return "marked mathematical text"
        if _svg(ancestor, {"g"}) and re.fullmatch(r"text_\d+", ancestor.getAttribute("id")):
            descendants = [n for n in ancestor.getElementsByTagName("*") if _svg(n, {"text"})]
            if len(descendants) > 1:
                return "explicit multiline/positioned text group"
    return None


def _reason(root, protected):
    ancestors = list(_ancestors(root))
    descendants = list(root.getElementsByTagName("*"))
    if any(el.getAttribute("id") in protected for el in ancestors + descendants):
        return "protected text subtree"
    if any(not _svg(el, {"svg", "g", "a", "text"}) for el in ancestors):
        return "unsupported ancestor or reusable definition"
    if any(not _svg(el, {"tspan"}) for el in descendants):
        return "unsupported nested text element"
    problem = _math_or_multiline(root)
    if problem:
        return problem
    for el in ancestors + descendants:
        if any(el.hasAttribute(key) for key in ("textLength", "lengthAdjust", "writing-mode", "direction", "unicode-bidi", "white-space", "inline-size", "shape-inside", "sodipodi:role")):
            return "explicit or complex text layout"
        if _LAYOUT_CSS.search(el.getAttribute("style")):
            return "CSS-controlled text layout"
        if _svg(el, {"text", "tspan"}):
            for key in ("x", "y", "dx", "dy", "rotate"):
                if el.hasAttribute(key) and (el is not root or not _SCALAR.fullmatch(el.getAttribute(key))):
                    return "independently positioned text or character coordinate array"
    return None


def _document_risk(doc):
    if any(n.nodeType == Node.PROCESSING_INSTRUCTION_NODE and n.target.lower() == "xml-stylesheet"
           for n in doc.childNodes):
        return "external stylesheet"
    for el in doc.getElementsByTagName("*"):
        tag = _tag(el).lower()
        if tag in {"script", "animate", "animatecolor", "animatetransform", "animatemotion", "set", "link"}:
            return "dynamic SVG or external stylesheet"
        if tag == "style":
            css = "".join(n.data for n in el.childNodes if n.nodeType in {Node.TEXT_NODE, Node.CDATA_SECTION_NODE})
            if re.sub(r"\s+", "", css) not in _PAINT_CSS:
                return "unsupported stylesheet"
    return None


def _atomic_write(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, name = tempfile.mkstemp(dir=path.parent, suffix=".svg")
    try:
        with os.fdopen(fd, "wb") as stream:
            stream.write(data)
        if path.exists():
            os.chmod(name, path.stat().st_mode & 0o777)
        os.replace(name, path)
    finally:
        if os.path.exists(name):
            os.unlink(name)


def normalize_svg_nowrap(svg_path, *, output_path=None, preserve_ids=("pubfig-preserve",), warn=True):
    """Insert Word Joiners in safe single-line labels, including font-run boundaries.

    Invoke only on explicit request. Default library write is in-place; pass
    output_path for a separate copy. Ambiguous labels are preserved and reported.
    Repeated invocation is idempotent. No path/glyph coordinates are rewritten.
    """
    source = Path(svg_path)
    output = source if output_path is None else Path(output_path)
    original = source.read_bytes()
    doc = minidom.parseString(original)
    if not _svg(doc.documentElement, {"svg"}):
        doc.unlink()
        raise ValueError("Input must be SVG")
    report = {"path": str(output), "changed": False, "text_elements": 0,
              "modified_texts": 0, "inserted_joiners": 0, "skipped_texts": 0, "warnings": []}
    protected = {preserve_ids} if isinstance(preserve_ids, str) else set(preserve_ids)
    risk = _document_risk(doc)
    roots = [el for el in doc.getElementsByTagName("*") if _svg(el, {"text"})]
    report["text_elements"] = len(roots)

    def skip(root, reason):
        report["skipped_texts"] += 1
        label = root.getAttribute("id") or root.parentNode.getAttribute("id") or "text"
        message = f"{label}: {reason}; left unchanged"
        report["warnings"].append(message)
        if warn:
            warnings.warn(message, SVGNoWrapWarning, stacklevel=3)

    for root in roots:
        problem = risk or _reason(root, protected)
        if problem:
            skip(root, problem)
            continue
        nodes = list(_children(root))
        value = "".join(node.data for node in nodes)
        if not value.strip():
            continue
        if (value != value.strip(" ") or "  " in value or not all(_ordinary(ch) for ch in value)
                or _MATH.search(value)):
            skip(root, "non-plain, multiline, mathematical or significant whitespace text")
            continue
        # Insert only between adjacent ordinary characters; existing joiners
        # block both neighboring boundaries. The preceding run owns the joiner
        # across a tspan boundary, preserving the existing font declarations.
        offset, inserted = 0, 0
        for node in nodes:
            parts = []
            for ch in node.data:
                parts.append(ch)
                if offset + 1 < len(value) and ch != WORD_JOINER and value[offset + 1] != WORD_JOINER:
                    parts.append(WORD_JOINER)
                    inserted += 1
                offset += 1
            new = "".join(parts)
            if new != node.data:
                node.data = new
        if inserted:
            report["modified_texts"] += 1
            report["inserted_joiners"] += inserted
    report["changed"] = report["inserted_joiners"] > 0
    result = doc.toxml(encoding="utf-8") if report["changed"] else original
    if report["changed"] or output.resolve() != source.resolve():
        _atomic_write(output, result)
    doc.unlink()
    return report


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("svg", type=Path)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--output", type=Path, help="Write a separate SVG")
    mode.add_argument("--in-place", action="store_true", help="Explicitly overwrite input")
    args = parser.parse_args(argv)
    print(json.dumps(normalize_svg_nowrap(args.svg, output_path=args.output, warn=False), ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
