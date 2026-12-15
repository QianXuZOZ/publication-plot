"""Bilingual adaptive-step acceptance/rejection control-flow example.

This is a generic algorithm sketch, not a model of a particular solver.
"""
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
        "title": "试步接受与拒绝流程" if chinese else "Trial-step acceptance and rejection",
        "accepted": "已接受状态" if chinese else "Accepted state",
        "accepted_math": r"$z_k,\ t_k$",
        "predict": "预测试步" if chinese else "Predict trial step",
        "predict_math": r"$t_k+\Delta t$",
        "evaluate": "评估误差与事件" if chinese else "Evaluate error\nand events",
        "decision": "接受试步？" if chinese else "Accept trial?",
        "commit": "提交试步" if chinese else "Commit trial",
        "commit_math": r"$z_{k+1}$",
        "reject": "拒绝试步；保留状态" if chinese else "Reject trial; retain state",
        "reject_math": r"$z_k,\ t_k$",
        "reduce": "减小试步" if chinese else "Reduce trial step",
        "reduce_math": r"$\Delta t$",
        "accept_edge": "接受试步" if chinese else "Accept trial",
        "reject_edge": "拒绝试步；保留当前已接受状态" if chinese
                       else "Reject trial; retain current accepted state",
        "retry_edge": "以保留状态重试" if chinese else "Retry from retained state",
        "advance_edge": "推进到下一已接受状态" if chinese else "Advance to next accepted state",
        "event_title": "事件语义" if chinese else "Event semantics",
        "event_note": "事件可改变局部坐标中心；物理状态保持连续。" if chinese
                      else "An event can change the local coordinate center; the physical state remains continuous.",
    }
    diagram = Diagram(DiagramConfig(kind="diagram", language=language,
                                    width=8.4, height=4.1, font_size=8.2,
                                    line_width=1.05, resolution=600,
                                    svg_office_compatible=True,
                                    svg_clip_mode="preserve"))
    diagram.text((6.8, 7.35), labels["title"], fontsize=11, fontweight="bold")

    # Main forward pass. Every box describes a state transition or check; the
    # helper does not infer solver equations or event-reset rules.
    def labeled_block(identifier, xy, size, caption, formula=None, **styles):
        diagram.block(identifier, xy, size, "", **styles)
        if formula:
            diagram.text((xy[0], xy[1] + 0.14), caption, fontsize=7.3)
            diagram.text((xy[0], xy[1] - 0.14), formula, fontsize=8.0)
        else:
            diagram.text(xy, caption, fontsize=7.3)

    # Keep CJK prose and MathText in separate Text artists. MathText parses a
    # whole string containing `$...$`; combining Chinese prose with formula
    # markup would send the Chinese glyphs through the math font parser.
    labeled_block("accepted", (1.4, 3.65), (1.9, 0.92), labels["accepted"], labels["accepted_math"])
    labeled_block("predict", (4.0, 3.65), (2.05, 0.92), labels["predict"], labels["predict_math"], role="signal")
    diagram.block("evaluate", (6.65, 3.65), (2.05, 0.92), labels["evaluate"], role="signal")
    diagram.block("decision", (9.45, 3.65), (1.0, 1.0), "",
                  angle=45, role="signal", facecolor="#f5f9fd")
    diagram.text((9.45, 3.65), labels["decision"], fontsize=7.1)
    labeled_block("commit", (12.0, 4.45), (2.15, 0.98), labels["commit"], labels["commit_math"],
                  facecolor="#f3f8f1")
    labeled_block("reject", (9.45, 1.65), (2.45, 0.98), labels["reject"], labels["reject_math"],
                  facecolor="#fff8f2")
    labeled_block("reduce", (5.25, 1.65), (2.05, 0.98), labels["reduce"], labels["reduce_math"], role="signal")

    # The event note is separate from the accept/reject decision: it states a
    # continuity convention without prescribing any particular event model.
    diagram.region("event-semantics", (6.65, 5.55), (10.0, 1.05),
                   label=labels["event_title"], role="signal", linestyle=":",
                   alpha=0.75, label_fontsize=8.0)
    diagram.text((6.65, 5.46), labels["event_note"], fontsize=7.7,
                 color="#234c70")

    arrow = {"role": "signal", "arrowstyle": "-|>", "linewidth": 1.0}
    diagram.connect(("accepted", "east"), ("predict", "west"), **arrow)
    diagram.connect(("predict", "east"), ("evaluate", "west"), **arrow)
    diagram.connect(("evaluate", "east"), ("decision", "west"), **arrow)
    diagram.connect(("decision", "east"), ("commit", "west"),
                    via=[(10.55, 3.65), (10.55, 4.45)], label=r"$z_{k+1}$", **arrow)
    diagram.text((10.55, 3.48), labels["accept_edge"], fontsize=6.8, color="#1f77b4")
    diagram.connect(("decision", "south"), ("reject", "north"), label=r"$t_k+\Delta t$", **arrow)
    # Put the branch condition beside the branch so it names both the trial
    # time and the accepted state that remains in force after rejection.
    diagram.text((10.9, 2.72), labels["reject_edge"], fontsize=6.9,
                 ha="left", color="#1f77b4")
    diagram.text((10.9, 2.42), r"$z_k,\ t_k$", fontsize=7.5,
                 ha="left", color="#1f77b4")
    diagram.connect(("reject", "west"), ("reduce", "east"), **arrow)
    diagram.connect(("reduce", "west"), ("predict", "south"),
                    via=[(4.0, 1.65), (4.0, 2.95)], label=r"$z_k$", **arrow)
    diagram.text((3.3, 2.25), labels["retry_edge"], fontsize=6.9,
                 ha="right", color="#1f77b4")
    diagram.connect(("commit", "north"), ("accepted", "north"),
                    via=[(12.0, 6.65), (1.4, 6.65)], label=r"$z_{k+1}$", **arrow)
    diagram.text((6.65, 6.38), labels["advance_edge"], fontsize=6.9,
                 color="#1f77b4")

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    base = OUTPUT_DIR / f"control-loop-{language}"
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
