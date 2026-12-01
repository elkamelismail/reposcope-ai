resource "google_bigquery_dataset" "transformation" {
  for_each                   = local.settings.transformation.datasets
  project                    = local.gcp.project_id
  dataset_id                 = each.value
  location                   = local.gcp.bigquery_location
  description                = "RepoScope ${each.key} layer, managed by dbt."
  delete_contents_on_destroy = false
  labels                     = local.labels

  depends_on = [google_project_service.required["bigquery.googleapis.com"]]
}

resource "google_service_account" "transformation" {
  project      = local.gcp.project_id
  account_id   = local.settings.transformation.service_account_id
  display_name = "RepoScope dbt transformation"

  depends_on = [google_project_service.required["iam.googleapis.com"]]
}

resource "google_bigquery_dataset_iam_member" "transformation_raw_reader" {
  project    = local.gcp.project_id
  dataset_id = google_bigquery_dataset.raw.dataset_id
  role       = "roles/bigquery.dataViewer"
  member     = "serviceAccount:${google_service_account.transformation.email}"
}

resource "google_bigquery_dataset_iam_member" "transformation_writer" {
  for_each   = google_bigquery_dataset.transformation
  project    = local.gcp.project_id
  dataset_id = each.value.dataset_id
  role       = "roles/bigquery.dataEditor"
  member     = "serviceAccount:${google_service_account.transformation.email}"
}

resource "google_project_iam_member" "transformation_jobs" {
  project = local.gcp.project_id
  role    = "roles/bigquery.jobUser"
  member  = "serviceAccount:${google_service_account.transformation.email}"
}
