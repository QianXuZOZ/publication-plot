"""Materialize shared helpers and build independently installable skill ZIPs.

Run --check in CI to detect generated-copy drift. No Git metadata is created.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import shutil
import zipfile

ROOT = Path(__file__).resolve().parents[1]
SKILLS = ("publication-plot", "scientific-diagram")
EXCLUDED = {".git", "__pycache__", ".pytest_cache", ".build-deps", "node_modules", "dist", "build"}


def files(root):
    return sorted(p for p in root.rglob("*") if p.is_file()
                  and not EXCLUDED.intersection(p.relative_to(root).parts)
                  and p.suffix not in {".pyc", ".pyo"})


def mappings():
    for name in SKILLS:
        skill = ROOT / "skills" / name
        for source in files(ROOT / "shared" / "python"):
            yield source, skill / "assets" / "python" / source.relative_to(ROOT / "shared" / "python")
        yield ROOT / "shared" / "palette-catalog.json", skill / "assets" / "palette-catalog.json"
        for source in files(ROOT / "shared" / "palette-licenses"):
            yield source, skill / "assets" / "palette-licenses" / source.relative_to(ROOT / "shared" / "palette-licenses")


def copy_or_check(source, target, check):
    if target.exists() and source.read_bytes() == target.read_bytes():
        return
    if check:
        raise RuntimeError("Generated helper is missing/stale: " + target.relative_to(ROOT).as_posix())
    target.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(source, target)


def sync_gate_manifest(check=False):
    directory = ROOT / "shared" / "python"
    names = ("figure_io.py", "svg_clips.py", "svg_fonts.py", "svg_math.py",
             "svg_nowrap.py", "validate_svg.py", "panel_captions.py")
    hashes = {}
    for name in names:
        data = (directory / name).read_bytes().replace(b"\r\n", b"\n")
        hashes[name] = hashlib.sha1(b"blob " + str(len(data)).encode("ascii") + b"\0" + data).hexdigest()
    manifest = {"git_blobs": hashes, "version": (ROOT / "shared" / "VERSION").read_text().strip()}
    path = directory / "svg_gate_manifest.json"
    if path.is_file() and json.loads(path.read_text(encoding="utf-8")) == manifest:
        return
    if check:
        raise RuntimeError("SVG gate manifest is missing/stale; run scripts/build_skills.py")
    path.write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def synchronize(check=False):
    sync_gate_manifest(check)
    for source, target in mappings():
        copy_or_check(source, target, check)
    # Compatibility snapshot: old repository-root installations and URLs remain
    # functional. The two directories under skills/ are the maintained packages.
    data = ROOT / "skills" / "publication-plot"
    for source in files(data):
        relative = source.relative_to(data)
        if relative.as_posix() in {"README.md", ".gitignore"}:
            continue
        copy_or_check(source, ROOT / relative, check)


def package(output):
    output = output.resolve()
    for name in SKILLS:
        if output.is_relative_to((ROOT / "skills" / name).resolve()):
            raise ValueError("Package output must be outside skill source folders")
    output.mkdir(parents=True, exist_ok=True)
    manifest = {"schema_version": 1, "shared_version": (ROOT / "shared" / "VERSION").read_text().strip(), "packages": []}
    for name in SKILLS:
        skill = ROOT / "skills" / name
        if not (skill / "SKILL.md").is_file():
            raise FileNotFoundError("Missing skill entrypoint: " + name)
        archive = output / (name + ".zip")
        count = 0
        with zipfile.ZipFile(archive, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=9) as bundle:
            for path in files(skill):
                if path.is_symlink():
                    raise ValueError("Skill packages must contain regular files")
                entry = zipfile.ZipInfo(name + "/" + path.relative_to(skill).as_posix(), (2026, 1, 1, 0, 0, 0))
                entry.compress_type = zipfile.ZIP_DEFLATED
                entry.external_attr = 0o100644 << 16
                bundle.writestr(entry, path.read_bytes())
                count += 1
        manifest["packages"].append({"name": name, "file": archive.name, "files": count,
                                      "bytes": archive.stat().st_size,
                                      "sha256": hashlib.sha256(archive.read_bytes()).hexdigest()})
    (output / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return manifest


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="Check generated helpers without modifying them")
    parser.add_argument("--no-zip", action="store_true", help="Synchronize helpers without packaging")
    parser.add_argument("--output-dir", type=Path, default=ROOT / "dist")
    args = parser.parse_args(argv)
    synchronize(args.check)
    if args.check or args.no_zip:
        print("Shared helpers and legacy data entrypoint are synchronized.")
    else:
        print(json.dumps(package(args.output_dir), ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
