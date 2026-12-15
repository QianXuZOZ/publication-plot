"""Verify existing figures can be exported without data-plot restyling."""
from pathlib import Path
import sys
import tempfile
import unittest
import xml.etree.ElementTree as ET

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from pubfig import Config, export_figure


class ExportPassthroughChecks(unittest.TestCase):
    def tearDown(self):
        plt.close("all")

    def test_export_preserves_custom_canvas_background_geometry_and_styles(self):
        fig, ax = plt.subplots(figsize=(2.2, 1.8), facecolor="#fff8e7")
        ax.set_position([.17, .16, .69, .71])
        line, = ax.plot([1, 4], [3, 2], color="#37a864", linewidth=3.2,
                        linestyle="-.", marker="o", markersize=6)
        text = ax.text(2, 2.5, "Custom annotation", family="DejaVu Sans", fontsize=11,
                       fontweight="bold", fontstyle="italic")
        ax.set_xlim(0, 6)
        ax.set_ylim(0, 5)
        ax.set_axis_off()
        def snapshot():
            return (tuple(fig.get_size_inches()), fig.get_facecolor(), ax.axison,
                    ax.get_xlim(), ax.get_ylim(), tuple(ax.get_position().bounds),
                    line.get_color(), line.get_linestyle(), line.get_linewidth(),
                    line.get_marker(), line.get_markersize(), tuple(text.get_fontfamily()),
                    text.get_fontsize(), text.get_fontweight(), text.get_fontstyle())
        expected = snapshot()
        with tempfile.TemporaryDirectory() as folder:
            paths = export_figure(fig, Path(folder)/"preserved", Config(width=7.16, resolution=72),
                                  generator=__file__, restyle=False)
            self.assertEqual(snapshot(), expected)
            self.assertEqual({p.suffix for p in paths}, {".svg", ".png", ".pdf"})
            root = ET.parse(paths[0]).getroot()
            self.assertAlmostEqual(float(root.get("width").removesuffix("pt")), 2.2*72)
            fonts = [node.get("font-family") for node in root.iter()]
            self.assertIn("DejaVu Sans", fonts)
            readme = (Path(folder)/"README.md").read_text(encoding="utf-8")
            self.assertTrue(all(readme.count(f"<!-- pubfig:{p.name} -->") == 1 for p in paths))

    def test_visio_no_wrap_is_explicit_and_svg_only(self):
        fig, ax = plt.subplots(figsize=(2, 2))
        ax.set_axis_off()
        label = ax.text(.1, .5, "PLL control", family="DejaVu Sans")
        self.assertFalse(Config().svg_visio_no_wrap)
        with self.assertRaises(ValueError):
            Config(svg_visio_no_wrap="yes")
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            a = export_figure(fig, root/"ordinary", Config(resolution=72), formats=("svg", "png"), restyle=False)
            b = export_figure(fig, root/"nowrap", Config(resolution=72, svg_visio_no_wrap=True),
                              formats=("svg", "png"), restyle=False)
            self.assertNotIn("\u2060", a[0].read_text(encoding="utf-8"))
            self.assertIn("\u2060".join("PLL control"), b[0].read_text(encoding="utf-8"))
            self.assertEqual(a[1].read_bytes(), b[1].read_bytes())
            self.assertEqual(label.get_text(), "PLL control")

    def test_existing_calls_keep_default_data_style(self):
        fig, ax = plt.subplots(figsize=(2, 2))
        line, = ax.plot([0, 1], [0, 1], color="pink", linewidth=7, marker="x")
        cfg = Config(resolution=72)
        with tempfile.TemporaryDirectory() as folder:
            export_figure(fig, Path(folder)/"data", cfg, formats="svg", generator=__file__)
        self.assertEqual(tuple(fig.get_size_inches()), cfg.size)
        self.assertEqual(line.get_color(), cfg.colors[0])
        self.assertEqual(line.get_linewidth(), cfg.line_width)
        self.assertEqual(line.get_marker(), "None")


if __name__ == "__main__":
    unittest.main()
