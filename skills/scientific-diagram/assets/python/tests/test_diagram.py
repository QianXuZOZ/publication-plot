"""Focused tests for explicit geometry, style preservation, and self-contained use."""
from __future__ import annotations

import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import warnings
import unittest
from unittest import mock

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch

ASSET_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ASSET_DIR))

from diagram import Diagram, DiagramConfig, _mathtext_context, export_diagram


class DiagramTests(unittest.TestCase):
    def tearDown(self):
        plt.close("all")

    def test_config_and_owned_or_user_axes(self):
        cfg = DiagramConfig()
        self.assertEqual((cfg.kind, cfg.language), ("diagram", "zh"))
        self.assertEqual((cfg.width, cfg.height), (3.5, 2.5))
        self.assertEqual(cfg.svg_clip_mode, "preserve")
        self.assertFalse(cfg.svg_visio_no_wrap)
        with self.assertRaises(ValueError):
            DiagramConfig(svg_visio_no_wrap="yes")
        with self.assertRaises(ValueError):
            DiagramConfig(kind="network")
        with self.assertRaises(ValueError):
            DiagramConfig(svg_clip_mode="guess")
        with self.assertRaises(ValueError):
            DiagramConfig(resolution=71)
        with self.assertRaises(ValueError):
            DiagramConfig(svg_office_compatible="yes")

        owned = Diagram(DiagramConfig(width=4, height=2))
        self.assertFalse(owned.ax.axison)
        self.assertEqual(owned.ax.get_aspect(), 1.0)
        fig, ax = plt.subplots()
        ax.set_xlim(-3, 7)
        ax.set_ylim(-2, 5)
        before = (ax.get_xlim(), ax.get_ylim(), ax.axison)
        supplied = Diagram(DiagramConfig(), ax=ax)
        supplied.node("B1", (0, 0), "bus", kind="bus")
        self.assertEqual((ax.get_xlim(), ax.get_ylim(), ax.axison), before)

    def test_connect_rejects_unknown_ids_and_ports_before_drawing(self):
        diagram = Diagram()
        diagram.node("G1", (0, 0), "G1", kind="generator")
        diagram.node("B1", (2, 0), "B1", kind="bus")
        before = (len(diagram.ax.patches), len(diagram.ax.lines), len(diagram.ax.texts),
                  len(diagram._connections))
        for source, target in (("missing", "B1"), ("G1", ("B1", "up"))):
            with self.assertRaises(ValueError):
                diagram.connect(source, target)
            self.assertEqual((len(diagram.ax.patches), len(diagram.ax.lines), len(diagram.ax.texts),
                              len(diagram._connections)), before)
        with self.assertRaises(ValueError):
            diagram.node("G1", (3, 0), "duplicate", kind="generator")
        self.assertEqual(len(diagram._components), 2)

    def test_ports_waypoints_and_style_choices_are_retained(self):
        diagram = Diagram(DiagramConfig(signal_color="#1e5aa8"))
        diagram.node("G1", (0, 0), "G1", kind="generator", edgecolor="green")
        diagram.node("B1", (2, 0), "B1", kind="bus")
        diagram.node("L1", (4, 0), "L1", kind="load", facecolor="#f2f2f2")
        power = diagram.connect(("G1", "east"), ("B1", "west"),
                                color="crimson", linewidth=2.3, arrowstyle="-|>")
        signal = diagram.connect("B1", "L1", via=[(2.5, 1.2), (3.5, 1.2)],
                                 role="signal", label="measured value")
        self.assertIsInstance(power, FancyArrowPatch)
        self.assertEqual(power.get_edgecolor(), matplotlib.colors.to_rgba("crimson"))
        self.assertAlmostEqual(power.get_linewidth(), 2.3)
        self.assertEqual(signal.get_color(), "#1e5aa8")
        self.assertEqual(diagram._connections[0]["start"], (0.2, 0.0))
        self.assertEqual(diagram._connections[0]["finish"], (1.77, 0.0))
        self.assertEqual(diagram._connections[1]["points"][1:3], [(2.5, 1.2), (3.5, 1.2)])

    def test_validation_reports_overlap_and_label_overflow_but_ignores_region_containment(self):
        diagram = Diagram(DiagramConfig(width=3, height=2, font_size=12))
        diagram.region("zone", (0, 0), (4, 2), "intentional region")
        diagram.block("small", (0, 0), (0.28, 0.24), "a long label that cannot fit")
        diagram.block("overlap", (0.16, 0), (0.28, 0.24), "B")
        report = diagram.validate()
        self.assertFalse(report["ok"])
        self.assertTrue(any("overlap geometrically" in message for message in report["warnings"]))
        self.assertTrue(any("extends beyond its component bounds" in message for message in report["warnings"]))
        self.assertFalse(any("'zone' and" in message for message in report["warnings"]))
        self.assertEqual(report["checked"]["components"], 3)

    def test_validation_reports_fixed_axes_clipping_and_font_coverage(self):
        fig, ax = plt.subplots()
        ax.set_xlim(0, 1)
        ax.set_ylim(0, 1)
        clipped = Diagram(DiagramConfig(), ax=ax)
        clipped.block("far", (2, 2), (0.4, 0.3), "outside")
        report = clipped.validate()
        self.assertTrue(any("extends beyond the visible axes" in message for message in report["warnings"]))

        missing_font = Diagram(DiagramConfig(latin_font="NoSuchFontForDiagramTests"))
        missing_font.text((0.5, 0.5), "X")
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            font_report = missing_font.validate()
        self.assertTrue(any("is not installed" in message for message in font_report["warnings"]))

        mixed = Diagram(DiagramConfig())
        mixed.text((0.5, 0.5), "中文说明 $z_k$")
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            mixed_report = mixed.validate()
        self.assertTrue(any("mixes CJK prose and MathText" in message
                            and "separate Text artists" in message
                            for message in mixed_report["warnings"]))

    def test_export_preserves_existing_figure_state_and_svg_text(self):
        fig, ax = plt.subplots(figsize=(4.2, 2.4), dpi=100)
        ax.set_xlim(-1, 3)
        ax.set_ylim(-2, 2)
        (line,) = ax.plot([0, 1, 2], [0, 1, 0], color="darkorange", marker="s",
                          markersize=8, linewidth=2.5)
        ax.set_facecolor("#f7f5ef")
        explicit_math = ax.text(1.2, 1.3, r"$y^2$", math_fontfamily="dejavusans")
        diagram = Diagram(DiagramConfig(resolution=120, svg_office_compatible=False, math_fontset="custom"), ax=ax)
        helper_math = diagram.text((1.6, -1.2), r"$z_k$", color="purple")
        math_rc_before = {key: matplotlib.rcParams[key] for key in
                          ("mathtext.fontset", "mathtext.rm", "mathtext.it", "mathtext.bf")}
        with _mathtext_context(fig, diagram.cfg):
            self.assertEqual(matplotlib.rcParams["mathtext.fontset"], "custom")
            self.assertEqual(matplotlib.rcParams["mathtext.rm"], "Times New Roman")
            self.assertEqual(matplotlib.rcParams["mathtext.it"], "Times New Roman:italic")
            self.assertEqual(matplotlib.rcParams["mathtext.bf"], "Times New Roman:bold")
        before = {
            "size": tuple(fig.get_size_inches()),
            "facecolor": fig.get_facecolor(),
            "limits": (ax.get_xlim(), ax.get_ylim()),
            "line": (line.get_color(), line.get_marker(), line.get_markersize(),
                     line.get_linewidth(), tuple(line.get_xdata()), tuple(line.get_ydata())),
            "svgfonttype": matplotlib.rcParams["svg.fonttype"],
            "explicit_math_family": explicit_math.get_math_fontfamily(),
            "helper_math_family": helper_math.get_math_fontfamily(),
        }
        cfg = diagram.cfg
        with tempfile.TemporaryDirectory() as directory:
            outputs = export_diagram(fig, Path(directory) / "state-check", cfg,
                                     formats=("svg", "png", "pdf"), generator="test_diagram.py")
            self.assertEqual([path.suffix for path in outputs], [".svg", ".png", ".pdf"])
            self.assertTrue(all(path.is_file() and path.stat().st_size > 100 for path in outputs))
            svg = outputs[0].read_text(encoding="utf-8")
            self.assertIn("<text", svg)
            self.assertTrue((Path(directory) / "README.md").is_file())
        after = {
            "size": tuple(fig.get_size_inches()),
            "facecolor": fig.get_facecolor(),
            "limits": (ax.get_xlim(), ax.get_ylim()),
            "line": (line.get_color(), line.get_marker(), line.get_markersize(),
                     line.get_linewidth(), tuple(line.get_xdata()), tuple(line.get_ydata())),
            "svgfonttype": matplotlib.rcParams["svg.fonttype"],
            "explicit_math_family": explicit_math.get_math_fontfamily(),
            "helper_math_family": helper_math.get_math_fontfamily(),
        }
        self.assertEqual(after, before)
        self.assertEqual(math_rc_before, {key: matplotlib.rcParams[key] for key in math_rc_before})
        self.assertEqual(helper_math.get_math_fontfamily(), "custom")
        self.assertEqual(explicit_math.get_math_fontfamily(), "dejavusans")

    def test_export_forwards_office_font_flag(self):
        fig, _ = plt.subplots()
        with mock.patch("figure_io.export_files", return_value=[]) as export_files:
            export_diagram(fig, "unused", DiagramConfig(svg_office_compatible=True), formats=("svg",))
        self.assertIs(export_files.call_args.kwargs["svg_office_compatible"], True)
        self.assertEqual(export_files.call_args.kwargs["svg_clip_mode"], "preserve")
        self.assertFalse(export_files.call_args.kwargs["svg_visio_no_wrap"])
        with mock.patch("figure_io.export_files", return_value=[]) as export_files:
            export_diagram(fig, "unused", DiagramConfig(svg_visio_no_wrap=True), formats=("svg",))
        self.assertTrue(export_files.call_args.kwargs["svg_visio_no_wrap"])

    def test_helpers_run_from_a_standalone_copied_directory(self):
        with tempfile.TemporaryDirectory() as directory:
            target = Path(directory)
            for name in ("diagram.py", "figure_io.py", "svg_fonts.py", "svg_clips.py", "svg_math.py", "svg_nowrap.py", "validate_svg.py", "panel_captions.py", "svg_gate_manifest.json"):
                shutil.copy2(ASSET_DIR / name, target / name)
            env = os.environ.copy()
            env.pop("PYTHONPATH", None)
            result = subprocess.run(
                [sys.executable, "-c",
                 "from diagram import Diagram, DiagramConfig; d=Diagram(DiagramConfig()); d.node('B1',(0,0),'B1',kind='bus'); print(d.validate()['ok'])"],
                cwd=target, env=env, text=True, capture_output=True, check=False)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertIn("True", result.stdout)


if __name__ == "__main__":
    unittest.main()
