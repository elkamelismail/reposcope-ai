# Project guide: where each responsibility lives

Read [the README](../README.md) for the objective and results. This guide explains the source tree without repeating the deployment manual.

## Runtime path

`collect.pipeline` runs in the ingestion image. Airflow waits for it, then starts the transformation image, which runs freshness and dbt. The analyst image hosts Streamlit and the agent; query tools read the analytical views. Terraform owns infrastructure, dbt owns analytical models, and Airflow owns scheduled execution.

## Local-only folders

| Folder | Why it exists | Git policy |
| --- | --- | --- |
| data/ | Raw local runs, AI evaluation output and browser render previews | Ignored; preserve useful collection history |
| .venv/ | Installed Python environment | Ignored; recreate from requirements |
| terraform/.terraform/ | Downloaded providers and initialization data | Ignored |
| transformation/dbt/target/ and logs/ | Compiled SQL, manifests, run summaries and logs | Ignored |
| .git/ | Version history and repository metadata | Git-managed internal directory |

Terraform state and plans are also local/ignored. They are operational records, not cleanup clutter; keep state while its resources exist. Actual reviewed screenshots belong in docs/screenshots/.

## File responsibilities

| File | Purpose |
| --- | --- |
| [.dockerignore](../.dockerignore) | Exclude local/generated/private files from direct Docker builds. |
| [.env.example](../.env.example) | Empty optional GitHub-token template; the app does not load it automatically. |
| [.github/workflows/checks.yml](../.github/workflows/checks.yml) | Run offline Python unit tests on GitHub pushes and pull requests; no cloud credentials. |
| [.gitignore](../.gitignore) | Protect local environments, credentials, data, state and generated artifacts from Git. |
| [Dockerfile](../Dockerfile) | Shared Python base and three runtime image targets: ingestion, transformation and analyst. |
| [README.md](../README.md) | Project objective, pipeline, recorded results and reader entry point. |
| [agent/__init__.py](../agent/__init__.py) | Mark the analyst modules as an importable Python package. |
| [agent/analyst.py](../agent/analyst.py) | Model instructions, history handling, bounded tool-call loop and grounded answer assembly. |
| [agent/requirements.txt](../agent/requirements.txt) | Vertex Gen AI SDK and Streamlit dependencies for the analyst image/local UI. |
| [agent/tools.py](../agent/tools.py) | Five allowlisted SELECT tools; repository/row-limit validation and refresh metadata. |
| [app/main.py](../app/main.py) | Chat UI, conversation state, escaped evidence tables and user-visible errors. |
| [cloudbuild.yaml](../cloudbuild.yaml) | Remote Docker build steps and Artifact Registry image publication. |
| [collect/__init__.py](../collect/__init__.py) | Mark collection code as a Python package for python -m entry points. |
| [collect/cloud_load.py](../collect/cloud_load.py) | Validate, archive and replay-safely merge a saved run into BigQuery through staging tables. |
| [collect/github_client.py](../collect/github_client.py) | Serial HTTP requests, pagination, bounded retries and rate-limit failures. |
| [collect/main.py](../collect/main.py) | CLI extraction and immutable local run creation, including manifest and PR filtering. |
| [collect/pipeline.py](../collect/pipeline.py) | Cloud ingestion entry point: collection, validation, archive and load in one process. |
| [collect/validate.py](../collect/validate.py) | Check local run structure, IDs, counts, dates and relationships without cloud writes. |
| [config/images.yaml](../config/images.yaml) | Generated immutable deployment image references; public metadata, not credentials. |
| [config/repositories.yaml](../config/repositories.yaml) | The three allowed GitHub source repository identifiers. |
| [config/settings.yaml](../config/settings.yaml) | One shared configuration for cloud names, locations, runtime switches, schedule and model. |
| [docs/airflow.md](../docs/airflow.md) | Composer operations, task ordering, historical migration proof and teardown. |
| [docs/architecture-full.mmd](../docs/architecture-full.mmd) | Full deployment architecture; Mermaid topology source. |
| [docs/architecture-full.png](../docs/architecture-full.png) | Full deployment architecture; rendered image for sharing. |
| [docs/architecture-full.svg](../docs/architecture-full.svg) | Full deployment architecture; editable native vector asset. |
| [docs/architecture.md](../docs/architecture.md) | Explanation of build, orchestration, data, query and access flows. |
| [docs/data_model.md](../docs/data_model.md) | Raw contract, fact grain, dimensions, sentinel members and SCD2 limitations. |
| [docs/demo.md](../docs/demo.md) | Presentation flow, private hosted access, live AI evaluation and limitations. |
| [docs/pipeline.mmd](../docs/pipeline.mmd) | Concise presentation architecture; Mermaid topology source. |
| [docs/pipeline.png](../docs/pipeline.png) | Concise presentation architecture; rendered image for sharing. |
| [docs/pipeline.svg](../docs/pipeline.svg) | Concise presentation architecture; editable native vector asset. |
| [docs/project-guide.md](../docs/project-guide.md) | This responsibility map and repository ownership boundaries. |
| [docs/project-review.md](../docs/project-review.md) | Cleanup findings, changes and validation performed during the documentation review. |
| [docs/resource-inventory.md](../docs/resource-inventory.md) | Public resource identifiers from Terraform state and dbt object names; no raw state. |
| [docs/runbook.md](../docs/runbook.md) | Detailed local commands, deployment stages, configuration ownership, costs and teardown. |
| [docs/screenshots/README.md](../docs/screenshots/README.md) | Exact screenshot requirements, filenames, SQL queries and capture instructions. |
| [docs/verification.md](../docs/verification.md) | Dated observed release checks; distinguishes live checks from pending CI/screenshots. |
| [evaluation/questions.yaml](../evaluation/questions.yaml) | Live question cases and expected analytical tools; contains no generated answers. |
| [orchestration/dags/reposcope_pipeline.py](../orchestration/dags/reposcope_pipeline.py) | Daily Airflow DAG linking ingestion success to the transformation job; no catchup. |
| [requirements.txt](../requirements.txt) | Core collection, YAML, Cloud Storage and BigQuery dependencies. |
| [scripts/build_images.py](../scripts/build_images.py) | Allowlist build input, submit Cloud Build and update image digests; --analyst-only supported. |
| [scripts/draw_architecture.py](../scripts/draw_architecture.py) | Generate the concise presentation SVG from native vector shapes. |
| [scripts/draw_full_architecture.py](../scripts/draw_full_architecture.py) | Generate the full deployment SVG using shared settings. |
| [scripts/evaluate_agent.py](../scripts/evaluate_agent.py) | Explicit live AI evaluation command; outputs answers to ignored data/. Safe to import. |
| [scripts/run_dbt.py](../scripts/run_dbt.py) | Read shared configuration and invoke dbt through its Python API using ADC. |
| [scripts/transform_pipeline.py](../scripts/transform_pipeline.py) | Cloud transformation entry point: freshness first, then dbt build; stop on failure. |
| [terraform/.terraform.lock.hcl](../terraform/.terraform.lock.hcl) | Provider version/checksum lock; commit it for reproducible initialization. |
| [terraform/agent.tf](../terraform/agent.tf) | Analyst read/model identity, optional private service and manual smoke-test job. |
| [terraform/airflow.tf](../terraform/airflow.tf) | Composer, its identity, invocation permissions and managed DAG/config uploads. |
| [terraform/bigquery.tf](../terraform/bigquery.tf) | Raw dataset and three partitioned, clustered observation tables. |
| [terraform/build.tf](../terraform/build.tf) | Artifact Registry, build bucket, builder identity and scoped build/storage access. |
| [terraform/iam.tf](../terraform/iam.tf) | Ingestion identity and landing/raw/job permissions. |
| [terraform/orchestration.tf](../terraform/orchestration.tf) | Deploy the two containerized pipeline jobs; scheduling is in the Airflow DAG. |
| [terraform/outputs.tf](../terraform/outputs.tf) | Expose project, region and raw resource names; UI URLs live with their resource definitions. |
| [terraform/providers.tf](../terraform/providers.tf) | Read shared YAML and configure the Google provider, region and common labels. |
| [terraform/schemas/raw_entity.json](../terraform/schemas/raw_entity.json) | Shared BigQuery raw-observation envelope contract used by Terraform and the loader. |
| [terraform/services.tf](../terraform/services.tf) | Manage required project API enablement; retain earlier API enablement without old runtimes. |
| [terraform/storage.tf](../terraform/storage.tf) | Private durable raw landing bucket with guarded deletion. |
| [terraform/transformation.tf](../terraform/transformation.tf) | Five dbt datasets, transformation identity and read/write permissions. |
| [terraform/variables.tf](../terraform/variables.tf) | Terraform settings path and raw-table deletion protection inputs. |
| [terraform/versions.tf](../terraform/versions.tf) | Terraform and Google provider version requirements. |
| [tests/test_agent.py](../tests/test_agent.py) | Offline tool validation, evidence passing and total attempted-call budget checks. |
| [tests/test_cloud_load.py](../tests/test_cloud_load.py) | Offline replay, upload-precondition and observation preparation checks. |
| [tests/test_collect.py](../tests/test_collect.py) | Offline checks for pagination, PR filtering, demo caps and trusted request hosts. |
| [tests/test_orchestration.py](../tests/test_orchestration.py) | Offline failure-ordering and build-context exclusion checks. |
| [tests/test_validate.py](../tests/test_validate.py) | Offline run fixtures covering integrity errors, dates and optional author handling. |
| [transformation/dbt/dbt_project.yml](../transformation/dbt/dbt_project.yml) | dbt model paths, materializations and configured dataset routing. |
| [transformation/dbt/macros/generate_schema_name.sql](../transformation/dbt/macros/generate_schema_name.sql) | Use exact shared dataset names instead of dbt target-prefix naming. |
| [transformation/dbt/macros/observation_key.sql](../transformation/dbt/macros/observation_key.sql) | Stable hash key for one raw observation per run/repository/entity. |
| [transformation/dbt/models/analytics/observed_issue_changes.sql](../transformation/dbt/models/analytics/observed_issue_changes.sql) | One row per tracked snapshot transition after the initial observed issue version. |
| [transformation/dbt/models/analytics/observed_status_summary.sql](../transformation/dbt/models/analytics/observed_status_summary.sql) | One row per repository: latest open/closed counts within observed issue coverage. |
| [transformation/dbt/models/analytics/resolution_metrics.sql](../transformation/dbt/models/analytics/resolution_metrics.sql) | One row per repository: closed sample size and exact median/average lifetime hours to latest closure. |
| [transformation/dbt/models/analytics/stale_issues.sql](../transformation/dbt/models/analytics/stale_issues.sql) | One row per observed open issue with no source update for at least 30 days; coverage is incomplete. |
| [transformation/dbt/models/analytics/weekly_activity.sql](../transformation/dbt/models/analytics/weekly_activity.sql) | One row per repository and Monday-start week: sampled creation and latest closure counts. |
| [transformation/dbt/models/curated/issues.sql](../transformation/dbt/models/curated/issues.sql) | One latest observed row per GitHub issue ID, with repository and sentinel dimension keys. |
| [transformation/dbt/models/curated/milestones.sql](../transformation/dbt/models/curated/milestones.sql) | One latest observed row per GitHub milestone ID. |
| [transformation/dbt/models/curated/repositories.sql](../transformation/dbt/models/curated/repositories.sql) | One latest observed row per GitHub repository ID. |
| [transformation/dbt/models/marts/dim_author.sql](../transformation/dbt/models/marts/dim_author.sql) | Author dimension: one row per observed author ID, plus the -1 unknown member. |
| [transformation/dbt/models/marts/dim_date.sql](../transformation/dbt/models/marts/dim_date.sql) | Calendar dimension: one UTC date per date_key for creation and closure joins. |
| [transformation/dbt/models/marts/dim_milestone.sql](../transformation/dbt/models/marts/dim_milestone.sql) | Milestone dimension: one row per milestone ID, plus the -1 no-milestone member. |
| [transformation/dbt/models/marts/dim_repository.sql](../transformation/dbt/models/marts/dim_repository.sql) | Repository dimension: one row per repository ID, with latest descriptive attributes. |
| [transformation/dbt/models/marts/fct_issues.sql](../transformation/dbt/models/marts/fct_issues.sql) | One issue in its latest observed state; closure date is nullable for open issues. |
| [transformation/dbt/models/schema.yml](../transformation/dbt/models/schema.yml) | Model grains/descriptions and generic key, relationship and enum tests. |
| [transformation/dbt/models/staging/sources.yml](../transformation/dbt/models/staging/sources.yml) | Raw source table references and 24h/48h freshness thresholds. |
| [transformation/dbt/models/staging/stg_issues.sql](../transformation/dbt/models/staging/stg_issues.sql) | One typed issue observation per run; source pull requests were excluded during loading. |
| [transformation/dbt/models/staging/stg_milestones.sql](../transformation/dbt/models/staging/stg_milestones.sql) | One typed milestone observation per run, including open and closed milestones. |
| [transformation/dbt/models/staging/stg_repositories.sql](../transformation/dbt/models/staging/stg_repositories.sql) | One typed repository observation per run; JSON extraction before latest-state selection. |
| [transformation/dbt/profiles.yml](../transformation/dbt/profiles.yml) | Credential-free dbt profile; ADC and environment-based project/location. |
| [transformation/dbt/snapshots/issues_snapshot.sql](../transformation/dbt/snapshots/issues_snapshot.sql) | SCD2 strategy tracking issue state, title and milestone changes. |
| [transformation/dbt/tests/assert_fact_preserves_issue_count.sql](../transformation/dbt/tests/assert_fact_preserves_issue_count.sql) | Fail when the issue fact loses or duplicates curated issues. |
| [transformation/dbt/tests/assert_nonnegative_repository_metrics.sql](../transformation/dbt/tests/assert_nonnegative_repository_metrics.sql) | Fail on negative repository stars or fork counts. |
| [transformation/dbt/tests/assert_raw_observation_uniqueness.sql](../transformation/dbt/tests/assert_raw_observation_uniqueness.sql) | Fail on duplicate raw (run_id, repository, entity_id) observations. |
| [transformation/dbt/tests/assert_snapshot_intervals.sql](../transformation/dbt/tests/assert_snapshot_intervals.sql) | Fail on invalid or overlapping issue version intervals. |
| [transformation/dbt/tests/assert_valid_issue_dates.sql](../transformation/dbt/tests/assert_valid_issue_dates.sql) | Fail on inconsistent issue state/dates, missing titles or negative comments. |
| [transformation/requirements.txt](../transformation/requirements.txt) | Separate dbt Core and BigQuery adapter dependencies. |
