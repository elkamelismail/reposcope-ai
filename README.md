# RepoScope AI

**Explore GitHub issue activity through a tested data pipeline and an AI analyst.**

RepoScope AI collects public data from [pandas](https://github.com/pandas-dev/pandas),
[Polars](https://github.com/pola-rs/polars) and [Dask](https://github.com/dask/dask),
builds an analytical warehouse in BigQuery, and answers questions through a Streamlit
chat powered by Vertex AI.

[Overview](#overview) | [Architecture](#architecture) | [Results](#results) | [Quick start](#quick-start) | [Data model](#data-model) | [Screenshots](#screenshots) | [Project structure](#project-structure)

## Overview

The project connects data engineering and AI in one workflow:

1. **Collect** repository, issue and milestone data through the GitHub REST API.
2. **Validate and preserve** each collection run in Cloud Storage, excluding pull requests
   from issue analytics.
3. **Load** observations into BigQuery with replay-safe loading for unchanged runs.
4. **Transform and test** the data with dbt: typed views, curated tables, a star schema,
   issue history and analytical views.
5. **Schedule** the pipeline with Apache Airflow on Cloud Composer, daily at
   **08:00 Europe/Paris**.
6. **Explore** the warehouse through an AI analyst that uses read-only query tools and
   returns supporting results, refresh timestamps and query IDs.

Example questions:

- How many observed issues are open or closed in each repository?
- What are the median closure times and sample sizes?
- When were the sampled issues created and last closed?
- Which state, title or milestone changes were recorded between observations?

Collection covers issues updated within a configurable lookback, **30 days by default**.
Metrics describe the collected sample. Closure time measures creation to latest closure;
snapshot history records changes observed by the pipeline.

## Architecture

![RepoScope AI pipeline and technology stack](docs/pipeline.png)

[Full-size pipeline](docs/pipeline.png) | [Vector version](docs/pipeline.svg)

Airflow runs ingestion first, waits for success, then starts freshness checks and dbt.
The AI application reads the resulting analytical views. Storage and cloud runtimes use
**Paris (europe-west9)**; Vertex AI inference uses the **global endpoint**.

| Technology | Role |
| --- | --- |
| Python 3.12 / GitHub REST API | Extraction, validation and cloud loading |
| Cloud Storage | Raw archives and load-ready NDJSON files, organized by run |
| BigQuery / SQL | Observation history and analytical warehouse |
| dbt Core / dbt-bigquery | Models, SCD2 snapshots, freshness checks and data tests |
| Apache Airflow / Cloud Composer | Scheduling and task dependencies |
| Docker / Cloud Build | Remote builds of ingestion, transformation and analyst images |
| Artifact Registry / Cloud Run | Container storage and execution |
| Vertex AI / Gemini 3.5 Flash Lite | Tool selection and natural-language answers |
| Streamlit | Chat interface and query evidence display |
| Terraform / IAM | Infrastructure and separate workload identities |
| Cloud Logging | Build, job and application logs |
| Git / GitHub Actions | Version control and automated source checks |

<details>
<summary>Full architecture and deployment flow</summary>

![Complete RepoScope AI deployment architecture](docs/architecture-full.png)

[Full-size architecture](docs/architecture-full.png) | [Vector version](docs/architecture-full.svg)

Cloud Build packages an explicit set of source files, builds three Docker images and
publishes them to Artifact Registry. Terraform deploys immutable image digests to the
Cloud Run ingestion/transformation jobs, private analyst service and manual analyst-check
job. Composer stores the Airflow DAG and shared settings in its managed bucket.

Five service accounts separate build, ingestion, transformation, orchestration and analyst
permissions. Local tools use Application Default Credentials; cloud runtimes use attached
workload identities. The analyst has read access to its warehouse datasets and permission
to invoke Vertex AI. The hosted chat requires IAM authentication.

</details>

## Results

The deployment and checks below were verified on **1 December 2026**.

| Check | Recorded result |
| --- | --- |
| Airflow pipeline | final_verify_20261201 succeeded |
| dbt build | 16 models, 1 snapshot and 99 data tests passed |
| Source freshness | All three raw sources passed |
| Python unit tests | 21 passed |
| Live AI evaluation | Three tool-routing and evidence checks passed |
| Cloud analyst smoke test | BigQuery and Vertex access succeeded |
| Hosted authentication | Authenticated health request 200; anonymous request 403 |

The warehouse contained **1,131 distinct observed issues** with source refresh at
**15:45 UTC on 1 December 2026**:

| Repository | Observed issues | Open | Closed |
| --- | ---: | ---: | ---: |
| pandas-dev/pandas | 617 | 236 | 381 |
| pola-rs/polars | 488 | 169 | 319 |
| dask/dask | 26 | 25 | 1 |

The screenshots below show the pipeline, warehouse, history and AI answer from this demo.
These counts represent collected observations rather than complete repository backlogs.

## Quick start

Requires **Python 3.12**, the **gcloud CLI**, and access to a deployed RepoScope warehouse.
The chat runs locally and queries the GCP project configured in config/settings.yaml.

```bash
git clone https://github.com/elkamelismail/reposcope-ai.git
cd reposcope-ai
python -m venv .venv
# Windows Git Bash:
source .venv/Scripts/activate
# Linux/macOS: source .venv/bin/activate
python -m pip install -r requirements.txt -r agent/requirements.txt
gcloud auth application-default login
python -m streamlit run app/main.py
```

Open **http://localhost:8501** and ask:

> Compare median closure times across the three repositories and include sample sizes.

Expand the evidence panel to inspect returned rows, source refresh timestamps and query IDs.
For your own deployment, configure your project and deploy the infrastructure as described below.

<details>
<summary>Collect data, load the warehouse and run checks</summary>

Run commands from the repository root with the virtual environment activated.
Optional authenticated collection uses GITHUB_TOKEN exported in your shell;
.env.example provides the variable name, and .env files are not loaded automatically.

```bash
python -m collect.main --days 30
# Set this to the successful run folder printed by collection:
RUN_DIR="data/raw/<your-successful-run-folder>"
python -m collect.validate "$RUN_DIR"
python -m collect.cloud_load "$RUN_DIR" --dry-run
python -m collect.cloud_load "$RUN_DIR"

python -m pip install -r transformation/requirements.txt
python scripts/run_dbt.py source freshness
python scripts/run_dbt.py build
python -m unittest discover -s tests -v
# Live BigQuery and Vertex evaluation:
python scripts/evaluate_agent.py
```

Only successful, uncapped, validated runs load into the warehouse. Each run preserves
original API responses, filtered issues, metadata and a manifest. Cloud Storage separates
runs/<run_id>/raw/ archives from runs/<run_id>/load/ files.

Raw observations are keyed by (run_id, repository, entity_id). Temporary staging tables
and an insert-only MERGE prevent duplicate inserts when replaying the same unchanged run.
A different run preserves a new observation. Keep uploaded run contents unchanged;
if a local load fails, rerun that saved run. Run warehouse builds sequentially.

</details>

<details>
<summary>Deploy or update the GCP infrastructure</summary>

Deployment requires Terraform and a billing-enabled GCP project. Set your project ID,
locations and globally unique bucket names in config/settings.yaml. Configure sources in
config/repositories.yaml. The build script generates immutable references in config/images.yaml;
rebuild these images for your own project.

For a **fresh deployment**, set orchestration.enabled=false, airflow.enabled=false and
agent.enabled=false before bootstrapping. On an existing deployment, disabling these
switches plans removal of the corresponding runtimes.

```bash
terraform -chdir=terraform init
terraform -chdir=terraform plan -out=bootstrap.tfplan
terraform -chdir=terraform apply bootstrap.tfplan
python scripts/build_images.py
# Set orchestration.enabled=true, airflow.enabled=true and agent.enabled=true:
terraform -chdir=terraform plan -out=runtime.tfplan
terraform -chdir=terraform apply runtime.tfplan
```

Update an existing deployment by rebuilding the affected images and applying a reviewed plan:

```bash
python scripts/build_images.py
# For analyst changes only: python scripts/build_images.py --analyst-only
terraform -chdir=terraform plan -out=update.tfplan
terraform -chdir=terraform apply update.tfplan
```

Shared settings are copied into images, so runtime source/configuration changes require
rebuilding the affected image. Terraform manages DAG/settings uploads directly.
Cloud Build performs Docker builds remotely; a local Docker daemon is not required.
Keep Terraform state locally while its resources exist.

</details>

<details>
<summary>Access Airflow and the hosted analyst</summary>

The DAG uses one active run/task, waits for each Cloud Run job and starts transformation
after successful ingestion. A new DAG starts paused for inspection.

```bash
terraform -chdir=terraform output airflow_url
gcloud composer environments run reposcope-airflow --location=europe-west9 --project=reposcope-ai-516413 dags list-import-errors -- --output=json
gcloud composer environments run reposcope-airflow --location=europe-west9 --project=reposcope-ai-516413 dags unpause -- reposcope_pipeline
gcloud composer environments run reposcope-airflow --location=europe-west9 --project=reposcope-ai-516413 dags trigger -- reposcope_pipeline
```

Use your authenticated gcloud session to access the private deployed chat:

```bash
gcloud run services proxy reposcope-analyst --region=europe-west9 --project=reposcope-ai-516413 --port=8080
```

Open http://localhost:8080. The local Streamlit command is also available.
Run the deployed analyst's BigQuery/Vertex smoke check with:

```bash
gcloud run jobs execute reposcope-analyst-check --region=europe-west9 --project=reposcope-ai-516413 --wait
```

Replace project/resource names when using your own deployment.

</details>

## Data model

| BigQuery dataset | Contents |
| --- | --- |
| reposcope_raw | Repository, issue and milestone observation envelopes |
| reposcope_staging | Three typed views extracting raw JSON fields |
| reposcope_curated | Three latest-observed-state tables |
| reposcope_marts | dim_repository, dim_author, dim_milestone, dim_date and fct_issues |
| reposcope_snapshots | SCD2 history of observed issue state, title and milestone changes |
| reposcope_analytics | Five analytical views used by the AI tools |

The issue fact contains one row per issue in its latest observed state. Missing authors
and milestones use sentinel dimension members. Creation and closure dates join to dim_date;
open issues have null closure date and time-to-close. Timestamps use UTC.

| Analytical view | AI tool | Purpose |
| --- | --- | --- |
| observed_status_summary | get_repository_status | Latest observed open/closed counts |
| resolution_metrics | get_resolution_metrics | Median/average closure hours and sample sizes |
| weekly_activity | get_weekly_activity | Sampled issue creation and latest closure dates |
| stale_issues | list_stale_issues | Observed open issues with no update for 30 days |
| observed_issue_changes | get_observed_changes | Snapshot-recorded issue transitions |

The agent uses these five parameterized, read-only tools, with up to 100 rows per tool
and six attempted calls per question. Supporting results include view names, query IDs
and refresh timestamps. Stale-issue results reflect the recent-update collection scope.

The 99 dbt data tests cover keys, relationships, valid states, dates, raw uniqueness,
fact row preservation and snapshot intervals. Three source freshness checks run before
dbt build, warning after 24 hours and failing after 48 based on collection timestamps.

## Screenshots

Execution and result captures from **1 December 2026**.

### Airflow orchestration

Two successful runs, with collection/loading followed by freshness checks and dbt.

![Airflow DAG overview with two successful runs and both tasks green](docs/screenshots/airflow-run.png)

### dbt validation

All three raw sources passed freshness checks. The build report records
**PASS=116, WARN=0, ERROR=0, SKIP=0**, including 99 passing data tests.
The [plain-text report](docs/screenshots/dbt-build.txt) was exported from saved dbt artifacts.

![dbt freshness results showing PASS for issues, milestones and repositories](docs/screenshots/dbt-freshness.png)

![Saved dbt build report showing 116 successful nodes and 99 passing tests](docs/screenshots/dbt-build.png)

### Docker images in Artifact Registry

The Paris repository contains analyst, ingestion and transformation images.

![Artifact Registry overview showing the reposcope Docker repository in Paris](docs/screenshots/registry-repository.png)

![Artifact Registry image list showing analyst, ingestion and transformation](docs/screenshots/registry-images.png)

### Cloud Storage landing files

Raw archives and three load-ready NDJSON files are preserved by collection run.

![Private Paris landing bucket with raw repository folders and three NDJSON load files](docs/screenshots/landing-files.png)

### BigQuery analytics

Observed issue counts and refresh timestamps for all three repositories.

![BigQuery query and observed issue status results for all three repositories](docs/screenshots/warehouse-results.png)

### SCD2 issue history

Two observed versions of the same issue show an open-to-closed transition. The previous
version's end time matches the new version's start time; a null dbt_valid_to marks the
current version. Validity timestamps describe when the pipeline observed each version.

![BigQuery SCD2 history showing open and closed versions of the same issue](docs/screenshots/snapshot-history.png)

### AI analyst

An answer comparing median closure times, with sample sizes, source view and refresh time.

![RepoScope AI answer comparing median closure times and sample sizes](docs/screenshots/ai-answer.png)

## Project structure

```text
reposcope-ai/
|-- README.md                 # Project documentation
|-- docs/                     # Pipeline, architecture and execution screenshots
|-- collect/                  # Extraction, validation and cloud loading
|-- transformation/dbt/       # Models, snapshot and data tests
|-- orchestration/dags/       # Airflow schedule and task ordering
|-- agent/                    # Model instructions and BigQuery tools
|-- app/                      # Streamlit chat and evidence display
|-- terraform/                # GCP resources and permissions
|-- config/                   # Shared settings, sources and image digests
|-- scripts/                  # Builds, dbt, evaluation and diagram generation
|-- tests/                    # Offline Python tests
|-- evaluation/               # Live AI question cases
|-- Dockerfile                # Ingestion, transformation and analyst targets
`-- cloudbuild.yaml           # Remote Docker build steps
```

Local data, credentials, virtual environments, Terraform state/plans and generated dbt
artifacts are excluded from Git. Source checks are defined in .github/workflows/checks.yml.
