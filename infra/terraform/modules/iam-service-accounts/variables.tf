variable "project_id" {
  description = "Identifiant du projet GCP cible (ex. aegis-sre-dev)."
  type        = string
}

variable "environment" {
  description = "Environnement cible (dev ou prod)."
  type        = string

  validation {
    condition     = contains(["dev", "prod"], var.environment)
    error_message = "environment doit être 'dev' ou 'prod'."
  }
}

variable "state_bucket_name" {
  description = "Nom du bucket GCS stockant le state Terraform (lecture seule pour sa-tf-plan)."
  type        = string
}
