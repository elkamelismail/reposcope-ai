"""Validate a local collection without changing its raw files."""
import argparse
from collections import Counter
from datetime import datetime
import json
from pathlib import Path
import re


def timestamp(value):
    if not isinstance(value, str):
        raise ValueError("Missing or invalid timestamp")
    parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if parsed.tzinfo is None:
        raise ValueError("Timestamp must include a timezone")
    return parsed


def read_pages(folder, pattern):
    paths = sorted(folder.glob(pattern))
    if not paths:
        raise ValueError(f"Missing pages: {pattern}")
    records = []
    for path in paths:
        page = json.loads(path.read_text(encoding="utf-8"))
        if not isinstance(page, list) or any(not isinstance(item, dict) for item in page):
            raise ValueError(f"Expected a list of objects: {path.name}")
        records.extend(page)
    return records


def validate_repository(folder, summary, since):
    errors, warnings = [], []
    issues = read_pages(folder, "issues_filtered_*.json")
    raw = read_pages(folder, "issues_raw_*.json")
    milestones = read_pages(folder, "milestones_raw_*.json")
    metadata = json.loads((folder / "repository.json").read_text(encoding="utf-8"))
    repo = summary["repository"]
    if metadata.get("full_name") != repo or not metadata.get("id"):
        errors.append("Repository metadata does not match the manifest")
    expected_issues = [item for item in raw if "pull_request" not in item]
    if issues != expected_issues:
        errors.append("Filtered issue pages do not match raw records with PRs excluded")
    for label, records, key in (("issue IDs", issues, "id"), ("issue numbers", issues, "number"),
                                 ("milestone IDs", milestones, "id")):
        values = [item.get(key) for item in records]
        if any(type(value) is not int or value <= 0 for value in values):
            errors.append(f"Missing or invalid {label}")
        if len(set(values)) != len(values):
            errors.append(f"Duplicate {label}")
    for key, actual in (("issues", len(issues)), ("milestones", len(milestones)),
                        ("pull_requests_excluded", len(raw) - len(expected_issues))):
        if summary.get(key) != actual:
            errors.append(f"Manifest {key} count does not match files")
    milestone_ids = {item.get("id") for item in milestones}
    missing_authors = no_milestone = 0
    for issue in issues:
        label = f"Issue #{issue.get('number', '?')}"
        if "pull_request" in issue:
            errors.append(f"{label}: pull request in filtered data")
        if not isinstance(issue.get("title"), str) or not issue["title"].strip():
            errors.append(f"{label}: missing title")
        if issue.get("state") not in ("open", "closed"):
            errors.append(f"{label}: invalid state")
        if type(issue.get("comments")) is not int or issue["comments"] < 0:
            errors.append(f"{label}: invalid comment count")
        if issue.get("repository_url") != f"https://api.github.com/repos/{repo}":
            errors.append(f"{label}: repository relationship mismatch")
        user = issue.get("user")
        if not user:
            missing_authors += 1
        elif not user.get("id") or not user.get("login"):
            errors.append(f"{label}: incomplete author identifier")
        milestone = issue.get("milestone")
        if milestone is None:
            no_milestone += 1
        elif milestone.get("id") not in milestone_ids:
            target = warnings if summary.get("milestones_truncated") else errors
            target.append(f"{label}: referenced milestone not in collected milestones")
        try:
            created, updated = timestamp(issue.get("created_at")), timestamp(issue.get("updated_at"))
            if updated < created:
                errors.append(f"{label}: updated before creation")
            if updated < timestamp(since):
                errors.append(f"{label}: updated before collection cutoff")
            closed = issue.get("closed_at")
            if issue.get("state") == "closed" and closed is None:
                errors.append(f"{label}: closed issue without closure date")
            if issue.get("state") == "open" and closed is not None:
                errors.append(f"{label}: open issue has closure date")
            if closed is not None and not created <= timestamp(closed) <= updated:
                errors.append(f"{label}: closure date outside creation/update interval")
        except (ValueError, TypeError):
            errors.append(f"{label}: invalid or missing timestamp")
    if missing_authors:
        warnings.append(f"{missing_authors} issues have no author; model with an unknown author")
    for entity in ("issues", "milestones"):
        if summary.get(f"{entity}_truncated"):
            warnings.append(f"{entity} were truncated by the collection page cap")
    return {"repository": repo, "issues": len(issues), "milestones": len(milestones),
            "states": dict(Counter(item.get("state") for item in issues)),
            "issues_without_milestone": no_milestone, "issues_without_author": missing_authors,
            "errors": errors, "warnings": warnings}


def validate_run(run):
    manifest = json.loads((run / "manifest.json").read_text(encoding="utf-8"))
    report = {"run": run.name, "collection_status": manifest.get("status"),
              "errors": [], "warnings": [], "repositories": []}
    if manifest.get("status") not in ("success", "partial"):
        report["errors"].append("Collection did not complete successfully")
    if manifest.get("status") == "partial":
        report["warnings"].append("Partial collection: completeness is not guaranteed")
    summaries = manifest.get("repositories", [])
    if not summaries:
        report["errors"].append("Manifest contains no repositories")
    seen = set()
    for summary in summaries:
        repo = summary.get("repository", "")
        if not re.fullmatch(r"[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+", repo) or repo in seen:
            report["errors"].append("Invalid or duplicate repository in manifest")
            continue
        seen.add(repo)
        try:
            result = validate_repository(run / repo.replace("/", "__"), summary,
                                         manifest["issue_updated_since"])
            report["repositories"].append(result)
        except (OSError, ValueError, TypeError, KeyError) as exc:
            report["errors"].append(f"{repo}: cannot validate files ({type(exc).__name__})")
    report["error_count"] = len(report["errors"]) + sum(len(r["errors"]) for r in report["repositories"])
    report["warning_count"] = len(report["warnings"]) + sum(len(r["warnings"]) for r in report["repositories"])
    report["status"] = "failed" if report["error_count"] else "passed"
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("run", type=Path, help="Run directory containing manifest.json")
    args = parser.parse_args()
    try:
        report = validate_run(args.run)
    except (OSError, ValueError, TypeError) as exc:
        parser.exit(1, f"Unable to read run manifest: {type(exc).__name__}\n")
    print(json.dumps(report, indent=2))
    return int(report["status"] == "failed")


if __name__ == "__main__":
    raise SystemExit(main())
