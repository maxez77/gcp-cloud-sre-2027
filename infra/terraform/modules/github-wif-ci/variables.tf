variable "project_id" {
  description = "Identifiant du projet GCP."
  type        = string
}

variable "environment" {
  description = "Environnement cible (dev/staging/prod)."
  type        = string
}

variable "pool_id" {
  description = "Identifiant du Workload Identity Pool (4-32 chars)."
  type        = string
  default     = "github-actions-pool"

  validation {
    condition     = can(regex("^[a-z0-9-]{4,32}$", var.pool_id))
    error_message = "pool_id doit contenir entre 4 et 32 caractères [a-z0-9-]."
  }
}

variable "provider_id" {
  description = "Identifiant du Workload Identity Provider."
  type        = string
  default     = "github-oidc"

  validation {
    condition     = can(regex("^[a-z0-9-]{4,32}$", var.provider_id))
    error_message = "provider_id doit contenir entre 4 et 32 caractères [a-z0-9-]."
  }
}

variable "github_owner" {
  description = "Propriétaire GitHub autorisé (utilisateur ou organisation exacte)."
  type        = string

  validation {
    condition     = can(regex("^[A-Za-z0-9](?:[A-Za-z0-9-]{0,37}[A-Za-z0-9])?$", var.github_owner))
    error_message = "SECURITY_BLOCK : github_owner invalide (aucun wildcard autorisé)."
  }
}

variable "github_owner_id" {
  description = "ID numérique immuable du propriétaire GitHub (anti-reclaim)."
  type        = string

  validation {
    condition     = can(regex("^[0-9]{1,20}$", var.github_owner_id))
    error_message = "SECURITY_BLOCK : github_owner_id doit être un identifiant numérique GitHub immuable."
  }
}

variable "github_repo" {
  description = "Nom exact du dépôt GitHub autorisé."
  type        = string

  validation {
    condition     = can(regex("^[A-Za-z0-9._-]{1,100}$", var.github_repo)) && !strcontains(var.github_repo, "*")
    error_message = "SECURITY_BLOCK : github_repo invalide (aucun wildcard autorisé)."
  }
}

variable "github_repo_id" {
  description = "ID numérique immuable du dépôt GitHub (anti-rename/reclaim)."
  type        = string

  validation {
    condition     = can(regex("^[0-9]{1,20}$", var.github_repo_id))
    error_message = "SECURITY_BLOCK : github_repo_id doit être un identifiant numérique GitHub immuable."
  }
}

variable "allowed_ref" {
  description = "Référence Git autorisée (branche protégée uniquement)."
  type        = string
  default     = "refs/heads/main"

  validation {
    condition     = can(regex("^refs/heads/[A-Za-z0-9._/-]+$", var.allowed_ref)) && !strcontains(var.allowed_ref, "*")
    error_message = "SECURITY_BLOCK : allowed_ref doit être une branche exacte refs/heads/<nom>."
  }
}

variable "allowed_workflow_path" {
  description = "Chemin exact du workflow GitHub autorisé à obtenir le token WIF."
  type        = string
  default     = ".github/workflows/ci-security-iac.yml"

  validation {
    condition     = can(regex("^\\.github/workflows/[A-Za-z0-9._-]+\\.ya?ml$", var.allowed_workflow_path))
    error_message = "SECURITY_BLOCK : allowed_workflow_path doit cibler un fichier .github/workflows/*.yml exact."
  }
}

variable "tf_plan_service_account_name" {
  description = "Resource name complet du SA lecture seule (projects/<id>/serviceAccounts/<email>)."
  type        = string

  validation {
    condition     = can(regex("^projects/[a-z0-9-]+/serviceAccounts/[a-z0-9-]+@[a-z0-9-]+\\.iam\\.gserviceaccount\\.com$", var.tf_plan_service_account_name))
    error_message = "tf_plan_service_account_name doit être un resource name complet de Service Account GCP."
  }
}
