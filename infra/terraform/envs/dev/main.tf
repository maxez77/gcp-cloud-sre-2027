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

  docker_config {
    immutable_tags = true
  }

  cleanup_policies {
    id     = "keep-recent-5"
    action = "KEEP"
    most_recent_versions {
      keep_count = 5
    }
  }

  # Obligatoire sur GCP : KEEP seul ne supprime rien ; DELETE purge les anciennes images hors top 5
  cleanup_policies {
    id     = "delete-older-than-30d"
    action = "DELETE"
    condition {
      tag_state  = "ANY"
      older_than = "2592000s"
    }
  }
}

# M1 — Cloud Run telemetry-api durci (IAM obligatoire, scale-to-zero, digest @sha256)
module "telemetry_api_cloud_run" {
  count  = var.telemetry_api_image_digest != "" ? 1 : 0
  source = "../../modules/cloud-run-service"

  project_id            = var.project_id
  region                = var.region
  service_name          = "telemetry-api"
  image_digest_uri      = var.telemetry_api_image_digest
  service_account_email = module.iam_service_accounts.api_runtime_sa_email
  allowed_invokers      = var.allowed_invokers
  environment           = var.environment
  max_instance_count    = 2
}

# M2 — Cloud Run sre-assistant durci (SA strictement READ-ONLY, Vertex AI IAM natif, max=1)
module "sre_assistant_cloud_run" {
  count  = var.sre_assistant_image_digest != "" ? 1 : 0
  source = "../../modules/cloud-run-service"

  project_id            = var.project_id
  region                = var.region
  service_name          = "sre-assistant"
  image_digest_uri      = var.sre_assistant_image_digest
  service_account_email = module.iam_service_accounts.agent_runtime_sa_email
  allowed_invokers      = var.allowed_invokers
  environment           = var.environment
  max_instance_count    = 1
  timeout_seconds       = 30

  extra_env_vars = {
    PLANNER_MODE      = "vertex"
    GCP_PROJECT_ID    = var.project_id
    VERTEX_LOCATION   = "eu"
    MODEL_NAME        = var.vertex_model_name
    MAX_AGENT_STEPS   = "6"
    MAX_OUTPUT_TOKENS = "2048"
    TIMEOUT_SECONDS   = "15"
    RATE_LIMIT_RPM    = "6"
  }
}

# M1 — Observabilité SRE + Alertes Sécurité compensatoires (CreateServiceAccountKey, 5xx, exclusion /healthz)
module "sre_observability" {
  count  = var.alert_email != "" ? 1 : 0
  source = "../../modules/sre-observability"

  project_id             = var.project_id
  alert_email            = var.alert_email
  cloud_run_service_name = "telemetry-api"
}

# M3 — Workload Identity Federation OIDC GitHub Actions (optionnel, 0 clé JSON, SA lecture seule uniquement)
module "github_wif_ci" {
  count  = var.github_owner != "" && var.github_repo != "" && var.github_owner_id != "" && var.github_repo_id != "" ? 1 : 0
  source = "../../modules/github-wif-ci"

  project_id                   = var.project_id
  environment                  = var.environment
  github_owner                 = var.github_owner
  github_owner_id              = var.github_owner_id
  github_repo                  = var.github_repo
  github_repo_id               = var.github_repo_id
  tf_plan_service_account_name = "projects/${var.project_id}/serviceAccounts/${module.iam_service_accounts.tf_plan_sa_email}"
}
