# Airflow orchestration in Cloud Composer

The RepoScope DAG uses CloudRunExecuteJobOperator to execute existing jobs:

```mermaid
flowchart LR
    A[Airflow scheduler: 08:00 Europe/Paris] --> I[collect_and_load]
    I --> D[freshness_and_dbt_build]
    I --> C[Cloud Run ingestion]
    D --> T[Cloud Run transformation]
```

The first job collects, validates, archives, and merges source observations. The second
checks source freshness before dbt build. Both operators wait for their jobs to finish;
failed ingestion blocks transformation through Airflow's default all-success dependency.
Cloud Run jobs retain their ingestion/transformation identities. Airflow uses its separate
environment service account to invoke them and inspect execution state.

## Deployment

Terraform manages the small Composer 3 environment in Paris, its environment account,
required permissions, and the DAG/config objects uploaded into its managed DAG bucket.
The exact Composer image is pinned in config/settings.yaml, selected from the image list
available in Paris. The environment includes Airflow and its Google provider; dbt remains
in its existing Cloud Run image, so no dbt packages are installed into Composer.

The DAG reads the shared config from REPOSCOPE_SETTINGS_PATH; Terraform uploads the same
config/settings.yaml to dags/config/settings.yaml in the Composer bucket. No secret values
or service-account keys are uploaded. Composer obtains credentials from its environment
identity, and google_cloud_default uses those credentials.

The schedule remains daily at 08:00 Europe/Paris, including daylight-saving adjustment.
catchup is disabled and max_active_runs/max_active_tasks are both one. Tasks have no
automatic retries because blindly rerunning ingestion starts another observation run.
Each task has a 20-minute execution limit and the DAG run has a 40-minute limit.
The DAG starts paused on first upload so it can be inspected before cutover.

## Inspect and run

From the repository root (the project and region below match shared configuration):

```bash
gcloud composer environments run reposcope-airflow --location=europe-west9 --project=reposcope-ai-516413 dags list-import-errors -- --output=json
gcloud composer environments run reposcope-airflow --location=europe-west9 --project=reposcope-ai-516413 dags list -- --output=json
gcloud composer environments run reposcope-airflow --location=europe-west9 --project=reposcope-ai-516413 dags unpause -- reposcope_pipeline
gcloud composer environments run reposcope-airflow --location=europe-west9 --project=reposcope-ai-516413 dags trigger -- reposcope_pipeline
gcloud composer environments run reposcope-airflow --location=europe-west9 --project=reposcope-ai-516413 dags list-runs -- -d reposcope_pipeline --output=json
```

terraform -chdir=terraform output airflow_url prints the managed Airflow UI URL. Sign in with an account
that has the appropriate GCP/Composer permissions. Do not publish UI credentials or keys.
DAG pause/unpause and manual triggering are runtime Airflow state, not cloud infrastructure.

## Cost and teardown

Composer is billed while idle. Cloud Run, BigQuery, storage, build artifacts and logging
also have usage-based charges. This environment should be removed after the demonstration
when continuous managed orchestration is no longer needed.

Set airflow.enabled=false in config/settings.yaml, review terraform plan, then apply it
to remove Composer, its DAG/config objects and its job invocation bindings. This leaves
the Cloud Run jobs and warehouse available for local/manual execution. Airflow run history
is lost with the environment. Check for any retained managed bucket data and snapshots
before assuming every Composer-related storage charge has stopped. Retain Terraform state
locally and never commit it. The raw landing bucket and warehouse data are not removed by
this Airflow-only switch.

## Verified migration

On 2026-12-01, Composer 3 in Paris provisioned with the pinned default image
composer-3-airflow-2.11.1-build.27. Airflow reported no DAG import errors. The DAG was
unpaused after its metadata registration, and manual run migration_verify_20261201
completed with state success. Task timestamps (UTC) confirmed the dependency:

| Task | Start | End | State |
| --- | --- | --- | --- |
| collect_and_load | 15:22:07 | 15:23:29 | success |
| freshness_and_dbt_build | 15:23:30 | 15:24:27 | success |

The full DAG ran from 15:22:04 to 15:24:28 UTC. The old Cloud Scheduler job was paused
before this test. Following success, its workflow, scheduler, dedicated identities and
invocation bindings were retired through Terraform. API enablement records remain managed
but no old orchestration runtime remains. The daily schedule is owned by Airflow.

The Airflow-triggered dbt build passed all 116 nodes (16 models, 1 snapshot, 99 tests)
with zero errors, warnings or skips. All 15 local Python tests passed after cutover.
