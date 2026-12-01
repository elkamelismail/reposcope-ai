# RepoScope AI

An end-to-end GitHub analytics pipeline with a conversational AI analyst.

## Current milestone: local collection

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
Repeated runs intentionally preserve source history; future warehouse loads must merge by
GitHub issue ID. Automatic checkpoints, warehouse deduplication, and full backlog bootstrap
are not implemented yet. No data or credentials are committed.

The client follows pagination, retries transient server/network failures, and stops on
HTTP 403/429 with retry/reset guidance rather than retrying before the limit resets.

## Planned architecture

GitHub API -> Python ingestion -> Cloud Storage -> BigQuery raw -> dbt curated,
SCD2 snapshots and star schema -> read-only agent tools -> chat interface.
Terraform will provision cloud infrastructure; orchestration will run ingestion before dbt.
Cloud deployment, dbt, scheduling, and AI are future milestones.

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
[the warehouse contract](docs/data_model.md). The collector is still local-only;
cloud upload and idempotent warehouse loading are the next implementation milestone.

Storage and BigQuery usage can incur charges. This milestone creates no always-running
compute. It does not configure a billing budget or spending cap.

For teardown, first set deletion_protection=false through a Terraform apply. Then
remove or export data intentionally before terraform destroy: the bucket refuses
removal while nonempty and the dataset refuses removal while tables remain. Never
commit state or manually remove it to bypass deletion protections.
