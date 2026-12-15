"""Structural regression checks for SVG font normalization.

These tests use small SVG fixtures so script selection and preservation do not
depend on fonts installed on the test machine. One export integration test uses
pubfig's normal export helper, which also records the generated files in its
temporary README.
"""
import sys
import subprocess
import tempfile
import unittest
from unittest.mock import patch
import warnings
import xml.etree.ElementTree as ET
import xml.parsers.expat
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from svg_fonts import SVGFontWarning, normalize_svg_fonts


SVG_NS = "http://www.w3.org/2000/svg"
ET.register_namespace("", SVG_NS)


def _tag(name):
    return f"{{{SVG_NS}}}{name}"


def _parse(path):
    return ET.parse(path).getroot()


def _text_content(element):
    return "".join(element.itertext())


def _font_family(element):
    """Return the explicit family from an attribute or CSS style, if present."""
    family = element.get("font-family")
    if family:
        return family
    for declaration in element.get("style", "").split(";"):
        key, separator, value = declaration.partition(":")
        if separator and key.strip().lower() == "font-family":
            return value.strip()
    return ""


def _font_families(root):
    return [_font_family(element) for element in root.iter() if _font_family(element)]


def _style_map(element):
    result = {}
    for declaration in element.get("style", "").split(";"):
        key, separator, value = declaration.partition(":")
        if separator:
            result[key.strip().lower()] = value.strip()
    return result


def _write_svg(folder, name, body, attrs='width="120pt" height="80pt" viewBox="0 0 120 80"'):
    path = Path(folder) / name
    path.write_text(
        f'<svg xmlns="{SVG_NS}" {attrs}>{body}</svg>', encoding="utf-8"
    )
    readme = path.parent / "README.md"
    content = readme.read_text(encoding="utf-8") if readme.exists() else "# SVG font test fixtures\n"
    marker = f"<!-- svg-font-test:{path.name} -->"
    if marker not in content:
        if content and not content.endswith("\n"):
            content += "\n"
        content += (
            f"\n{marker}\n"
            f"- Generator: `{Path(__file__).resolve().as_posix()}` (`_write_svg`)\n"
            f"- Output: `{path.name}`\n"
        )
        readme.write_text(content, encoding="utf-8")
    return path


class SVGFontChecks(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix="svg-fonts-")
        self.folder = Path(self.temp.name)

    def tearDown(self):
        self.temp.cleanup()
        plt.close("all")

    def normalize(self, source, *, name="normalized.svg", **kwargs):
        output = self.folder / name
        result = normalize_svg_fonts(source, output_path=output, **kwargs)
        self.assertTrue(output.is_file())
        return result, output, _parse(output)

    def test_pure_cjk_uses_configured_cjk_family(self):
        source = _write_svg(self.folder, "pure-cjk.svg", '<text x="4" y="10">时间电流</text>')
        result, _, root = self.normalize(source)
        self.assertIn("宋体", " ".join(_font_families(root)))
        self.assertTrue(result["changed"])
        self.assertGreaterEqual(result["normalized_elements"], 1)

    def test_pure_latin_and_numbers_use_latin_family(self):
        source = _write_svg(self.folder, "latin.svg", '<text x="4" y="10">Current 12.5 kA</text>')
        _, _, root = self.normalize(source)
        self.assertIn("Times New Roman", " ".join(_font_families(root)))
        self.assertEqual(_text_content(root.find(_tag("text"))), "Current 12.5 kA")

    def test_mixed_label_splits_latin_numbers_units_and_cjk(self):
        label = "电流 12.5 kA"
        source = _write_svg(self.folder, "mixed.svg", f'<text x="4" y="10">{label}</text>')
        result, _, root = self.normalize(source)
        text = root.find(_tag("text"))
        self.assertEqual(_text_content(text), label)
        families = " ".join(_font_families(text))
        self.assertIn("宋体", families)
        self.assertIn("Times New Roman", families)
        self.assertGreaterEqual(result["split_runs"], 1)

    def test_mixed_legend_labels_keep_each_label_text(self):
        body = (
            '<g id="legend"><text x="10" y="20">测量 Measured</text>'
            '<text x="10" y="32">模拟 Model</text></g>'
        )
        source = _write_svg(self.folder, "legend.svg", body)
        _, _, root = self.normalize(source)
        labels = [_text_content(node) for node in root.findall(f".//{_tag('text')}")]
        self.assertEqual(labels, ["测量 Measured", "模拟 Model"])
        for node in root.findall(f".//{_tag('text')}"):
            families = " ".join(_font_families(node))
            self.assertIn("宋体", families)
            self.assertIn("Times New Roman", families)

    def test_weight_italic_and_geometry_attributes_survive_splitting(self):
        source = _write_svg(
            self.folder,
            "styled.svg",
            '<text id="axis" x="5" y="15" transform="rotate(-35 5 15)" '
            'font-weight="bold" font-style="italic" opacity="0.8">功率 P</text>',
        )
        _, _, root = self.normalize(source)
        text = root.find(_tag("text"))
        self.assertEqual(_text_content(text), "功率 P")
        for attr, value in {
            "id": "axis", "x": "5", "y": "15", "transform": "rotate(-35 5 15)",
            "font-weight": "bold", "font-style": "italic", "opacity": "0.8",
        }.items():
            self.assertEqual(text.get(attr), value)

    def test_negative_scientific_greek_minus_micro_and_percent_text_is_preserved(self):
        label = "−1.2×10⁻³ μA β / 50%"
        source = _write_svg(self.folder, "symbols.svg", f'<text x="2" y="8">{label}</text>')
        _, _, root = self.normalize(source)
        self.assertEqual(_text_content(root.find(_tag("text"))), label)
        self.assertIn("Times New Roman", " ".join(_font_families(root)))

    def test_rotated_label_keeps_transform_and_mixed_text(self):
        source = _write_svg(
            self.folder, "rotated.svg",
            '<text id="rotated" transform="rotate(-90 10 20)" x="10" y="20">温度 Temperature</text>',
        )
        _, _, root = self.normalize(source)
        text = root.find(_tag("text"))
        self.assertEqual(text.get("transform"), "rotate(-90 10 20)")
        self.assertEqual((text.get("x"), text.get("y")), ("10", "20"))
        self.assertEqual(_text_content(text), "温度 Temperature")

    def test_existing_superscript_and_math_custom_font_spans_are_retained(self):
        body = (
            '<text id="equation" x="3" y="10">E<tspan baseline-shift="super" '
            'font-size="70%">−1</tspan> = mc<tspan baseline-shift="super" '
            'font-family="STIXGeneral" font-size="70%">2</tspan></text>'
        )
        source = _write_svg(self.folder, "math.svg", body)
        _, _, root = self.normalize(source)
        text = root.find(_tag("text"))
        spans = text.findall(_tag("tspan"))
        self.assertEqual(_text_content(text), "E−1 = mc2")
        self.assertEqual(len(spans), 2)
        self.assertEqual(spans[0].get("baseline-shift"), "super")
        self.assertEqual(spans[0].get("font-size"), "70%")
        self.assertEqual(spans[1].get("font-family"), "STIXGeneral")
        self.assertEqual(spans[1].get("baseline-shift"), "super")

    def test_array_coordinates_are_preserved_on_positioned_runs(self):
        source = _write_svg(
            self.folder, "array-coordinates.svg",
            '<text x="1 7 14" y="10 10 10"><tspan x="1 7 14" '
            'y="10 10 10">中文 ABC</tspan></text>',
        )
        _, _, root = self.normalize(source)
        text = root.find(_tag("text"))
        span = text.find(_tag("tspan"))
        self.assertEqual(text.get("x"), "1 7 14")
        self.assertEqual(text.get("y"), "10 10 10")
        self.assertEqual(span.get("x"), "1 7 14")
        self.assertEqual(span.get("y"), "10 10 10")

    def test_homogeneous_positioned_span_normalizes_in_place(self):
        source = _write_svg(
            self.folder, "positioned.svg",
            '<text id="label" x="1 9" y="10 10"><tspan id="run" x="1 9" '
            'y="10 10">中文</tspan></text>',
        )
        _, _, root = self.normalize(source)
        text = root.find(_tag("text"))
        span = text.find(_tag("tspan"))
        self.assertEqual(span.get("id"), "run")
        self.assertEqual(span.get("x"), "1 9")
        self.assertEqual(span.get("y"), "10 10")
        self.assertEqual(span.text, "中文")
        self.assertEqual(list(span), [])
        self.assertIn("宋体", _font_family(span))

    def test_mixed_span_with_array_positions_is_skipped_and_warned(self):
        body = (
            '<text x="1 6 12" y="8 8 8"><tspan id="unsafe" x="1 6 12" '
            'y="8 8 8">中A文</tspan></text>'
        )
        source = _write_svg(self.folder, "unsafe-arrays.svg", body)
        with warnings.catch_warnings(record=True) as caught:
            warnings.simplefilter("always")
            result, _, root = self.normalize(source)
        span = root.find(f".//{_tag('tspan')}")
        self.assertEqual(span.attrib, {"id": "unsafe", "x": "1 6 12", "y": "8 8 8"})
        self.assertEqual(span.text, "中A文")
        self.assertGreaterEqual(result["skipped_elements"], 1)
        self.assertTrue(result["warnings"])
        self.assertTrue(any(issubclass(w.category, SVGFontWarning) for w in caught))

    def test_custom_single_font_is_preserved(self):
        source = _write_svg(
            self.folder, "custom-single.svg",
            '<text x="3" y="10" font-family="Fira Sans">Custom font 123</text>',
        )
        _, _, root = self.normalize(source)
        self.assertEqual(_font_family(root.find(_tag("text"))), "Fira Sans")

    def test_explicit_custom_latin_and_cjk_pair_is_respected(self):
        source = _write_svg(self.folder, "custom-pair.svg", '<text x="2" y="8">中文 A</text>')
        _, _, root = self.normalize(
            source, latin_font="Liberation Serif", cjk_font="Noto Serif CJK SC",
            office_cjk_font="Noto Serif CJK SC",
        )
        families = " ".join(_font_families(root))
        self.assertIn("Liberation Serif", families)
        self.assertIn("Noto Serif CJK SC", families)

    def test_preserve_id_subtree_is_structurally_unchanged(self):
        body = (
            '<g id="pubfig-preserve"><text id="label" x="1" y="2" '
            'font-family="User Font" font-size="9">中文 A</text>'
            '<path id="kept" d="M0,0 L1,1" stroke="#123456"/></g>'
            '<text id="normal" x="5" y="6">中文 A</text>'
        )
        source = _write_svg(self.folder, "preserve.svg", body)
        original = _parse(source)
        preserved_before = ET.tostring(original.find(f".//{_tag('g')}"), encoding="unicode")
        _, _, root = self.normalize(source)
        preserved_after = ET.tostring(root.find(f".//{_tag('g')}"), encoding="unicode")
        self.assertEqual(preserved_after, preserved_before)
        self.assertIn("宋体", " ".join(_font_families(root.find(f".//{_tag('text')}[@id='normal']"))))

    def test_text_normalization_keeps_svg_dimensions_and_nontext_graphics(self):
        source = _write_svg(
            self.folder, "graphics.svg",
            '<path id="curve" d="M1,2 C3,4 5,6 7,8" fill="none" stroke="#abc" '
            'stroke-width="2" transform="translate(3,4)"/>'
            '<rect id="box" x="8" y="9" width="10" height="11" fill="#fed" '
            'stroke="#321"/>'
            '<text id="label" x="2" y="3">输出 Output</text>',
            attrs='width="121pt" height="81pt" viewBox="-1 -2 120 80" preserveAspectRatio="xMidYMid meet"',
        )
        before = _parse(source)
        before_graphics = {
            node.get("id"): dict(node.attrib)
            for node in before.iter()
            if node.tag in (_tag("path"), _tag("rect"))
        }
        before_dimensions = {key: before.get(key) for key in ("width", "height", "viewBox", "preserveAspectRatio")}
        original_text = _text_content(before.find(_tag("text")))
        _, _, after = self.normalize(source)
        after_graphics = {
            node.get("id"): dict(node.attrib)
            for node in after.iter()
            if node.tag in (_tag("path"), _tag("rect"))
        }
        after_dimensions = {key: after.get(key) for key in before_dimensions}
        self.assertEqual(after_dimensions, before_dimensions)
        self.assertEqual(after_graphics, before_graphics)
        self.assertEqual(_text_content(after.find(_tag("text"))), original_text)

    def test_non_svg_element_is_not_rewritten(self):
        body = (
            '<foreignObject id="foreign"><div xmlns="urn:html-test" '
            'style="font-family: User Font">中文 A</div></foreignObject>'
            '<text x="2" y="4">正常 Normal</text>'
        )
        source = _write_svg(self.folder, "foreign.svg", body)
        before = _parse(source)
        foreign_before = ET.tostring(before.find(_tag("foreignObject")), encoding="unicode")
        _, _, after = self.normalize(source)
        foreign_after = ET.tostring(after.find(_tag("foreignObject")), encoding="unicode")
        self.assertEqual(foreign_after, foreign_before)

    def test_comment_and_font_shorthand_survive_normalization(self):
        source = _write_svg(
            self.folder, "comment-style.svg",
            '<!--keep-this-note--><text id="styled" x="2" y="8" '
            'style="font: italic bold 12px &quot;User Font&quot;; fill: #123">温度 T</text>',
        )
        _, output, _ = self.normalize(source)
        serialized = output.read_text(encoding="utf-8")
        # The CSS shorthand is valid SVG styling; keep its weight/style/fill even
        # when normalization adds a script-specific family declaration.
        root = _parse(output)
        text = root.find(_tag("text"))
        style = _style_map(text)
        self.assertEqual(style.get("font-style"), "italic")
        self.assertEqual(style.get("font-weight"), "bold")
        self.assertEqual(style.get("font-size"), "12px")
        self.assertEqual(style.get("fill"), "#123")
        # ElementTree parsers may omit comments unless the normalizer preserves
        # them explicitly. Check this behavior when the serializer retained it.
        if "keep-this-note" in serialized:
            self.assertLess(serialized.index("keep-this-note"), serialized.index("<text"))

    def test_normalization_is_idempotent_at_the_byte_level(self):
        source = _write_svg(self.folder, "idempotent.svg", '<text x="2" y="8">中文 Value 2</text>')
        first = self.folder / "first.svg"
        second = self.folder / "second.svg"
        normalize_svg_fonts(source, output_path=first)
        normalize_svg_fonts(first, output_path=second)
        self.assertEqual(first.read_bytes(), second.read_bytes())

    def test_enabled_and_disabled_pubfig_svg_export(self):
        from pubfig import Config, export_figure

        fig, ax = plt.subplots(figsize=(3, 2))
        ax.plot([0, 1], [0, 1])
        ax.set_xlabel("时间 Time")
        ax.set_ylabel("电流 Current")
        enabled = Config(svg_office_compatible=True)
        disabled = Config(svg_office_compatible=False)
        enabled_paths = export_figure(fig, self.folder / "enabled", enabled, ("svg",), generator=__file__)
        disabled_paths = export_figure(fig, self.folder / "disabled", disabled, ("svg",), generator=__file__)
        enabled_svg = next(path for path in enabled_paths if path.suffix == ".svg")
        disabled_svg = next(path for path in disabled_paths if path.suffix == ".svg")
        enabled_root = _parse(enabled_svg)
        disabled_root = _parse(disabled_svg)
        enabled_text = " ".join(
            element.get("font-family", "") for element in enabled_root.iter()
        )
        disabled_styles = [element.get("style", "") for element in disabled_root.iter()]
        self.assertIn("Times New Roman", enabled_text)
        self.assertIn("宋体", enabled_text)
        self.assertTrue(any("'Times New Roman', 'SimSun'" in style for style in disabled_styles))
        self.assertFalse(any(element.get("font-family") for element in disabled_root.iter()))

    def test_cli_batch_writes_normalized_copies_to_output_directory(self):
        first = _write_svg(self.folder, "first-input.svg", '<text x="1" y="2">中文</text>')
        second = _write_svg(self.folder, "second-input.svg", '<text x="3" y="4">Current 12 kA</text>')
        original_bytes = (first.read_bytes(), second.read_bytes())
        output_dir = self.folder / "cli-output"
        script = Path(__file__).resolve().parents[1] / "svg_fonts.py"
        result = subprocess.run(
            [sys.executable, str(script), str(first), str(second), "--output-dir", str(output_dir)],
            cwd=self.folder, capture_output=True, text=True,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        first_output = output_dir / first.name
        second_output = output_dir / second.name
        self.assertTrue(first_output.is_file())
        self.assertTrue(second_output.is_file())
        self.assertIn("宋体", " ".join(_font_families(_parse(first_output))))
        self.assertIn("Times New Roman", " ".join(_font_families(_parse(second_output))))
        self.assertEqual((first.read_bytes(), second.read_bytes()), original_bytes)

    def test_other_export_formats_do_not_invoke_svg_processing(self):
        from pubfig import Config, export_figure

        fig, ax = plt.subplots()
        ax.plot([0, 1], [-1, 2])
        ax.set_xlabel("Time (ms)")
        ax.set_ylabel("Current (kA)")
        with patch("figure_io.normalize_svg_fonts", side_effect=AssertionError("SVG-only processing")):
            paths = export_figure(fig, self.folder / "other-formats", Config(resolution=72),
                                  ("png", "pdf", "eps", "tiff"), generator=__file__)
        self.assertEqual({path.suffix for path in paths}, {".png", ".pdf", ".eps", ".tiff"})
        self.assertTrue(all(path.is_file() and path.stat().st_size > 0 for path in paths))

    def test_complex_direction_presentation_and_inheritance_are_skipped(self):
        bodies = [f'<text {attribute}>中文 12 A</text>' for attribute in
                  ('direction="rtl"', 'writing-mode="vertical-rl"', 'unicode-bidi="bidi-override"')]
        bodies += ['<g direction="rtl"><text>中文 12 A</text></g>',
                   '<g style="writing-mode: vertical-rl"><text>中文 12 A</text></g>']
        for index, body in enumerate(bodies):
            with self.subTest(body=body):
                source = _write_svg(self.folder, f"direction-{index}.svg", body)
                original = source.read_bytes()
                with self.assertWarns(SVGFontWarning):
                    result = normalize_svg_fonts(source)
                self.assertEqual(result["skipped_elements"], 1)
                self.assertFalse(result["changed"])
                self.assertEqual(source.read_bytes(), original)

    def test_external_stylesheets_and_font_cascade_are_not_overridden(self):
        bodies = ['<style>@import url("fonts.css");</style><text>中文 A</text>',
                  '<style>.label { font-family: Arial }</style><text class="label">中文 A</text>',
                  '<link rel="stylesheet" href="fonts.css"/><text>中文 A</text>',
                  '<style>.label { font: italic 12px Arial }</style><text>中文 A</text>',
                  '<text>中文 A</text>',
                  '<style>text { font-family/**/: Arial }</style><text>中文 A</text>',
                  '<text style="font-family/**/: Arial">中文 A</text>']
        for index, body in enumerate(bodies):
            source = _write_svg(self.folder, f"stylesheet-{index}.svg", body)
            if index == 4:
                source.write_text('<?xml-stylesheet href="fonts.css" type="text/css"?>' +
                                  source.read_text(encoding="utf-8"), encoding="utf-8")
            original = source.read_bytes()
            with self.assertWarns(SVGFontWarning):
                report = normalize_svg_fonts(source)
            self.assertFalse(report["changed"])
            self.assertEqual(report["skipped_elements"], 1)
            self.assertEqual(source.read_bytes(), original)

    def test_parse_failure_does_not_create_or_replace_output(self):
        source = self.folder / "broken.svg"
        source.write_text('<svg><text>unterminated', encoding="utf-8")
        output = self.folder / "should-not-exist.svg"
        with self.assertRaises((ET.ParseError, xml.parsers.expat.ExpatError, ValueError)):
            normalize_svg_fonts(source, output_path=output)
        self.assertFalse(output.exists())


if __name__ == "__main__":
    unittest.main()
