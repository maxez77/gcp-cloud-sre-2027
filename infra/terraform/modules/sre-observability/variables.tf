variable "project_id" {
  description = "Identifiant du projet GCP cible."
  type        = string
}

variable "alert_email" {
  description = "Adresse email de réception des alertes SRE et Sécurité."
  type        = string
  sensitive   = true
}

variable "cloud_run_service_name" {
  description = "Nom du service Cloud Run supervisé."
  type        = string
  default     = "telemetry-api"
}
