"""Upload a validated run and merge its observations into BigQuery."""
import argparse
from datetime import datetime, timedelta, timezone
import hashlib
import json
from pathlib import Path
import re
from uuid import uuid4
import warnings

from google.api_core.exceptions import PreconditionFailed
from google.cloud import bigquery, storage
import yaml

from collect.validate import read_pages, timestamp, validate_run

ROOT = Path(__file__).resolve().parents[1]
ENTITIES = ("repositories", "issues", "milestones")
COLUMNS = ("run_id", "repository", "entity_id", "collected_at", "source_updated_at", "payload")


def prepare_run(run):
    report = validate_run(run)
    if report["status"] != "passed" or report["collection_status"] != "success":
        raise ValueError("Only successful, uncapped, validated runs can be loaded")
    if not re.fullmatch(r"[A-Za-z0-9_-]+", run.name):
        raise ValueError("Run folder name must contain only letters, digits, underscores or hyphens")
    manifest_path = run / "manifest.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    collected_at = timestamp(manifest["started_at"]).astimezone(timezone.utc).isoformat()
    rows = {entity: [] for entity in ENTITIES}
    files = [manifest_path]
    for summary in manifest["repositories"]:
        if summary.get("issues_truncated") or summary.get("milestones_truncated"):
            raise ValueError("Truncated runs cannot be loaded")
        repo = summary["repository"]
        folder = run / repo.replace("/", "__")
        metadata_path = folder / "repository.json"
        records = {
            "repositories": [json.loads(metadata_path.read_text(encoding="utf-8"))],
            "issues": read_pages(folder, "issues_filtered_*.json"),
            "milestones": read_pages(folder, "milestones_raw_*.json"),
        }
        files.append(metadata_path)
        for pattern in ("issues_raw_*.json", "issues_filtered_*.json", "milestones_raw_*.json"):
            files.extend(sorted(folder.glob(pattern)))
        for entity, items in records.items():
            for item in items:
                if type(item.get("id")) is not int or item["id"] <= 0:
                    raise ValueError(f"Invalid {entity} entity ID")
                updated = item.get("updated_at")
                if updated is not None:
                    timestamp(updated)
                rows[entity].append(dict(zip(COLUMNS, (
                    run.name, repo, item["id"], collected_at, updated, item))))
    for entity, items in rows.items():
        keys = {(item["run_id"], item["repository"], item["entity_id"]) for item in items}
        if len(keys) != len(items):
            raise ValueError(f"Duplicate observation keys in {entity}")
    return rows, files


def load_settings(path):
    settings = yaml.safe_load(path.read_text(encoding="utf-8"))
    gcp, landing = settings["gcp"], settings["landing"]
    if not re.fullmatch(r"[a-z][a-z0-9-]{4,28}[a-z0-9]", gcp["project_id"]):
        raise ValueError("Invalid GCP project ID")
    identifiers = [landing["dataset_id"], *landing["tables"].values()]
    if any(not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", name) for name in identifiers):
        raise ValueError("Invalid dataset/table SQL identifier")
    if set(landing["tables"]) != set(ENTITIES) or len(set(landing["tables"].values())) != 3:
        raise ValueError("Expected three distinct repositories/issues/milestones tables")
    if gcp["region"].lower() != gcp["bigquery_location"].lower():
        raise ValueError("Bucket and BigQuery must share a region for this loader")
    return settings


def upload_once(bucket, name, content, content_type):
    digest = hashlib.sha256(content).hexdigest()
    blob = bucket.blob(name)
    if blob.exists():
        blob.reload()
        if (blob.metadata or {}).get("sha256") != digest:
            raise ValueError(f"Cloud object conflicts with local content: {name}")
        return False
    blob.metadata = {"sha256": digest}
    try:
        blob.upload_from_string(content, content_type=content_type, if_generation_match=0)
        return True
    except PreconditionFailed:
        blob.reload()
        if (blob.metadata or {}).get("sha256") != digest:
            raise ValueError(f"Concurrent upload conflicts with local content: {name}") from None
        return False


def merge_sql(target, staging):
    # Identifiers come only from validated config or our generated staging ID.
    columns = ", ".join(COLUMNS)
    values = ", ".join("S." + column for column in COLUMNS)
    return f"""MERGE `{target}` T USING `{staging}` S
ON T.run_id = S.run_id AND T.repository = S.repository AND T.entity_id = S.entity_id
WHEN NOT MATCHED THEN INSERT ({columns}) VALUES ({values})"""


def query_config(run_id=None):
    return bigquery.QueryJobConfig(
        maximum_bytes_billed=100_000_000,
        query_parameters=[] if run_id is None else [bigquery.ScalarQueryParameter("run_id", "STRING", run_id)],
    )


def merge_entity(client, target, uri, schema, location):
    staging = target + "_stage_" + uuid4().hex
    table = bigquery.Table(staging, schema=schema)
    table.expires = datetime.now(timezone.utc) + timedelta(days=1)
    client.create_table(table)
    try:
        config = bigquery.LoadJobConfig(
            schema=schema, source_format=bigquery.SourceFormat.NEWLINE_DELIMITED_JSON,
            write_disposition=bigquery.WriteDisposition.WRITE_TRUNCATE,
        )
        client.load_table_from_uri(uri, staging, job_config=config, location=location).result()
        job = client.query(merge_sql(target, staging), job_config=query_config(), location=location)
        job.result()
        return job.num_dml_affected_rows or 0
    finally:
        try:
            client.delete_table(staging, not_found_ok=True)
        except Exception:
            warnings.warn("Could not remove staging table; it expires automatically within one day")


def load_run(run, settings, rows, files):
    gcp, landing = settings["gcp"], settings["landing"]
    project, location = gcp["project_id"], gcp["bigquery_location"]
    warehouse = bigquery.Client(project=project, location=location)
    bucket = storage.Client(project=project).get_bucket(landing["bucket_name"])
    dataset = warehouse.get_dataset(f"{project}.{landing['dataset_id']}")
    if bucket.location.lower() != gcp["region"].lower() or dataset.location.lower() != location.lower():
        raise ValueError("Deployed resource locations do not match configuration")
    schema = [bigquery.SchemaField.from_api_repr(field) for field in json.loads(
        (ROOT / "terraform/schemas/raw_entity.json").read_text(encoding="utf-8"))]
    # Resolve all destination tables before writing any cloud data.
    targets = {entity: f"{project}.{landing['dataset_id']}.{landing['tables'][entity]}" for entity in ENTITIES}
    for target in targets.values():
        actual = warehouse.get_table(target)
        if [(f.name, f.field_type, f.mode) for f in actual.schema] != [(f.name, f.field_type, f.mode) for f in schema]:
            raise ValueError(f"Destination schema mismatch: {target}")
    uploaded = skipped = 0
    for path in files:
        name = f"runs/{run.name}/raw/{path.relative_to(run).as_posix()}"
        created = upload_once(bucket, name, path.read_bytes(), "application/json")
        uploaded += int(created)
        skipped += int(not created)
    results = {}
    for entity, items in rows.items():
        target = targets[entity]
        inserted = 0
        if items:
            ndjson = ("\n".join(json.dumps(item, ensure_ascii=False) for item in items) + "\n").encode("utf-8")
            name = f"runs/{run.name}/load/{entity}.ndjson"
            created = upload_once(bucket, name, ndjson, "application/x-ndjson")
            uploaded += int(created)
            skipped += int(not created)
            inserted = merge_entity(warehouse, target, f"gs://{bucket.name}/{name}", schema, location)
        sql = f"""SELECT COUNT(*) AS row_count,
COUNT(DISTINCT TO_JSON_STRING(STRUCT(run_id, repository, entity_id))) AS unique_count
FROM `{target}` WHERE run_id = @run_id"""
        result = next(iter(warehouse.query(sql, job_config=query_config(run.name), location=location).result()))
        if result.row_count != len(items) or result.unique_count != len(items):
            raise ValueError(f"Warehouse count or uniqueness mismatch: {entity}")
        results[entity] = {"expected": len(items), "warehouse_rows": result.row_count, "inserted": inserted}
        print(f"{entity}: {result.row_count} rows for this run; {inserted} inserted", flush=True)
    return {"status": "success", "run_id": run.name, "project": project, "location": location,
            "objects_uploaded": uploaded, "objects_unchanged": skipped, "tables": results}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("run", type=Path)
    parser.add_argument("--config", type=Path, default=ROOT / "config/settings.yaml")
    parser.add_argument("--dry-run", action="store_true", help="Validate and prepare locally without cloud calls")
    args = parser.parse_args()
    try:
        settings = load_settings(args.config)
        rows, files = prepare_run(args.run)
        if args.dry_run:
            print(json.dumps({"status": "ready", "run_id": args.run.name,
                              "raw_files": len(files), "rows": {key: len(value) for key, value in rows.items()}}, indent=2))
            return 0
        print(json.dumps(load_run(args.run, settings, rows, files), indent=2))
        return 0
    except Exception as exc:
        # Do not print API exception bodies which may include raw query/data details.
        parser.exit(1, f"Cloud load failed ({type(exc).__name__}). "
                    "Check validation, resource configuration, ADC permissions, and GCP job status.\n")


if __name__ == "__main__":
    raise SystemExit(main())
