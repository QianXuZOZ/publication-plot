"""Conservative editable SVG font normalization for Microsoft Office.

Matplotlib still uses Times New Roman / SimSun internally. This standard-
library-only module changes SVG font declarations and safe text runs after
export. It does not outline text, recompute positions or install fonts.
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
_NUMBER = r"[+-]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][+-]?\d+)?"
_DEFAULT_NAMES = {"times new roman", "simsun", "宋体"}
_GENERIC_NAMES = {"serif", "sans-serif", "monospace", "cursive", "fantasy"}


class SVGFontWarning(UserWarning):
    """A text subtree could not be normalized without risking its layout."""


def _local(node):
    return node.localName or node.nodeName.split(":")[-1]


def _svg(node, names):
    return (node.nodeType == Node.ELEMENT_NODE and _local(node) in names
            and node.namespaceURI in (None, SVG_NS))


def _split_css(value, separator):
    """Split declarations/families without splitting quoted strings/functions."""
    parts, start, quote, escaped, depth = [], 0, None, False, 0
    for index, char in enumerate(value):
        if escaped:
            escaped = False
            continue
        if char == "\\":
            escaped = True
        elif quote:
            if char == quote:
                quote = None
        elif char in "\"'":
            quote = char
        elif char == "(":
            depth += 1
        elif char == ")":
            depth -= 1
        elif char == separator and depth == 0:
            parts.append(value[start:index].strip())
            start = index + 1
    if quote or depth != 0:
        raise ValueError("unbalanced CSS quote or function")
    parts.append(value[start:].strip())
    return [part for part in parts if part]


def _families(value):
    value = re.sub(r"\s*!important\s*$", "", value, flags=re.I)
    if "var(" in value.lower():
        raise ValueError("CSS variable font families need manual review")
    result = []
    for part in _split_css(value, ","):
        if len(part) >= 2 and part[0] in "\"'" and part[-1] == part[0]:
            part = part[1:-1]
        part = part.replace("\\'", "'").replace('\\"', '"').strip()
        if not part or any(char in part for char in "\"',;"):
            raise ValueError("font name cannot be represented as a plain single family")
        result.append(part)
    return tuple(result)


def _expand_font(value):
    """Expand common SVG/Matplotlib CSS font shorthand without losing resets."""
    important = bool(re.search(r"\s*!important\s*$", value, re.I))
    clean = re.sub(r"\s*!important\s*$", "", value, flags=re.I).strip()
    match = re.fullmatch(
        r"(?P<prefix>.*?)\b(?P<size>(?:\d+(?:\.\d*)?|\.\d+)(?:px|pt|pc|em|rem|ex|ch|cm|mm|in|%))"
        r"(?:\s*/\s*(?P<height>(?:[\d.]+(?:px|pt|em|rem|%)?|normal)))?\s+(?P<family>.+)",
        clean, re.I)
    if not match:
        raise ValueError("unsupported CSS font shorthand")
    values = {"font-style": "normal", "font-variant": "normal", "font-weight": "normal",
              "font-stretch": "normal", "font-size": match["size"],
              "line-height": match["height"] or "normal", "font-family": match["family"]}
    for word in match["prefix"].lower().split():
        if word == "normal":
            continue
        if word in {"italic", "oblique"}:
            values["font-style"] = word
        elif word in {"bold", "bolder", "lighter"} or re.fullmatch(r"[1-9]00", word):
            values["font-weight"] = word
        elif word == "small-caps":
            values["font-variant"] = word
        elif word in {"ultra-condensed", "extra-condensed", "condensed", "semi-condensed",
                      "semi-expanded", "expanded", "extra-expanded", "ultra-expanded"}:
            values["font-stretch"] = word
        else:
            raise ValueError("unsupported CSS font shorthand prefix")
    return [(key, val + (" !important" if important else "")) for key, val in values.items()]


def _style(node):
    result = []
    if "/*" in node.getAttribute("style"):
        raise ValueError("inline CSS comments need manual review before font rewriting")
    for declaration in _split_css(node.getAttribute("style"), ";"):
        if ":" not in declaration:
            raise ValueError("invalid inline CSS declaration")
        name, value = declaration.split(":", 1)
        name, value = name.strip(), value.strip()
        result.extend(_expand_font(value) if name.lower() == "font" else [(name, value)])
    return result


def _font_states(document, default):
    states, styles, errors = {}, {}, {}

    def visit(node, inherited):
        if node.nodeType != Node.ELEMENT_NODE:
            return
        family = inherited
        try:
            declarations = _style(node)
            styles[node] = declarations
            if node.hasAttribute("font-family"):
                parsed = _families(node.getAttribute("font-family"))
                if parsed not in {("inherit",), ("unset",)}:
                    family = parsed
            priority = -1
            for key, value in declarations:
                if key.lower() == "font-family":
                    importance = int(bool(re.search(r"\s*!important\s*$", value, re.I)))
                    if importance < priority:
                        continue
                    priority = importance
                    parsed = _families(value)
                    family = inherited if parsed in {("inherit",), ("unset",)} else parsed
        except ValueError as error:
            styles[node] = None
            errors[node] = str(error)
        states[node] = family or default
        for child in node.childNodes:
            visit(child, states[node])

    visit(document.documentElement, default)
    return states, styles, errors


def _char_kind(char, previous="latin"):
    code = ord(char)
    category = unicodedata.category(char)
    if category.startswith("M") or code in {0x200C, 0x200D} or 0xE0100 <= code <= 0xE01EF:
        return previous
    if (0x3400 <= code <= 0x4DBF or 0x4E00 <= code <= 0x9FFF
            or 0xF900 <= code <= 0xFAFF or 0x20000 <= code <= 0x2FA1F
            or 0x30000 <= code <= 0x323AF or 0x2E80 <= code <= 0x303F
            or (0xFF00 <= code <= 0xFFEF and category.startswith("P"))):
        return "cjk"
    if (code <= 0x024F or 0x0370 <= code <= 0x03FF or 0x1F00 <= code <= 0x1FFF
            or 0x2000 <= code <= 0x206F or 0x2070 <= code <= 0x209F
            or 0x2100 <= code <= 0x23FF or code == 0xFEFF):
        return "latin"
    return "other"


def _runs(text):
    result = []
    previous = "latin"
    for char in text:
        kind = _char_kind(char, previous)
        if result and result[-1][0] == kind:
            result[-1] = (kind, result[-1][1] + char)
        else:
            result.append((kind, char))
        previous = kind
    return result


def _targets(family, latin, cjk, office_cjk):
    canonical = [value.casefold() for value in family]
    if any(value in {"initial", "revert", "revert-layer"} for value in canonical):
        raise ValueError("CSS-wide font reset needs manual review")
    # Explicit non-default single fonts, including math/symbol fonts, win.
    if len(family) == 1 and canonical[0] not in _DEFAULT_NAMES:
        return {"latin": family[0], "cjk": family[0], "other": family[0]}
    allowed = _DEFAULT_NAMES | _GENERIC_NAMES | {latin.casefold(), cjk.casefold()}
    if any(value not in allowed for value in canonical):
        raise ValueError("custom fallback font list cannot be resolved safely")
    chinese = office_cjk if cjk.casefold() in {"simsun", "宋体"} else cjk
    return {"latin": latin, "cjk": chinese, "other": None}


def _ancestors(node, stop=None):
    while node is not None and node.nodeType == Node.ELEMENT_NODE:
        yield node
        if node is stop:
            break
        node = node.parentNode


def _position_risk(node, root):
    for element in _ancestors(node):
        if _svg(element, {"text", "tspan"}):
            if any(element.hasAttribute(key) for key in ("textLength", "lengthAdjust")):
                return "textLength/lengthAdjust text needs manual review before run splitting"
            for key in ("x", "y", "dx", "dy", "rotate"):
                if element.hasAttribute(key) and len(re.findall(_NUMBER, element.getAttribute(key))) > 1:
                    return "mixed text with per-character positioning arrays was left unchanged"
        directions = [(key, element.getAttribute(key)) for key in
                      ("direction", "unicode-bidi", "writing-mode") if element.hasAttribute(key)]
        directions.extend(_style(element))
        for key, value in directions:
            if key.lower() in {"direction", "unicode-bidi", "writing-mode"} and value not in {"ltr", "normal", "horizontal-tb"}:
                return "complex text direction/writing mode was left unchanged"
    return None


def _rewrite_family(node, family, declarations):
    kept = [(key, value) for key, value in declarations if key.lower() != "font-family"]
    if kept:
        node.setAttribute("style", "; ".join(f"{key}: {value}" for key, value in kept))
    elif node.hasAttribute("style"):
        node.removeAttribute("style")
    node.setAttribute("font-family", family)


def _record_normalization(output, source):
    readme = output.parent / "README.md"
    marker = f"<!-- pubfig:{output.name} -->"
    suffix = "SVG font normalization: `svg_fonts.py`"
    lines = readme.read_text(encoding="utf-8").splitlines() if readme.exists() else ["# Figure provenance"]
    matches = [index for index, line in enumerate(lines) if line.startswith(marker)]
    if matches:
        index = matches[0]
        if suffix not in lines[index]:
            lines[index] += "; " + suffix
        for duplicate in reversed(matches[1:]):
            del lines[duplicate]
    else:
        lines.extend(["", f"{marker} `{output.name}` — generating code: `svg_fonts.py`; source: `{source.name}`"])
    readme.write_text("\n".join(lines) + "\n", encoding="utf-8")


def _atomic_write(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    descriptor, temporary = tempfile.mkstemp(prefix=".svg-fonts-", suffix=".tmp", dir=path.parent)
    try:
        with os.fdopen(descriptor, "wb") as stream:
            stream.write(data)
        if path.exists():
            os.chmod(temporary, path.stat().st_mode)
        os.replace(temporary, path)
    finally:
        if os.path.exists(temporary):
            os.unlink(temporary)


def normalize_svg_fonts(svg_path, *, output_path=None, latin_font="Times New Roman",
                        cjk_font="SimSun", office_cjk_font="宋体",
                        preserve_ids=("pubfig-preserve",), warn=True):
    """Normalize safe editable SVG text and return an explicit change report.

    Existing positioning/tspan/math structures are retained. Unsafe roots are
    unchanged and reported; custom single fonts are never forcibly replaced.
    Parse failure raises before any SVG or provenance file is written.
    """
    source = Path(svg_path)
    output = Path(output_path) if output_path is not None else source
    for name in (latin_font, cjk_font, office_cjk_font):
        if not isinstance(name, str) or not name.strip() or any(c in name for c in "\"',;"):
            raise ValueError("Font arguments must be plain single family names without quotes or lists")
    original = source.read_bytes()
    document = minidom.parseString(original)
    if not _svg(document.documentElement, {"svg"}):
        raise ValueError("Input document root must be SVG")
    report = {"path": str(output), "changed": False, "text_elements": 0,
              "normalized_elements": 0, "split_runs": 0, "skipped_elements": 0, "warnings": []}
    states, styles, errors = _font_states(document, (latin_font, cjk_font))
    protected = {preserve_ids} if isinstance(preserve_ids, str) else set(preserve_ids)
    external_stylesheet = any(node.nodeType == Node.PROCESSING_INSTRUCTION_NODE
                              and node.target.lower() == "xml-stylesheet"
                              for node in document.childNodes)
    external_stylesheet = external_stylesheet or any(
        _local(element) == "link" and "stylesheet" in element.getAttribute("rel").lower().split()
        for element in document.getElementsByTagName("*"))
    font_stylesheet = external_stylesheet or any(re.search(r"(?:font-family\s*:|(?:^|[;{])\s*font\s*:|@import\b)",
                                  re.sub(r"/\*.*?\*/", "", "".join(n.data for n in element.childNodes
                                         if n.nodeType in {Node.TEXT_NODE, Node.CDATA_SECTION_NODE}), flags=re.S), re.I)
                          for element in document.getElementsByTagName("*") if _local(element) == "style")
    roots = [element for element in document.getElementsByTagName("*") if _svg(element, {"text"})]
    report["text_elements"] = len(roots)

    def note(message):
        report["warnings"].append(message)
        if warn:
            warnings.warn(message, SVGFontWarning, stacklevel=3)

    if not roots:
        note("SVG contains no editable text elements; outlined glyphs/paths cannot be recovered as editable text.")
    for root in roots:
        elements = [root] + list(root.getElementsByTagName("*"))
        problem, plans = None, []
        if font_stylesheet:
            problem = "stylesheet font rules need manual review; inline presentation attributes cannot safely override the cascade"
        elif any(element.getAttribute("id") in protected for element in list(_ancestors(root)) + elements):
            problem = "pubfig-preserve text subtree was left unchanged"
        elif any(_local(element) in {"textPath", "tref", "altGlyph", "foreignObject"} for element in elements):
            problem = "complex textPath/tref/alternate-glyph structure was left unchanged"
        if problem is None:
            try:
                for ancestor in _ancestors(root):
                    if ancestor in errors:
                        raise ValueError(errors[ancestor])
                for element in elements:
                    if not _svg(element, {"text", "tspan"}):
                        raise ValueError("unsupported nested SVG text element")
                    if element in errors:
                        raise ValueError(errors[element])
                    targets = _targets(states[element], latin_font, cjk_font, office_cjk_font)
                    chunks = []
                    for node in list(element.childNodes):
                        if node.nodeType not in {Node.TEXT_NODE, Node.CDATA_SECTION_NODE} or not node.data:
                            continue
                        runs = _runs(node.data)
                        selected = [(targets[kind], value) for kind, value in runs]
                        if any(family is None for family, value in selected):
                            raise ValueError("text has script/symbol coverage outside the supported CJK/Latin mapping")
                        # A custom single-font span needs no splitting at all.
                        merged = []
                        for family, value in selected:
                            if merged and merged[-1][0] == family:
                                merged[-1] = (family, merged[-1][1] + value)
                            else:
                                merged.append((family, value))
                        if len(merged) > 1:
                            risk = _position_risk(element, root)
                            if risk:
                                raise ValueError(risk)
                        chunks.append((node, merged))
                    families = [family for node, runs in chunks for family, value in runs]
                    # The parent family of a mixed string is its first run;
                    # all inserted runs have explicit independent families.
                    inherited = states[element]
                    container_family = (office_cjk_font if inherited[0].casefold() in {"simsun", "宋体"}
                                        else inherited[0]) if len(inherited) == 1 else targets["latin"]
                    base = families[0] if families else container_family
                    plans.append((element, base, chunks))
            except ValueError as error:
                problem = str(error)
        if problem:
            report["skipped_elements"] += 1
            label = root.getAttribute("id") or root.parentNode.getAttribute("id") if root.parentNode.nodeType == Node.ELEMENT_NODE else "text"
            note(f"{label or 'text'}: {problem}")
            continue
        before = root.toxml()
        for element, base, chunks in plans:
            _rewrite_family(element, base, styles[element])
            for node, runs in chunks:
                if len(runs) <= 1:
                    continue
                for family, value in runs:
                    prefix = (element.prefix + ":") if element.prefix else ""
                    span = document.createElementNS(element.namespaceURI or SVG_NS, prefix + "tspan")
                    span.setAttribute("font-family", family)
                    span.appendChild(document.createTextNode(value))
                    element.insertBefore(span, node)
                    report["split_runs"] += 1
                element.removeChild(node)
        if root.toxml() != before:
            report["normalized_elements"] += 1
    report["changed"] = report["normalized_elements"] > 0
    result = document.toxml(encoding="utf-8") if report["changed"] else original
    if report["changed"] or output.resolve() != source.resolve():
        _atomic_write(output, result)
        _record_normalization(output, source)
    document.unlink()
    return report


def main(argv=None):
    parser = argparse.ArgumentParser(description="Normalize editable SVG font declarations for Office; never outline text.")
    parser.add_argument("inputs", nargs="+", type=Path, help="SVG files or directories")
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--in-place", action="store_true", help="Repair original SVG files")
    mode.add_argument("--output-dir", type=Path, help="Write repaired copies, preserving relative directory structure")
    parser.add_argument("--recursive", action="store_true", help="Find SVG files recursively in input directories")
    parser.add_argument("--latin-font", default="Times New Roman")
    parser.add_argument("--cjk-font", default="SimSun", help="Internal/source Chinese font family")
    parser.add_argument("--office-cjk-font", default="宋体")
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
            report = normalize_svg_fonts(source, output_path=destination, latin_font=args.latin_font,
                                         cjk_font=args.cjk_font, office_cjk_font=args.office_cjk_font)
            print(json.dumps(report, ensure_ascii=False))
        except Exception as error:
            failures += 1
            print(json.dumps({"path": str(source), "error": str(error)}, ensure_ascii=False))
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
