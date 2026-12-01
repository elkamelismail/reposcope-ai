# RepoScope AI

An end-to-end GitHub analytics pipeline with Apache Airflow orchestration, dbt models,
and a conversational AI analyst.

## Sources and scope

We monitor pandas-dev/pandas, pola-rs/polars, and dask/dask through GitHub's REST API.
They share a data-processing theme and expose changing issues and repository metadata.
Collection includes repository information, issues updated within the configured lookback,
and milestones. Pull requests returned by the issues endpoint are retained in original
response archives but excluded from the issue warehouse table. We collect comment counts,
not individual comment bodies.

The current extraction is a recent-updates sample, not the complete issue backlog.
Never present sample open-issue counts as a repository's total backlog or its open/closed
split as a resolution rate. A full bootstrap and incremental checkpoints remain future work.

## Architecture

```mermaid
flowchart TD
    A[Cloud Composer: Airflow DAG, 08:00 Europe/Paris] --> I[Cloud Run: collect, validate, upload and merge]
    G[GitHub REST API] --> I
    I --> B[Cloud Storage: raw files and load NDJSON]
    B --> R[BigQuery raw tables]
    I -->|success| T[Cloud Run: source freshness then dbt build]
    R --> T
    T --> C[Curated tables]
    C --> M[Dimensions, issue fact and analytical views]
    C --> H[SCD2 issue snapshot]
    H --> M
```

Terraform provisions cloud infrastructure in project reposcope-ai-516413, with regional
resources in Paris (europe-west9). dbt manages model tables, views and snapshots within
Terraform-provisioned datasets. Configuration and names come from config/settings.yaml;
config/repositories.yaml defines the source repositories. The AI layer uses Vertex AI with five bounded read-only tools; inference uses the approved global endpoint.

## Repository layout

```text
collect/                    Python collection, validation and cloud loading
config/                     Shared configuration and immutable image references
terraform/                  Cloud resources, IAM and Composer DAG/config upload
transformation/dbt/         Staging, curated, marts, analytics, snapshots and tests
orchestration/dags/          Airflow DAG
scripts/                    Image builds, dbt runner and transformation entry point
tests/                      Python tests
docs/                       Data model and Airflow operations
Dockerfile / cloudbuild.yaml Two pipeline images built through Cloud Build
```

## Local setup

Python 3.12 is used locally and in the pipeline images. From Bash on Windows:

```bash
python -m venv .venv
source .venv/Scripts/activate
python -m pip install -r requirements.txt
# Install when running dbt locally:
python -m pip install -r transformation/requirements.txt
```

Optional: export GITHUB_TOKEN in your shell for authenticated collection. .env.example
contains only the variable name; .env files are not loaded automatically. Never commit tokens.
Cloud jobs currently use the public GitHub API without a token. If shared network rate
limits become a problem, supply a future token through Secret Manager rather than images.

For local cloud access, use Application Default Credentials:

```bash
gcloud auth application-default login
```

No service-account key files are required. Local tools use your ADC identity; deployed
jobs use their attached service accounts. Project arguments/configuration explicitly target
RepoScope even if the global gcloud default points to another project.

## Collect, validate and load

```bash
# Small local demo; the page cap marks it partial:
python -m collect.main --repo pandas-dev/pandas --days 7 --max-pages 2
# All configured repositories, without a cap:
python -m collect.main --days 30
# Replace the run directory below with your own:
python -m collect.validate data/raw/20261201T132952Z_4ab6888a
python -m collect.cloud_load data/raw/20261201T132952Z_4ab6888a --dry-run
python -m collect.cloud_load data/raw/20261201T132952Z_4ab6888a
```

Each collection creates a unique run folder with metadata, original response pages,
filtered issue pages and a manifest. Validation checks required fields, unique identifiers,
state/date/range rules, source/filter consistency, counts and milestone relationships.
Missing authors are warnings; an absent milestone is valid. Partial or failed runs cannot
be loaded into the warehouse. The cutoff is issue updated_at, not created_at.

Cloud loading archives files under runs/<run_id>/raw/ and warehouse-ready envelopes under
runs/<run_id>/load/. Create-only uploads and SHA-256 metadata protect unchanged objects;
conflicting content at an existing path is rejected. Do not edit or rename uploaded runs.

BigQuery load jobs read NDJSON into short-lived staging tables, then insert-only MERGE
on (run_id, repository, entity_id). Replaying the same unchanged run inserts no additional
observations. Different runs preserve new observations even when entities are unchanged.
Staging tables are cleaned up and expire after one day if cleanup fails. Each loader query
has a 100 MB maximum-bytes-billed guard; this is not a project budget.

The three merges are sequential, not a cross-table transaction. If a local load fails,
rerun the same unchanged run. Cloud ingestion uses ephemeral local files and archives them
before loading; investigate partial failures before manually running dbt. Airflow starts
transformation only after successful ingestion.

## dbt models and tests

```bash
python scripts/run_dbt.py debug
python scripts/run_dbt.py source freshness
python scripts/run_dbt.py build
python -m unittest discover -s tests -v
```

The runner supplies config values to dbt and invokes its Python API. profiles.yml contains
only environment references and ADC authentication, with a 1 GB per-query billing guard.
The shared development target uses exact configured dataset names; run one local dbt
process at a time and do not overlap local/manual builds with the scheduled DAG.

| Dataset | Contents |
| --- | --- |
| reposcope_raw | Original repository, issue and milestone observation envelopes |
| reposcope_staging | Three views extracting typed values from raw JSON |
| reposcope_curated | Latest repository, issue and milestone tables |
| reposcope_marts | dim_repository, dim_author, dim_milestone, dim_date, fct_issues |
| reposcope_snapshots | issues_snapshot tracking state, title and milestone changes |
| reposcope_analytics | Five business-question views |

fct_issues has one row per issue in its latest observed state. Missing authors and absent
milestones use -1 sentinel members; open issues have null closure date and time-to-close.
The date dimension supports creation and closure date relationships. See
[the data model](docs/data_model.md) for the raw contract and star schema.

Analytical views answer these questions within observed coverage:

- observed_status_summary: What is the latest open/closed mix in the collected sample?
- resolution_metrics: How long did currently closed sampled issues take to close?
  Exact median/average hours and sample sizes are included; closure does not mean a fix.
- weekly_activity: When were sampled issues created and last closed? Counts are incomplete
  for all-repository activity and do not reconstruct every reopen/close event.
- stale_issues: Which observed open issues have had no source update for 30 days?
  Recent-updates extraction omits many untouched issues, so results may be empty/incomplete.
- observed_issue_changes: Which state/title/milestone transitions did snapshots observe?

Snapshots start with the first dbt observation. Validity timestamps describe observation
time, not GitHub's exact change time. Changes only to comments do not create tracked
versions. Deleted issues and intermediate changes between builds are not reconstructed.

The 99 dbt data tests check unique/non-null keys, fact-to-dimension relationships, enums,
raw observation uniqueness, dates/ranges, fact row preservation and snapshot intervals.
Three source freshness checks warn after 24 hours and fail after 48 based on collected_at.
Freshness is table-level and does not prove each repository was collected recently.

## Deploy and operate

Terraform configuration, images and the deployment procedure are versioned. Review plans
before applying; state, variable values, provider downloads and saved plans remain local.
The provider lock file belongs in Git. Keep Terraform state until teardown; do not create
independent states managing the same resources.

For a fresh deployment, first set orchestration.enabled=false and airflow.enabled=false
in shared configuration so build resources can exist before runtime images. Only use this
bootstrap procedure on a new deployment: disabling these switches on an existing deployment
plans removal of the corresponding runtime resources.

```bash
terraform -chdir=terraform init
terraform -chdir=terraform plan -out=bootstrap.tfplan
terraform -chdir=terraform apply bootstrap.tfplan
python scripts/build_images.py
# Set orchestration.enabled=true and airflow.enabled=true, then:
terraform -chdir=terraform plan -out=runtime.tfplan
terraform -chdir=terraform apply runtime.tfplan
```

The image builder submits an explicit allowlist to Cloud Build in Paris. It excludes local
data, credentials, state, Git metadata and virtual environments, then records registry image
digests in config/images.yaml. Those image references are deployment metadata, not secrets.
Rebuild after changing job source or baked-in collection/warehouse configuration.

Composer hosts the Airflow scheduler and UI. The DAG runs daily at 08:00 Europe/Paris,
with catchup disabled and at most one active run/task. It waits for collect_and_load to
succeed before freshness_and_dbt_build. Tasks have no automatic retries and a 20-minute
execution limit. The DAG starts paused on first upload; wait for its database registration,
check imports and unpause before triggering a verification run. See
[the Airflow guide](docs/airflow.md) for commands, permissions, and troubleshooting.

```bash
terraform -chdir=terraform output airflow_url
```

## Security, cost and teardown

No secrets, .env files, private keys, raw data, Terraform state/plans, virtual environments,
or generated dbt artifacts belong in Git or the build context. Staged source is checked
before commits. The storage buckets block public access. Ingestion and transformation
have separate workload identities; Composer has its own orchestration identity.

Composer is billed continuously, including while idle. Remove it after the demonstration
when it is no longer needed: set airflow.enabled=false, review the plan and apply. This
removes Composer and its DAG objects while retaining the warehouse, landing bucket and
Cloud Run jobs. Check retained managed bucket data/snapshots for residual storage costs.

Cloud Build, Artifact Registry, Cloud Run, BigQuery, storage and logs may incur usage
charges. Build source/log files have a 7-day lifecycle cleanup rule, subject to bucket
soft-delete retention. Images remain until intentionally removed. No spending cap or
billing budget is configured.

BigQuery raw tables have deletion protection; the landing bucket refuses deletion while
nonempty. For a full teardown, export/remove data intentionally, disable table deletion
protection through Terraform apply, then review terraform destroy. Do not delete state
or bypass protections to hide resources.

## API references

- https://docs.github.com/en/rest/issues/issues#list-repository-issues
- https://docs.github.com/en/rest/issues/milestones#list-milestones
- https://airflow.apache.org/docs/apache-airflow-providers-google/stable/operators/cloud/cloud_run.html
- https://docs.cloud.google.com/composer/docs/composer-3/terraform-create-environments

## Verified Airflow run

On 2026-12-01, migration_verify_20261201 completed successfully in Composer. Both DAG
tasks succeeded in order, and no import errors were reported. The previous Workflows
and Cloud Scheduler runtime was retired after verification. Airflow owns the daily
08:00 Europe/Paris schedule. See docs/airflow.md for the task timestamps and operations.

## Pipeline schema

![RepoScope AI pipeline](docs/pipeline.svg)

Editable diagram source: [pipeline.mmd](docs/pipeline.mmd).

## AI analyst and final demonstration

```bash
python -m pip install -r agent/requirements.txt
python -m streamlit run app/main.py
python scripts/evaluate_agent.py
```

See [the demo guide](docs/demo.md) for private hosted access, grounded question examples,
verification commands, known limitations and the instructor submission checklist.
Vertex model inference is global; warehouse, storage and cloud runtimes stay in Paris.
Model calls are billed separately. The UI shows supporting rows, source refresh dates and
query job identifiers. No API keys or service-account key files are required.

Final observed validation results: [verification.md](docs/verification.md).

The presentation SVG can be regenerated with `python scripts/draw_architecture.py`.

## Full deployment architecture

![Complete deployment architecture](docs/architecture-full.svg)

[Architecture explanation](docs/architecture.md) | [Full-size PNG](docs/architecture-full.png) | [Resource inventory](docs/resource-inventory.md)

This expands the overview to show Docker, Cloud Build, Artifact Registry, Composer,
all Cloud Run workloads, storage buckets, every BigQuery dataset, identities and APIs.
