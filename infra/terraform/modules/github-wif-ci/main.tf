# Module M3 — Workload Identity Federation (OIDC) durci pour GitHub Actions (zéro clé JSON statique)

resource "google_iam_workload_identity_pool" "github" {
  project                   = var.project_id
  workload_identity_pool_id = var.pool_id
  display_name              = "GitHub Actions WIF (${var.environment})"
  description               = "Pool OIDC GitHub Actions verrouillé sur ${var.github_owner}/${var.github_repo}."
}

resource "google_iam_workload_identity_pool_provider" "github" {
  project                            = var.project_id
  workload_identity_pool_id          = google_iam_workload_identity_pool.github.workload_identity_pool_id
  workload_identity_pool_provider_id = var.provider_id
  display_name                       = "GitHub OIDC Provider"
  description                        = "Provider OIDC verrouillé par IDs immuables, branche main, event push et workflow exact."

  oidc {
    issuer_uri = "https://token.actions.githubusercontent.com"
  }

  attribute_mapping = {
    "google.subject"                = "assertion.sub"
    "attribute.actor"               = "assertion.actor"
    "attribute.repository"          = "assertion.repository"
    "attribute.repository_id"       = "assertion.repository_id"
    "attribute.repository_owner"    = "assertion.repository_owner"
    "attribute.repository_owner_id" = "assertion.repository_owner_id"
    "attribute.ref"                 = "assertion.ref"
    "attribute.event_name"          = "assertion.event_name"
    "attribute.job_workflow_ref"    = "assertion.job_workflow_ref"
  }

  # Anti-confused-deputy strict : IDs numériques immuables + branche protégée + push + workflow exact
  attribute_condition = join(" && ", [
    "assertion.repository_owner_id == '${var.github_owner_id}'",
    "assertion.repository_id == '${var.github_repo_id}'",
    "assertion.repository_owner == '${var.github_owner}'",
    "assertion.repository == '${var.github_owner}/${var.github_repo}'",
    "assertion.ref == '${var.allowed_ref}'",
    "assertion.event_name == 'push'",
    "assertion.job_workflow_ref == '${var.github_owner}/${var.github_repo}/${var.allowed_workflow_path}@${var.allowed_ref}'",
  ])
}

# Autorise UNIQUEMENT le workflow exact sur la branche protégée à emprunter le SA lecture seule (sa-tf-plan)
resource "google_service_account_iam_member" "github_tf_plan_wif" {
  service_account_id = var.tf_plan_service_account_name
  role               = "roles/iam.workloadIdentityUser"
  member             = "principalSet://iam.googleapis.com/${google_iam_workload_identity_pool.github.name}/attribute.job_workflow_ref/${var.github_owner}/${var.github_repo}/${var.allowed_workflow_path}@${var.allowed_ref}"
}
