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
