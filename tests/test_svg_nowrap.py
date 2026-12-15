"""Opt-in Word Joiner regressions: content, structure, safety and SVG-only export."""
from pathlib import Path
import sys
import tempfile
import unittest
from xml.dom import Node, minidom

ROOT = Path(__file__).resolve().parents[1]
if (ROOT / "shared" / "python").is_dir():
    sys.path.insert(0, str(ROOT / "shared" / "python"))
from svg_nowrap import WORD_JOINER, normalize_svg_nowrap


class SVGNoWrapTests(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.path = Path(self.directory.name) / "sample.svg"

    def write(self, content):
        self.path.write_text('<svg xmlns="http://www.w3.org/2000/svg" width="100" height="100">' + content + '</svg>', encoding="utf-8")

    def value(self, node):
        return "".join(child.data if child.nodeType in {Node.TEXT_NODE, Node.CDATA_SECTION_NODE}
                       else self.value(child) if child.nodeType == Node.ELEMENT_NODE else ""
                       for child in node.childNodes)

    def text(self):
        doc = minidom.parse(str(self.path))
        return {e.getAttribute("id"): (self.value(e), e.toxml()) for e in doc.getElementsByTagName("text")}

    def test_plain_mixed_and_existing_joiners(self):
        self.write('<style>*{stroke-linejoin: round; stroke-linecap: butt}</style>'
                   '<g transform="translate(3 4)"><text id="zh" x="5" y="8" font-family="宋体">解析</text>'
                   '<text id="mixed"><tspan font-family="Times New Roman">A</tspan><tspan font-family="宋体">：参考值</tspan></text>'
                   '<text id="latin">PLL control</text><text id="existing">解&#x2060;析</text></g>'
                   '<path id="line" d="M 1 2 L 3 4"/>')
        original = self.text()
        report = normalize_svg_nowrap(self.path, warn=False)
        result = self.text()
        self.assertEqual(report["modified_texts"], 3)
        self.assertEqual(report["inserted_joiners"], 15)
        for name in original:
            self.assertEqual(result[name][0].replace(WORD_JOINER, ""), original[name][0].replace(WORD_JOINER, ""))
            self.assertEqual(result[name][0], WORD_JOINER.join(original[name][0].replace(WORD_JOINER, "")))
        self.assertIn('font-family="Times New Roman">A' + WORD_JOINER, result["mixed"][1])
        self.assertIn('font-family="宋体"', result["mixed"][1])
        self.assertIn('x="5" y="8"', result["zh"][1])
        self.assertIn('<path id="line" d="M 1 2 L 3 4"/>', self.path.read_text(encoding="utf-8"))
        previous = self.path.read_bytes()
        self.assertEqual(normalize_svg_nowrap(self.path, warn=False)["inserted_joiners"], 0)
        self.assertEqual(self.path.read_bytes(), previous)

    def test_unsafe_texts_unchanged(self):
        self.write('<text id="multi">第一行\n第二行</text>'
                   '<text id="positioned"><tspan x="0 3" y="10">解析</tspan></text>'
                   '<text id="length" textLength="8">解析</text>'
                   '<text id="combining">e&#x301;lan</text>'
                   '<text id="space">A  B</text>'
                   '<g id="text_1"><!-- $x^2$ --><text id="math">x2</text></g>'
                   '<g id="text_2"><text id="line1">第一行</text><text id="line2">第二行</text></g>'
                   '<g id="pubfig-preserve"><text id="protected">保留</text></g>'
                   '<defs><text id="reusable">解析</text></defs>'
                   '<text id="single">A</text>')
        before = self.path.read_bytes()
        report = normalize_svg_nowrap(self.path, warn=False)
        self.assertFalse(report["changed"])
        self.assertEqual(report["skipped_texts"], 10)
        self.assertEqual(self.path.read_bytes(), before)

    def test_unsupported_stylesheet_preserved(self):
        self.write('<style>text { white-space: pre; }</style><text>解析</text>')
        before = self.path.read_bytes()
        report = normalize_svg_nowrap(self.path, warn=False)
        self.assertEqual(report["skipped_texts"], 1)
        self.assertEqual(self.path.read_bytes(), before)

    def test_separate_copy(self):
        self.write('<text>解析</text>')
        before = self.path.read_bytes()
        output = self.path.with_name("copy.svg")
        report = normalize_svg_nowrap(self.path, output_path=output, warn=False)
        self.assertEqual(report["inserted_joiners"], 1)
        self.assertEqual(self.path.read_bytes(), before)
        self.assertIn("解" + WORD_JOINER + "析", output.read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
