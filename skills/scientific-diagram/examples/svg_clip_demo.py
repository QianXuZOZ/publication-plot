"""Generate a small, explicit SVG clipping comparison (not a Visio test).

Run from any directory. Optional Chrome/Chromium produces same-renderer previews;
the normalization module itself uses only the Python standard library.
"""
from pathlib import Path
import json
import os
import shutil
import subprocess
import sys
import tempfile
import warnings

SKILL = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SKILL / "assets/python"))
from figure_io import record_provenance
from svg_clips import normalize_svg_clips

OUTPUT = SKILL / "docs/svg-clips"
GENERATOR = "examples/svg_clip_demo.py"

SVG = '''<svg xmlns="http://www.w3.org/2000/svg" width="252pt" height="126pt" viewBox="0 0 252 126">
<defs><clipPath id="panel"><rect x="24" y="32" width="204" height="72"/></clipPath></defs>
<rect width="252" height="126" fill="white"/>
<rect x="24" y="32" width="204" height="72" fill="none" stroke="#999999" stroke-width="0.5"/>
<text x="24" y="18" font-family="Times New Roman" font-size="10">Clip comparison: explicit toy geometry</text>
<path id="inside" d="M 48 52 L 204 52" clip-path="url(#panel)" fill="none" stroke="#0072b2" stroke-width="2"/>
<path id="crossing" d="M 0 84 L 252 84" clip-path="url(#panel)" fill="none" stroke="#d55e00" stroke-width="2"/>
<text x="48" y="45" font-family="Times New Roman" font-size="8">Interior line: redundant clip</text>
<text x="48" y="77" font-family="Times New Roman" font-size="8">Crossing line: necessary clip</text>
</svg>'''


def provenance(path):
    record_provenance(path, __file__)
    readme = path.parent / "README.md"
    # Public examples retain portable generator paths while preserving notes.
    value = readme.read_text(encoding="utf-8")
    value = value.replace(Path(__file__).resolve().as_posix(), GENERATOR)
    readme.write_text(value, encoding="utf-8")


def main():
    OUTPUT.mkdir(parents=True, exist_ok=True)
    raw = OUTPUT / "clip-raw.svg"
    raw.write_text(SVG, encoding="utf-8")
    provenance(raw)
    with warnings.catch_warnings(record=True):
        auto = normalize_svg_clips(raw, output_path=OUTPUT/"clip-auto.svg", mode="auto")
        force = normalize_svg_clips(raw, output_path=OUTPUT/"clip-remove.svg", mode="remove")
    for path in (OUTPUT/"clip-auto.svg", OUTPUT/"clip-remove.svg"):
        provenance(path)
    report = {"auto": auto, "remove": force, "visio_tested": False}
    candidates = [shutil.which(name) for name in ("chrome", "chromium", "chromium-browser", "msedge")]
    candidates += [str(Path(os.environ.get("PROGRAMFILES", "C:/Program Files"))/"Google/Chrome/Application/chrome.exe"),
                   str(Path(os.environ.get("PROGRAMFILES(X86)", "C:/Program Files (x86)"))/"Microsoft/Edge/Application/msedge.exe")]
    browser = next((value for value in candidates if value and Path(value).is_file()), None)
    if browser is None:
        report["preview"] = "Not rendered: optional Chrome/Chromium is unavailable"
    else:
        import matplotlib.image as mpimg
        import numpy as np
        renders = {}
        with tempfile.TemporaryDirectory(prefix="svg-render-") as profile:
            assert Path(profile).resolve().is_relative_to(Path(tempfile.gettempdir()).resolve())
            for stem in ("clip-raw", "clip-auto", "clip-remove"):
                path = OUTPUT / (stem+".png")
                command = [browser, "--headless=new", "--disable-gpu", "--hide-scrollbars",
                           "--no-first-run", "--no-default-browser-check", "--disable-background-networking",
                           "--force-device-scale-factor=1.5", "--window-size=336,168",
                           "--virtual-time-budget=1000", "--user-data-dir="+profile,
                           "--screenshot="+str(path), (OUTPUT/(stem+".svg")).resolve().as_uri()]
                result = subprocess.run(command, capture_output=True, timeout=30,
                                        creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
                if result.returncode or not path.is_file():
                    raise RuntimeError("Headless SVG rendering failed")
                provenance(path)
                renders[stem] = mpimg.imread(path)
        report["same_renderer"] = "Chrome/Chromium headless, 1.5 device scale (144 dpi)"
        report["auto_pixels_identical"] = bool(np.array_equal(renders["clip-raw"], renders["clip-auto"]))
        report["force_pixels_differ"] = not bool(np.array_equal(renders["clip-raw"], renders["clip-remove"]))
        if not report["auto_pixels_identical"] or not report["force_pixels_differ"]:
            raise RuntimeError("SVG clip rendering comparison/control failed")
    for key in ("auto", "remove"):
        report[key]["path"] = Path(report[key]["path"]).name
    (OUTPUT/"validation.json").write_text(json.dumps(report, ensure_ascii=False, indent=2)+"\n", encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
