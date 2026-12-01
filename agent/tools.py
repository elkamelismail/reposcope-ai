"""Bounded parameterized SELECT queries; the model never supplies SQL."""
from datetime import datetime, timezone
from pathlib import Path
import yaml
from google.cloud import bigquery

ROOT = Path(__file__).resolve().parents[1]
VIEWS = {
    "get_repository_status": "observed_status_summary",
    "get_resolution_metrics": "resolution_metrics",
    "get_weekly_activity": "weekly_activity",
    "list_stale_issues": "stale_issues",
    "get_observed_changes": "observed_issue_changes",
}
ORDERS = {"weekly_activity": "week_start DESC, repository", "stale_issues": "days_since_update DESC, issue_id", "observed_issue_changes": "change_observed_at DESC, issue_id"}


def settings():
    return yaml.safe_load((ROOT / "config/settings.yaml").read_text(encoding="utf-8"))


def query_tool(name, arguments, client=None):
    """Select an allowlisted view, validate filters, then return rows and freshness metadata.

    The caller supplies a tool name and parameters, never SQL or a dataset identifier.
    This performs read-only BigQuery jobs; results are capped at 100 rows per tool.
    """
    if name not in VIEWS or set(arguments) - {"repository", "limit"}:
        raise ValueError("Unknown analytical tool or argument")
    repository = arguments.get("repository", "")
    limit = arguments.get("limit", 20)
    repos = yaml.safe_load((ROOT / "config/repositories.yaml").read_text(encoding="utf-8-sig"))["repositories"]
    if not isinstance(repository, str) or (repository and repository not in repos):
        raise ValueError("Repository must be one of the configured sources")
    if type(limit) is not int or not 1 <= limit <= 100:
        raise ValueError("limit must be an integer from 1 to 100")
    s = settings()
    project, dataset = s["gcp"]["project_id"], s["transformation"]["datasets"]["analytics"]
    client = client or bigquery.Client(project=project, location=s["gcp"]["bigquery_location"])
    view = VIEWS[name]
    sql = f"SELECT * FROM `{project}.{dataset}.{view}` WHERE (@repository = '' OR repository = @repository) ORDER BY {ORDERS.get(view, 'repository')} LIMIT @limit"
    config = bigquery.QueryJobConfig(maximum_bytes_billed=100_000_000, query_parameters=[bigquery.ScalarQueryParameter("repository", "STRING", repository), bigquery.ScalarQueryParameter("limit", "INT64", limit)])
    job = client.query(sql, job_config=config)
    rows = [dict(row) for row in job.result()]
    freshness_job = client.query(f"SELECT repository, last_collected_at FROM `{project}.{dataset}.observed_status_summary` ORDER BY repository", job_config=bigquery.QueryJobConfig(maximum_bytes_billed=100_000_000))
    return {"view": f"{project}.{dataset}.{view}", "query_job_id": job.job_id,
            "rows": rows, "returned_rows": len(rows), "row_limit": limit,
            "data_refreshed": [dict(row) for row in freshness_job.result()],
            "queried_at": datetime.now(timezone.utc).isoformat(),
            "coverage": "Observed issues from recent-update collections, not a complete backlog. Results are limited; weekly dates are creation/latest closure dates, not complete event history."}
