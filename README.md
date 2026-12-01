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
The landing infrastructure is deployed. dbt, cloud execution, scheduling, and AI are
future milestones.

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
future Cloud Run execution. No key files are needed. Both the bucket and dataset must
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

Current limitations remain: no automatic checkpoints or full-backlog bootstrap, no dbt
models, and no cloud scheduling yet. The local collector still runs separately from loading.

### Verified cloud load

On 2026-12-01, run `20261201T132952Z_4ab6888a` loaded 3 repository observations,
1,127 issue observations, and 158 milestone observations into the Paris raw dataset.
Cloud Storage received 64 source files plus 3 NDJSON load files. A second sequential
execution skipped all 67 unchanged objects and inserted zero additional rows into
all three tables. Warehouse row counts and unique observation keys matched the local
input after both executions. The 12 local tests also passed. Raw data stays out of Git.
