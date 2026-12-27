variable "billing_account_id" {
  description = "Identifiant du compte Google Cloud Billing (format XXXXXX-XXXXXX-XXXXXX)."
  type        = string
  sensitive   = true
}

variable "project_number" {
  description = "Numéro du projet GCP cible (projects/<PROJECT_NUMBER>)."
  type        = string
}

variable "display_name" {
  description = "Nom lisible du budget FinOps."
  type        = string
  default     = "aegis-sre-dev-monthly-budget"
}

variable "monthly_budget_eur" {
  description = "Plafond budgétaire mensuel en EUR (plafonné à 15 EUR en dev)."
  type        = number
  default     = 15

  validation {
    condition     = var.monthly_budget_eur >= 1 && var.monthly_budget_eur <= 15
    error_message = "Le budget mensuel dev doit rester compris entre 1 et 15 EUR."
  }
}
