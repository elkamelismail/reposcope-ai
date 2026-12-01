locals {
  runtime = local.settings.orchestration
  images  = try(yamldecode(file("${path.module}/../config/images.yaml")), {})
  jobs = {
    ingestion = {
      name    = local.runtime.ingestion_job
      account = google_service_account.ingestion.email
      memory  = "1Gi"
    }
    transformation = {
      name    = local.runtime.transformation_job
      account = google_service_account.transformation.email
      memory  = "2Gi"
    }
  }
}

resource "google_cloud_run_v2_job" "pipeline" {
  for_each            = local.runtime.enabled ? local.jobs : {}
  project             = local.gcp.project_id
  location            = local.gcp.region
  name                = each.value.name
  deletion_protection = false
  labels              = local.labels

  template {
    task_count  = 1
    parallelism = 1
    template {
      service_account = each.value.account
      timeout         = "900s"
      max_retries     = 0
      containers {
        image = local.images[each.key]
        resources {
          limits = { cpu = "1", memory = each.value.memory }
        }
      }
    }
  }
  depends_on = [google_project_service.required["run.googleapis.com"],
    google_bigquery_dataset_iam_member.ingestion_writer,
    google_bigquery_dataset_iam_member.transformation_writer,
  google_storage_bucket_iam_member.ingestion_bucket_metadata]
}

resource "google_service_account" "workflow" {
  project      = local.gcp.project_id
  account_id   = local.runtime.workflow_service_account_id
  display_name = "RepoScope workflow"
  depends_on   = [google_project_service.required["iam.googleapis.com"]]
}

resource "google_service_account" "scheduler" {
  project      = local.gcp.project_id
  account_id   = local.runtime.scheduler_service_account_id
  display_name = "RepoScope scheduler"
  depends_on   = [google_project_service.required["iam.googleapis.com"]]
}

resource "google_cloud_run_v2_job_iam_member" "workflow_invoke" {
  for_each = google_cloud_run_v2_job.pipeline
  project  = local.gcp.project_id
  location = local.gcp.region
  name     = each.value.name
  role     = "roles/run.invoker"
  member   = "serviceAccount:${google_service_account.workflow.email}"
}

resource "google_project_iam_member" "workflow_run_viewer" {
  project = local.gcp.project_id
  role    = "roles/run.viewer"
  member  = "serviceAccount:${google_service_account.workflow.email}"
}

resource "google_workflows_workflow" "pipeline" {
  count           = local.runtime.enabled ? 1 : 0
  project         = local.gcp.project_id
  region          = local.gcp.region
  name            = local.runtime.workflow_name
  description     = "Collect and load, then freshness and dbt build."
  service_account = google_service_account.workflow.email
  call_log_level  = "LOG_ERRORS_ONLY"
  labels          = local.labels
  source_contents = templatefile("${path.module}/../orchestration/workflow.yaml", {
    ingestion_job      = google_cloud_run_v2_job.pipeline["ingestion"].id
    transformation_job = google_cloud_run_v2_job.pipeline["transformation"].id
  })
  depends_on = [google_project_service.required["workflows.googleapis.com"],
  google_cloud_run_v2_job_iam_member.workflow_invoke, google_project_iam_member.workflow_run_viewer]
}

resource "google_project_iam_member" "scheduler_invoke" {
  count   = local.runtime.enabled ? 1 : 0
  project = local.gcp.project_id
  role    = "roles/workflows.invoker"
  member  = "serviceAccount:${google_service_account.scheduler.email}"
}

resource "google_cloud_scheduler_job" "pipeline" {
  count            = local.runtime.enabled ? 1 : 0
  project          = local.gcp.project_id
  region           = local.gcp.region
  name             = local.runtime.schedule_name
  schedule         = local.runtime.schedule
  time_zone        = local.runtime.time_zone
  paused           = local.runtime.schedule_paused
  attempt_deadline = "60s"
  retry_config { retry_count = 0 }
  http_target {
    uri         = "https://workflowexecutions.googleapis.com/v1/${google_workflows_workflow.pipeline[0].id}/executions"
    http_method = "POST"
    headers     = { "Content-Type" = "application/json" }
    body        = base64encode(jsonencode({ argument = "{}" }))
    oauth_token {
      service_account_email = google_service_account.scheduler.email
      scope                 = "https://www.googleapis.com/auth/cloud-platform"
    }
  }
  depends_on = [google_project_service.required["cloudscheduler.googleapis.com"],
  google_project_iam_member.scheduler_invoke]
}
