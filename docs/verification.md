# Release verification - 2026-12-01

Observed results, not simulated screenshots:

| Check | Result |
| --- | --- |
| Python unit tests | 20 passed |
| Terraform final plan | No changes / no drift |
| Python dependencies | pip check passed |
| Five live BigQuery query tools | All returned bounded results with query IDs |
| Live Vertex tool-routing/grounding evaluation | 3 of 3 passed |
| Streamlit interactive chat | Real answer and evidence table rendered successfully |
| Analyst workload identity | reposcope-analyst-check-f5j8s completed successfully |
| Hosted chat authentication | Anonymous health request 403; authenticated request 200 |
| Final Airflow DAG run | final_verify_20261201: success |
| Final dbt build | PASS=116, WARN=0, ERROR=0, SKIP=0 |
| Diagram verification | SVG rendered in Edge and visually inspected; PNG exported |

The final Airflow run started at 15:45:04 UTC and ended at 15:47:53 UTC. The dbt summary
was logged at 15:47:40 UTC. Its 116 nodes consist of 16 models, 1 snapshot and 99 tests.
Airflow retains the daily 08:00 Europe/Paris schedule. Cloud Run, storage, BigQuery and
Composer are in Paris; Vertex inference uses the owner-approved global endpoint with
model gemini-3.5-flash-lite. No secret keys are required or stored in source.

The hosted application is private. Authentication was verified against its health endpoint;
the actual question/answer/evidence interaction was tested with Streamlit's application
runner. The separate cloud smoke job verified the deployed service identity can query
BigQuery and invoke Vertex. Source checks were added for GitHub Actions but have not yet
run on GitHub because these local commits have not been pushed by this work session.

Live evaluation output is in ignored data/agent-evaluation.json. It checks correct tool
routing and evidence presence, not a formal guarantee of every natural-language assertion.
See demo.md for known coverage limits, presentation commands and submission steps.
