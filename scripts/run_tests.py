"""Run bounded test suites in separate processes to isolate helper imports."""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SUITES = ("skills/publication-plot/assets/python/tests",
          "skills/scientific-diagram/assets/python/tests", "tests")


def main():
    for suite in SUITES:
        print("Testing " + suite, flush=True)
        result = subprocess.run([sys.executable, "-X", "utf8", "-m", "unittest", "discover", "-s", suite, "-v"], cwd=ROOT)
        if result.returncode:
            return result.returncode
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
