# Screenshot capture guide

Send the first four screenshots in chat or save them here with the filenames below.
Once supplied, the real images can be embedded beside the results in the main README.
The architecture diagrams already exist; they are illustrations, not execution proof.

## First four screenshots

| Filename | Where to capture | What must be visible | Claim it supports |
| --- | --- | --- | --- |
| airflow-run.png | Composer > Airflow > reposcope_pipeline > Grid/Graph > final_verify_20261201 (or a newer successful run) | DAG/run name, successful status, both green tasks collect_and_load and freshness_and_dbt_build, and run time/date | The full pipeline runs in order |
| dbt-checks.png | Cloud Run transformation execution logs, or your terminal after dbt build and source freshness | Final PASS=116 / WARN=0 / ERROR=0 / SKIP=0 summary and three source freshness PASS lines; use two images if they do not fit | Transformations and data checks passed |
| warehouse-results.png | BigQuery console | Project dataset tree, query text and a populated result table from reposcope_analytics.observed_status_summary | The warehouse contains usable analytical results |
| ai-answer.png | Streamlit chat | A question, the real answer, an expanded evidence section with returned rows and source refresh time | The AI answers using warehouse evidence |

For the AI screenshot, ask: "Compare median closure times and include sample sizes."
For the BigQuery screenshot, run:

```sql
-- Observed sample only; not each repository's complete backlog.
SELECT repository, observed_issues, observed_open_issues,
       observed_closed_issues, last_collected_at
FROM `reposcope-ai-516413.reposcope_analytics.observed_status_summary`
ORDER BY repository;
```

## Recommended additional proof

| Filename | What to capture |
| --- | --- |
| snapshot-history.png | BigQuery results showing at least two versions of the same issue, including state/title/milestone and dbt_valid_from/dbt_valid_to |
| landing-files.png | The private landing bucket with a run folder expanded to show raw JSON and load NDJSON |
| registry-images.png | Artifact Registry > reposcope with ingestion, transformation and analyst images, preferably visible digests |

Use this query to select a real changed issue for the SCD2 screenshot:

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

If no changed issue is returned, capture the initial snapshot and clearly label it as
initial history, or wait for a genuine source change and the next successful build.
Do not manufacture a change to obtain an image.

## Capture quality and privacy

Use readable PNGs and crop to the relevant panel. Keep run names, timestamps, query text
and results visible. Hide personal email/avatar details, billing/payment information,
access tokens, keys, credential files and unrelated browser tabs. Project and resource
names are normal deployment metadata. Screenshots intended for the README will be committed
to this folder after review; generated local evaluation outputs remain ignored in data/.

Suggested captions: "Airflow run [ID] succeeded on [date]", "dbt build passed all 116
nodes", "Observed issue status at [refresh time]", and "AI answer with warehouse evidence".
Use the actual run/date/count shown in the screenshot if it differs from the recorded demo.
