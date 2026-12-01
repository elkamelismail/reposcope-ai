# RepoScope AI

An end-to-end GitHub analytics pipeline with a conversational AI analyst.

## Collection and cloud loading

Configured sources: pandas-dev/pandas, pola-rs/polars, and dask/dask.
Collects repository metadata, issues updated within a chosen window, and milestones.
The issue endpoint also returns pull requests: original responses are preserved, while
separate filtered files contain only issues. No individual comment bodies are fetched.

### Run on Windows PowerShell

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m collect.main --repo pandas-dev/pandas --days 7 --max-pages 2
```

Optional: set GITHUB_TOKEN in your shell for authenticated requests. Do not commit it.
.env.example documents the variable; .env files are not loaded automatically.

Collect all configured repositories without a demo page cap:

```powershell
.\.venv\Scripts\python.exe -m collect.main --days 30
```

Explicit update cutoff:

```powershell
.\.venv\Scripts\python.exe -m collect.main --repo pandas-dev/pandas --since 2026-11-01T00:00:00Z
```

Run checks:

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

### Output and limitations

Each invocation creates a unique folder under data/raw with repository metadata,
numbered raw response pages, filtered issue pages, and a manifest. Runs are labeled
success, partial (page cap reached), or failed. Failed runs must not feed downstream models.
A partial run completes the requested demo but is not a complete extraction.

The cutoff uses issue **updated_at**, not created_at. This is a recent-updates collection,
not the complete repository backlog. Do not calculate total backlog from these files.
Milestones are fetched independently with state=all; a demo cap also applies to them.
Repeated runs intentionally preserve source history; warehouse loads merge observations by run ID, repository, and GitHub entity ID. Automatic checkpoints, warehouse deduplication, and full backlog bootstrap
are not implemented yet. No data or credentials are committed.

The client follows pagination, retries transient server/network failures, and stops on
HTTP 403/429 with retry/reset guidance rather than retrying before the limit resets.

## Planned architecture

GitHub API -> Python ingestion -> Cloud Storage -> BigQuery raw -> dbt curated,
SCD2 snapshots and star schema -> read-only agent tools -> chat interface.
Terraform will provision cloud infrastructure; orchestration will run ingestion before dbt.
The pipeline is deployed to Cloud Run and scheduled through Workflows. Local execution
remains available. The AI analyst and chat interface are future milestones.

## API references

- https://docs.github.com/en/rest/issues/issues#list-repository-issues
- https://docs.github.com/en/rest/issues/milestones#list-milestones
- https://docs.github.com/en/rest/using-the-rest-api/best-practices-for-using-the-rest-api

## Validate a local run

From Bash with the virtual environment activated:

```bash
python -m collect.validate data/raw/20261201T132952Z_4ab6888a
```

Replace the directory with your run. The validator reads local files without changing
raw data or calling GitHub. It prints a JSON report and exits nonzero on validation errors.
Checks cover required issue fields, unique IDs/numbers, states, timestamps, repository and
milestone relationships, raw/filtered consistency, and manifest counts. Missing authors
are warnings because source accounts may be unavailable; missing milestones are optional.
Page-capped runs are flagged as partial even when their collected records pass validation.
Passing validates collected records, not full backlog coverage or historical completeness.

## GCP deployment configuration

`config/settings.yaml` defines project `reposcope-ai-516413` and Paris (`europe-west9`)
for regional resources and BigQuery datasets. Future Terraform and application code
will read this shared configuration; local collection does not yet use GCP.

Use explicit project arguments in gcloud commands because your CLI default may refer
to another project. Terraform will also receive its project from configuration.

Read-only checks on 2026-12-01 confirmed an active project, enabled billing, a working
CLI login and Application Default Credentials, and enabled BigQuery and Cloud Storage
APIs. Google Cloud SDK 593.0.0 and Terraform 1.17.1 were installed. This confirms billing
is linked; it does not report current spend, remaining credits, or budget alerts.
No cloud resources were created by these checks. Cloud Run, Artifact Registry,
Workflows, Scheduler, Secret Manager, and IAM APIs will be handled in the Terraform
setup when needed.

## Terraform: landing infrastructure

Terraform now reads config/settings.yaml to provision a private Paris bucket, a Paris
BigQuery raw dataset, three partitioned tables, and an ingestion service account with
bucket-scoped object access, dataset-scoped editing, and project-level BigQuery job
execution. It also manages the four required APIs. No service-account keys are created.
Existing enabled APIs are retained on destroy. Provider authentication uses local ADC.

From Bash:

```bash
cd terraform
terraform init
terraform fmt -check -recursive
terraform validate
terraform plan -out=landing.tfplan
# Review the plan before applying:
terraform apply landing.tfplan
```

This root targets the configured project regardless of your gcloud default project.
The provider lock file belongs in Git. State, variable values, downloaded providers,
and saved plans stay local and ignored. Keep local state until teardown; do not share
it or run a second independent state against the same resources. Remote state and
cloud execution will be added in later milestones.

Tables retain raw entity payloads as JSON with collection metadata; see
[the warehouse contract](docs/data_model.md). Collection runs locally; the separate cloud loader uploads validated runs and merges
their observations into BigQuery (see below).

Storage and BigQuery usage can incur charges. This milestone creates no always-running
compute. It does not configure a billing budget or spending cap.

For teardown, first set deletion_protection=false through a Terraform apply. Then
remove or export data intentionally before terraform destroy: the bucket refuses
removal while nonempty and the dataset refuses removal while tables remain. Never
commit state or manually remove it to bypass deletion protections.

## Load a validated run into GCP

From the project root in Bash with the venv activated:

```bash
python -m pip install -r requirements.txt
python -m collect.cloud_load data/raw/20261201T132952Z_4ab6888a --dry-run
python -m collect.cloud_load data/raw/20261201T132952Z_4ab6888a
```

The dry run validates and prepares rows locally without cloud requests. Actual loading
uses ADC for your local account; the deployed ingestion service account is reserved for
Cloud Run execution. No key files are needed. Both the bucket and dataset must
match the configured region, and destination schemas must match before upload starts.

Only successful, uncapped, validated runs are accepted. Original files are uploaded to
`runs/<run_id>/raw/`; warehouse envelopes are uploaded as NDJSON to
`runs/<run_id>/load/`. Objects are created with generation preconditions and SHA-256
metadata. Replays skip unchanged objects; differing content at the same path is rejected.
Do not edit or rename a run after uploading it.

BigQuery load jobs read NDJSON from Cloud Storage into short-lived staging tables.
An insert-only MERGE preserves one observation per (run_id, repository, entity_id).
A new run preserves a new observation, even if the source entity did not change.
Staging tables are deleted after use and have a one-day expiry as a cleanup fallback.
Runtime staging tables are transient job artifacts; durable resources remain in Terraform.
Queries have a 100 MB maximum-bytes-billed guard per query; this is not a project budget.

The command checks row counts and unique keys for the run after each merge and prints
newly inserted row counts. Rerun the same command: expected insertion counts are zero.
Execution is sequential; simultaneous loads of the same run are not supported.
The three merges are not a cross-table transaction: if a load fails, rerun the same
unchanged run to complete it. Downstream orchestration must wait for whole-command success.
Cloud Storage operations, stored data, and BigQuery queries may incur usage charges.

Current limitations remain: no automatic checkpoints or full-backlog bootstrap,
and no AI interface yet. Local collection and loading remain separate commands; the cloud ingestion entry point runs both.

### Verified cloud load

On 2026-12-01, run `20261201T132952Z_4ab6888a` loaded 3 repository observations,
1,127 issue observations, and 158 milestone observations into the Paris raw dataset.
Cloud Storage received 64 source files plus 3 NDJSON load files. A second sequential
execution skipped all 67 unchanged objects and inserted zero additional rows into
all three tables. Warehouse row counts and unique observation keys matched the local
input after both executions. The 12 local tests also passed. Raw data stays out of Git.

## dbt transformation layer

Install the transformation dependency separately in the project venv. From the project
root in Bash:

```bash
python -m pip install -r transformation/requirements.txt
python scripts/run_dbt.py debug
python scripts/run_dbt.py source freshness
python scripts/run_dbt.py build
```

The Python runner reads project, region, raw table names, and output dataset names
from config/settings.yaml, then invokes dbt through its Python API. profiles.yml has
only environment references and uses ADC. No credentials are stored in the repository.
Local dbt uses your ADC identity; the transformation service account is prepared for
Cloud Run execution and has raw read access, transformation dataset write access,
and BigQuery job execution permissions. The dbt profile limits each query to 1 GB billed;
this is a per-query guard, not a budget or cap on total project spending.

| Dataset | Contents |
| --- | --- |
| reposcope_staging | Three views extracting typed values from raw JSON |
| reposcope_curated | Latest repository, issue, and milestone tables |
| reposcope_marts | Four dimensions and fct_issues |
| reposcope_snapshots | issues_snapshot tracking status, title, and milestone changes |
| reposcope_analytics | Five business-question views |

Terraform provisions datasets and IAM. dbt manages model tables, views, and snapshot
contents. Generated dbt targets, logs, manifests, compiled SQL, and downloaded packages
are ignored by Git. Run one dbt process at a time for this shared dev target; the schema
macro deliberately uses configured dataset names without per-user prefixes.

### Analytical scope

- observed_status_summary: latest open/closed mix within the collected sample.
- resolution_metrics: exact median/average creation-to-closure hours for currently
  closed issues, including sample size. Closure does not necessarily mean a bug fix.
- weekly_activity: creation dates and latest closure dates for the collected issues;
  not all-repository event counts or a complete history of reopenings.
- stale_issues: observed open issues with no source update for 30 days. The recent-update
  extraction misses older untouched issues, so this view can be empty or incomplete.
- observed_issue_changes: transitions actually seen by dbt snapshots, starting at the
  first snapshot execution. Empty initially; no historical changes are invented.

SCD2 validity timestamps describe when dbt observed a version, not GitHub's exact
change time. The snapshot checks state, title, and milestone_id; changes solely to
comment counts do not create a new tracked version. Intermediate changes between
builds, deleted issues, and changes before observation are not reconstructed.

Tests cover unique/non-null model keys, foreign keys from the fact to every dimension,
state/account-type enums, raw observation uniqueness, dates, numeric ranges, fact row
preservation, and snapshot interval consistency. Source freshness warns after 24 hours
and fails after 48 based on collected_at; this is table-level freshness, not proof that
every repository was recently collected. Missing authors use -1; no milestone uses -1.
A complete issue backlog and daily total-backlog fact remain future work.

### Verified transformation run

On 2026-12-01, Terraform deployed 5 transformation datasets and the dedicated service
account permissions in Paris (13 additions). The final dbt build passed all 16 models,
1 snapshot and 99 data tests, with no failures or skipped nodes. All 3 raw source
freshness checks passed. fct_issues contained 1,127 rows, dim_author contained 700 members
including the unknown sentinel, and issues_snapshot contained 1,127 active versions.
A second snapshot execution against unchanged input created no additional versions.
observed_issue_changes was empty, as expected before observing a tracked transition.
The 12 Python tests and pip dependency checks passed; Terraform reported no drift.

## Cloud execution and daily orchestration

The full runtime is defined in Terraform. Cloud Scheduler invokes Workflows; the
workflow waits for the ingestion Cloud Run job to finish successfully before starting
the transformation job. The latter runs source freshness before dbt build. Any job
failure stops the workflow. Jobs run one task with no automatic task retries and a
15-minute timeout. Workflow connector waits are limited to 20 minutes per job.

```mermaid
flowchart LR
    S[Cloud Scheduler: 08:00 Europe/Paris] --> W[Cloud Workflows]
    W --> I[Cloud Run: collect, validate, upload and merge]
    G[GitHub API] --> I
    I --> B[Cloud Storage raw and NDJSON]
    B --> R[BigQuery raw tables]
    I -->|success| D[Cloud Run: source freshness and dbt build]
    R --> D
    D --> M[Curated, dimensions, fact, snapshot and analytics]
```

config/settings.yaml contains the schedule, time zone, lookback, resource names,
`enabled` deployment switch, and `schedule_paused` switch. The time zone handles Paris
summer/winter time. Only enable the schedule after a successful manual workflow run.
Do not launch overlapping manual runs: the shared dbt target and loader do not have a
distributed concurrency lock. Scheduler invokes the workflow asynchronously; scheduler
HTTP success alone is not proof that the pipeline succeeded. Check workflow status.

### Build and deploy

The two Docker targets use the ingestion and transformation service accounts at runtime.
No user credentials or service-account key files are copied into images. Cloud Run obtains
short-lived credentials through its attached service identity. The build account can write
to the image repository and the separate private build-source/log bucket; it has no raw
warehouse write role. Workflow can invoke the two jobs and read Cloud Run execution state;
the scheduler identity can invoke workflows in this project.

On an initial checkout, set orchestration.enabled=false before the first Terraform apply
so the Artifact Registry repository and build resources can exist before images are built.
This switch is for bootstrap; setting it false on an existing deployment plans removal of
the runtime resources, so review that change carefully.

```bash
# After creating the build resources with Terraform:
python scripts/build_images.py
# Then set orchestration.enabled=true, keeping schedule_paused=true during verification.
cd terraform
terraform plan -out=runtime.tfplan
terraform apply runtime.tfplan
```

The builder copies an explicit source allowlist into a temporary directory, submits that
small context to Cloud Build in Paris, and records the two registry digests in
config/images.yaml. Image references are deployment metadata, not secrets, and belong
in Git. Terraform deploys those immutable digests. Source/data/state/credentials outside
the allowlist are never submitted. Rebuild images after changing source or baked-in config.

Build source archives and logs are stored in the separate private build bucket with a
7-day lifecycle cleanup rule (bucket soft-delete retention can retain deleted objects
longer). Artifact Registry retains images until intentionally cleaned up. Cloud Build,
Cloud Run jobs, Scheduler, Workflows, logs, storage and BigQuery may incur usage charges;
there is no always-running Composer environment. No project spending cap is configured.

### Run and inspect

```bash
gcloud workflows run reposcope-pipeline --location=europe-west9 --project=reposcope-ai-516413
gcloud workflows executions list reposcope-pipeline --location=europe-west9 --project=reposcope-ai-516413
gcloud run jobs executions list --job=reposcope-ingestion --region=europe-west9 --project=reposcope-ai-516413
gcloud run jobs executions list --job=reposcope-transformation --region=europe-west9 --project=reposcope-ai-516413
```

Change schedule_paused in shared config and use Terraform to pause/resume recurring runs.
The deployed collector currently uses the public GitHub API without a token. If its shared
network address hits API limits, the job fails rather than retrying before the reset;
a future GitHub token must be supplied through Secret Manager, never baked into the image.

Cloud ingestion uses an ephemeral working directory, then uploads a complete validated
run and loads it before exiting. New executions have distinct run IDs; they preserve
new observations even if source records did not change. Checkpoint-based incremental
extraction is still future work. A partially failed cloud load may leave raw observations;
downstream dbt runs only after a fully successful ingestion. Raw promotion is not yet a
cross-table transaction, so an operator must investigate failures before manual rebuilds.

### Verified cloud workflow

On 2026-12-01, Cloud Build produced the two images from 44 allowlisted files
(about 50 KiB of submitted source). Workflow execution
`0fce4303-9cb9-40cd-8c87-008fbf67c441` completed successfully in approximately 182 seconds.
Both Cloud Run jobs exited successfully under their dedicated service accounts.
Transformation passed 3 freshness checks and all 116 dbt nodes (16 models, 1 snapshot,
99 tests), with no failures or skipped nodes. The daily scheduler is enabled for
08:00 Europe/Paris. Python orchestration and collector tests also pass (15 tests).

Post-run checks confirmed two collection runs, 1,128 distinct observed issue IDs,
1,128 fact rows and exactly one active snapshot version per issue. The snapshot exposed
5 real tracked transitions across runs. Each run contained 1,127 issue observations;
the union grew by one because the recent-update collection window changes over time.
Scheduler state was ENABLED with cron `0 8 * * *` and time zone Europe/Paris.
Terraform reported no remaining infrastructure changes after enabling the schedule.
