"""Bilingual, illustrative toy power-network topology using explicit nodes/edges."""
from __future__ import annotations

from pathlib import Path
import re
import sys

import matplotlib.pyplot as plt

SKILL_DIR = Path(__file__).resolve().parents[1]
ASSET_DIR = SKILL_DIR / "assets" / "python"
OUTPUT_DIR = SKILL_DIR / "docs" / "examples"
sys.path.insert(0, str(ASSET_DIR))

from diagram import Diagram, DiagramConfig


def _portable_provenance(output_dir: Path, output_names: list[str]) -> None:
    """Keep generated README links relative to this public skill directory."""
    readme = output_dir / "README.md"
    lines = readme.read_text(encoding="utf-8").splitlines() if readme.exists() else ["# Example figure provenance"]
    generator = f"../../examples/{Path(__file__).name}"
    for name in output_names:
        marker = f"<!-- pubfig:{name} -->"
        for index, line in enumerate(lines):
            if line.startswith(marker):
                lines[index] = re.sub(r"generating code: `[^`]*`",
                                      f"generating code: `{generator}`", line)
                break
    readme.write_text("\n".join(lines) + "\n", encoding="utf-8")


def draw(language: str) -> list[Path]:
    chinese = language == "zh"
    labels = {
        "title": "示意玩具网络" if chinese else "Illustrative toy network",
        "generator": "G1",
        "bus1": "B1",
        "transformer": "T1",
        "bus2": "B2",
        "renewable": "PV1",
        "bus3": "B3",
        "load": "L1",
        "junction": "J1",
        "note": "仅为示意网络；不是 IEEE 118 系统。" if chinese
                else "Illustrative topology only; this is not the IEEE 118 system.",
        "legend": "G1 发电机 · T1 变压器 · PV1 光伏 · L1 负荷" if chinese
                  else "G1 generator · T1 transformer · PV1 renewable · L1 load",
    }
    diagram = Diagram(DiagramConfig(kind="topology", language=language,
                                    width=6.4, height=2.4, font_size=8.5,
                                    line_width=1.0, resolution=600,
                                    svg_office_compatible=True,
                                    svg_clip_mode="preserve"))
    diagram.text((5.55, 4.5), labels["title"], fontsize=11, fontweight="bold")

    # These named coordinates are an explicitly supplied illustrative graph.
    # They do not represent IEEE 118 data or imply hidden electrical parameters.
    diagram.node("G1", (0.65, 2.1), labels["generator"], kind="generator", size=1.05,
                 label_offset=(0, -0.40))
    diagram.text((0.65, 2.1), "G", fontsize=8.5)
    diagram.node("B1", (2.35, 2.1), labels["bus1"], kind="bus", size=1.1)
    diagram.node("T1", (4.05, 2.1), labels["transformer"], kind="transformer", size=1.0)
    diagram.node("B2", (5.8, 2.1), labels["bus2"], kind="bus", size=1.1)
    diagram.node("PV1", (5.8, 3.2), labels["renewable"], kind="renewable", size=1.0)
    diagram.node("B3", (8.65, 2.1), labels["bus3"], kind="bus", size=1.1)
    diagram.node("L1", (10.3, 2.1), labels["load"], kind="load", size=1.0,
                 label_offset=(0, -0.26))
    diagram.text((10.3, 2.1), "L", fontsize=8.5)

    # The dot is an explicit junction. A geometric line crossing without this
    # symbol is not registered as an electrical connection by this helper.
    diagram.junction((7.2, 2.1), id="J1", label=labels["junction"],
                     label_offset=(0.06, 0.08), radius=0.045)
    diagram.connect(("G1", "east"), ("B1", "west"), color="black")
    diagram.connect(("B1", "east"), ("T1", "west"), color="black")
    diagram.connect(("T1", "east"), ("B2", "west"), color="black")
    diagram.connect(("B2", "east"), ("B3", "west"), via=[(7.2, 2.1)], color="black")
    diagram.connect(("PV1", "south"), ("B2", "north"), color="black")
    diagram.connect(("B3", "east"), ("L1", "west"), color="black")
    diagram.text((5.5, 0.83), labels["legend"], fontsize=7.2, color="#444444")
    diagram.text((5.5, 0.48), labels["note"], fontsize=7.0, color="#444444")

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    base = OUTPUT_DIR / f"topology-{language}"
    outputs = diagram.export(base, formats=("svg", "png", "pdf"),
                             generator=Path(__file__).resolve())
    _portable_provenance(OUTPUT_DIR, [path.name for path in outputs])
    report = diagram.validate()
    if report["warnings"]:
        print(f"{language} geometry/font warnings: {report['warnings']}")
    plt.close(diagram.fig)
    return outputs


def main() -> None:
    for language in ("en", "zh"):
        draw(language)


if __name__ == "__main__":
    main()
