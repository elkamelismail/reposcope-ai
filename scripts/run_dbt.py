"""Run dbt with project/region/dataset configuration shared with Terraform."""
import json
import os
from pathlib import Path
import sys
import yaml

ROOT = Path(__file__).resolve().parents[1]


def main():
    settings = yaml.safe_load((ROOT / "config/settings.yaml").read_text(encoding="utf-8"))
    datasets = settings["transformation"]["datasets"]
    env = os.environ.copy()
    env.update(REPOSCOPE_PROJECT=settings["gcp"]["project_id"],
               REPOSCOPE_LOCATION=settings["gcp"]["bigquery_location"],
               REPOSCOPE_DBT_DATASET=datasets["staging"],
               DBT_SEND_ANONYMOUS_USAGE_STATS="false")
    variables = {"raw_dataset": settings["landing"]["dataset_id"],
                 "raw_tables": settings["landing"]["tables"], "datasets": datasets}
    try:
        from dbt.cli.main import dbtRunner
    except ImportError:
        raise SystemExit("Install transformation/requirements.txt in the active venv first") from None
    project = ROOT / "transformation/dbt"
    command = [*(sys.argv[1:] or ["build"]), "--project-dir", str(project),
               "--profiles-dir", str(project), "--vars", json.dumps(variables)]
    os.environ.update(env)
    result = dbtRunner().invoke(command)
    return 0 if result.success else 1


if __name__ == "__main__":
    raise SystemExit(main())
