resource "google_service_account" "ingestion" {
  project      = local.gcp.project_id
  account_id   = local.landing.ingestion_service_account_id
  display_name = "RepoScope ingestion"
  description  = "Uploads landing files and loads raw BigQuery observations. No private key created."

  depends_on = [google_project_service.required["iam.googleapis.com"]]
}

resource "google_storage_bucket_iam_member" "ingestion_objects" {
  bucket = google_storage_bucket.landing.name
  role   = "roles/storage.objectUser"
  member = "serviceAccount:${google_service_account.ingestion.email}"
}

resource "google_bigquery_dataset_iam_member" "ingestion_writer" {
  project    = local.gcp.project_id
  dataset_id = google_bigquery_dataset.raw.dataset_id
  role       = "roles/bigquery.dataEditor"
  member     = "serviceAccount:${google_service_account.ingestion.email}"
}

resource "google_project_iam_member" "ingestion_jobs" {
  project = local.gcp.project_id
  role    = "roles/bigquery.jobUser"
  member  = "serviceAccount:${google_service_account.ingestion.email}"
}
