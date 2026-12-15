"""Mandatory SVG gate: real renderer evidence, receipt and fail-closed export."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

HELPERS = Path(__file__).resolve().parents[1] / "shared" / "python"
sys.path.insert(0, str(HELPERS))
from figure_io import SVGValidationError, export_validated_svg
from validate_svg import preflight, validate_svg


class SVGDeliveryChecks(unittest.TestCase):
    def test_preflight_and_receipt(self):
        self.assertEqual(preflight(HELPERS)["status"], "pass")
        fig, ax = plt.subplots()
        ax.set_axis_off()
        ax.text(.1, .8, "PLL control", family="DejaVu Sans")
        ax.text(.1, .5, r"$\hat u^+ + \dot z$", math_fontfamily="stix")
        self.addCleanup(plt.close, fig)
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "test.svg"
            receipt = path.with_suffix(".svg.validation.json")
            failed = path.with_suffix(".svg.validation.failed.json")
            export_validated_svg(fig, path, generator=__file__)
            report = json.loads(receipt.read_text(encoding="utf-8"))
            self.assertEqual(report["status"], "pass")
            self.assertEqual(report["counts"]["math"], 1)
            self.assertEqual(report["counts"]["math_as_text"], 0)
            self.assertEqual(report["counts"]["plain"], 1)
            command = [sys.executable, str(HELPERS / "validate_svg.py"), str(path)]
            self.assertEqual(subprocess.run(command, capture_output=True).returncode, 0)
            original, old_receipt = path.read_bytes(), receipt.read_bytes()
            ax.text(.1, .2, r"mixed $x$", math_fontfamily="stix")
            with self.assertRaises(SVGValidationError):
                export_validated_svg(fig, path, generator=__file__)
            self.assertTrue(failed.exists())
            self.assertEqual(path.read_bytes(), original)
            self.assertEqual(receipt.read_bytes(), old_receipt)
            self.assertEqual(subprocess.run(command, capture_output=True).returncode, 1)
            ax.texts[-1].remove()
            export_validated_svg(fig, path, generator=__file__)
            self.assertFalse(failed.exists())
            path.write_bytes(path.read_bytes() + b"\n")
            self.assertEqual(subprocess.run(command, capture_output=True).returncode, 1)

    def test_raw_svg_does_not_pass(self):
        fig, ax = plt.subplots()
        self.addCleanup(plt.close, fig)
        ax.set_axis_off()
        ax.text(.1, .5, r"$\hat u^+$")
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "raw.svg"
            with matplotlib.rc_context({"svg.fonttype": "none"}):
                fig.savefig(path)
            report = validate_svg(path, office=False)
            self.assertEqual(report["status"], "fail")
            self.assertGreater(report["counts"]["math_as_text"], 0)

    def test_no_wrap_opt_in(self):
        fig, ax = plt.subplots()
        self.addCleanup(plt.close, fig)
        ax.set_axis_off()
        ax.text(.1, .5, "PLL control", family="DejaVu Sans")
        with tempfile.TemporaryDirectory() as folder:
            a, b = Path(folder) / "normal.svg", Path(folder) / "nowrap.svg"
            export_validated_svg(fig, a, generator=__file__)
            export_validated_svg(fig, b, svg_visio_no_wrap=True, generator=__file__)
            self.assertNotIn("\u2060", a.read_text(encoding="utf-8"))
            self.assertIn("\u2060".join("PLL control"), b.read_text(encoding="utf-8"))
            cmd = [sys.executable, str(HELPERS / "validate_svg.py"), str(b)]
            self.assertEqual(subprocess.run(cmd, capture_output=True).returncode, 1)
            self.assertEqual(subprocess.run(cmd + ["--no-wrap"], capture_output=True).returncode, 0)


if __name__ == "__main__":
    unittest.main()
