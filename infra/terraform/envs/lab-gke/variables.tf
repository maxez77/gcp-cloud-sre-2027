variable "project_id" {
  description = "Identifiant du projet GCP cible."
  type        = string
}

variable "region" {
  description = "Région GCP (ADR-0001 : europe-west9)."
  type        = string
  default     = "europe-west9"

  validation {
    condition     = var.region == "europe-west9"
    error_message = "ADR-0001 : la région du lab GKE doit être europe-west9."
  }
}

variable "authorized_operator_cidr" {
  description = "IP publique /32 unique de Maxime (passée via TF_VAR_authorized_operator_cidr, jamais commitée)."
  type        = string
  sensitive   = true
}

variable "api_runtime_sa_email" {
  description = "Email du SA runtime existant (ex. sa-api-runtime-dev@<project>.iam.gserviceaccount.com)."
  type        = string
}
