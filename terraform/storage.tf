resource "google_storage_bucket" "landing" {
  project                     = local.gcp.project_id
  name                        = local.landing.bucket_name
  location                    = local.gcp.region
  storage_class               = "STANDARD"
  uniform_bucket_level_access = true
  public_access_prevention    = "enforced"
  force_destroy               = false
  labels                      = local.labels

  depends_on = [google_project_service.required["storage.googleapis.com"]]
}
