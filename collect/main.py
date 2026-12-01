"""Collect recent GitHub issue updates into immutable local run folders."""
import argparse
from datetime import datetime, timedelta, timezone
import json
import os
from pathlib import Path
import re
import sys
from uuid import uuid4

import yaml
from collect.github_client import GitHubClient

ROOT = Path(__file__).resolve().parents[1]


def write_json(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def issue_records(records):
    return [record for record in records if "pull_request" not in record]


def collect_repository(client, repo, folder, since, max_pages):
    folder.mkdir(parents=True, exist_ok=True)
    metadata, _ = client.get(f"https://api.github.com/repos/{repo}")
    write_json(folder / "repository.json", metadata)
    summary = {"repository": repo, "issues": 0, "pull_requests_excluded": 0,
               "milestones": 0, "issues_truncated": False, "milestones_truncated": False}
    for entity in ("issues", "milestones"):
        params = {"state": "all", "per_page": 100}
        if entity == "issues":
            params.update(since=since, sort="updated", direction="asc")
        for page, (records, truncated) in enumerate(
                client.pages(f"/repos/{repo}/{entity}", params, max_pages), start=1):
            # Preserve the exact source records, including PRs returned by /issues.
            write_json(folder / f"{entity}_raw_{page:04d}.json", records)
            if entity == "issues":
                issues = issue_records(records)
                write_json(folder / f"issues_filtered_{page:04d}.json", issues)
                summary["issues"] += len(issues)
                summary["pull_requests_excluded"] += len(records) - len(issues)
            else:
                summary["milestones"] += len(records)
            summary[f"{entity}_truncated"] = truncated
    return summary


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, default=ROOT / "config/repositories.yaml")
    parser.add_argument("--repo", help="Collect only this configured owner/repository")
    parser.add_argument("--days", type=int, default=30, help="Issue update lookback; default 30")
    parser.add_argument("--since", help="Override lookback with a timezone-aware ISO timestamp")
    parser.add_argument("--max-pages", type=int, help="Demo cap per endpoint; marks truncated output")
    parser.add_argument("--output", type=Path, default=ROOT / "data/raw")
    args = parser.parse_args(argv)
    if args.days < 1 or (args.max_pages is not None and args.max_pages < 1):
        parser.error("--days and --max-pages must be positive")
    config = yaml.safe_load(args.config.read_text(encoding="utf-8-sig"))
    repos = config.get("repositories") if isinstance(config, dict) else None
    if not isinstance(repos, list) or not repos or any(
            not isinstance(repo, str) or not re.fullmatch(r"[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+", repo)
            for repo in repos):
        parser.error("Config must contain a nonempty repositories list of owner/name strings")
    repos = list(dict.fromkeys(repos))
    if args.repo:
        if args.repo not in repos:
            parser.error("--repo must appear in the configuration")
        repos = [args.repo]
    started = datetime.now(timezone.utc)
    since = started - timedelta(days=args.days)
    if args.since:
        try:
            since = datetime.fromisoformat(args.since.replace("Z", "+00:00"))
        except ValueError:
            parser.error("Invalid --since timestamp")
        if since.tzinfo is None:
            parser.error("--since must include a timezone")
        if since > started:
            parser.error("--since cannot be in the future")
    since_text = since.astimezone(timezone.utc).isoformat().replace("+00:00", "Z")
    run = args.output / (started.strftime("%Y%m%dT%H%M%SZ") + "_" + uuid4().hex[:8])
    manifest = {"status": "running", "started_at": started.isoformat(),
                "issue_updated_since": since_text, "max_pages": args.max_pages,
                "scope": "Issues updated since cutoff; not a complete repository backlog",
                "repositories": []}
    write_json(run / "manifest.json", manifest)
    client = GitHubClient(os.environ.get("GITHUB_TOKEN"))
    try:
        for repo in repos:
            print(f"Collecting {repo} ...", flush=True)
            result = collect_repository(client, repo, run / repo.replace("/", "__"),
                                        since_text, args.max_pages)
            manifest["repositories"].append(result)
            print(f"  {result['issues']} issues, {result['pull_requests_excluded']} PRs excluded, "
                  f"{result['milestones']} milestones", flush=True)
        manifest["status"] = "partial" if any(
            r["issues_truncated"] or r["milestones_truncated"]
            for r in manifest["repositories"]) else "success"
    except Exception as exc:
        manifest["status"] = "failed"
        manifest["error"] = type(exc).__name__
        print(f"Collection failed: {exc}", file=sys.stderr)
    finally:
        manifest["finished_at"] = datetime.now(timezone.utc).isoformat()
        write_json(run / "manifest.json", manifest)
    print(f"Run status: {manifest['status']}; output: {run}")
    return 1 if manifest["status"] == "failed" else 0


if __name__ == "__main__":
    raise SystemExit(main())
