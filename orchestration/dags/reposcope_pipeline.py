"""Airflow orchestrates existing Cloud Run jobs using its attached Google identity."""
from datetime import timedelta
import os
from pathlib import Path

from airflow import DAG
from airflow.providers.google.cloud.operators.cloud_run import CloudRunExecuteJobOperator
import pendulum
import yaml

settings_path = Path(os.environ.get(
    "REPOSCOPE_SETTINGS_PATH",
    str(Path(__file__).resolve().parents[2] / "config/settings.yaml"),
))
settings = yaml.safe_load(settings_path.read_text(encoding="utf-8"))
gcp = settings["gcp"]
runtime = settings["orchestration"]
airflow = settings["airflow"]

with DAG(
    dag_id=airflow["dag_id"],
    description="Collect and load GitHub observations, then freshness and dbt build",
    start_date=pendulum.datetime(2026, 12, 1, tz=runtime["time_zone"]),
    schedule=runtime["schedule"],
    catchup=False,
    max_active_runs=1,
    max_active_tasks=1,
    dagrun_timeout=timedelta(minutes=40),
    is_paused_upon_creation=True,
    default_args={"owner": "reposcope", "retries": 0},
    tags=["reposcope", "github", "dbt"],
) as dag:
    collect_and_load = CloudRunExecuteJobOperator(
        task_id="collect_and_load",
        project_id=gcp["project_id"],
        region=gcp["region"],
        job_name=runtime["ingestion_job"],
        gcp_conn_id="google_cloud_default",
        deferrable=False,
        timeout_seconds=1100,
        execution_timeout=timedelta(minutes=20),
        do_xcom_push=False,
    )
    transform = CloudRunExecuteJobOperator(
        task_id="freshness_and_dbt_build",
        project_id=gcp["project_id"],
        region=gcp["region"],
        job_name=runtime["transformation_job"],
        gcp_conn_id="google_cloud_default",
        deferrable=False,
        timeout_seconds=1100,
        execution_timeout=timedelta(minutes=20),
        do_xcom_push=False,
    )
    collect_and_load >> transform
