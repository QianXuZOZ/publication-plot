"""Regenerate the bilingual palette galleries shipped in docs/gallery/.

Requires matplotlib, numpy, and pymupdf. All curves are synthetic; the skill's
frozen catalog is the only palette input. Run from any working directory.
"""
from pathlib import Path
import math
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle
import numpy as np
import pymupdf

REPO = Path(__file__).resolve().parents[1]
OUTPUT = REPO / "docs" / "gallery"
sys.path.insert(0, str(REPO / "assets" / "python"))
from pubfig import Config, PALETTES, get_palette, publication_style, format_label, apply_style, validate, export_figure

PORTABLE_GENERATOR = "examples/draw_bilingual_gallery.py"
STYLES = ("-", "--", "-.", ":", (0, (6, 1.4, 1.2, 1.4)), (0, (3, 1, 1, 1, 1, 1)))
TIME_MS = np.linspace(0, 40, 601)
# Vertically separated signals make all six identities visible at crossings.
SIGNALS = np.array([(5-i)*0.32 + 0.12*np.sin(2*np.pi*50*TIME_MS/1000 + i*0.35)
                    for i in range(6)])


def labels(language):
    return (("时间", "电流", "信号") if language == "zh" else ("time", "current", "Signal"))


def draw_panel(fig, cell, palette, cfg, index=None, full_palette=False):
    rows = 2 if full_palette else 1
    inner = cell.subgridspec(2, 1, height_ratios=[4.8, 1.5 if full_palette else 0.65], hspace=0.02)
    ax = fig.add_subplot(inner[0])
    colors = get_palette(palette)
    time_label, current_label, signal_label = labels(cfg.language)
    line_colors = [colors[i % len(colors)] for i in range(6)]
    for i, (values, color) in enumerate(zip(SIGNALS, line_colors)):
        ax.plot(TIME_MS, values, color=color, linestyle=STYLES[i], linewidth=cfg.line_width,
                label=f"{signal_label} {i+1}", gid="pubfig-preserve")
    ax.set_xlabel(format_label(time_label, "ms", cfg.language))
    ax.set_ylabel(format_label(current_label, "kA", cfg.language))
    ax.set(xlim=(0, 40), ylim=(-0.25, 2.28), xticks=[0, 10, 20, 30, 40], yticks=[0, 1, 2])
    note = (f"{len(colors)}色" if cfg.language == "zh" else f"{len(colors)} colors")
    if len(colors) < 6:
        note += "，颜色循环" if cfg.language == "zh" else "; colors cycled"
    prefix = f"{index:02d}  " if index is not None else ""
    ax.set_title(f"{prefix}{palette}\n{note}", pad=5)
    legend = ax.legend(loc="upper center", ncol=3, handlelength=1.8, columnspacing=0.9,
                       handletextpad=0.35, borderaxespad=0.2, labelspacing=0.25)
    legend.set_gid("pubfig-preserve")  # retain the six exact dash patterns

    chips = fig.add_subplot(inner[1])
    chips.set_gid("pubfig-preserve")
    chips.set_axis_off()
    chips.set(xlim=(0, 6), ylim=(0, rows))
    shown = colors if full_palette else line_colors
    for i, color in enumerate(shown):
        row, col = divmod(i, 6)
        y = rows-row-1
        chips.add_patch(Rectangle((col+0.06, y+0.44), 0.88, 0.35,
                                  facecolor=color, edgecolor="#BBBBBB", linewidth=0.35))
        label = f"{i+1}: {color}" if full_palette else color
        chips.text(col+0.5, y+0.2, label, ha="center", va="center",
                   fontfamily=cfg.families, fontsize=5.8 if full_palette else 5.5)
    assert len(ax.lines) == 6
    return ax


def export_checked(fig, stem, cfg):
    apply_style(fig, cfg)
    report = validate(fig, cfg)
    if report["warnings"]:
        raise RuntimeError(f"Figure QA failed for {stem}: {report}")
    files = export_figure(fig, OUTPUT / stem, cfg, generator=__file__)
    for output in files:
        record_portable_provenance(output)
    plt.close(fig)
    return files


def record_portable_provenance(output):
    """Keep gallery provenance stable and free of machine-specific paths."""
    readme = OUTPUT / "README.md"
    marker = f"<!-- pubfig:{output.name} -->"
    entry = f"{marker} `{output.name}` — generating code: `{PORTABLE_GENERATOR}`"
    lines = readme.read_text(encoding="utf-8").splitlines() if readme.exists() else ["# Figure provenance", ""]
    matches = [index for index, line in enumerate(lines) if line.startswith(marker)]
    if matches:
        lines[matches[0]] = entry
        for index in reversed(matches[1:]):
            del lines[index]
    else:
        lines.append(entry)
    readme.write_text("\n".join(lines).rstrip() + "\n", encoding="utf-8")


def showcase(language):
    cfg = Config(language=language, palette="custom-glasbey", height=3.45)
    with publication_style(cfg):
        fig = plt.figure(layout="constrained")
        draw_panel(fig, fig.add_gridspec(1, 1)[0], "custom-glasbey", cfg, full_palette=True)
        footnote = ("合成数据；曲线使用前6色，色卡展示全部12色。" if language == "zh" else
                    "Synthetic data; six lines and the full 12-color palette.")
        fig.supxlabel(footnote, fontsize=7)
        return export_checked(fig, f"custom-glasbey-{language}", cfg)


def gallery(language):
    names = ["custom-glasbey"] + [name for name in PALETTES if name != "custom-glasbey"]
    pdfs = []
    files = []
    for start in range(0, len(names), 6):
        subset = names[start:start+6]
        nrows = math.ceil(len(subset)/3)
        cfg = Config(language=language, profile="ieee-wide", width=10.8,
                     height=3.35*nrows+0.45, font_size=7.5,
                     title_size=9, xlabel_size=8, ylabel_size=8, legend_size=6.5)
        with publication_style(cfg):
            fig = plt.figure(layout="constrained")
            cells = fig.add_gridspec(nrows, 3, hspace=0.12, wspace=0.06)
            for i, name in enumerate(subset):
                draw_panel(fig, cells[i//3, i%3], name, cfg, index=start+i+1)
            title = "分类配色对照｜每图六条合成曲线" if language == "zh" else "Categorical palette comparison | Six synthetic signals per panel"
            footnote = ("所有面板使用相同数据与坐标范围；色卡顺序对应信号1—6。" if language == "zh" else
                        "Identical data and axis limits in all panels; swatches correspond to signals 1–6.")
            fig.suptitle(title, fontsize=12)
            fig.supxlabel(footnote, fontsize=8)
            page = start//6+1
            exported = export_checked(fig, f"palettes-{language}-{page:02d}", cfg)
            files.extend(exported)
            pdfs.extend(path for path in exported if path.suffix == ".pdf")
            print(f"Exported {language} gallery page {page}, {len(subset)} panels, six lines each.")
    combined = OUTPUT / f"all-palettes-{language}.pdf"
    with pymupdf.open() as document:
        for path in pdfs:
            with pymupdf.open(path) as page_document:
                document.insert_pdf(page_document)
        document.save(combined)
    record_portable_provenance(combined)
    return files + [combined]


def main():
    OUTPUT.mkdir(parents=True, exist_ok=True)
    assert len(PALETTES) == 21
    assert get_palette("custom-glasbey")[:4] == ("#0005E6", "#FEA500", "#F60507", "#38A464")
    files = []
    for language in ("zh", "en"):
        files.extend(showcase(language))
        files.extend(gallery(language))
    print(f"Complete: {len(files)} figure files in {OUTPUT}")


if __name__ == "__main__":
    main()
