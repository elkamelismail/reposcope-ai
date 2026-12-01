# RepoScope AI

**Turn GitHub issue activity into tested analytics that you can explore through chat.**

RepoScope AI is a data engineering capstone. It collects public GitHub data, preserves
observations, builds a BigQuery warehouse with dbt, and lets an AI analyst answer questions
using read-only queries and visible supporting results.

[Objective](#objective) | [Architecture](#architecture) | [Results](#verified-results) | [Run](#run-the-project) | [Data model](#data-model-and-ai-behavior) | [Screenshots](#execution-screenshots) | [Costs](#limits-security-and-costs)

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

### Pipeline and technologies

![RepoScope AI pipeline](docs/pipeline.png)

[Open full-size pipeline](docs/pipeline.png) | [Vector version](docs/pipeline.svg)

Green arrows show data and query traffic, purple dashed arrows show Airflow task ordering,
and blue arrows show container builds and deployment. Cloud Build builds the three Docker
images remotely; a local Docker daemon is not required. Terraform deploys them by immutable
digest from Artifact Registry. GitHub Actions is configured for source checks; deployments
are started manually through the build script and Terraform.

<details>
<summary>Full architecture and cloud resources</summary>

![Full RepoScope AI architecture](docs/architecture-full.png)

[Open full-size architecture](docs/architecture-full.png) | [Vector version](docs/architecture-full.svg)

The deployment had **59 Terraform-managed resource instances** on 1 December 2026,
including APIs, identities and individual permission bindings:

| Component | What it contains or does |
| --- | --- |
| Cloud Storage | Private landing bucket for raw JSON/load NDJSON; build bucket for source archives and logs |
| BigQuery | Six datasets and three durable raw tables; dbt owns the transformed objects |
| Cloud Composer | Small Composer 3 environment hosting Airflow; its managed bucket holds the DAG and settings |
| Cloud Run | Ingestion, transformation and manual analyst-check jobs; private analyst service |
| Artifact Registry | reposcope repository with ingestion, transformation and analyst images |
| Cloud Build | Remote Docker builds using an explicit source allowlist |
| Vertex AI | Gemini 3.5 Flash Lite via the approved global inference endpoint |
| IAM | Five application service accounts: build, ingestion, transformation, Airflow and analyst |
| Authentication | Local Application Default Credentials; attached workload identities in GCP |
| Cloud Logging | Build, runtime and Airflow/task logs; no custom log sink |
| Terraform | Infrastructure, API enablement, permissions and DAG/config uploads |

The analyst has read access to analytics, marts and snapshots, BigQuery job permission
and Vertex access. It has no dataset write role. Airflow invokes the two pipeline jobs;
ingestion and transformation use separate data permissions. The chat has no public
allUsers invoker binding. Composer internals are Google-managed. Older Workflows and
Scheduler APIs remain enabled, but their old workflow/scheduler runtimes were removed.

Editable diagram sources are docs/pipeline.mmd and docs/architecture-full.mmd. Generate
SVGs with scripts/draw_architecture.py and scripts/draw_full_architecture.py; re-export
the matching PNGs after changes.

</details>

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

<details>
<summary>Verification details and limits of the checks</summary>

- Airflow run final_verify_20261201 succeeded from 15:45:04 to 15:47:53 UTC on 1 December 2026.
- Its dbt summary was PASS=116, WARN=0, ERROR=0, SKIP=0: 16 models, 1 snapshot and 99 tests.
- The cleanup review passed 21 Python tests, dbt parse, pip check and three live AI evaluation cases.
- Updated analyst deployment passed cloud smoke execution reposcope-analyst-check-phnrj;
  the post-deployment Terraform plan reported no changes.
- Build ID: 5095f2ad-e776-4b47-9956-97dd24efb0f3. Deployed digests are in config/images.yaml.
- The issue counts above came from observed_status_summary at 16:13:43 UTC;
  query ID: 2b488d2b-0ca1-4b6d-8af9-f17b43cd7f6e.
- Hosted authentication was tested against the health endpoint. Chat/evidence rendering
  was tested separately with Streamlit's application runner; the cloud smoke job checked
  the deployed identity's BigQuery and Vertex access.
- Live evaluations check tool routing and evidence presence, not every generated sentence.
  Local evaluation output stays in ignored data/agent-evaluation.json.
- GitHub Actions is configured; a successful remote workflow is not claimed before the
  commits are pushed and the workflow runs. The execution screenshots are included below.

These are dated execution results. Consolidating documentation does not represent a new
pipeline run, and offline UI fixtures are not used as screenshot evidence.

</details>

## Run the project

Requires **Python 3.12**, the **gcloud CLI**, and GCP access. Deployment also requires
Terraform. Run commands from the repository root. Examples use Bash on Windows.

```bash
python -m venv .venv
source .venv/Scripts/activate
python -m pip install -r requirements.txt -r agent/requirements.txt
gcloud auth application-default login
python -m streamlit run app/main.py
```

Open http://localhost:8501 and ask: **"Compare median closure times and include sample sizes."**
Expand the evidence to inspect rows, view names, query IDs and refresh dates.

For the private deployed app, use an authenticated gcloud session:

```bash
gcloud run services proxy reposcope-analyst --region=europe-west9 --project=reposcope-ai-516413 --port=8080
```

Open http://localhost:8080. Direct unauthenticated access may return 403. Use the local
Streamlit app if the proxy/browser combination cannot carry its WebSocket session.

<details>
<summary>Collect, validate, load and run dbt</summary>

Optional: export GITHUB_TOKEN in your shell. .env.example is an empty template;
.env files are not loaded automatically. Cloud collection currently uses the public
GitHub API without a token.

```bash
python -m collect.main --days 30
# Use the actual successful run folder printed above:
RUN_DIR="data/raw/<your-successful-run-folder>"
python -m collect.validate "$RUN_DIR"
python -m collect.cloud_load "$RUN_DIR" --dry-run
python -m collect.cloud_load "$RUN_DIR"

python -m pip install -r transformation/requirements.txt
python scripts/run_dbt.py debug
python scripts/run_dbt.py source freshness
python scripts/run_dbt.py build
python -m unittest discover -s tests -v
# Makes live BigQuery/Vertex calls:
python scripts/evaluate_agent.py
```

For a small local collection, add --repo pandas-dev/pandas --days 7 --max-pages 2.
The page cap marks the run partial; only successful, uncapped, validated runs can load.
Validation checks fields, identifiers, counts, dates and milestone relationships.
Missing authors are warnings; absent milestones and empty entity lists are valid.

Each run stores original API responses, filtered issues, metadata and a manifest.
Cloud archives use runs/<run_id>/raw/ and runs/<run_id>/load/. Create-only uploads and
SHA-256 metadata reject conflicting content. Keep uploaded runs unchanged.

Raw rows use run_id, repository, entity_id, collected_at, source_updated_at and the
original JSON payload. collected_at is the UTC collection start, not upload time.
The loader uses temporary staging tables and insert-only MERGE on
(run_id, repository, entity_id). Replaying the same unchanged run inserts no duplicates;
a different run intentionally preserves a new observation. Sequential merges are not
a cross-table transaction. If a local load fails, rerun the same unchanged run.
Temporary tables are cleaned up, with a one-day expiry fallback.

</details>

<details>
<summary>Deploy or update the GCP infrastructure</summary>

Configuration belongs in:

| File | Purpose |
| --- | --- |
| config/settings.yaml | Project, locations, resource names, runtime switches, schedule and model |
| config/repositories.yaml | Source repository allowlist |
| config/images.yaml | Immutable image digests generated by the build script |

For another project, change the project ID and globally unique bucket names, then rebuild
images. Committed digests belong to the current project. Keep the provider lock file in Git;
keep Terraform state locally while resources exist.

For a **fresh deployment only**, set orchestration.enabled=false, airflow.enabled=false
and agent.enabled=false before bootstrapping. On an existing deployment, disabling these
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

For an existing deployment, rebuild affected images, review the plan and apply:

```bash
python scripts/build_images.py
# Or rebuild just the AI app:
# python scripts/build_images.py --analyst-only
terraform -chdir=terraform plan -out=update.tfplan
terraform -chdir=terraform apply update.tfplan
```

The builder uploads an explicit source allowlist, excluding local data, credentials,
Git metadata, state and environments. Shared settings are baked into images; changing
runtime source/settings requires rebuilding the affected image and applying its digest.
Terraform uploads DAG/settings files directly into the Composer bucket.

</details>

<details>
<summary>Operate Airflow and check the deployed analyst</summary>

Airflow runs daily at 08:00 Europe/Paris, with daylight-saving adjustment, catchup disabled
and one active run/task. collect_and_load waits for ingestion; freshness_and_dbt_build
runs only after success. Tasks have no automatic retries, a 20-minute execution limit
and a 40-minute DAG limit. A new DAG starts paused for inspection.

```bash
terraform -chdir=terraform output airflow_url
gcloud composer environments run reposcope-airflow --location=europe-west9 --project=reposcope-ai-516413 dags list-import-errors -- --output=json
gcloud composer environments run reposcope-airflow --location=europe-west9 --project=reposcope-ai-516413 dags unpause -- reposcope_pipeline
gcloud composer environments run reposcope-airflow --location=europe-west9 --project=reposcope-ai-516413 dags trigger -- reposcope_pipeline
gcloud composer environments run reposcope-airflow --location=europe-west9 --project=reposcope-ai-516413 dags list-runs -- -d reposcope_pipeline --output=json
gcloud run jobs execute reposcope-analyst-check --region=europe-west9 --project=reposcope-ai-516413 --wait
```

Wait for a new DAG to register and inspect import errors before unpausing it. The analyst
check is a manual smoke job with no recurring schedule. Avoid overlapping local/manual
warehouse builds with the scheduled DAG.

</details>

## Data model and AI behavior

| BigQuery dataset | Contents |
| --- | --- |
| reposcope_raw | Repository, issue and milestone observation envelopes |
| reposcope_staging | Three typed views extracting raw JSON fields |
| reposcope_curated | Three latest-observed-state tables |
| reposcope_marts | dim_repository, dim_author, dim_milestone, dim_date, fct_issues |
| reposcope_snapshots | issues_snapshot tracking observed state/title/milestone changes |
| reposcope_analytics | Five analytical views used by the AI tools |

The issue fact has one row per issue in its latest observed state. Missing authors and
milestones use -1 sentinel members; open issues have null closure date/time-to-close.
Creation and closure dates join to dim_date. Times are UTC. Curated models choose source
update time, then collection time and run ID as tie-breakers. SAFE_CAST failures become
nulls and required-field tests detect missing core values. BigQuery does not enforce
raw uniqueness; the loader and dbt tests check it.

| Analytical view / AI tool | Question it answers |
| --- | --- |
| observed_status_summary / get_repository_status | Latest observed open/closed mix |
| resolution_metrics / get_resolution_metrics | Median/average closure hours, with sample sizes |
| weekly_activity / get_weekly_activity | Creation and latest closure dates of sampled issues |
| stale_issues / list_stale_issues | Observed open issues without an update for 30 days |
| observed_issue_changes / get_observed_changes | Snapshot-recorded state, title or milestone transitions |

The agent selects from these five tools; it cannot submit arbitrary SQL. Tools reject
unknown repositories/arguments, return at most 100 rows and use parameterized SELECTs.
Every attempted tool call counts toward a six-call limit. Only bounded results are sent
to the model. Issue titles are treated as untrusted data; inspect evidence before relying
on generated conclusions.

The 99 dbt data tests cover keys, relationships, enums, dates/ranges, raw uniqueness,
fact row preservation and snapshot intervals. Three source freshness checks warn after
24 hours and fail after 48 based on collected_at. Freshness is table-level and does not
prove every repository was collected recently. The transformation job runs freshness
before dbt build; source freshness is a separate dbt command.

## Execution screenshots

The following captures document the project on **1 December 2026**.

### Airflow orchestration

The DAG overview shows two successful runs, with both collect_and_load and
freshness_and_dbt_build green. The latest displayed run started at 15:45:04 UTC.

![Airflow DAG overview with two successful runs and both tasks green](docs/screenshots/airflow-run.png)

### dbt source freshness

All three raw sources passed their freshness checks in this local execution.

![dbt freshness results showing PASS for issues, milestones and repositories](docs/screenshots/dbt-freshness.png)

### dbt models and tests

The saved build report records 16 models, 1 snapshot and 99 passing data tests:
PASS=116, WARN=0, ERROR=0, SKIP=0. This is a screenshot of the
[report generated from saved dbt artifacts](docs/screenshots/dbt-build.txt), completed
at 16:35:18 UTC, rather than a terminal capture. The report retains the dbt State
reuse message from the execution log.

![Saved dbt build report showing 116 successful nodes and 99 passing tests](docs/screenshots/dbt-build.png)

### BigQuery analytical results

The query returns 1,131 observed issues across Dask, pandas and Polars, with source
refresh at 15:45:16 UTC. These counts describe the collected sample.

![BigQuery query and observed issue status results for all three repositories](docs/screenshots/warehouse-results.png)

### AI analyst

The chat compares median closure times and includes sample sizes, the source view and
refresh timestamp. The evidence panel is available beneath the answer; it is collapsed
in this capture. Dask's sample contains only one closed issue, so it offers little basis
for comparison.

![RepoScope AI answer comparing median closure times and sample sizes](docs/screenshots/ai-answer.png)

<details>
<summary>Optional additional screenshots</summary>

Save any additional real captures in docs/screenshots/:

| Filename | What to capture |
| --- | --- |
| snapshot-history.png | Two real versions of one issue with dbt_valid_from/dbt_valid_to |
| landing-files.png | Landing bucket run folder showing raw JSON and load NDJSON |
| registry-images.png | Artifact Registry reposcope repository with the three image digests |

Use the actual run/date/count shown in the capture. Hide personal email/payment details,
tokens, keys and unrelated browser tabs. Project and resource names may remain visible.

</details>

<details>
<summary>SQL for the BigQuery and snapshot screenshots</summary>

```sql
SELECT repository, observed_issues, observed_open_issues,
       observed_closed_issues, last_collected_at
FROM `reposcope-ai-516413.reposcope_analytics.observed_status_summary`
ORDER BY repository;
```

Select a real changed issue for the SCD2 screenshot:

```sql
WITH changed AS (
  SELECT issue_id
  FROM `reposcope-ai-516413.reposcope_snapshots.issues_snapshot`
  GROUP BY issue_id
  HAVING COUNT(*) > 1
  ORDER BY issue_id
  LIMIT 1
)
SELECT issue_id, state, title, milestone_id, dbt_valid_from, dbt_valid_to
FROM `reposcope-ai-516413.reposcope_snapshots.issues_snapshot`
WHERE issue_id IN (SELECT issue_id FROM changed)
ORDER BY dbt_valid_from;
```

If no changed issue is returned, label the capture as initial history or wait for a real
source change and the next build. Do not manufacture a source change to obtain an image.

</details>

## Project structure

```text
reposcope-ai/
|-- README.md                 # All project documentation
|-- docs/
|   |-- pipeline.png          # Main pipeline illustration
|   |-- architecture-full.png # Detailed architecture illustration
|   |-- *.svg, *.mmd          # Vector assets and diagram topology
|   `-- screenshots/          # Real execution/result captures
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

Local data/, .venv/, Terraform state/plans/providers and dbt target/logs are operational
artifacts ignored by Git. Preserve useful raw history and keep state while its resources
exist. The source-check workflow lives in .github/workflows/checks.yml.

## Limits, security and costs

- Collection uses issue updated_at within the lookback. It cannot establish the complete
  backlog or historical event counts. GitHub's repository open_issues_count includes PRs.
- Snapshot validity describes observation time, not GitHub's exact change time. History
  starts with our first observation and can miss intermediate changes, deleted issues
  and changes only to comments.
- Closure time uses creation to latest closure. Closing an issue does not prove a fix.
  Weekly views describe sampled creation/latest closure dates; stale-issue results may be
  empty or incomplete because extraction only collects recently updated issues.
- Extraction checkpoints, a distributed loader lock, atomic cross-table promotion,
  a full issue bootstrap and autonomous billing shutdown are not implemented.
- Raw data, credentials, .env files, private keys, local environments, Terraform state/plans
  and generated dbt artifacts stay outside Git and builds. Authentication is keyless.
- Query guards limit billed bytes to 100 MB per loader/tool query and 1 GB per dbt query.
  These are per-query guards, not a project spending cap. No billing budget is configured.
- **Composer is billed while idle.** Vertex, Cloud Build, Artifact Registry, Cloud Run,
  BigQuery, storage and logs also have usage costs. Build source/log files have a seven-day
  cleanup lifecycle, subject to bucket soft-delete retention; images remain until removed.

<details>
<summary>Remove unused cloud resources</summary>

To stop Composer after the demonstration, set airflow.enabled=false, review the Terraform
plan and apply it. This removes the environment, DAG/config objects and job invocation
bindings, retaining Cloud Run jobs, landing data and the warehouse. Airflow run history
is lost. Check retained managed bucket data/snapshots for residual storage costs.

orchestration.enabled controls the two pipeline jobs; agent.enabled controls the chat
service and manual smoke job. Disabling runtimes can leave identities, build/storage
resources and datasets. Always review the actual plan.

For full teardown, intentionally export/remove data, disable raw-table deletion protection
through a reviewed Terraform apply, then review terraform destroy. The landing bucket
refuses deletion while nonempty. Keep Terraform state until resource teardown completes.

</details>
