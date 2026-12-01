# Demo and acceptance guide

1. Open Composer with `terraform -chdir=terraform output airflow_url`. Show the green
   final_verify_20261201 DAG run and its sequential task timestamps. Capture the UI
   screenshot for the instructor submission; do not include credentials in the screenshot.
2. Show the original JSON history in the private landing bucket and raw observations
   in BigQuery. Demonstrate that replaying an unchanged run inserts zero duplicates.
3. Run `python scripts/run_dbt.py source freshness` and `python scripts/run_dbt.py build`.
   Show four dimensions, fct_issues, snapshot versions and five business-question views.
4. Install `python -m pip install -r agent/requirements.txt` and start the local chat:
   `python -m streamlit run app/main.py`. Open http://localhost:8501.
5. Ask for observed issue status, median closure times with sample sizes, and recorded
   issue transitions. Expand evidence to inspect rows, view names, query IDs and refresh dates.
6. Run `python scripts/evaluate_agent.py` for three live routing/grounding checks. The
   ignored data/agent-evaluation.json stores results. These checks verify tool selection
   and evidence presence; they do not prove every generated sentence is semantically correct.

## Private hosted chat

The Cloud Run chat service requires GCP IAM authentication; no allUsers invoker binding
is created. Use your authenticated gcloud session:

```bash
gcloud run services proxy reposcope-analyst --region=europe-west9 --project=reposcope-ai-516413 --port=8080
```

Open http://localhost:8080. Direct browsing to the service URL without an identity token
may return 403. The local Streamlit command above remains available if a proxy/browser
combination cannot carry the Streamlit WebSocket session.

A manually executable Cloud Run job named reposcope-analyst-check verifies BigQuery and
Vertex access under the deployed analyst identity. It has no schedule and no idle compute.

## AI scope and location

The model is gemini-3.5-flash-lite through Vertex's global inference endpoint, approved
by the project owner. Storage, BigQuery, Composer and Cloud Run remain in Paris.
Only bounded query results are sent to the model. The analyst has BigQuery read access
to analytics, marts and snapshots and job execution permission; no dataset write role.
The model sees tool descriptions, not an arbitrary SQL execution tool. Five tools are
allowlisted, limit rows to at most 100, and reject unknown repositories/arguments.
The first model response must select a tool; the loop is bounded to six tool calls.

Results describe observed coverage, not a complete backlog. Unsupported time filters,
revenue, developer productivity and complete reopen histories cannot be inferred. Issue
titles are treated as untrusted data. Grounding and row limits reduce risk but do not
replace reviewing answers and query evidence before making decisions.

## Submission and limitations

The core capstone is implemented: collection, per-run landing, replay-safe raw loading,
curated layer, star schema, snapshot, source freshness, tests, five analytical views,
Airflow orchestration, Terraform and documentation. The optional AI chat layer is added.
A complete issue bootstrap, extraction checkpoints, a distributed loader lock, atomic
promotion across all three raw tables, and an autonomous billing shutdown are not implemented.
Keep these limitations visible during the demonstration.

Use your own repository link https://github.com/elkamelismail/reposcope-ai in the teaching
repository submission. Local commits must be pushed before the instructor can review them.
The final Airflow screenshot and instructor submission are human review/presentation steps.
Composer continues to incur idle charges until explicitly removed as described in airflow.md.
