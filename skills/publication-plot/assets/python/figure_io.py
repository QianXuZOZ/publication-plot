"""Shared export/provenance helpers; never restyle or resize a figure.

The caller controls temporary renderer rc settings. This module is copied into
each installable skill so neither skill imports the other's installation.
"""
from pathlib import Path

if __package__:
    from .svg_math import svg_math_export, MODES
    from .svg_fonts import normalize_svg_fonts
    from .svg_clips import normalize_svg_clips
else:
    from svg_math import svg_math_export, MODES
    from svg_fonts import normalize_svg_fonts
    from svg_clips import normalize_svg_clips


def record_provenance(output, generator):
    output = Path(output)
    readme = output.parent / "README.md"
    key = f"<!-- pubfig:{output.name} -->"
    entry = f"{key} `{output.name}` — generating code: `{Path(generator).resolve().as_posix()}`"
    lines = readme.read_text(encoding="utf-8").splitlines() if readme.exists() else ["# Figure provenance"]
    indices = [i for i, line in enumerate(lines) if line.startswith(key)]
    if indices:
        lines[indices[0]] = entry
        lines = [line for i, line in enumerate(lines) if i not in indices[1:]]
    else:
        lines.extend(["", entry])
    readme.write_text("\n".join(lines) + "\n", encoding="utf-8")


def export_files(fig, base_path, formats=("svg", "png", "pdf"), *, resolution=600,
                 generator=None, facecolor=None, svg_office_compatible=True,
                 latin_font="Times New Roman", cjk_font="SimSun", svg_clip_mode="preserve",
                 svg_math_mode="text", svg_visio_no_wrap=False):
    """Save without changing artists, canvas, limits, layout, or typography.

    ``facecolor=None`` retains the current figure background. Font normalization
    and clip processing only touch SVG after the original export is registered.
    Word Joiner insertion is independent and strictly opt-in for editable SVG.
    """
    base = Path(base_path)
    formats = (formats,) if isinstance(formats, str) else tuple(formats)
    formats = tuple(str(fmt).lower().lstrip(".") for fmt in formats)
    if not formats or any(fmt not in {"svg", "png", "pdf", "eps", "tif", "tiff"} for fmt in formats):
        raise ValueError("formats must be PDF, PNG, SVG, EPS, TIF or TIFF")
    if svg_math_mode not in MODES:
        raise ValueError("svg_math_mode must be text, path or all_path")
    if svg_clip_mode not in {"preserve", "auto", "remove"}:
        raise ValueError("svg_clip_mode must be preserve, auto or remove")
    if not isinstance(svg_office_compatible, bool):
        raise ValueError("svg_office_compatible must be a bool")
    if not isinstance(svg_visio_no_wrap, bool):
        raise ValueError("svg_visio_no_wrap must be a bool")
    if resolution < 72:
        raise ValueError("resolution must be at least 72 dpi")
    base.parent.mkdir(parents=True, exist_ok=True)
    paths = []
    for fmt in formats:
        output = base.parent / f"{base.name}.{fmt}"
        from contextlib import nullcontext
        with svg_math_export(svg_math_mode) if fmt == "svg" else nullcontext():
            fig.savefig(output, format=fmt, dpi=resolution,
                        facecolor=fig.get_facecolor() if facecolor is None else facecolor,
                        bbox_inches=None)
        record_provenance(output, generator or __file__)
        if fmt == "svg":
            if svg_office_compatible and svg_math_mode != "all_path":
                normalize_svg_fonts(output, latin_font=latin_font, cjk_font=cjk_font)
            if svg_clip_mode != "preserve":
                normalize_svg_clips(output, mode=svg_clip_mode)
            if svg_visio_no_wrap and svg_math_mode != "all_path":
                if __package__:
                    from .svg_nowrap import normalize_svg_nowrap
                else:
                    from svg_nowrap import normalize_svg_nowrap
                normalize_svg_nowrap(output)
        paths.append(output)
    return paths
