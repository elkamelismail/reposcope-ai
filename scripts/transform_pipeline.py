"""Cloud Run entry point: fail on stale sources, then run dbt models/tests."""
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]


def main():
    runner = ROOT / "scripts/run_dbt.py"
    for arguments in (["source", "freshness"], ["build"]):
        result = subprocess.run([sys.executable, str(runner), *arguments], cwd=ROOT)
        if result.returncode:
            return result.returncode
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
