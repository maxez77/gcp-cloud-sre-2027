variable "project_id" {
  description = "Identifiant du projet GCP dev (ex. aegis-sre-dev-xxxx)."
  type        = string
}

variable "project_number" {
  description = "Numéro du projet GCP dev."
  type        = string
}

variable "billing_account_id" {
  description = "Identifiant du compte Cloud Billing (fourni via variable TF_VAR_billing_account_id, jamais commité)."
  type        = string
  sensitive   = true
}

variable "region" {
  description = "Région GCP principale (ADR-0001 : europe-west9 Paris)."
  type        = string
  default     = "europe-west9"

  validation {
    condition     = var.region == "europe-west9"
    error_message = "ADR-0001 : la région de l'environnement dev doit être europe-west9."
  }
}

variable "environment" {
  description = "Nom d'environnement."
  type        = string
  default     = "dev"

  validation {
    condition     = var.environment == "dev"
    error_message = "Ce répertoire cible exclusivement l'environnement dev."
  }
}

variable "state_bucket_name" {
  description = "Nom du bucket GCS contenant le state Terraform."
  type        = string
}

variable "monthly_budget_eur" {
  description = "Plafond mensuel FinOps en EUR."
  type        = number
  default     = 15

  validation {
    condition     = var.monthly_budget_eur >= 1 && var.monthly_budget_eur <= 15
    error_message = "Le budget dev est plafonné à 15 EUR/mois."
  }
}

variable "telemetry_api_image_digest" {
  description = "URI Artifact Registry épinglée @sha256:... de telemetry-api (vide avant M1)."
  type        = string
  default     = ""
}

variable "sre_assistant_image_digest" {
  description = "URI Artifact Registry épinglée @sha256:... de sre-assistant (vide avant M2)."
  type        = string
  default     = ""
}

variable "vertex_model_name" {
  description = "Modèle Gemini Flash Vertex AI pour sre-assistant."
  type        = string
  default     = "gemini-3.8-flash"

  validation {
    condition     = can(regex("^[a-z0-9][a-z0-9.-]{2,63}$", var.vertex_model_name))
    error_message = "SECURITY_BLOCK : vertex_model_name invalide."
  }
}

variable "allowed_invokers" {
  description = "Identités IAM autorisées à invoquer telemetry-api (jamais allUsers)."
  type        = set(string)
  default     = []
}

variable "alert_email" {
  description = "Email de réception des alertes SRE/Sécurité (passé via TF_VAR_alert_email)."
  type        = string
  default     = ""
  sensitive   = true
}

variable "github_owner" {
  description = "Propriétaire GitHub exact pour activer WIF OIDC en M3 (vide = module désactivé)."
  type        = string
  default     = ""
}

variable "github_owner_id" {
  description = "ID numérique immuable du propriétaire GitHub pour WIF OIDC."
  type        = string
  default     = ""
}

variable "github_repo" {
  description = "Nom exact du dépôt GitHub pour activer WIF OIDC en M3 (vide = module désactivé)."
  type        = string
  default     = ""
}

variable "github_repo_id" {
  description = "ID numérique immuable du dépôt GitHub pour WIF OIDC."
  type        = string
  default     = ""
}
