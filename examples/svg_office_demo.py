"""Generate mixed-script SVG compatibility examples for publication-plot.

Run with: python examples/svg_office_demo.py
Requires matplotlib and NumPy; no Office automation is performed.
"""
from pathlib import Path
import sys

import matplotlib.pyplot as plt
import numpy as np
from matplotlib.ticker import MaxNLocator

REPO_ROOT = Path(__file__).resolve().parents[1]
BUNDLED_HELPERS = REPO_ROOT / "assets" / "python"
if BUNDLED_HELPERS.is_dir():
    sys.path.insert(0, str(BUNDLED_HELPERS))

from pubfig import (  # noqa: E402
    Config,
    apply_style,
    export_figure,
    format_label,
    get_palette,
    publication_style,
    validate,
)

OUTPUT_DIR = REPO_ROOT / "docs" / "svg-office"
GENERATOR = Path(__file__).resolve()


def _report(fig, cfg, label):
    report = validate(fig, cfg)
    if report["warnings"]:
        print(f"{label} review warnings:")
        for warning in report["warnings"]:
            print(f"  - {warning}")
    else:
        print(f"{label}: no helper warnings")
    return report


def build_mixed_science_figure(cfg):
    time_ms = np.linspace(-5.0, 25.0, 601)
    seconds = time_ms / 1000
    current_a = 0.84 * np.sin(2 * np.pi * 50 * seconds)
    current_b = 0.62 * np.sin(2 * np.pi * 50 * seconds + np.pi / 5)
    labels = ("实验组 A", "基准组 B")
    colors = get_palette(cfg.palette, n=len(labels))

    with publication_style(cfg):
        fig, ax = plt.subplots(layout="constrained")
        ax.plot(time_ms, current_a, label=labels[0], color=colors[0])
        ax.plot(time_ms, current_b, label=labels[1], color=colors[1])
        ax.set_xlabel(format_label("时间", "ms", cfg.language))
        ax.set_ylabel(format_label("电流", "kA", cfg.language))
        ax.set_title("混合文字电流波形")
        ax.set_xlim(-5, 25)
        ax.set_ylim(-1.05, 1.05)
        ax.xaxis.set_major_locator(MaxNLocator(7))
        ax.yaxis.set_major_locator(MaxNLocator(5))
        ax.tick_params(axis="both", which="both", direction="in")
        ax.legend(loc="upper right")
        ax.text(
            0.02,
            0.96,
            "f = 50 Hz · I_peak ≈ 0.84 kA",
            transform=ax.transAxes,
            va="top",
            fontsize=8,
        )
        apply_style(fig, cfg)
        _report(fig, cfg, "Mixed science figure")
        return fig


def _probe_panel(ax, heading, value):
    ax.set_axis_off()
    ax.text(0.02, 0.94, heading, transform=ax.transAxes, va="top", fontweight="bold")
    return ax.text(0.04, 0.53, value, transform=ax.transAxes, va="center", wrap=True)


def build_typography_probe(cfg):
    with publication_style(cfg):
        fig, axes = plt.subplots(2, 3, layout="constrained")
        for ax in axes.flat:
            ax.set_axis_off()

        _probe_panel(axes[0, 0], "CJK + Latin units", "时间/ms · Current (kA) · 电压/kV")
        greek_minus = _probe_panel(
            axes[0, 1],
            "Greek, Unicode minus, counts",
            "α  β  Ω · −2.35 × 10⁻⁶\n1.2e−3 A",
        )
        greek_minus.set_fontsize(8)

        bold_italic = _probe_panel(axes[0, 2], "Bold + italic", "Bold italic: Voltage (kV)")
        bold_italic.set_fontweight("bold")
        bold_italic.set_fontstyle("italic")

        rotated = _probe_panel(axes[1, 0], "Rotated text", "旋转文字 · Voltage (kV)")
        rotated.set_rotation(28)

        _probe_panel(
            axes[1, 1],
            "Math scripts",
            r"$I_{\mathrm{rms}}=2.4\,\mathrm{kA},\quad e^{-t/\tau},\quad x^2$",
        )

        ax = axes[1, 2]
        ax.set_axis_off()
        ax.text(0.02, 0.94, "Custom font + preserve ID", transform=ax.transAxes, va="top",
                fontweight="bold")
        custom = ax.text(0.04, 0.54, "Arial sample 0123", transform=ax.transAxes,
                         va="center", fontfamily="Arial")
        custom.set_gid("pubfig-preserve")
        custom.set_fontfamily("Arial")

        apply_style(fig, cfg)
        # This is a typography diagnostic sheet, not a labeled scientific chart.
        return fig


def _make_provenance_portable():
    readme = OUTPUT_DIR / "README.md"
    lines = readme.read_text(encoding="utf-8").splitlines()
    tick = chr(96)
    for index, line in enumerate(lines):
        prefix, marker, rest = line.partition(" — generating code: " + tick)
        if not marker:
            continue
        end = rest.find(tick)
        if end >= 0:
            lines[index] = (
                prefix
                + " — generating code: " + tick + "examples/svg_office_demo.py" + tick
                + rest[end + 1:]
            )
    readme.write_text("\n".join(lines) + "\n", encoding="utf-8")


def main():
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    # The skill defaults remain Chinese Python figures, AAAS colors and inward ticks.
    # SimSun is matplotlib's internal family; the SVG exporter localizes CJK to 宋体.
    office_cfg = Config(
        language="zh",
        profile="ieee-wide",
        palette="ggsci-aaas",
        latin_font="Times New Roman",
        cjk_font="SimSun",
    )
    raw_cfg = Config(
        language=office_cfg.language,
        profile=office_cfg.profile,
        palette=office_cfg.palette,
        latin_font=office_cfg.latin_font,
        cjk_font=office_cfg.cjk_font,
        svg_office_compatible=False,
    )

    fig = build_mixed_science_figure(office_cfg)
    try:
        office_paths = export_figure(
            fig,
            OUTPUT_DIR / "mixed-science-office",
            office_cfg,
            generator=GENERATOR,
        )
        raw_paths = export_figure(
            fig,
            OUTPUT_DIR / "mixed-science-raw",
            raw_cfg,
            formats=("svg",),
            generator=GENERATOR,
        )
    finally:
        plt.close(fig)

    probe = build_typography_probe(office_cfg)
    try:
        probe_paths = export_figure(
            probe,
            OUTPUT_DIR / "typography-probe",
            office_cfg,
            generator=GENERATOR,
        )
        raw_probe_paths = export_figure(
            probe,
            OUTPUT_DIR / "typography-probe-raw",
            raw_cfg,
            formats=("svg",),
            generator=GENERATOR,
        )
    finally:
        plt.close(probe)

    _make_provenance_portable()
    print("Generated the same figures as Office-compatible and raw SVG:")
    for path in (*office_paths, *raw_paths, *probe_paths, *raw_probe_paths):
        print(f"  {path.relative_to(REPO_ROOT)}")


if __name__ == "__main__":
    main()
