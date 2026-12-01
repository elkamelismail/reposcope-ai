"""Cloud Run entry point: collect, validate, upload and load a fresh run."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from collect.main import main as collect_main
from collect.cloud_load import ROOT, load_run, load_settings, prepare_run


def main():
    settings = load_settings(ROOT / "config/settings.yaml")
    days = settings["orchestration"]["lookback_days"]
    if type(days) is not int or days < 1:
        raise ValueError("lookback_days must be a positive integer")
    with TemporaryDirectory(prefix="reposcope-") as temp:
        output = Path(temp) / "raw"
        code = collect_main(["--days", str(days), "--output", str(output)])
        if code:
            return code
        runs = list(output.iterdir())
        if len(runs) != 1:
            raise ValueError("Expected exactly one collection run")
        rows, files = prepare_run(runs[0])
        print(json.dumps(load_run(runs[0], settings, rows, files), indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
