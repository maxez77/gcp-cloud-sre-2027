output "api_runtime_sa_email" {
  description = "Service Account Cloud Run telemetry-api."
  value       = module.iam_service_accounts.api_runtime_sa_email
}

output "agent_runtime_sa_email" {
  description = "Service Account read-only sre-assistant."
  value       = module.iam_service_accounts.agent_runtime_sa_email
}

output "tf_plan_sa_email" {
  description = "Service Account lecture seule terraform plan."
  value       = module.iam_service_accounts.tf_plan_sa_email
}

output "artifact_registry_repo" {
  description = "Nom complet du dépôt Artifact Registry."
  value       = google_artifact_registry_repository.containers.name
}
