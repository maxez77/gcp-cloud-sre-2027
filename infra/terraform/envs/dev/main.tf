# Socle M0 — Environnement dev (europe-west9, budget max 15 EUR/mois)

module "iam_service_accounts" {
  source = "../../modules/iam-service-accounts"

  project_id        = var.project_id
  environment       = var.environment
  state_bucket_name = var.state_bucket_name
}

module "finops_budget" {
  source = "../../modules/finops-budget"

  billing_account_id = var.billing_account_id
  project_number     = var.project_number
  display_name       = "aegis-sre-${var.environment}-budget-${var.monthly_budget_eur}eur"
  monthly_budget_eur = var.monthly_budget_eur
}

# Dépôt Artifact Registry (keepCount <= 5 pour rester dans le Free Tier 0.5 GiB ; Artifact Analysis Scanning OFF)
resource "google_artifact_registry_repository" "containers" {
  project       = var.project_id
  location      = var.region
  repository_id = "aegis-sre-${var.environment}"
  description   = "Images conteneurs Aegis-SRE (${var.environment}) — nettoyage automatique <= 5 tags."
  format        = "DOCKER"

  cleanup_policy_dry_run = false

  cleanup_policies {
    id     = "keep-recent-5"
    action = "KEEP"
    most_recent_versions {
      keep_count = 5
    }
  }
}
