"""Check independent packaging and generated-copy synchronization."""
import importlib.util
from pathlib import Path
import tempfile
import unittest
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]


def load(name, filename):
    spec = importlib.util.spec_from_file_location(name, ROOT / "scripts" / filename)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class DistributionChecks(unittest.TestCase):
    def test_shared_tools_and_legacy_snapshot_are_synchronized(self):
        build = load("skill_build", "build_skills.py")
        build.synchronize(check=True)

    def test_both_archives_import_without_other_skill_and_have_local_resources(self):
        build = load("skill_build", "build_skills.py")
        verify = load("skill_verify", "verify_packages.py")
        with tempfile.TemporaryDirectory(prefix="scientific-skill-packages-") as folder:
            build.package(Path(folder))
            results = verify.verify(Path(folder))
        self.assertEqual({row["name"] for row in results}, {"publication-plot", "scientific-diagram"})

    def test_install_keeps_unmanaged_files_and_backs_up_changed_helpers(self):
        build = load("skill_install_build", "build_skills.py")
        with tempfile.TemporaryDirectory(prefix="scientific-skill-install-") as folder:
            folder = Path(folder)
            packages, target, backup = folder/"packages", folder/"skills", folder/"backups"
            build.package(packages)
            skill = target/"scientific-diagram"
            existing = skill/"assets/python/diagram.py"
            existing.parent.mkdir(parents=True)
            existing.write_text("user's previous helper", encoding="utf-8")
            notes = skill/"local-notes.txt"
            notes.write_text("preserve these notes", encoding="utf-8")
            result = subprocess.run([sys.executable, "-X", "utf8", str(ROOT/"scripts/install_local.py"),
                                     str(packages), "--skills-root", str(target), "--backup-root", str(backup),
                                     "--skill", "scientific-diagram"], capture_output=True, text=True, encoding="utf-8")
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(notes.read_text(encoding="utf-8"), "preserve these notes")
            copies = list(backup.glob("*/scientific-diagram/assets/python/diagram.py"))
            self.assertEqual(len(copies), 1)
            self.assertEqual(copies[0].read_text(encoding="utf-8"), "user's previous helper")
            self.assertEqual(existing.read_bytes(), (ROOT/"skills/scientific-diagram/assets/python/diagram.py").read_bytes())


if __name__ == "__main__":
    unittest.main()
