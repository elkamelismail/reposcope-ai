resource "google_bigquery_dataset" "raw" {
  project                    = local.gcp.project_id
  dataset_id                 = local.landing.dataset_id
  friendly_name              = "RepoScope raw GitHub observations"
  description                = "Append-only observations; one entity per collection run."
  location                   = local.gcp.bigquery_location
  delete_contents_on_destroy = false
  labels                     = local.labels

  depends_on = [google_project_service.required["bigquery.googleapis.com"]]
}

resource "google_bigquery_table" "raw" {
  for_each            = local.landing.tables
  project             = local.gcp.project_id
  dataset_id          = google_bigquery_dataset.raw.dataset_id
  table_id            = each.value
  deletion_protection = var.deletion_protection
  description         = "Raw ${each.key}: one GitHub entity per repository and collection run."
  labels              = local.labels
  schema              = file("${path.module}/schemas/raw_entity.json")
  clustering          = ["repository", "entity_id"]

  time_partitioning {
    type  = "DAY"
    field = "collected_at"
  }
}
