"""Submit an explicit source allowlist to Cloud Build and record image digests."""
import argparse
import hashlib
import os
from pathlib import Path
import shutil
import subprocess
from tempfile import TemporaryDirectory
import yaml

ROOT = Path(__file__).resolve().parents[1]


def build_files(root):
    fixed = ["Dockerfile", ".dockerignore", "cloudbuild.yaml", "requirements.txt",
             "config/settings.yaml", "config/repositories.yaml", "terraform/schemas/raw_entity.json",
             "scripts/run_dbt.py", "scripts/transform_pipeline.py", "transformation/requirements.txt",
             "transformation/dbt/dbt_project.yml", "transformation/dbt/profiles.yml"]
    files = [root / name for name in fixed]
    files.extend(sorted((root / "collect").glob("*.py")))
    files.extend(sorted((root / "agent").glob("*.py")))
    files.append(root / "agent/requirements.txt")
    files.extend(sorted((root / "app").glob("*.py")))
    for folder in ("macros", "models", "snapshots", "tests"):
        base = root / "transformation/dbt" / folder
        files.extend(sorted(path for path in base.rglob("*") if path.suffix in (".sql", ".yml", ".yaml") and path.is_file()))
    for path in files:
        if path.is_symlink() or not path.is_file():
            raise ValueError(f"Missing or symlinked build source: {path.relative_to(root)}")
    return files


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--analyst-only", action="store_true", help="Build only the chat image and preserve the other image digests")
    args = parser.parse_args(argv)
    targets = ("analyst",) if args.analyst_only else ("ingestion", "transformation", "analyst")
    settings = yaml.safe_load((ROOT / "config/settings.yaml").read_text(encoding="utf-8"))
    gcp, runtime = settings["gcp"], settings["orchestration"]
    project, region = gcp["project_id"], gcp["region"]
    base = f"{region}-docker.pkg.dev/{project}/{runtime['artifact_repository']}"
    gcloud = shutil.which("gcloud.cmd" if os.name == "nt" else "gcloud")
    if not gcloud:
        raise SystemExit("gcloud is required")
    digest = hashlib.sha256()
    sources = build_files(ROOT)
    with TemporaryDirectory(prefix="reposcope-build-") as temp:
        context = Path(temp)
        for path in sources:
            relative = path.relative_to(ROOT)
            content = path.read_bytes()
            digest.update(relative.as_posix().encode() + b"\0" + content + b"\0")
            target = context / relative
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(content)
        if targets == ("analyst",):
            build_config = yaml.safe_load((context / "cloudbuild.yaml").read_text())
            build_config["steps"] = [step for step in build_config["steps"] if step["args"][2] in targets]
            build_config["images"] = [ref for ref in build_config["images"] if "/analyst:" in ref]
            (context / "cloudbuild.yaml").write_text(yaml.safe_dump(build_config), encoding="utf-8")
        tag = digest.hexdigest()[:16]
        print(f"Submitting {len(sources)} allowlisted source files; image tag: {tag}", flush=True)
        command = [gcloud, "builds", "submit", str(context), "--quiet", "--project=" + project,
                   "--region=" + region, "--config=" + str(context / "cloudbuild.yaml"),
                   "--service-account=projects/" + project + "/serviceAccounts/" + runtime['build_service_account_id'] + "@" + project + ".iam.gserviceaccount.com",
                   "--gcs-source-staging-dir=gs://" + runtime['build_bucket'] + "/source",
                   "--gcs-log-dir=gs://" + runtime['build_bucket'] + "/logs",
                   "--substitutions=_IMAGE_BASE=" + base + ",_IMAGE_TAG=" + tag]
        result = subprocess.run(command)
        if result.returncode:
            return result.returncode
    images_path = ROOT / "config/images.yaml"
    images = yaml.safe_load(images_path.read_text()) if images_path.exists() else {}
    for entity in targets:
        reference = f"{base}/{entity}:{tag}"
        value = subprocess.check_output([gcloud, "artifacts", "docker", "images", "describe", reference,
                                       "--project=" + project, "--format=value(image_summary.digest)"], text=True).strip()
        if not value.startswith("sha256:") or len(value) != 71:
            raise ValueError("Registry did not return a valid image digest")
        images[entity] = f"{base}/{entity}@{value}"
    path = ROOT / "config/images.yaml"
    path.write_text(yaml.safe_dump(images, sort_keys=False), encoding="utf-8")
    print("Recorded immutable image references in config/images.yaml (no credentials).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
