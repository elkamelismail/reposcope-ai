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
