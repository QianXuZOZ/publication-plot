"""Minimal Python/matplotlib integration using the bundled helper."""
from pathlib import Path
import sys

import matplotlib.pyplot as plt
import numpy as np

# Make the repository example runnable without a separate PYTHONPATH setup.
REPO_ROOT = Path(__file__).resolve().parents[1]
BUNDLED_HELPERS = REPO_ROOT / "assets" / "python"
if BUNDLED_HELPERS.is_dir():
    sys.path.insert(0, str(BUNDLED_HELPERS))

from pubfig import (
    Config,
    apply_style,
    export_figure,
    format_label,
    get_palette,
    publication_style,
    recommend_palette,
    validate,
)


def main():
    time_ms = np.linspace(0, 40, 401)
    current_ka = (
        0.45 * np.sin(2 * np.pi * 50 * time_ms / 1000),
        0.35 * np.sin(2 * np.pi * 50 * time_ms / 1000 + np.pi / 4),
    )
    labels = ("工况 A", "工况 B")
    choice = recommend_palette(chart_type="line", series_count=len(current_ka))
    cfg = Config(language="zh", palette=choice["palette"])
    print("Palette recommendation:", choice["palette"], "—", choice["reason"])
    colors = get_palette(cfg.palette, n=len(current_ka))

    with publication_style(cfg):
        fig, ax = plt.subplots(layout="constrained")
        for values, label, color in zip(current_ka, labels, colors):
            ax.plot(time_ms, values, label=label, color=color)
        ax.set_xlabel(format_label("时间", "ms", cfg.language))
        ax.set_ylabel(format_label("电流", "kA", cfg.language))
        ax.legend()
        apply_style(fig, cfg)
        report = validate(fig, cfg)
        if report["warnings"]:
            print("Figure review:", report["warnings"])

        output = Path(__file__).resolve().parent / "output" / "current"
        paths = export_figure(fig, output, cfg, generator=Path(__file__).resolve())
        plt.close(fig)
        print("Exported:", *(str(path) for path in paths), sep="\n  ")


if __name__ == "__main__":
    main()
