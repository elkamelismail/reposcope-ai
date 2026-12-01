locals {
  settings = yamldecode(file(var.settings_path))
  gcp      = local.settings.gcp
  landing  = local.settings.landing
  labels = {
    application = "reposcope-ai"
    managed_by  = "terraform"
  }
}

provider "google" {
  project = local.gcp.project_id
  region  = local.gcp.region
}
