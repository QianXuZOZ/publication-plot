"""Synthetic plotting integration checks; run without scientific datasets."""
import sys
from pathlib import Path
import tempfile
import unittest
import warnings
import shutil
import subprocess

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from pubfig import Config, publication_style, format_label, apply_style, validate, export_figure
from pubfig import CATALOG, PALETTES, COLORMAPS, get_palette, get_colormap, recommend_palette


class PublicationChecks(unittest.TestCase):
    def tearDown(self):
        plt.close("all")

    def test_bilingual_labels(self):
        self.assertEqual(format_label("时间", "ms"), "时间/ms")
        self.assertEqual(format_label("电流", "kA", "zh"), "电流/kA")
        self.assertEqual(format_label("time", "ms", "en"), "Time (ms)")
        self.assertEqual(format_label("比例", "", "zh"), "比例")
        self.assertEqual(format_label("速度", "m/s", "zh"), "速度/m/s")
        with self.assertRaises(ValueError):
            Config(language="cn")

    def test_styling_preserves_data_and_semantic_artists(self):
        cfg = Config(language="en", add_markers=True)
        with publication_style(cfg):
            fig, ax = plt.subplots(layout="constrained")
            x = np.linspace(0.1, 2, 31)
            line, = ax.plot(x, np.sin(x), label="response")
            preserved, = ax.plot(x, np.cos(x), color="magenta", gid="pubfig-preserve")
            ref = ax.axhline(0, color="gray", linestyle=":")
            ax.set(xlabel="time (ms)", ylabel="current (kA)", xscale="log")
            ax.xaxis.label.set_gid("pubfig-preserve")
            ax.xaxis.label.set_fontsize(6)
            original = (line.get_xdata().copy(), line.get_ydata().copy(), ax.get_xlim(), ax.get_ylim())
            ax.legend()
            apply_style(fig, cfg)
            apply_style(fig, cfg)
            np.testing.assert_array_equal(line.get_xdata(), original[0])
            np.testing.assert_array_equal(line.get_ydata(), original[1])
            self.assertEqual(ax.get_xlim(), original[2])
            self.assertEqual(ax.get_ylim(), original[3])
            self.assertEqual(ax.get_xscale(), "log")
            self.assertEqual(preserved.get_color(), "magenta")
            self.assertEqual(ref.get_color(), "gray")
            self.assertEqual(ax.xaxis.label.get_fontsize(), 6)
            self.assertLessEqual(len(x[::line.get_markevery()]), 8)
            self.assertEqual(ax.get_legend().legend_handles[0].get_color(), line.get_color())
            # A preserved container also protects the style of its child text.
            legend = ax.get_legend()
            legend.set_gid("pubfig-preserve")
            legend.get_texts()[0].set_fontfamily("DejaVu Sans")
            legend.get_texts()[0].set_fontsize(5)
            apply_style(fig, cfg)
            self.assertEqual(legend.get_texts()[0].get_fontfamily(), ["DejaVu Sans"])
            self.assertEqual(legend.get_texts()[0].get_fontsize(), 5)

    def test_bilingual_export_and_font_embedding(self):
        # PDF inspection is optional in reusable tests; matplotlib is the helper's only dependency.
        try:
            import pymupdf
        except ImportError:
            pymupdf = None
        with tempfile.TemporaryDirectory(prefix="pubfig-python-") as folder:
            folder = Path(folder)
            readme = folder / "README.md"
            readme.write_text("Manual project notes.\n", encoding="utf-8")
            for language, labels in (("zh", ("时间", "电流")), ("en", ("time", "current"))):
                cfg = Config() if language == "zh" else Config(language=language)
                with publication_style(cfg), warnings.catch_warnings(record=True) as caught:
                    warnings.simplefilter("always")
                    fig, ax = plt.subplots(layout="constrained")
                    ax.plot([0, 1, 2], [-1, 2, 1], label="测试 A" if language == "zh" else "test A")
                    ax.set_xlabel(format_label(labels[0], "ms", language))
                    ax.set_ylabel(format_label(labels[1], "kA", language))
                    ax.legend()
                    apply_style(fig, cfg)
                    report = validate(fig, cfg)
                    paths = export_figure(fig, folder / language, cfg, generator=__file__)
                    self.assertFalse(report["warnings"], report)
                    self.assertFalse(any("Glyph" in str(w.message) for w in caught), caught)
                self.assertTrue(all(p.is_file() and p.stat().st_size > 0 for p in paths))
                self.assertEqual([p.suffix for p in paths], [".svg", ".png", ".pdf"])
                if pymupdf is not None:
                    with pymupdf.open(next(p for p in paths if p.suffix == ".pdf")) as pdf:
                        page = pdf[0]
                        self.assertAlmostEqual(page.rect.width, 3.5 * 72, places=2)
                        fonts = " ".join(font[3] for font in page.get_fonts())
                        self.assertIn("TimesNewRoman", fonts.replace("-", ""))
                        if language == "zh":
                            self.assertIn("SimSun", fonts)
                            spans = [s for b in page.get_text("dict")["blocks"] if "lines" in b
                                     for line in b["lines"] for s in line["spans"]]
                            self.assertTrue(any("ms" in s["text"] and "Times" in s["font"] for s in spans), spans)
                export_figure(fig, folder / language, cfg, ("png",), generator=__file__)
            content = readme.read_text(encoding="utf-8")
            self.assertTrue(content.startswith("Manual project notes."))
            self.assertEqual(content.count("<!-- pubfig:zh.png -->"), 1)
            self.assertIn(Path(__file__).resolve().as_posix(), content)

    def test_missing_fonts_and_clipping_are_reported(self):
        cfg = Config(language="en", cjk_font="Missing-Pubfig-Test-Font")
        with publication_style(Config(language="en")):
            fig, ax = plt.subplots()
            ax.set(xlabel="time (ms)", ylabel="current (kA)")
            fig.text(-0.3, -0.3, "clipped")
            report = validate(fig, cfg)
        self.assertTrue(any("Missing font" in s for s in report["warnings"]))
        self.assertTrue(any("clipped" in s for s in report["warnings"]))

    def test_catalog_lookup_and_scalar_map_preservation(self):
        self.assertEqual(len(PALETTES), 21)
        self.assertEqual(len(COLORMAPS), 8)
        self.assertEqual(get_palette("colorblind"), ("#0072B2", "#D55E00", "#009E73", "#CC79A7", "#E69F00", "#56B4E9", "#000000", "#F0E442"))
        for entry in CATALOG["categorical"]:
            self.assertEqual(get_palette(entry["name"]), tuple(entry["colors"]))
            self.assertEqual(Config(palette=entry["name"]).colors, tuple(entry["colors"]))
        self.assertEqual(get_palette("NPG", 4), get_palette("ggsci-npg")[:4])
        self.assertEqual(get_palette("bright"), get_palette("vivid"))
        self.assertNotEqual(get_palette("muted"), get_palette("tol-muted"))
        custom = get_palette("custom-glasbey")
        self.assertEqual(custom[:4], ("#0005E6", "#FEA500", "#F60507", "#38A464"))
        self.assertEqual(len(custom), 12)
        self.assertEqual(len(set(custom)), 12)
        self.assertTrue(set(custom[4:]).issubset(get_palette("colorcet-glasbey")))
        self.assertEqual(custom, get_palette("reference-glasbey"))
        for name, entry in COLORMAPS.items():
            original = np.array(entry["rgb"])
            np.testing.assert_allclose(get_colormap(name).colors, original)
            np.testing.assert_allclose(get_colormap(name+"-r").colors, original[::-1])
            sampled = get_colormap(name, 7).colors
            np.testing.assert_allclose(sampled[[0, -1]], original[[0, -1]])
            np.testing.assert_allclose(get_colormap(name, 1).colors[0], original[0])
        for callback in (lambda: get_palette("crameri-vik"), lambda: get_colormap("tol-bright"),
                         lambda: get_palette("monochrome", 5), lambda: get_colormap("vik", 0)):
            with self.assertRaises(ValueError):
                callback()
        np.testing.assert_allclose(get_colormap("vik_r").colors, get_colormap("crameri-vik-r").colors)
        cfg = Config(palette="ggsci-npg")
        with publication_style(cfg):
            fig, ax = plt.subplots()
            data = np.arange(9).reshape(3, 3)
            image = ax.imshow(data, cmap=get_colormap("crameri-batlow"), vmin=-1, vmax=10)
            before = (image.get_cmap(), image.get_clim())
            apply_style(fig, cfg)
            self.assertIs(image.get_cmap(), before[0])
            self.assertEqual(image.get_clim(), before[1])
            np.testing.assert_array_equal(image.get_array(), data)

    def test_copied_helper_is_self_contained_with_catalog(self):
        helper = Path(__file__).resolve().parents[1] / "pubfig.py"
        catalog = helper.parent.parent / "palette-catalog.json"
        with tempfile.TemporaryDirectory(prefix="pubfig-copy-") as folder:
            folder = Path(folder)
            shutil.copy2(helper, folder / helper.name)
            shutil.copy2(helper.with_name("svg_fonts.py"), folder / "svg_fonts.py")
            shutil.copy2(helper.with_name("svg_clips.py"), folder / "svg_clips.py")
            for name in ("figure_io.py", "svg_math.py", "svg_nowrap.py", "validate_svg.py", "panel_captions.py", "svg_gate_manifest.json"):
                shutil.copy2(helper.with_name(name), folder / name)
            shutil.copy2(catalog, folder / catalog.name)
            result = subprocess.run([sys.executable, "-c",
                "from pubfig import get_palette,get_colormap; assert len(get_palette('npg'))==10; assert get_colormap('vik').N==256"],
                cwd=folder, capture_output=True, text=True)
            self.assertEqual(result.returncode, 0, result.stderr)

    def test_recommendations_follow_chart_semantics_and_capacity(self):
        self.assertEqual(Config().palette, "ggsci-aaas")
        self.assertEqual(get_palette(), get_palette("ggsci-aaas"))
        cases = [
            ({"chart_type": "line", "series_count": 6}, "ggsci-aaas"),
            ({"chart_type": "bar", "series_count": 4}, "brewer-dark2"),
            ({"chart_type": "violin", "series_count": 4}, "brewer-set2"),
            ({"series_count": 3, "colorblind_safe": True}, "tol-high-contrast"),
            ({"series_count": 6, "colorblind_safe": True}, "tol-bright"),
            ({"series_count": 12}, "colorcet-glasbey"),
            ({"monochrome": True}, "monochrome"),
            ({"background": "dark"}, "tol-light"),
            ({"chart_type": "heatmap"}, "crameri-batlow"),
            ({"chart_type": "heatmap", "scalar_kind": "diverging"}, "crameri-vik"),
            ({"chart_type": "phase"}, "crameri-romao"),
        ]
        for kwargs, expected in cases:
            choice = recommend_palette(**kwargs)
            self.assertEqual(choice["palette"], expected)
            self.assertTrue(choice["reason"])
        capacity = recommend_palette(series_count=12, colorblind_safe=True)
        self.assertEqual(capacity["palette"], "tol-muted")
        self.assertTrue(capacity["needs_extra_encoding"])
        self.assertEqual(capacity["capacity"], 10)
        self.assertFalse(recommend_palette(series_count=6)["needs_extra_encoding"])
        for kwargs in ({"series_count": 0}, {"chart_type": "unknown"},
                       {"chart_type": "line", "scalar_kind": "diverging"}):
            with self.assertRaises(ValueError):
                recommend_palette(**kwargs)


if __name__ == "__main__":
    unittest.main()
