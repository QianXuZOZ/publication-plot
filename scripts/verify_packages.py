"""Verify package integrity, local references and isolated helper imports."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path, PurePosixPath
import re
import subprocess
import sys
import tempfile
import zipfile


def verify(directory):
    directory = Path(directory)
    manifest = json.loads((directory / "manifest.json").read_text(encoding="utf-8"))
    results = []
    for package in manifest["packages"]:
        path = directory / package["file"]
        if hashlib.sha256(path.read_bytes()).hexdigest() != package["sha256"]:
            raise ValueError("Archive checksum mismatch: " + path.name)
        with tempfile.TemporaryDirectory(prefix="figure-skill-package-") as folder:
            folder = Path(folder)
            with zipfile.ZipFile(path) as bundle:
                for name in bundle.namelist():
                    parts = PurePosixPath(name)
                    if (parts.is_absolute() or ".." in parts.parts or "\\" in name or ":" in name
                            or parts.parts[0] != package["name"]):
                        raise ValueError("Unsafe archive entry: " + name)
                bundle.extractall(folder)
            skill = folder / package["name"]
            entry = (skill / "SKILL.md").read_text(encoding="utf-8")
            if not entry.startswith("---\n") or f"name: {package['name']}\n" not in entry.split("---", 2)[1]:
                raise ValueError("Invalid skill entrypoint: " + package["name"])
            missing = []
            for doc in skill.rglob("*.md"):
                for target in re.findall(r"\]\(([^)]+)\)", doc.read_text(encoding="utf-8")):
                    target = target.strip("<>").split("#", 1)[0]
                    if not target or re.match(r"[A-Za-z][A-Za-z0-9+.-]*:", target):
                        continue
                    # Markdown targets with a title are uncommon in these packages.
                    if not (doc.parent / target).exists():
                        missing.append(doc.relative_to(skill).as_posix() + ": " + target)
            if missing:
                raise ValueError("Broken local resource references: " + "; ".join(missing))
            helper = skill / "assets" / "python"
            module = "pubfig" if package["name"] == "publication-plot" else "diagram"
            code = ("import sys; from pathlib import Path; sys.path.insert(0, sys.argv[1]); "
                    f"import {module},figure_io,svg_fonts,svg_clips,svg_math,svg_nowrap,validate_svg; "
                    f"assert Path({module}.__file__).resolve().is_relative_to(Path(sys.argv[1]).resolve()); "
                    "assert Path(figure_io.__file__).resolve().is_relative_to(Path(sys.argv[1]).resolve()); "
                    "report=figure_io._check_imports(); assert report['status']=='pass', report; "
                    f"assert report['version']=={manifest.version===undefined?"manifest['shared_version']!r":"manifest['shared_version']!r"}; "
                    f"print({module}.__name__)")
            run = subprocess.run([sys.executable, "-I", "-c", code, str(helper)], cwd=folder,
                                 capture_output=True, text=True, encoding="utf-8")
            if run.returncode:
                raise RuntimeError("Isolated package import failed: " + run.stderr)
            results.append({"name": package["name"], "sha256": package["sha256"],
                            "local_links": "passed", "isolated_import": "passed"})
    return results


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path, nargs="?", default=Path(__file__).resolve().parents[1]/"dist")
    args = parser.parse_args(argv)
    print(json.dumps(verify(args.directory), ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
