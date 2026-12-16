"""Shared export/provenance helpers with mandatory SVG delivery validation."""
from pathlib import Path
import json
import os
import sys
from tempfile import TemporaryDirectory

if __package__:
    from .panel_captions import validate_panel_captions
    from .svg_math import svg_math_export, MODES
    from .svg_fonts import normalize_svg_fonts
    from .svg_clips import normalize_svg_clips
    from .svg_nowrap import normalize_svg_nowrap
    from .validate_svg import VERSION, preflight, capture_svg_text, validate_svg
else:
    from panel_captions import validate_panel_captions
    from svg_math import svg_math_export, MODES
    from svg_fonts import normalize_svg_fonts
    from svg_clips import normalize_svg_clips
    from svg_nowrap import normalize_svg_nowrap
    from validate_svg import VERSION, preflight, capture_svg_text, validate_svg


class SVGValidationError(RuntimeError):
    """A required SVG check failed; no unvalidated SVG was published."""


def record_provenance(output, generator, validation=None):
    output = Path(output)
    readme = output.parent / "README.md"
    key = f"<!-- pubfig:{output.name} -->"
    entry = f"{key} `{output.name}` — generating code: `{Path(generator).resolve().as_posix()}`"
    if validation is not None:
        entry += (f"; SVG gate {validation['version']}: PASS; "
                  f"receipt: `{output.name}.validation.json`; SHA-256: `{validation['sha256']}`; "
                  "Office/Visio manual validation: not_tested")
    lines = readme.read_text(encoding="utf-8").splitlines() if readme.exists() else ["# Figure provenance"]
    indices = [i for i, line in enumerate(lines) if line.startswith(key)]
    if indices:
        lines[indices[0]] = entry
        lines = [line for i, line in enumerate(lines) if i not in indices[1:]]
    else:
        lines.extend(["", entry])
    readme.write_text("\n".join(lines) + "\n", encoding="utf-8")


def _check_imports():
    directory = Path(__file__).resolve().parent
    report = preflight(directory)
    for fn in (validate_panel_captions, svg_math_export, normalize_svg_fonts, normalize_svg_clips,
               normalize_svg_nowrap, preflight, capture_svg_text, validate_svg):
        module = sys.modules.get(fn.__module__)
        path = getattr(module, "__file__", None)
        if path is None or Path(path).resolve().parent != directory:
            report["errors"].append(f"non-local imported helper: {fn.__module__} ({path})")
    if report["errors"]:
        report["status"] = "fail"
    return report


def _json_write(path, report):
    path.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def export_validated_svg(fig, output, *, resolution=600, generator=None,
                         facecolor=None, svg_office_compatible=True,
                         latin_font="Times New Roman", cjk_font="SimSun",
                         svg_clip_mode="preserve", svg_math_mode="path",
                         svg_visio_no_wrap=False, math_fontset="stix",
                         vector_only=True, language=None, metadata=None):
    """Save, normalize, verify and publish one SVG without restyling the Figure.

    Existing project exporters may call this function for their SVG stage and
    retain their own PDF/PNG, manifest and caption logic. Failed validation
    leaves any existing published SVG/receipt unchanged. A separate failure
    report is written and an exception is raised. No Office rendering claim.
    """
    output = Path(output)
    if output.suffix.lower() != ".svg":
        raise ValueError("output must be an SVG path")
    if svg_math_mode not in MODES or svg_clip_mode not in {"preserve", "auto", "remove"}:
        raise ValueError("invalid SVG math or clipping mode")
    if not all(isinstance(v, bool) for v in (svg_office_compatible, svg_visio_no_wrap, vector_only)):
        raise ValueError("SVG options must be bools")
    output.parent.mkdir(parents=True, exist_ok=True)
    receipt = output.with_suffix(output.suffix + ".validation.json")
    failed = output.with_suffix(output.suffix + ".validation.failed.json")
    policy = {"math_mode": svg_math_mode, "office": svg_office_compatible,
              "latin_font": latin_font, "cjk_font": cjk_font,
              "no_wrap": svg_visio_no_wrap, "math_fontset": math_fontset,
              "vector_only": vector_only}
    report = {"status": "fail", "version": VERSION, "svg": str(output),
              "policy": policy, "clip_mode": svg_clip_mode, "language": language,
              "generator": str(Path(generator or __file__).resolve()),
              "office_manual_validation": "not_tested", "errors": [], "warnings": []}
    try:
        report["preflight"] = _check_imports()
        if report["preflight"]["status"] != "pass":
            report["errors"] = report["preflight"]["errors"]
            raise SVGValidationError("SVG helper preflight failed")
        report["panel_captions"] = validate_panel_captions(fig)
        with TemporaryDirectory(prefix=".svg-gate-", dir=output.parent) as folder:
            staged = Path(folder) / output.name
            with svg_math_export(svg_math_mode), capture_svg_text() as events:
                fig.savefig(staged, format="svg", dpi=resolution,
                            facecolor=fig.get_facecolor() if facecolor is None else facecolor,
                            bbox_inches=None, metadata=metadata)
            report["render_events"] = events
            processing = {}
            if svg_office_compatible and svg_math_mode != "all_path":
                processing["fonts"] = normalize_svg_fonts(staged, latin_font=latin_font, cjk_font=cjk_font)
            if svg_clip_mode != "preserve":
                processing["clips"] = normalize_svg_clips(staged, mode=svg_clip_mode)
            if svg_visio_no_wrap and svg_math_mode != "all_path":
                processing["no_wrap"] = normalize_svg_nowrap(staged)
            report["postprocessing"] = processing
            report.update(validate_svg(staged, expected=events, **policy))
            report["svg"] = str(output)
            for key, result in processing.items():
                report["warnings"].extend(f"{key}: {w}" for w in result.get("warnings", []))
                if "path" in result:
                    result["path"] = str(output)
            if report["status"] != "pass":
                raise SVGValidationError("SVG structural acceptance failed")
            staged_receipt = Path(folder) / receipt.name
            _json_write(staged_receipt, report)
            os.replace(staged, output)
            os.replace(staged_receipt, receipt)
        failed.unlink(missing_ok=True)
    except Exception as error:
        report["status"] = "fail"
        report["errors"].append(f"{type(error).__name__}: {error}")
        _json_write(failed, report)
        raise SVGValidationError(f"SVG acceptance failed; see {failed}: " + "; ".join(report["errors"][:5])) from error
    record_provenance(output, generator or __file__, report)
    return output


def export_files(fig, base_path, formats=("svg", "png", "pdf"), *, resolution=600,
                 generator=None, facecolor=None, svg_office_compatible=True,
                 latin_font="Times New Roman", cjk_font="SimSun", svg_clip_mode="preserve",
                 svg_math_mode="text", svg_visio_no_wrap=False, math_fontset="custom",
                 vector_only=False, language=None):
    """Save without changing artists, canvas, limits, layout, or typography."""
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
        if fmt == "svg":
            export_validated_svg(fig, output, resolution=resolution, generator=generator,
                                 facecolor=facecolor, svg_office_compatible=svg_office_compatible,
                                 latin_font=latin_font, cjk_font=cjk_font, svg_clip_mode=svg_clip_mode,
                                 svg_math_mode=svg_math_mode, svg_visio_no_wrap=svg_visio_no_wrap,
                                 math_fontset=math_fontset, vector_only=vector_only, language=language)
        else:
            validate_panel_captions(fig)
            fig.savefig(output, format=fmt, dpi=resolution,
                        facecolor=fig.get_facecolor() if facecolor is None else facecolor,
                        bbox_inches=None)
            record_provenance(output, generator or __file__)
        paths.append(output)
    return paths
