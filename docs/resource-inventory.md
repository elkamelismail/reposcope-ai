# Full architecture resource inventory

Generated from the local Terraform state on 2026-12-01. Only public resource identifiers, types and addresses are included; raw Terraform state and credentials are not copied.

The diagram groups related resources for readability. This inventory lists every Terraform-managed instance, including API enablement and individual IAM bindings. Google-managed Composer internals, default logging infrastructure, build executions, container layers, transient load tables and dbt-created objects have different lifecycle owners.

## Terraform-managed resources

**59 managed resource instances.**

| Resource type | Instances |
| --- | ---: |
| `google_artifact_registry_repository` | 1 |
| `google_artifact_registry_repository_iam_member` | 1 |
| `google_bigquery_dataset` | 6 |
| `google_bigquery_dataset_iam_member` | 10 |
| `google_bigquery_table` | 3 |
| `google_cloud_run_v2_job` | 3 |
| `google_cloud_run_v2_job_iam_member` | 2 |
| `google_cloud_run_v2_service` | 1 |
| `google_composer_environment` | 1 |
| `google_project_iam_member` | 6 |
| `google_project_service` | 12 |
| `google_service_account` | 5 |
| `google_storage_bucket` | 2 |
| `google_storage_bucket_iam_member` | 4 |
| `google_storage_bucket_object` | 2 |

## Instance list

| Terraform address | Resource identifier |
| --- | --- |
| `google_artifact_registry_repository.images` | `projects/reposcope-ai-516413/locations/europe-west9/repositories/reposcope` |
| `google_artifact_registry_repository_iam_member.build_writer` | `projects/reposcope-ai-516413/locations/europe-west9/repositories/reposcope/roles/artifactregistry.writer/serviceAccount:reposcope-build@reposcope-ai-516413.iam.gserviceaccount.com` |
| `google_bigquery_dataset.raw` | `projects/reposcope-ai-516413/datasets/reposcope_raw` |
| `google_bigquery_dataset.transformation["analytics"]` | `projects/reposcope-ai-516413/datasets/reposcope_analytics` |
| `google_bigquery_dataset.transformation["curated"]` | `projects/reposcope-ai-516413/datasets/reposcope_curated` |
| `google_bigquery_dataset.transformation["marts"]` | `projects/reposcope-ai-516413/datasets/reposcope_marts` |
| `google_bigquery_dataset.transformation["snapshots"]` | `projects/reposcope-ai-516413/datasets/reposcope_snapshots` |
| `google_bigquery_dataset.transformation["staging"]` | `projects/reposcope-ai-516413/datasets/reposcope_staging` |
| `google_bigquery_dataset_iam_member.analyst_reader["analytics"]` | `projects/reposcope-ai-516413/datasets/reposcope_analytics/roles/bigquery.dataViewer/serviceAccount:reposcope-analyst@reposcope-ai-516413.iam.gserviceaccount.com` |
| `google_bigquery_dataset_iam_member.analyst_reader["marts"]` | `projects/reposcope-ai-516413/datasets/reposcope_marts/roles/bigquery.dataViewer/serviceAccount:reposcope-analyst@reposcope-ai-516413.iam.gserviceaccount.com` |
| `google_bigquery_dataset_iam_member.analyst_reader["snapshots"]` | `projects/reposcope-ai-516413/datasets/reposcope_snapshots/roles/bigquery.dataViewer/serviceAccount:reposcope-analyst@reposcope-ai-516413.iam.gserviceaccount.com` |
| `google_bigquery_dataset_iam_member.ingestion_writer` | `projects/reposcope-ai-516413/datasets/reposcope_raw/roles/bigquery.dataEditor/serviceAccount:reposcope-ingestion@reposcope-ai-516413.iam.gserviceaccount.com` |
| `google_bigquery_dataset_iam_member.transformation_raw_reader` | `projects/reposcope-ai-516413/datasets/reposcope_raw/roles/bigquery.dataViewer/serviceAccount:reposcope-transformation@reposcope-ai-516413.iam.gserviceaccount.com` |
| `google_bigquery_dataset_iam_member.transformation_writer["analytics"]` | `projects/reposcope-ai-516413/datasets/reposcope_analytics/roles/bigquery.dataEditor/serviceAccount:reposcope-transformation@reposcope-ai-516413.iam.gserviceaccount.com` |
| `google_bigquery_dataset_iam_member.transformation_writer["curated"]` | `projects/reposcope-ai-516413/datasets/reposcope_curated/roles/bigquery.dataEditor/serviceAccount:reposcope-transformation@reposcope-ai-516413.iam.gserviceaccount.com` |
| `google_bigquery_dataset_iam_member.transformation_writer["marts"]` | `projects/reposcope-ai-516413/datasets/reposcope_marts/roles/bigquery.dataEditor/serviceAccount:reposcope-transformation@reposcope-ai-516413.iam.gserviceaccount.com` |
| `google_bigquery_dataset_iam_member.transformation_writer["snapshots"]` | `projects/reposcope-ai-516413/datasets/reposcope_snapshots/roles/bigquery.dataEditor/serviceAccount:reposcope-transformation@reposcope-ai-516413.iam.gserviceaccount.com` |
| `google_bigquery_dataset_iam_member.transformation_writer["staging"]` | `projects/reposcope-ai-516413/datasets/reposcope_staging/roles/bigquery.dataEditor/serviceAccount:reposcope-transformation@reposcope-ai-516413.iam.gserviceaccount.com` |
| `google_bigquery_table.raw["issues"]` | `projects/reposcope-ai-516413/datasets/reposcope_raw/tables/issues` |
| `google_bigquery_table.raw["milestones"]` | `projects/reposcope-ai-516413/datasets/reposcope_raw/tables/milestones` |
| `google_bigquery_table.raw["repositories"]` | `projects/reposcope-ai-516413/datasets/reposcope_raw/tables/repositories` |
| `google_cloud_run_v2_job.analyst_check[0]` | `projects/reposcope-ai-516413/locations/europe-west9/jobs/reposcope-analyst-check` |
| `google_cloud_run_v2_job.pipeline["ingestion"]` | `projects/reposcope-ai-516413/locations/europe-west9/jobs/reposcope-ingestion` |
| `google_cloud_run_v2_job.pipeline["transformation"]` | `projects/reposcope-ai-516413/locations/europe-west9/jobs/reposcope-transformation` |
| `google_cloud_run_v2_job_iam_member.airflow_invoke["ingestion"]` | `projects/reposcope-ai-516413/locations/europe-west9/jobs/reposcope-ingestion/roles/run.invoker/serviceAccount:reposcope-airflow@reposcope-ai-516413.iam.gserviceaccount.com` |
| `google_cloud_run_v2_job_iam_member.airflow_invoke["transformation"]` | `projects/reposcope-ai-516413/locations/europe-west9/jobs/reposcope-transformation/roles/run.invoker/serviceAccount:reposcope-airflow@reposcope-ai-516413.iam.gserviceaccount.com` |
| `google_cloud_run_v2_service.analyst[0]` | `projects/reposcope-ai-516413/locations/europe-west9/services/reposcope-analyst` |
| `google_composer_environment.airflow[0]` | `projects/reposcope-ai-516413/locations/europe-west9/environments/reposcope-airflow` |
| `google_project_iam_member.airflow_run_viewer` | `reposcope-ai-516413/roles/run.viewer/serviceAccount:reposcope-airflow@reposcope-ai-516413.iam.gserviceaccount.com` |
| `google_project_iam_member.airflow_worker` | `reposcope-ai-516413/roles/composer.worker/serviceAccount:reposcope-airflow@reposcope-ai-516413.iam.gserviceaccount.com` |
| `google_project_iam_member.analyst_jobs` | `reposcope-ai-516413/roles/bigquery.jobUser/serviceAccount:reposcope-analyst@reposcope-ai-516413.iam.gserviceaccount.com` |
| `google_project_iam_member.analyst_model` | `reposcope-ai-516413/roles/aiplatform.user/serviceAccount:reposcope-analyst@reposcope-ai-516413.iam.gserviceaccount.com` |
| `google_project_iam_member.ingestion_jobs` | `reposcope-ai-516413/roles/bigquery.jobUser/serviceAccount:reposcope-ingestion@reposcope-ai-516413.iam.gserviceaccount.com` |
| `google_project_iam_member.transformation_jobs` | `reposcope-ai-516413/roles/bigquery.jobUser/serviceAccount:reposcope-transformation@reposcope-ai-516413.iam.gserviceaccount.com` |
| `google_project_service.required["aiplatform.googleapis.com"]` | `reposcope-ai-516413/aiplatform.googleapis.com` |
| `google_project_service.required["artifactregistry.googleapis.com"]` | `reposcope-ai-516413/artifactregistry.googleapis.com` |
| `google_project_service.required["bigquery.googleapis.com"]` | `reposcope-ai-516413/bigquery.googleapis.com` |
| `google_project_service.required["cloudbuild.googleapis.com"]` | `reposcope-ai-516413/cloudbuild.googleapis.com` |
| `google_project_service.required["cloudscheduler.googleapis.com"]` | `reposcope-ai-516413/cloudscheduler.googleapis.com` |
| `google_project_service.required["composer.googleapis.com"]` | `reposcope-ai-516413/composer.googleapis.com` |
| `google_project_service.required["iam.googleapis.com"]` | `reposcope-ai-516413/iam.googleapis.com` |
| `google_project_service.required["run.googleapis.com"]` | `reposcope-ai-516413/run.googleapis.com` |
| `google_project_service.required["serviceusage.googleapis.com"]` | `reposcope-ai-516413/serviceusage.googleapis.com` |
| `google_project_service.required["storage.googleapis.com"]` | `reposcope-ai-516413/storage.googleapis.com` |
| `google_project_service.required["workflowexecutions.googleapis.com"]` | `reposcope-ai-516413/workflowexecutions.googleapis.com` |
| `google_project_service.required["workflows.googleapis.com"]` | `reposcope-ai-516413/workflows.googleapis.com` |
| `google_service_account.airflow` | `projects/reposcope-ai-516413/serviceAccounts/reposcope-airflow@reposcope-ai-516413.iam.gserviceaccount.com` |
| `google_service_account.analyst` | `projects/reposcope-ai-516413/serviceAccounts/reposcope-analyst@reposcope-ai-516413.iam.gserviceaccount.com` |
| `google_service_account.build` | `projects/reposcope-ai-516413/serviceAccounts/reposcope-build@reposcope-ai-516413.iam.gserviceaccount.com` |
| `google_service_account.ingestion` | `projects/reposcope-ai-516413/serviceAccounts/reposcope-ingestion@reposcope-ai-516413.iam.gserviceaccount.com` |
| `google_service_account.transformation` | `projects/reposcope-ai-516413/serviceAccounts/reposcope-transformation@reposcope-ai-516413.iam.gserviceaccount.com` |
| `google_storage_bucket.build` | `reposcope-ai-516413-build` |
| `google_storage_bucket.landing` | `reposcope-ai-516413-landing` |
| `google_storage_bucket_iam_member.build_bucket_metadata` | `b/reposcope-ai-516413-build/roles/storage.legacyBucketReader/serviceAccount:reposcope-build@reposcope-ai-516413.iam.gserviceaccount.com` |
| `google_storage_bucket_iam_member.build_objects` | `b/reposcope-ai-516413-build/roles/storage.objectAdmin/serviceAccount:reposcope-build@reposcope-ai-516413.iam.gserviceaccount.com` |
| `google_storage_bucket_iam_member.ingestion_bucket_metadata` | `b/reposcope-ai-516413-landing/roles/storage.legacyBucketReader/serviceAccount:reposcope-ingestion@reposcope-ai-516413.iam.gserviceaccount.com` |
| `google_storage_bucket_iam_member.ingestion_objects` | `b/reposcope-ai-516413-landing/roles/storage.objectUser/serviceAccount:reposcope-ingestion@reposcope-ai-516413.iam.gserviceaccount.com` |
| `google_storage_bucket_object.airflow_dag[0]` | `europe-west9-reposcope-airf-08d4b5ea-bucket-dags/reposcope_pipeline.py` |
| `google_storage_bucket_object.airflow_settings[0]` | `europe-west9-reposcope-airf-08d4b5ea-bucket-dags/config/settings.yaml` |

## dbt-managed warehouse objects

Terraform provisions the six datasets and the three durable raw tables. dbt creates and maintains the models and snapshot below. Test queries are jobs rather than additional permanent model tables.

| Object | Kind | Materialization |
| --- | --- | --- |
| `reposcope-ai-516413.reposcope_analytics.observed_issue_changes` | model | view |
| `reposcope-ai-516413.reposcope_analytics.observed_status_summary` | model | view |
| `reposcope-ai-516413.reposcope_analytics.resolution_metrics` | model | view |
| `reposcope-ai-516413.reposcope_analytics.stale_issues` | model | view |
| `reposcope-ai-516413.reposcope_analytics.weekly_activity` | model | view |
| `reposcope-ai-516413.reposcope_curated.issues` | model | table |
| `reposcope-ai-516413.reposcope_curated.milestones` | model | table |
| `reposcope-ai-516413.reposcope_curated.repositories` | model | table |
| `reposcope-ai-516413.reposcope_marts.dim_author` | model | table |
| `reposcope-ai-516413.reposcope_marts.dim_date` | model | table |
| `reposcope-ai-516413.reposcope_marts.dim_milestone` | model | table |
| `reposcope-ai-516413.reposcope_marts.dim_repository` | model | table |
| `reposcope-ai-516413.reposcope_marts.fct_issues` | model | table |
| `reposcope-ai-516413.reposcope_snapshots.issues_snapshot` | snapshot | snapshot |
| `reposcope-ai-516413.reposcope_staging.stg_issues` | model | view |
| `reposcope-ai-516413.reposcope_staging.stg_milestones` | model | view |
| `reposcope-ai-516413.reposcope_staging.stg_repositories` | model | view |

## Runtime and Google-managed components

- Cloud Build builds Docker images and pushes them to Artifact Registry. Images are deployed by digest; the local Docker daemon is not used.
- Composer creates and manages its environment internals and DAG bucket. Terraform owns the DAG/config objects uploaded to that bucket.
- The loader creates temporary BigQuery staging tables, deletes them after use, and applies a one-day expiry fallback.
- Cloud Run and Composer emit platform logs; no custom log sink is defined in this project.
- Vertex model inference uses the approved global endpoint. Regional storage and compute remain in Paris.
- Workflows and Cloud Scheduler API enablement remains managed, but their old workflow/scheduler runtime resources were removed.
