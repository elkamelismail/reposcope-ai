resource "google_artifact_registry_repository" "images" {
  project       = local.gcp.project_id
  location      = local.gcp.region
  repository_id = local.settings.orchestration.artifact_repository
  format        = "DOCKER"
  description   = "RepoScope pipeline images"
  labels        = local.labels

  depends_on = [google_project_service.required["artifactregistry.googleapis.com"]]
}

resource "google_storage_bucket" "build" {
  project                     = local.gcp.project_id
  name                        = local.settings.orchestration.build_bucket
  location                    = local.gcp.region
  uniform_bucket_level_access = true
  public_access_prevention    = "enforced"
  force_destroy               = false
  labels                      = local.labels

  lifecycle_rule {
    condition { age = 7 }
    action { type = "Delete" }
  }
  depends_on = [google_project_service.required["storage.googleapis.com"]]
}

resource "google_service_account" "build" {
  project      = local.gcp.project_id
  account_id   = local.settings.orchestration.build_service_account_id
  display_name = "RepoScope image builder"
  depends_on   = [google_project_service.required["iam.googleapis.com"]]
}

resource "google_artifact_registry_repository_iam_member" "build_writer" {
  project    = local.gcp.project_id
  location   = google_artifact_registry_repository.images.location
  repository = google_artifact_registry_repository.images.name
  role       = "roles/artifactregistry.writer"
  member     = "serviceAccount:${google_service_account.build.email}"
}

resource "google_storage_bucket_iam_member" "build_objects" {
  bucket = google_storage_bucket.build.name
  role   = "roles/storage.objectAdmin"
  member = "serviceAccount:${google_service_account.build.email}"
}

resource "google_storage_bucket_iam_member" "build_bucket_metadata" {
  bucket = google_storage_bucket.build.name
  role   = "roles/storage.legacyBucketReader"
  member = "serviceAccount:${google_service_account.build.email}"
}

resource "google_storage_bucket_iam_member" "ingestion_bucket_metadata" {
  bucket = google_storage_bucket.landing.name
  role   = "roles/storage.legacyBucketReader"
  member = "serviceAccount:${google_service_account.ingestion.email}"
}
