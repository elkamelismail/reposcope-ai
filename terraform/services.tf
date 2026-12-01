resource "google_project_service" "required" {
  for_each = toset([
    "serviceusage.googleapis.com",
    "storage.googleapis.com",
    "bigquery.googleapis.com",
    "iam.googleapis.com",
    "run.googleapis.com",
    "artifactregistry.googleapis.com",
    "cloudbuild.googleapis.com",
    # Keep prior API enablement managed; their runtime resources have been retired.
    "workflows.googleapis.com",
    "workflowexecutions.googleapis.com",
    "cloudscheduler.googleapis.com",
    "composer.googleapis.com",
    "aiplatform.googleapis.com",
  ])
  project            = local.gcp.project_id
  service            = each.value
  disable_on_destroy = false
}
