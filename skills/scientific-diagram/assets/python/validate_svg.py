"""Fail-closed SVG delivery checks; no Office rendering claims.

Matplotlib render markers identify each actually rendered plain/math label.
The final SVG and its receipt are checked separately from geometry review.
"""
from __future__ import annotations

import argparse
from contextlib import contextmanager
import hashlib
import json
import math
from pathlib import Path
import re
from xml.dom import Node, minidom

VERSION = "1.4.0"
MARK = "pubfig-render-v1:"
CORE = ("figure_io.py", "svg_math.py", "svg_fonts.py", "svg_clips.py",
        "svg_nowrap.py", "validate_svg.py", "panel_captions.py")
NS = "http://www.w3.org/2000/svg"
WJ = "\u2060"
FORMULA = re.compile(r"(?<!\\)\$.*?(?<!\\)\$", re.S)


def git_blob(path):
    data = Path(path).read_bytes().replace(b"\r\n", b"\n")
    return hashlib.sha1(b"blob " + str(len(data)).encode() + b"\0" + data).hexdigest()


def preflight(helper_dir=None):
    """Require a coherent, versioned helper bundle; never silently downgrade."""
    directory = Path(helper_dir or Path(__file__).parent).resolve()
    errors = []
    try:
        manifest = json.loads((directory / "svg_gate_manifest.json").read_text(encoding="utf-8"))
        if manifest.get("version") != VERSION or set(manifest.get("git_blobs", {})) != set(CORE):
            errors.append("incompatible helper manifest; update all core helpers together")
        for name in CORE:
            path = directory / name
            if not path.is_file() or git_blob(path) != manifest.get("git_blobs", {}).get(name):
                errors.append(f"missing or modified core helper: {name}")
    except (OSError, ValueError, TypeError) as exc:
        errors.append(f"missing or invalid helper manifest: {exc}")
    return {"status": "fail" if errors else "pass", "version": VERSION,
            "helper_dir": str(directory), "errors": errors}


def _tag(node):
    return node.localName or node.nodeName.split(":")[-1]


def _elements(node, tag=None):
    return [e for e in node.getElementsByTagName("*") if e.namespaceURI == NS
            and (tag is None or _tag(e) == tag)]


def _walk(node):
    for child in node.childNodes:
        yield child
        if child.nodeType == Node.ELEMENT_NODE:
            yield from _walk(child)


def _visible_text(node):
    if node.nodeType in (Node.TEXT_NODE, Node.CDATA_SECTION_NODE):
        return node.data
    if node.nodeType != Node.ELEMENT_NODE or _tag(node) in {"title", "desc", "defs"}:
        return ""
    return "".join(_visible_text(ch) for ch in node.childNodes)


def _canonical(value):
    return " ".join(value.replace(WJ, "").split())


def _han(ch):
    c = ord(ch)
    return (0x2E80 <= c <= 0x303F or 0x3400 <= c <= 0x9FFF or
            0xF900 <= c <= 0xFAFF or 0x20000 <= c <= 0x323AF or
            0xFF00 <= c <= 0xFFEF)


@contextmanager
def capture_svg_text():
    """Record actual renderer calls without introducing SVG geometry/groups."""
    from matplotlib.backends.backend_svg import RendererSVG
    original, original_tex = RendererSVG.draw_text, RendererSVG.draw_tex
    expected = []

    def mark(renderer, kind, s, prop):
        entry = {"index": len(expected), "kind": kind, "source": s,
                 "families": list(prop.get_family()), "math_fontset": prop.get_math_fontfamily()}
        expected.append(entry)
        renderer.writer.comment(MARK + json.dumps(entry, ensure_ascii=False).encode().hex())

    def draw(renderer, gc, x, y, s, prop, angle, ismath=False, mtext=None):
        mark(renderer, "math" if ismath else "plain", s, prop)
        return original(renderer, gc, x, y, s, prop, angle, ismath, mtext)

    def tex(renderer, gc, x, y, s, prop, angle, *, mtext=None):
        mark(renderer, "tex", s, prop)
        return original_tex(renderer, gc, x, y, s, prop, angle, mtext=mtext)

    RendererSVG.draw_text, RendererSVG.draw_tex = draw, tex
    try:
        yield expected
    finally:
        RendererSVG.draw_text, RendererSVG.draw_tex = original, original_tex


def validate_svg(path, *, math_mode="path", office=True, latin_font="Times New Roman",
                 cjk_font="SimSun", no_wrap=False, math_fontset=None, vector_only=True, expected=None):
    """Require source/render evidence and inspect corresponding final objects.

    Without live expected events, a raw SVG is auditable but cannot receive
    a delivery PASS. A saved receipt supplies expected events for rechecking.
    """
    if math_mode not in {"text", "path", "all_path"}:
        raise ValueError("invalid math mode")
    path = Path(path)
    errors, warnings, events = [], [], []
    counts = {"plain": 0, "math": 0, "tex": 0, "math_as_text": 0,
              "text_elements": 0, "clip_references": 0, "joiners": 0}
    digest = None
    try:
        data = path.read_bytes()
        digest = hashlib.sha256(data).hexdigest()
        doc = minidom.parseString(data)
        root = doc.documentElement
        if root.namespaceURI != NS or _tag(root) != "svg":
            raise ValueError("root is not SVG")
        view = [float(x) for x in re.split(r"[ ,]+", root.getAttribute("viewBox").strip())]
        if len(view) != 4 or not all(map(math.isfinite, view)) or min(view[2:]) <= 0:
            errors.append("invalid or missing viewBox")
        elements = _elements(root)
        texts = _elements(root, "text")
        counts["text_elements"] = len(texts)
        counts["clip_references"] = sum(e.hasAttribute("clip-path") or "clip-path:" in e.getAttribute("style") for e in elements)
        counts["joiners"] = sum(_visible_text(t).count(WJ) for t in texts)
        if not no_wrap and counts["joiners"]:
            errors.append("unexpected U+2060 with no-wrap disabled")
        if math_mode == "all_path" and texts:
            errors.append("all_path mode still contains editable text")
        if vector_only and _elements(root, "image"):
            errors.append("embedded raster image; vector-only SVG required")
        ids = {e.getAttribute("id") for e in elements if e.hasAttribute("id")}
        covered = set()
        for comment in (n for n in _walk(root) if n.nodeType == Node.COMMENT_NODE and n.data.strip().startswith(MARK)):
            event = json.loads(bytes.fromhex(comment.data.strip()[len(MARK):]).decode())
            kind = event["kind"]
            if kind not in {"plain", "math", "tex"} or event["index"] != len(events):
                errors.append("invalid renderer marker order/type")
                continue
            events.append(event)
            counts[kind] += 1
            node = comment.nextSibling
            while node is not None and node.nodeType != Node.ELEMENT_NODE:
                if node.nodeType == Node.COMMENT_NODE and node.data.strip().startswith(MARK):
                    node = None
                    break
                node = node.nextSibling
            if node is None:
                errors.append(f"render event {event['index']} has no SVG object")
                continue
            group_texts = ([node] if _tag(node) == "text" else []) + _elements(node, "text")
            covered.update(group_texts)
            label = f"{kind} #{event['index']} {event['source']!r}"
            outline = math_mode == "all_path" or kind == "tex" or (kind == "math" and math_mode == "path")
            if kind == "math" and math_fontset and event["math_fontset"] != math_fontset:
                warnings.append(f"{label}: actual math fontset {event['math_fontset']} differs from configured {math_fontset}; check explicit override")
            if outline:
                if vector_only and kind == "math" and math_mode == "path" and FORMULA.search(event["source"]) and FORMULA.sub("", event["source"]).strip():
                    errors.append(f"{label}: mixed prose/math must use separate Text artists in diagram path mode")
                if group_texts:
                    errors.append(f"{label}: expected vector outlines, found editable text")
                    if kind == "math":
                        counts["math_as_text"] += 1
                visible = [e for e in ([node] + _elements(node)) if _tag(e) in {"path", "use"}
                           and not any(_tag(a) == "defs" for a in _parents(e))]
                if not visible and event["source"].strip():
                    errors.append(f"{label}: no visible outline glyphs")
                for e in visible:
                    if _tag(e) == "use":
                        href = e.getAttribute("href") or e.getAttributeNS("http://www.w3.org/1999/xlink", "href")
                        if not href.startswith("#") or href[1:] not in ids:
                            errors.append(f"{label}: unresolved glyph reference {href}")
            elif not group_texts:
                errors.append(f"{label}: expected editable text")
            elif kind == "plain":
                if _canonical("".join(_visible_text(t) for t in group_texts)) != _canonical(event["source"]):
                    errors.append(f"{label}: editable label content changed")
                if office:
                    _check_fonts(group_texts, event, latin_font, cjk_font, errors, label)
        for t in texts:
            if t not in covered:
                if expected is not None:
                    errors.append("editable text without corresponding renderer event")
                elif office:
                    _check_fonts([t], {"families": []}, latin_font, cjk_font, errors, "unmarked text")
        if expected is None:
            errors.append("no trusted render-event receipt; re-export through validated SVG helper")
            if math_mode == "path":
                for n in _walk(root):
                    if n.nodeType == Node.COMMENT_NODE and FORMULA.search(n.data) and _elements(n.parentNode, "text"):
                        counts["math_as_text"] += 1
                if counts["math_as_text"]:
                    errors.append(f"{counts['math_as_text']} marked formula groups contain text")
        elif events != expected:
            errors.append("render-event coverage/content differs from export receipt")
        doc.unlink()
    except (OSError, ValueError, TypeError, KeyError, UnicodeError, AttributeError, IndexError) as exc:
        errors.append(f"invalid SVG or renderer evidence: {exc}")
    except Exception as exc:
        errors.append(f"SVG parse/check failed: {type(exc).__name__}: {exc}")
    return {"status": "fail" if errors else "pass", "version": VERSION,
            "svg": str(path), "sha256": digest, "counts": counts,
            "errors": list(dict.fromkeys(errors)), "warnings": warnings,
            "office_manual_validation": "not_tested"}


def _parents(node):
    node = node.parentNode
    while node is not None and node.nodeType == Node.ELEMENT_NODE:
        yield node
        node = node.parentNode


def _check_fonts(texts, event, latin, cjk, errors, label):
    chinese = "宋体" if cjk.casefold() in {"simsun", "宋体"} else cjk
    defaults = {latin.casefold(), cjk.casefold(), chinese.casefold(), "times new roman", "simsun", "宋体"}
    families = event.get("families", [])
    custom = families[0] if len(families) == 1 and families[0].casefold() not in defaults | {"serif", "sans-serif", "monospace", "cursive", "fantasy"} else None
    for t in texts:
        for node in [t] + _elements(t):
            value = "".join(n.data for n in node.childNodes if n.nodeType in (Node.TEXT_NODE, Node.CDATA_SECTION_NODE)).replace(WJ, "")
            if not value.strip():
                continue
            family = node.getAttribute("font-family")
            style = node.getAttribute("style")
            if not family or re.search(r"(?:^|;)\s*font(?:-family)?\s*:", style, re.I) or any(c in family for c in "\"',;"):
                errors.append(f"{label}: missing independent font-family attribute for {value!r}")
                continue
            if custom and family.casefold() == custom.casefold():
                continue
            has_han = any(_han(ch) for ch in value)
            has_latin = any(ch.isalnum() and not _han(ch) for ch in value)
            if (has_han and has_latin) or family.casefold() != (chinese if has_han else latin).casefold():
                errors.append(f"{label}: wrong/mixed font run {family!r} for {value!r}")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("svg", nargs="?", type=Path)
    parser.add_argument("--preflight", type=Path, metavar="HELPER_DIR")
    parser.add_argument("--receipt", type=Path)
    parser.add_argument("--profile", choices=("diagram", "data"), default="diagram")
    parser.add_argument("--math-mode", choices=("text", "path", "all_path"))
    parser.add_argument("--raw-fonts", action="store_true")
    parser.add_argument("--no-wrap", action="store_true")
    parser.add_argument("--latin-font", default="Times New Roman")
    parser.add_argument("--cjk-font", default="SimSun")
    parser.add_argument("--math-fontset")
    parser.add_argument("--clip-mode", choices=("preserve", "auto", "remove"), default="preserve")
    args = parser.parse_args(argv)
    if args.preflight:
        result = preflight(args.preflight)
    elif args.svg:
        receipt_path = args.receipt or args.svg.with_suffix(args.svg.suffix + ".validation.json")
        policy = {"math_mode": args.math_mode or ("path" if args.profile == "diagram" else "text"),
                  "office": not args.raw_fonts, "latin_font": args.latin_font,
                  "cjk_font": args.cjk_font, "no_wrap": args.no_wrap,
                  "math_fontset": args.math_fontset or ("stix" if args.profile == "diagram" else "custom"),
                  "vector_only": args.profile == "diagram"}
        if receipt_path.is_file():
            try:
                receipt = json.loads(receipt_path.read_text(encoding="utf-8"))
                result = validate_svg(args.svg, expected=receipt["render_events"], **policy)
                if receipt.get("policy") != policy or receipt.get("clip_mode") != args.clip_mode:
                    result["errors"].append("receipt policy differs from required policy; use explicit authorized override flags")
                    result["status"] = "fail"
                if (receipt.get("status") != "pass" or receipt.get("version") != VERSION
                        or receipt.get("sha256") != result["sha256"]
                        or receipt.get("preflight", {}).get("status") != "pass"):
                    result["errors"].append("receipt is failed, stale, wrong version or does not match final SVG hash")
                    result["status"] = "fail"
            except (OSError, ValueError, KeyError, TypeError) as exc:
                result = {"status": "fail", "errors": [f"invalid receipt: {exc}"]}
        else:
            result = validate_svg(args.svg, **policy)
        if args.svg.with_suffix(args.svg.suffix + ".validation.failed.json").exists():
            result["errors"].append("failed export marker exists; re-export successfully before delivery")
            result["status"] = "fail"
        if result["status"] == "pass":
            check = preflight()
            if check["status"] != "pass":
                result["errors"].extend(check["errors"])
                result["status"] = "fail"
    else:
        parser.error("provide SVG or --preflight HELPER_DIR")
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if result["status"] == "pass" else 1


if __name__ == "__main__":
    raise SystemExit(main())
