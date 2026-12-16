"""Physical placement and export regression for the shared captions helper."""
import json
from pathlib import Path
import sys
import tempfile
import unittest

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager
from matplotlib.transforms import Bbox

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "shared" / "python"))
from panel_captions import add_panel_captions, remove_panel_captions, validate_panel_captions
from figure_io import export_validated_svg, SVGValidationError

# Fonts present in the test environment, rather than requiring commercial fonts.
# Tests of spacing use simple ASCII; the path-mode split test also checks real
# mixed Chinese/MathText export where a CJK font is available.
FONT = dict(latin_font="DejaVu Serif", cjk_font="DejaVu Sans")


def box(group, fig):
    return Bbox.union([t.get_window_extent(fig.canvas.get_renderer()) for t in group])


class PanelCaptionTests(unittest.TestCase):
    def tearDown(self):
        plt.close("all")

    def test_zh_two_rows_with_xlabel(self):
        fig, (a, b) = plt.subplots(2, 1, figsize=(4, 5), dpi=150)
        fig.subplots_adjust(left=.15, right=.92, top=.94, bottom=.18, hspace=.70)
        for ax in (a, b):
            ax.set_xlabel("Time (ms)")
            ax.plot([0, 1], [0, 2])
        groups = add_panel_captions(fig, [(a, "(a) A"), (b, "(b) B")], **FONT)
        renderer = fig.canvas.get_renderer()
        upper = box(groups[0], fig)
        self.assertEqual(groups[0][0].get_ha(), "center")
        self.assertAlmostEqual((a.get_tightbbox(renderer).y0 - upper.y1) / fig.dpi, .18, places=3)
        self.assertGreaterEqual((upper.y0 - b.bbox.y1) / fig.dpi, .22)
        self.assertLessEqual((upper.y0 - b.bbox.y1) / fig.dpi, .30)
        self.assertAlmostEqual(upper.x0 + upper.width / 2, a.bbox.x0 + a.bbox.width / 2)
        self.assertEqual(groups[0][0].get_fontsize(), 9)
        self.assertEqual(groups[0][0].get_fontweight(), "normal")

    def test_en_top_with_legend_and_group(self):
        fig, axes = plt.subplots(1, 3, figsize=(7, 2.5), dpi=100)
        fig.subplots_adjust(top=.68, bottom=.22, wspace=.5)
        line, = axes[0].plot([0, 1], label="Model")
        fig.legend(handles=[line], loc="upper center")
        groups = add_panel_captions(fig, [(axes[:2], "(a) Fault location"), (axes[2], "(b) Response")],
                                    language="en", **FONT)
        upper = box(groups[0], fig)
        self.assertEqual(groups[0][0].get_ha(), "left")
        self.assertAlmostEqual(upper.x0, axes[0].bbox.x0)
        self.assertAlmostEqual((upper.y0 - axes[0].bbox.y1) * 72 / fig.dpi, 4.5)
        self.assertGreater(fig.legends[0].get_window_extent().y0, upper.y1)

    def test_group_region_center_and_override(self):
        fig = plt.figure(figsize=(4, 3))
        region = Bbox.from_extents(.15, .45, .75, .85)
        group, = add_panel_captions(fig, [(region, "(a) Group")], language="en",
                                    position="below-center", **FONT)
        self.assertAlmostEqual(group[0].get_position()[0], .45)
        remove_panel_captions(fig)
        group, = add_panel_captions(fig, [(region, "(a)")], language="zh",
                                    position="inside-left", **FONT)
        self.assertAlmostEqual(group[0].get_position()[0], .15 + 4.5 / 72 / 4)

    def test_path_math_separate_and_export(self):
        fig = plt.figure(figsize=(4, 3), dpi=150)
        region = Bbox.from_extents(.15, .5, .85, .85)
        with self.assertRaisesRegex(ValueError, "separate plain text"):
            add_panel_captions(fig, [(region, r"(a) Current $i_d$")], **FONT)
        group, = add_panel_captions(fig, [(region, ["(a) Current", r"$i_d$"])], **FONT)
        self.assertEqual(len(group), 2)
        self.assertEqual(group[1].get_text(), r"$i_d$")
        self.assertEqual(group[0].get_position()[1], group[1].get_position()[1])
        with tempfile.TemporaryDirectory() as folder:
            out = Path(folder) / "caption.svg"
            export_validated_svg(fig, out, language="zh", svg_office_compatible=False,
                                 latin_font=FONT["latin_font"], cjk_font=FONT["cjk_font"])
            receipt = json.loads(out.with_suffix(".svg.validation.json").read_text())
            self.assertEqual(receipt["status"], "pass")
            self.assertEqual(receipt["panel_captions"]["position"], "below-center")
            self.assertEqual(receipt["panel_captions"]["panels"], 1)
            sources = {(e["source"], e["kind"]) for e in receipt["render_events"]}
            self.assertIn(("(a) Current", "plain"), sources)
            self.assertIn((r"$i_d$", "math"), sources)

    def test_chinese_math_split_with_available_cjk_font(self):
        available = {font.name for font in font_manager.fontManager.ttflist}
        cjk = next((name for name in ("SimSun", "Noto Serif CJK SC", "Noto Serif CJK JP")
                    if name in available), None)
        if cjk is None:
            self.skipTest("No test CJK font installed")
        fig = plt.figure(figsize=(4, 3), dpi=150)
        region = Bbox.from_extents(.12, .48, .88, .90)
        group, = add_panel_captions(fig, [(region, ["(a) 正序电流", r"$i_d$"])],
                                    latin_font="DejaVu Serif", cjk_font=cjk)
        self.assertEqual(group[0].get_text(), "(a) 正序电流")
        with tempfile.TemporaryDirectory() as folder:
            out = Path(folder) / "caption.svg"
            export_validated_svg(fig, out, language="zh",
                                 latin_font="DejaVu Serif", cjk_font=cjk)
            receipt = json.loads(out.with_suffix(".svg.validation.json").read_text())
            self.assertEqual(receipt["status"], "pass")
            self.assertEqual(receipt["counts"]["math"], 1)
            self.assertEqual(receipt["counts"]["math_as_text"], 0)
            self.assertIn("正序电流", out.read_text(encoding="utf-8"))

    def test_missing_space_fails_and_rolls_back(self):
        fig, ax = plt.subplots(figsize=(3, 2))
        fig.subplots_adjust(bottom=.08)
        with self.assertRaisesRegex(ValueError, "margin"):
            add_panel_captions(fig, [(ax, "(a) Caption")], **FONT)
        self.assertEqual(len(fig.texts), 0)
        self.assertFalse(hasattr(fig, "_pubfig_panel_captions"))

    def test_excessive_row_gap_rejected_unless_overridden(self):
        fig, (a, b) = plt.subplots(2, 1, figsize=(4, 5))
        fig.subplots_adjust(bottom=.2, top=.9, hspace=1.5)
        panels = [(a, "(a) A"), (b, "(b) B")]
        with self.assertRaisesRegex(ValueError, "next lower panel gap"):
            add_panel_captions(fig, panels, **FONT)
        self.assertFalse(fig.texts)
        add_panel_captions(fig, panels, row_gap_in=None, **FONT)
        validate_panel_captions(fig)

    def test_no_mixing_and_export_rechecks(self):
        fig, ax = plt.subplots(figsize=(3, 3))
        fig.subplots_adjust(bottom=.35)
        group, = add_panel_captions(fig, [(ax, "(a) Caption")], **FONT)
        with self.assertRaisesRegex(ValueError, "one call"):
            add_panel_captions(fig, [(ax, "(b) Other")], position="above-left", **FONT)
        group[0].set_position((.5, .6))
        with self.assertRaises(ValueError):
            validate_panel_captions(fig)
        with tempfile.TemporaryDirectory() as folder:
            out = Path(folder) / "caption.svg"
            with self.assertRaises(SVGValidationError):
                export_validated_svg(fig, out)
            self.assertFalse(out.exists())
            self.assertTrue(out.with_suffix(".svg.validation.failed.json").exists())


if __name__ == "__main__":
    unittest.main()
