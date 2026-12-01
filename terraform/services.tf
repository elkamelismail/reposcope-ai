resource "google_project_service" "required" {
  for_each = toset([
    "serviceusage.googleapis.com",
    "storage.googleapis.com",
    "bigquery.googleapis.com",
    "iam.googleapis.com",
  ])
  project            = local.gcp.project_id
  service            = each.value
  disable_on_destroy = false
}
