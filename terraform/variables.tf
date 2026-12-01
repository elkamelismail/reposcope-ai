variable "settings_path" {
  description = "Shared YAML configuration; relative paths resolve from this Terraform root."
  type        = string
  default     = "../config/settings.yaml"
}

variable "deletion_protection" {
  description = "Protect BigQuery tables from accidental deletion. Disable explicitly for teardown."
  type        = bool
  default     = true
}
