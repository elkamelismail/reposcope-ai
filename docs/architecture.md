# Complete RepoScope AI architecture

![Complete deployment architecture](architecture-full.svg)

[Full-size PNG](architecture-full.png) | [Editable SVG](architecture-full.svg) | [Mermaid source](architecture-full.mmd) | [Exact resource inventory](resource-inventory.md)

The full diagram complements the smaller [presentation overview](pipeline.svg). It separates four flows:

- **Blue:** source archive, Docker build, registry push and digest-pinned image deployment.
- **Purple dashed:** Airflow orchestration, dependencies and Terraform DAG/config upload.
- **Green:** source data, storage, warehouse transformations, read-only queries and model/chat traffic.
- **Gray dashed:** infrastructure provisioning and platform logging.

## Build and deployment

Local code and the Dockerfile are packaged using an explicit source allowlist. Cloud Build builds three Docker targets and pushes their images into the reposcope Artifact Registry repository. The build bucket holds source archives and build logs. config/images.yaml records immutable image digests. Terraform deploys the ingestion job, transformation job, private analyst service and manual analyst-check job using those references. Docker is used inside Cloud Build; the workstation's Docker daemon is not needed.

## Scheduled pipeline

Terraform provisions Composer and uploads the DAG and shared settings into its managed DAG bucket. Airflow runs at 08:00 Europe/Paris with one active run, invokes the ingestion job, waits for success, then invokes the transformation job. Ingestion collects, validates and archives data, loads temporary staging tables and merges observations into three durable raw tables. The transformation job checks source freshness, then builds dbt models, snapshot history and tests.

## Warehouse and application

BigQuery has six datasets: raw, staging, curated, marts, snapshots and analytics. The star schema contains four dimensions and one issue fact; the snapshot tracks observed issue changes. Five views answer the analytical questions. The private Streamlit service hosts both the chat interface and agent code. Its bounded tools issue parameterized SELECT queries and expose supporting rows, source refresh dates and query IDs. Vertex inference is global, as approved; storage and runtime remain in Paris.

## Security and operations

Five application identities separate build, ingestion, transformation, Airflow and analyst permissions. The analyst can read analytics, marts and snapshots and run query jobs; it has no dataset write role. No allUsers invoker binding is created on the chat service. Cloud Run and Composer use attached workload identities rather than exported key files. Their platform/task logs are available through Cloud Logging. The manual analyst-check job provides a cloud identity smoke test without a recurring schedule.

The resource inventory lists every Terraform-managed instance and the dbt-managed objects. Google-managed service agents and Composer internals are platform-managed dependencies rather than separately authored Terraform resources. Retained Workflows/Scheduler API enablement does not represent an active old workflow or scheduler.

Regenerate the SVG using `python scripts/draw_full_architecture.py`. The PNG is a 2240 x 1660 render of that SVG. Runtime data, credentials, temporary browser profiles and Terraform state remain outside Git.
