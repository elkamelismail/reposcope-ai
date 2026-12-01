output "project_id" {
  value = local.gcp.project_id
}

output "region" {
  value = local.gcp.region
}

output "landing_bucket" {
  value = google_storage_bucket.landing.name
}

output "raw_dataset" {
  value = google_bigquery_dataset.raw.dataset_id
}

output "raw_tables" {
  value = { for entity, table in google_bigquery_table.raw : entity => table.table_id }
}

output "ingestion_service_account" {
  value = google_service_account.ingestion.email
}
