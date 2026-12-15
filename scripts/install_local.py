"""Install verified standalone skill packages, backing up changed local files.

Updates are file based: unrelated local files are kept and no Git metadata is
created. Run build_skills.py first. No system fonts or application settings are
modified.
"""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import shutil
import tempfile
import zipfile

from verify_packages import verify


def install(directory, skills_root, backup_root, names):
    verify(directory)
    manifest = json.loads((directory/"manifest.json").read_text(encoding="utf-8"))
    skills_root = skills_root.expanduser().resolve()
    backup_root = backup_root.expanduser().resolve()
    if skills_root == Path(skills_root.anchor):
        raise ValueError("The skills directory must not be a filesystem root")
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
    results = []
    for package in manifest["packages"]:
        name = package["name"]
        if name not in names:
            continue
        if name not in {"publication-plot", "scientific-diagram"}:
            raise ValueError("Unknown skill package")
        target = (skills_root/name).resolve()
        if not target.is_relative_to(skills_root):
            raise ValueError("Invalid installation target")
        changed = 0
        with tempfile.TemporaryDirectory(prefix="skill-install-") as folder:
            extracted = Path(folder).resolve()
            assert extracted.is_relative_to(Path(tempfile.gettempdir()).resolve())
            with zipfile.ZipFile(directory/package["file"]) as archive:
                archive.extractall(extracted)
            source = extracted/name
            def order(path):
                priority = {"svg_fonts.py": 0, "svg_clips.py": 0, "figure_io.py": 1,
                            "pubfig.py": 2, "diagram.py": 2, "SKILL.md": 9}
                return priority.get(path.name, 5), path.relative_to(source).as_posix()
            for path in sorted((p for p in source.rglob("*") if p.is_file()), key=order):
                relative = path.relative_to(source)
                output = target/relative
                if not output.resolve().is_relative_to(target):
                    raise ValueError("An installation path escapes the skill directory")
                if output.exists() and output.read_bytes() == path.read_bytes():
                    continue
                if output.exists():
                    backup = backup_root/stamp/name/relative
                    backup.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copy2(output, backup)
                output.parent.mkdir(parents=True, exist_ok=True)
                descriptor, temporary = tempfile.mkstemp(prefix=".skill-", dir=output.parent)
                try:
                    with os.fdopen(descriptor, "wb") as stream:
                        stream.write(path.read_bytes())
                    os.replace(temporary, output)
                finally:
                    if os.path.exists(temporary):
                        os.unlink(temporary)
                changed += 1
        receipt = {"name": name, "package_sha256": package["sha256"],
                   "shared_version": manifest["shared_version"], "changed_files": changed}
        (target/".installation.json").write_text(json.dumps(receipt, indent=2)+"\n", encoding="utf-8")
        results.append(dict(receipt, path=str(target)))
    return results


def main(argv=None):
    root = Path(__file__).resolve().parents[1]
    default = Path(os.environ.get("CODEX_HOME", Path.home()/".codex"))
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", nargs="?", type=Path, default=root/"dist")
    parser.add_argument("--skills-root", type=Path, default=default/"skills")
    parser.add_argument("--backup-root", type=Path, default=default/"skill-backups")
    parser.add_argument("--skill", choices=("publication-plot", "scientific-diagram"), action="append")
    args = parser.parse_args(argv)
    print(json.dumps(install(args.directory, args.skills_root, args.backup_root,
                             set(args.skill or ("publication-plot", "scientific-diagram"))),
                     ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
