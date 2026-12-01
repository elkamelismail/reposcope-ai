resource "google_service_account" "airflow" {
  project      = local.gcp.project_id
  account_id   = local.settings.airflow.service_account_id
  display_name = "RepoScope Airflow orchestrator"
  depends_on   = [google_project_service.required["iam.googleapis.com"]]
}

resource "google_project_iam_member" "airflow_worker" {
  project = local.gcp.project_id
  role    = "roles/composer.worker"
  member  = "serviceAccount:${google_service_account.airflow.email}"
}

resource "google_project_iam_member" "airflow_run_viewer" {
  project = local.gcp.project_id
  role    = "roles/run.viewer"
  member  = "serviceAccount:${google_service_account.airflow.email}"
}

resource "google_cloud_run_v2_job_iam_member" "airflow_invoke" {
  for_each = local.settings.airflow.enabled ? google_cloud_run_v2_job.pipeline : {}
  project  = local.gcp.project_id
  location = local.gcp.region
  name     = each.value.name
  role     = "roles/run.invoker"
  member   = "serviceAccount:${google_service_account.airflow.email}"
}

resource "google_composer_environment" "airflow" {
  count   = local.settings.airflow.enabled ? 1 : 0
  project = local.gcp.project_id
  region  = local.gcp.region
  name    = local.settings.airflow.environment_name
  labels  = local.labels
  config {
    environment_size = local.settings.airflow.environment_size
    node_config {
      service_account = google_service_account.airflow.email
    }
    software_config {
      image_version = local.settings.airflow.image_version
      env_variables = {
        REPOSCOPE_SETTINGS_PATH = "/home/airflow/gcs/dags/config/settings.yaml"
      }

    }
  }
  depends_on = [google_project_service.required["composer.googleapis.com"],
    google_project_iam_member.airflow_worker,
    google_project_iam_member.airflow_run_viewer,
  google_cloud_run_v2_job_iam_member.airflow_invoke]
  timeouts {
    create = "60m"
    update = "60m"
    delete = "60m"
  }
}

resource "google_storage_bucket_object" "airflow_settings" {
  count        = local.settings.airflow.enabled ? 1 : 0
  bucket       = split("/", google_composer_environment.airflow[0].config[0].dag_gcs_prefix)[2]
  name         = "dags/config/settings.yaml"
  source       = "${path.module}/../config/settings.yaml"
  content_type = "application/yaml"
}

resource "google_storage_bucket_object" "airflow_dag" {
  count        = local.settings.airflow.enabled ? 1 : 0
  bucket       = split("/", google_composer_environment.airflow[0].config[0].dag_gcs_prefix)[2]
  name         = "dags/reposcope_pipeline.py"
  source       = "${path.module}/../orchestration/dags/reposcope_pipeline.py"
  content_type = "text/x-python"
  depends_on   = [google_storage_bucket_object.airflow_settings]
}

output "airflow_url" {
  value = try(google_composer_environment.airflow[0].config[0].airflow_uri, null)
}
