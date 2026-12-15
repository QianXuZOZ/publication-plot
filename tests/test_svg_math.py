"""SVG math renderer and marked legacy repair regressions."""
from pathlib import Path
import sys
import tempfile
import unittest
from xml.dom import minidom
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.backends.backend_svg import RendererSVG

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "shared" / "python"))
from svg_math import svg_math_export, outline_legacy_math


class MathSVGTests(unittest.TestCase):
    def test_modes_and_restoration(self):
        fig, ax = plt.subplots()
        ax.set_axis_off()
        ax.text(.1, .8, "PLL")
        ax.text(.1, .5, r"$\hat u^+ + \dot z$", math_fontfamily="stix")
        ax.text(.1, .2, r"$\frac{x}{y}$", math_fontfamily="stix")
        original = RendererSVG._draw_text_as_text
        before = matplotlib.rcParams["svg.fonttype"]
        with tempfile.TemporaryDirectory() as directory:
            for mode, expected in [("text", 3), ("path", 1), ("all_path", 0)]:
                output = Path(directory) / (mode + ".svg")
                with svg_math_export(mode):
                    fig.savefig(output)
                self.assertEqual(len(minidom.parse(str(output)).getElementsByTagName("text")), expected)
                self.assertIs(RendererSVG._draw_text_as_text, original)
                self.assertEqual(matplotlib.rcParams["svg.fonttype"], before)
            with self.assertRaisesRegex(RuntimeError, "test"):
                with svg_math_export("path"):
                    raise RuntimeError("test")
            self.assertIs(RendererSVG._draw_text_as_text, original)
        plt.close(fig)

    def test_legacy_marked_stix_math_and_idempotence(self):
        fig, ax = plt.subplots()
        ax.set_axis_off()
        ax.text(.1, .8, "PLL")
        ax.text(.1, .5, r"$\hat u^+ + \dot z$", math_fontfamily="stix")
        with tempfile.TemporaryDirectory() as directory:
            p = Path(directory) / "legacy.svg"
            with svg_math_export("text"):
                fig.savefig(p)
            report = outline_legacy_math(p, warn=False)
            self.assertGreater(report["outlined_glyphs"], 0)
            self.assertEqual(len(minidom.parse(str(p)).getElementsByTagName("text")), 1)
            b = p.read_bytes()
            self.assertEqual(outline_legacy_math(p, warn=False)["outlined_texts"], 0)
            self.assertEqual(p.read_bytes(), b)
        plt.close(fig)

    def test_unmarked_text_is_unchanged(self):
        with tempfile.TemporaryDirectory() as directory:
            p = Path(directory) / "ordinary.svg"
            b = b'<svg xmlns="http://www.w3.org/2000/svg"><text><tspan x="0" y="2">PLL</tspan></text></svg>'
            p.write_bytes(b)
            self.assertEqual(outline_legacy_math(p, warn=False)["outlined_texts"], 0)
            self.assertEqual(p.read_bytes(), b)


if __name__ == "__main__":
    unittest.main()
