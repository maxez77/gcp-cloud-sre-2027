variable "project_id" {
  description = "Identifiant du projet GCP cible."
  type        = string
}

variable "region" {
  description = "Région Cloud Run (europe-west9)."
  type        = string
}

variable "service_name" {
  description = "Nom du service Cloud Run."
  type        = string
}

variable "image_digest_uri" {
  description = "URI complète de l'image Artifact Registry (europe-west9) épinglée par digest @sha256:..."
  type        = string

  validation {
    condition     = can(regex("^europe-west9-docker\\.pkg\\.dev/.+@sha256:[a-f0-9]{64}$", var.image_digest_uri))
    error_message = "SECURITY_BLOCK : l'image doit provenir de europe-west9-docker.pkg.dev et être épinglée par digest @sha256:<64 hex>."
  }
}

variable "service_account_email" {
  description = "Service Account runtime dédié (moindre privilège)."
  type        = string
}

variable "allowed_invokers" {
  description = "Liste stricte des identités IAM autorisées à invoquer le service (format user/serviceAccount/group nominatif uniquement)."
  type        = set(string)

  validation {
    condition = (
      length(var.allowed_invokers) > 0 &&
      !contains(var.allowed_invokers, "allUsers") &&
      !contains(var.allowed_invokers, "allAuthenticatedUsers") &&
      alltrue([
        for m in var.allowed_invokers : can(regex("^(user|serviceAccount|group):[^@\\s]+@[^@\\s]+\\.[^@\\s]+$", m))
      ])
    )
    error_message = "SECURITY_BLOCK : chaque invoker doit être nominatif (user/serviceAccount/group:email) — aucun accès public/domaine autorisé."
  }
}

variable "environment" {
  description = "Environnement applicatif (dev ou prod)."
  type        = string
  default     = "dev"
}

variable "max_instance_count" {
  description = "Plafond anti-DoS / FinOps d'instances Cloud Run."
  type        = number
  default     = 2

  validation {
    condition     = var.max_instance_count >= 1 && var.max_instance_count <= 3
    error_message = "FINOPS_BLOCK : max_instance_count doit rester entre 1 et 3."
  }
}

variable "timeout_seconds" {
  description = "Timeout maximal par requête Cloud Run (borné <= 30s)."
  type        = number
  default     = 15

  validation {
    condition     = var.timeout_seconds >= 5 && var.timeout_seconds <= 30
    error_message = "FINOPS_BLOCK : timeout_seconds doit rester entre 5 et 30s."
  }
}

variable "extra_env_vars" {
  description = "Variables d'environnement non sensibles additionnelles pour le conteneur."
  type        = map(string)
  default     = {}
}
