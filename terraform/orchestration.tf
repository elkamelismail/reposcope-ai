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
