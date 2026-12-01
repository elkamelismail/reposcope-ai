resource "google_service_account" "analyst" {
  project      = local.gcp.project_id
  account_id   = local.settings.agent.service_account_id
  display_name = "RepoScope read-only analyst"
  depends_on   = [google_project_service.required["iam.googleapis.com"]]
}

resource "google_bigquery_dataset_iam_member" "analyst_reader" {
  for_each   = toset(["analytics", "marts", "snapshots"])
  project    = local.gcp.project_id
  dataset_id = google_bigquery_dataset.transformation[each.value].dataset_id
  role       = "roles/bigquery.dataViewer"
  member     = "serviceAccount:${google_service_account.analyst.email}"
}

resource "google_project_iam_member" "analyst_jobs" {
  project = local.gcp.project_id
  role    = "roles/bigquery.jobUser"
  member  = "serviceAccount:${google_service_account.analyst.email}"
}

resource "google_project_iam_member" "analyst_model" {
  project = local.gcp.project_id
  role    = "roles/aiplatform.user"
  member  = "serviceAccount:${google_service_account.analyst.email}"
}

resource "google_cloud_run_v2_service" "analyst" {
  count               = local.settings.agent.enabled && try(local.images.analyst, "") != "" ? 1 : 0
  project             = local.gcp.project_id
  location            = local.gcp.region
  name                = local.settings.agent.service_name
  deletion_protection = false
  ingress             = "INGRESS_TRAFFIC_ALL"
  template {
    service_account                  = google_service_account.analyst.email
    max_instance_request_concurrency = 4
    timeout                          = "300s"
    scaling {
      min_instance_count = 0
      max_instance_count = 1
    }
    containers {
      image = try(local.images.analyst, "")
      ports { container_port = 8080 }
      resources { limits = { cpu = "1", memory = "1Gi" } }
    }
  }
  depends_on = [google_project_service.required["aiplatform.googleapis.com"], google_bigquery_dataset_iam_member.analyst_reader, google_project_iam_member.analyst_model, google_project_iam_member.analyst_jobs]
}

output "analyst_url" {
  value = try(google_cloud_run_v2_service.analyst[0].uri, null)
}


resource "google_cloud_run_v2_job" "analyst_check" {
  count               = local.settings.agent.enabled && try(local.images.analyst, "") != "" ? 1 : 0
  project             = local.gcp.project_id
  location            = local.gcp.region
  name                = "${local.settings.agent.service_name}-check"
  deletion_protection = false
  template {
    task_count = 1
    template {
      service_account = google_service_account.analyst.email
      timeout         = "300s"
      max_retries     = 0
      containers {
        image   = try(local.images.analyst, "")
        command = ["python"]
        args    = ["-c", "from agent.analyst import ask; r=ask('Compare median closure times with sample sizes and explain coverage limitations'); assert r['evidence']; print(r['answer']); print('ANALYST_SMOKE_TEST_PASSED')"]
        resources { limits = { cpu = "1", memory = "1Gi" } }
      }
    }
  }
  depends_on = [google_project_iam_member.analyst_model, google_project_iam_member.analyst_jobs, google_bigquery_dataset_iam_member.analyst_reader]
}
