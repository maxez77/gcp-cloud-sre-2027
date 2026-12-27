# Service Accounts dédiés — Moindre privilège strict (ADR-0003)
# Interdiction absolue : aucune ressource google_service_account_key, aucun roles/owner ou roles/editor.

locals {
  api_runtime_roles = toset([
    "roles/logging.logWriter",
    "roles/monitoring.metricWriter",
    "roles/cloudtrace.agent",
  ])

  # Agent SRE strictement READ-ONLY sur l'infra + Vertex AI IAM natif (zéro Secret Manager)
  agent_runtime_roles = toset([
    "roles/aiplatform.user",
    "roles/logging.viewer",
    "roles/monitoring.viewer",
    "roles/run.viewer",
    "roles/logging.logWriter",
  ])

  # sa-tf-plan : rôles *.viewer ciblés (pas de roles/viewer global)
  tf_plan_roles = toset([
    "roles/run.viewer",
    "roles/artifactregistry.reader",
    "roles/monitoring.viewer",
    "roles/iam.securityReviewer",
  ])
}

resource "google_service_account" "api_runtime" {
  project      = var.project_id
  account_id   = "sa-api-runtime-${var.environment}"
  display_name = "Aegis-SRE Telemetry API Runtime (${var.environment})"
  description  = "Service Account runtime dédié à telemetry-api sur Cloud Run (moindre privilège)."
}

resource "google_service_account" "agent_runtime" {
  project      = var.project_id
  account_id   = "sa-agent-runtime-${var.environment}"
  display_name = "Aegis-SRE Assistant Runtime Read-Only (${var.environment})"
  description  = "Service Account runtime strictement read-only pour sre-assistant (ADK + Vertex AI)."
}

resource "google_service_account" "tf_plan" {
  project      = var.project_id
  account_id   = "sa-tf-plan-${var.environment}"
  display_name = "Aegis-SRE Terraform Plan Read-Only (${var.environment})"
  description  = "Service Account CI/CD lecture seule pour terraform plan -lock=false sur PR."
}

resource "google_project_iam_member" "api_runtime" {
  for_each = local.api_runtime_roles

  project = var.project_id
  role    = each.value
  member  = "serviceAccount:${google_service_account.api_runtime.email}"
}

resource "google_project_iam_member" "agent_runtime" {
  for_each = local.agent_runtime_roles

  project = var.project_id
  role    = each.value
  member  = "serviceAccount:${google_service_account.agent_runtime.email}"
}

resource "google_project_iam_member" "tf_plan" {
  for_each = local.tf_plan_roles

  project = var.project_id
  role    = each.value
  member  = "serviceAccount:${google_service_account.tf_plan.email}"
}

# Lecture seule stricte du state Terraform restreinte par IAM Condition au préfixe de l'environnement (isole lab-gke)
resource "google_storage_bucket_iam_member" "tf_plan_state_reader" {
  bucket = var.state_bucket_name
  role   = "roles/storage.objectViewer"
  member = "serviceAccount:${google_service_account.tf_plan.email}"

  condition {
    title       = "restrict-tfstate-prefix-${var.environment}"
    description = "Limite la lecture GCS uniquement au préfixe aegis-sre/${var.environment}/."
    expression  = "resource.name.startsWith(\"projects/_/buckets/${var.state_bucket_name}/objects/aegis-sre/${var.environment}/\")"
  }
}
