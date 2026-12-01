# RepoScope AI

**Turn GitHub issue activity into tested analytics that you can explore through chat.**

RepoScope AI is a data engineering capstone. It collects public GitHub data, preserves
observations, builds a BigQuery warehouse with dbt, and lets an AI analyst answer questions
using read-only queries and visible supporting results.

## Objective

Understand the issue activity of three Python data tools: [pandas](https://github.com/pandas-dev/pandas),
[Polars](https://github.com/pola-rs/polars) and [Dask](https://github.com/dask/dask).
The project answers questions such as:

- How many observed issues are open or closed in each repository?
- How long did currently closed sampled issues take to close?
- When were the sampled issues created and last closed?
- Which observed open issues have had no update for 30 days?
- Which status, title or milestone changes did our snapshots record?

**Scope matters:** collection covers issues updated within the configured lookback
(default: 30 days). It is an observed sample, not the complete repository backlog.
Closure time is measured from issue creation to its latest closure; it does not prove a
bug was fixed or measure overall maintainer performance.

## What the project does

1. **Collect:** fetch repositories, issues and milestones from GitHub; exclude pull requests
   from issue analytics; validate identifiers, fields, counts and dates.
2. **Preserve and load:** archive each run in Cloud Storage and merge observations into
   BigQuery. Replaying an unchanged run does not insert duplicate observations.
3. **Transform:** use dbt for typed staging views, latest-state curated tables, four
   dimensions, an issue fact table, SCD2 history and five analytical views.
4. **Schedule:** Airflow in Cloud Composer runs collection/loading before freshness checks
   and dbt, daily at **08:00 Europe/Paris**.
5. **Ask:** a private Streamlit app uses Vertex AI to select from five bounded query tools.
   Answers include supporting rows, source refresh dates and query job IDs.

Docker images are built by **Cloud Build**, stored in **Artifact Registry**, and run on
**Cloud Run**. Terraform provisions the infrastructure and permissions. Regional storage
and execution are in **Paris (europe-west9)**; Vertex inference uses the approved **global** endpoint.

## Architecture

![RepoScope AI overview](docs/pipeline.svg)

[Full Docker/GCP architecture](docs/architecture.md) | [Full-size diagram](docs/architecture-full.png) | [Resource inventory](docs/resource-inventory.md)

## Verified results

The results below were verified on **1 December 2026**.

| Check | Result |
| --- | --- |
| End-to-end Airflow run | `final_verify_20261201` succeeded |
| dbt build | 16 models, 1 snapshot and 99 tests passed |
| Source freshness | Three raw sources passed |
| Python tests | 21 passed after the cleanup review |
| AI evaluation | Three live routing/grounding checks passed |
| Cloud analyst identity | BigQuery and Vertex smoke test succeeded |
| Private chat service | Authenticated health request 200; anonymous request 403 |

The warehouse contains **1,131 distinct observed issues** across the collected runs:

| Repository | Observed issues | Open | Closed |
| --- | ---: | ---: | ---: |
| pandas-dev/pandas | 617 | 236 | 381 |
| pola-rs/polars | 488 | 169 | 319 |
| dask/dask | 26 | 25 | 1 |

These are latest observed states, with source refresh at **15:45 UTC on 1 December 2026**.
They describe our collected sample, not the repositories' complete backlogs.

[Detailed verification](docs/verification.md) explains what each check proves.
Screenshots are still to be supplied: [capture guide and exact filenames](docs/screenshots/README.md).

## Try the chat locally

Requires Python 3.12, the gcloud CLI and access to the configured GCP project. From Bash on Windows:

```bash
python -m venv .venv
source .venv/Scripts/activate
python -m pip install -r requirements.txt -r agent/requirements.txt
gcloud auth application-default login
python -m streamlit run app/main.py
```

Open http://localhost:8501. Ask: **"Compare median closure times and include the sample sizes."**
Expand the evidence to inspect the returned warehouse rows and refresh dates.
[Hosted access and demo steps](docs/demo.md) | [Full setup/deployment commands](docs/runbook.md)

## Project structure

| Folder/file | Responsibility |
| --- | --- |
| collect/ | GitHub extraction, local validation and cloud loading |
| transformation/dbt/ | Models, snapshot, analytical views and data tests |
| orchestration/dags/ | Airflow task ordering and schedule |
| agent/ | Model instructions and read-only BigQuery tools |
| app/ | Streamlit chat and evidence display |
| terraform/ | GCP resources, identities and permissions |
| config/ | Shared settings, repositories and image digests |
| scripts/ | Build, dbt, evaluation and diagram entry points |
| tests/ and evaluation/ | Offline unit tests and live AI question cases |
| docs/ | Architecture, runbook, evidence and screenshot guide |
| Dockerfile / cloudbuild.yaml | Three Docker image targets and remote builds |

[File-by-file project guide](docs/project-guide.md) | [Review findings](docs/project-review.md)

## Limits and costs

- Recent-update collection cannot establish a full historical backlog or complete event counts.
- SCD2 history starts with our first observation and can miss changes between runs.
- Replay safety applies to the same run. Different runs intentionally preserve new observations.
  Automatic extraction checkpoints, a distributed loader lock and atomic cross-table promotion
  are not implemented. Avoid overlapping local/manual builds with the scheduled DAG.
- AI routing/grounding checks verify tool use and evidence, not the correctness of every sentence.
- **Composer is billed while idle.** Model calls, storage and other cloud services also have
  usage costs. [Teardown instructions](docs/airflow.md#cost-and-teardown) explain how to remove it.

Raw data, credentials, local environments, Terraform state/plans and generated dbt artifacts
are Git-ignored. Authentication uses ADC or attached workload identities; no exported
service-account key is needed.

## Documentation

- [Runbook](docs/runbook.md): collect, validate, load, build, deploy and tear down.
- [Data model](docs/data_model.md): grains, keys, dimensions and SCD2 semantics.
- [Airflow](docs/airflow.md): DAG behavior, commands and cloud operations.
- [Demo](docs/demo.md): walkthrough, AI questions and submission steps.
- [Screenshots](docs/screenshots/README.md): what to capture and where to save it.
