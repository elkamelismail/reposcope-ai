# Runbook: setup, execution and deployment

This guide contains operational detail. Start with the [project overview](../README.md)
for the objective, pipeline and results. Run commands from the repository root unless stated.

For a different GCP project, configure your own project ID, globally unique bucket names,
source repositories and image references. The committed image digests belong to the current
project; rebuild and regenerate them before deploying into another project.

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
# Set this to the actual successful run folder printed by collection:
RUN_DIR="data/raw/<your-successful-run-folder>"
python -m collect.validate "$RUN_DIR"
python -m collect.cloud_load "$RUN_DIR" --dry-run
python -m collect.cloud_load "$RUN_DIR"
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
[the data model](data_model.md) for the raw contract and star schema.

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

For a fresh deployment, first set orchestration.enabled=false, airflow.enabled=false and agent.enabled=false
in shared configuration so build resources can exist before runtime images. Only use this
bootstrap procedure on a new deployment: disabling these switches on an existing deployment
plans removal of the corresponding runtime resources.

```bash
terraform -chdir=terraform init
terraform -chdir=terraform plan -out=bootstrap.tfplan
terraform -chdir=terraform apply bootstrap.tfplan
python scripts/build_images.py
# Set orchestration.enabled=true, airflow.enabled=true and agent.enabled=true, then:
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
[the Airflow guide](airflow.md) for commands, permissions, and troubleshooting.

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


## Run the AI interface locally

```bash
python -m pip install -r agent/requirements.txt
python -m streamlit run app/main.py
```

Open http://localhost:8501. For authenticated hosted access and live evaluation, use
[the demo guide](demo.md). Build only the analyst image with
`python scripts/build_images.py --analyst-only`, then review/apply the Terraform plan.

## Configuration ownership

| File | Purpose |
| --- | --- |
| config/settings.yaml | GCP locations/names, collection scope, schedule and model |
| config/repositories.yaml | Source repository allowlist |
| config/images.yaml | Immutable image digests generated by the image builder |
| .env.example | Empty optional GitHub token template; not auto-loaded |

`orchestration.enabled` controls the two pipeline jobs. `airflow.enabled` controls Composer
and its uploaded DAG/config objects. `agent.enabled` controls the analyst service and
manual smoke-test job. The identities/build/storage datasets can remain when runtimes are
disabled. Review the plan before changing these switches on an existing deployment.

Shared configuration is copied into container images. Changes to job source or the settings
it consumes require rebuilding the affected image and applying its new digest. DAG/config
uploads are managed directly by Terraform. Historical dbt build results remain in
[verification.md](verification.md); changing descriptions alone does not require rerunning
warehouse transformations.
