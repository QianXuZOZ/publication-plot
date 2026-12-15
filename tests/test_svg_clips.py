"""Focused tests for conservative SVG clip cleanup."""
from __future__ import annotations

from contextlib import redirect_stdout
import io
from pathlib import Path
import sys
import tempfile
import unittest
import warnings

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "shared" / "python"))

from svg_clips import SVGClipWarning, main, normalize_svg_clips  # noqa: E402


def _fixture(directory: Path, filename: str, source: str) -> Path:
    """Create an SVG fixture and provenance entry together."""
    directory.mkdir(parents=True, exist_ok=True)
    path = directory / filename
    path.write_text(source, encoding="utf-8")
    readme = directory / "README.md"
    marker = f"<!-- test-svg:{filename} -->"
    lines = readme.read_text(encoding="utf-8").splitlines() if readme.exists() else ["# SVG test fixtures"]
    if not any(line.startswith(marker) for line in lines):
        lines.extend(["", f"{marker} `{filename}` — generating code: `tests/test_svg_clips.py`"])
    readme.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return path


def _svg(body: str, *, view_box: str | None = None) -> str:
    view = f' viewBox="{view_box}"' if view_box else ""
    return (f'<svg xmlns="http://www.w3.org/2000/svg"{view}>'
            '<defs><clipPath id="clip"><rect x="0" y="0" width="100" height="100"/></clipPath></defs>'
            f"{body}</svg>")


class SVGClipTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.directory = Path(self.temp.name)

    def tearDown(self):
        self.temp.cleanup()

    def make(self, filename="source.svg", body="<rect x='10' y='10' width='20' height='20' clip-path='url(#clip)'/>", **kwargs):
        return _fixture(self.directory, filename, _svg(body, **kwargs))

    def test_default_preserves_bytes_and_output_copy_gets_provenance(self):
        source = self.make()
        original = source.read_bytes()
        with warnings.catch_warnings(record=True) as caught:
            warnings.simplefilter("always")
            report = normalize_svg_clips(source)
        self.assertEqual(source.read_bytes(), original)
        self.assertFalse(report["changed"])
        self.assertEqual(report["removed_references"], 0)
        self.assertEqual(caught, [])

        copied = self.directory / "copy" / "same.svg"
        copied_report = normalize_svg_clips(source, output_path=copied)
        self.assertFalse(copied_report["changed"])
        self.assertEqual(copied.read_bytes(), original)
        provenance = (copied.parent / "README.md").read_text(encoding="utf-8")
        self.assertIn("shared/python/svg_clips.py", provenance)
        self.assertIn("same.svg", provenance)

    def test_auto_removes_interior_rect_clip_and_is_idempotent(self):
        source = self.make(body='<rect id="inside" x="10" y="10" width="20" height="20" clip-path="url(#clip)"/>')
        report = normalize_svg_clips(source, mode="auto", warn=False)
        normalized = source.read_bytes()
        self.assertTrue(report["changed"])
        self.assertEqual(report["removed_references"], 1)
        self.assertNotIn(b'clip-path="url(#clip)"', normalized)
        self.assertIn(b'<clipPath id="clip">', normalized)
        self.assertIn("shared/python/svg_clips.py", (source.parent / "README.md").read_text(encoding="utf-8"))

        second = normalize_svg_clips(source, mode="auto", warn=False)
        self.assertFalse(second["changed"])
        self.assertEqual(source.read_bytes(), normalized)

    def test_line_polyline_polygon_and_m_l_h_v_path_use_stroke_bounds(self):
        body = '''
        <g stroke="black" stroke-width="2" stroke-linecap="round">
          <line id="line" x1="20" y1="20" x2="80" y2="80" clip-path="url(#clip)"/>
          <polyline id="polyline" points="10,10 20,30 30,10" clip-path="url(#clip)"/>
          <polygon id="polygon" points="40,40 50,60 60,40" clip-path="url(#clip)"/>
          <path id="path" d="M 10 70 l 0 15 h 15 V 70 z" clip-path="url(#clip)"/>
          <line id="outside" x1="-2" y1="10" x2="10" y2="10" clip-path="url(#clip)"/>
          <line id="stroke-crosses-edge" x1="1" y1="1" x2="5" y2="1" stroke-width="2" clip-path="url(#clip)"/>
        </g>'''
        source = self.make(body=body)
        report = normalize_svg_clips(source, mode="auto", warn=False)
        result = source.read_text(encoding="utf-8")
        self.assertEqual(report["removed_references"], 4)
        self.assertIn('id="outside"', result)
        self.assertIn('id="stroke-crosses-edge"', result)
        self.assertIn('clip-path="url(#clip)"', result)
        self.assertNotIn('id="line" x1="20" y1="20" x2="80" y2="80" clip-path', result)

    def test_unset_stroke_width_inherits_and_can_make_bounds_cross_clip(self):
        source = _fixture(self.directory, "unset-stroke.svg", '''
        <svg xmlns="http://www.w3.org/2000/svg">
          <defs><clipPath id="clip"><rect x="-1" y="-1" width="20" height="20"/></clipPath></defs>
          <g stroke="black" stroke-width="10" stroke-linejoin="bevel">
            <rect x="2" y="2" width="10" height="10" style="stroke-width:unset" clip-path="url(#clip)"/>
          </g>
        </svg>''')
        report = normalize_svg_clips(source, mode="auto", warn=False)
        self.assertFalse(report["changed"])
        self.assertEqual(report["removed_references"], 0)
        self.assertIn('clip-path="url(#clip)"', source.read_text(encoding="utf-8"))
        self.assertTrue(any("painted bounds" in message for message in report["warnings"]))

    def test_auto_skips_definition_geometry_reused_by_use(self):
        source = self.make(body='''
          <defs><rect id="shape" x="2" y="2" width="10" height="10" clip-path="url(#clip)"/></defs>
          <use href="#shape" stroke="black" stroke-width="10"/>
        ''')
        report = normalize_svg_clips(source, mode="auto", warn=False)
        self.assertFalse(report["changed"])
        self.assertIn('clip-path="url(#clip)"', source.read_text(encoding="utf-8"))
        self.assertTrue(any("unsupported ancestor" in message for message in report["warnings"]))

    def test_marker_shorthand_blocks_auto_removal(self):
        source = _fixture(self.directory, "marker-shorthand.svg", '''
        <svg xmlns="http://www.w3.org/2000/svg">
          <defs>
            <clipPath id="clip"><rect x="9" y="9" width="12" height="2"/></clipPath>
            <marker id="big" markerWidth="20" markerHeight="20" refX="10" refY="10" orient="auto">
              <path d="M0 0L20 10L0 20Z"/>
            </marker>
          </defs>
          <path d="M10 10 L20 10" style="marker:url(#big)" clip-path="url(#clip)"/>
        </svg>''')
        report = normalize_svg_clips(source, mode="auto", warn=False)
        self.assertFalse(report["changed"])
        self.assertIn('clip-path="url(#clip)"', source.read_text(encoding="utf-8"))
        self.assertTrue(any("marker shorthand" in message for message in report["warnings"]))

    def test_inline_css_clip_path_auto_removes_without_losing_other_style(self):
        source = self.make(body='<rect x="10" y="10" width="20" height="20" style="fill:red; clip-path:url(#clip); stroke:blue"/>')
        report = normalize_svg_clips(source, mode="auto", warn=False)
        result = source.read_text(encoding="utf-8")
        self.assertTrue(report["changed"])
        self.assertEqual(report["removed_references"], 1)
        self.assertNotIn("clip-path", result)
        self.assertIn("fill:red", result)
        self.assertIn("stroke:blue", result)

    def test_auto_globally_skips_animated_geometry_and_scripts(self):
        source = self.make(body='''
          <rect x="10" y="10" width="20" height="20" clip-path="url(#clip)">
            <animate attributeName="x" from="10" to="20" dur="1s" repeatCount="indefinite"/>
          </rect>
        ''')
        report = normalize_svg_clips(source, mode="auto", warn=False)
        self.assertFalse(report["changed"])
        self.assertEqual(report["removed_references"], 0)
        self.assertIn('clip-path="url(#clip)"', source.read_text(encoding="utf-8"))
        self.assertTrue(any("animation or script" in message for message in report["warnings"]))

    def test_simple_absolute_units_and_viewbox_coordinates(self):
        source = self.make(body='<rect x="1cm" y="1cm" width="1cm" height="1cm" clip-path="url(#clip)"/>')
        report = normalize_svg_clips(source, mode="auto", warn=False)
        self.assertEqual(report["removed_references"], 1)

        viewbox = self.make("viewbox.svg", body='<rect x="10" y="10" width="20" height="20" clip-path="url(#clip)"/>', view_box="0 0 100 100")
        view_report = normalize_svg_clips(viewbox, mode="auto", warn=False)
        self.assertEqual(view_report["removed_references"], 1)

    def test_uncertain_shapes_transforms_complex_clips_css_and_missing_refs_skip(self):
        body = '''
        <defs><clipPath id="complex"><circle cx="50" cy="50" r="45"/></clipPath></defs>
        <rect id="transform" transform="translate(1)" x="10" y="10" width="20" height="20" clip-path="url(#clip)"/>
        <use id="use" href="#shape" clip-path="url(#clip)"/>
        <text id="text" x="10" y="20" clip-path="url(#clip)">sample</text>
        <g id="group" clip-path="url(#clip)"><rect x="1" y="1" width="2" height="2"/></g>
        <rect id="complex-target" x="10" y="10" width="20" height="20" clip-path="url(#complex)"/>
        <rect id="missing" x="10" y="10" width="20" height="20" clip-path="url(#absent)"/>
        <style>.styled { clip-path: url(#clip); }</style>
        <rect class="styled" x="10" y="10" width="20" height="20"/>
        '''
        source = self.make(body=body)
        with warnings.catch_warnings(record=True) as caught:
            warnings.simplefilter("always", SVGClipWarning)
            report = normalize_svg_clips(source, mode="auto")
        self.assertFalse(report["changed"])
        self.assertEqual(report["removed_references"], 0)
        self.assertGreaterEqual(report["skipped_elements"], 6)
        self.assertTrue(caught)
        self.assertIn('clip-path="url(#clip)"', source.read_text(encoding="utf-8"))

        missing = self.make("missing.svg", body='<rect id="missing" x="10" y="10" width="20" height="20" clip-path="url(#absent)"/>')
        missing_report = normalize_svg_clips(missing, mode="auto", warn=False)
        self.assertTrue(any("local clipPath" in message for message in missing_report["warnings"]))

    def test_force_mode_removes_parseable_references_but_honors_preserve_id(self):
        body = '''
        <style>
          #outside { fill: red; clip-path: url(#clip); stroke: blue; }
          #pubfig-preserve { clip-path: url(#clip); }
        </style>
        <rect id="outside" x="1" y="1" width="2" height="2" clip-path="url(#clip)"
              style="fill:blue; clip-path:url(#clip); stroke-width:2"/>
        <rect id="pubfig-preserve" x="1" y="1" width="2" height="2" clip-path="url(#clip)"/>
        '''
        source = self.make(body=body)
        with warnings.catch_warnings(record=True) as caught:
            warnings.simplefilter("always", SVGClipWarning)
            report = normalize_svg_clips(source, mode="remove")
        result = source.read_text(encoding="utf-8")
        self.assertEqual(report["removed_references"], 3)
        self.assertIn('clip-path: url(#clip);', result)  # Protected stylesheet rule remains.
        self.assertIn('id="pubfig-preserve"', result)
        self.assertIn('clip-path="url(#clip)"', result)
        self.assertIn("fill:blue", result)
        self.assertIn("stroke-width:2", result)
        self.assertTrue(any("appearance may change" in message for message in report["warnings"]))
        self.assertTrue(caught)

    def test_malformed_xml_fails_before_output_write(self):
        source = _fixture(self.directory, "broken.svg", "<svg><rect></svg>")
        output = self.directory / "out" / "broken.svg"
        with self.assertRaises(Exception):
            normalize_svg_clips(source, output_path=output, mode="auto")
        self.assertFalse(output.exists())
        self.assertFalse((output.parent / "README.md").exists())

    def test_cli_copies_directory_tree(self):
        inputs = self.directory / "input"
        source = _fixture(inputs / "nested", "figure.svg", _svg('<rect x="10" y="10" width="20" height="20" clip-path="url(#clip)"/>'))
        output = self.directory / "output"
        stdout = io.StringIO()
        with redirect_stdout(stdout):
            status = main([str(inputs), "--output-dir", str(output), "--recursive", "--mode", "auto"])
        self.assertEqual(status, 0)
        copied = output / "nested" / source.name
        self.assertTrue(copied.exists())
        self.assertNotIn(b"clip-path=", copied.read_bytes())
        self.assertTrue((copied.parent / "README.md").exists())
        self.assertIn('"removed_references": 1', stdout.getvalue())


if __name__ == "__main__":
    unittest.main()
