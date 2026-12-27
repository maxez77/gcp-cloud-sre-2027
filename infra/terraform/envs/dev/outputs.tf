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

output "telemetry_api_uri" {
  description = "URL HTTPS protégée IAM du service Cloud Run telemetry-api (si M1 actif)."
  value       = length(module.telemetry_api_cloud_run) > 0 ? module.telemetry_api_cloud_run[0].service_uri : null
}

output "sre_assistant_uri" {
  description = "URL HTTPS protégée IAM du service Cloud Run sre-assistant (si M2 actif)."
  value       = length(module.sre_assistant_cloud_run) > 0 ? module.sre_assistant_cloud_run[0].service_uri : null
}

output "github_wif_provider_name" {
  description = "Nom complet du provider OIDC WIF GitHub Actions (si M3 WIF actif)."
  value       = length(module.github_wif_ci) > 0 ? module.github_wif_ci[0].workload_identity_provider_name : null
}

output "sre_dashboard_id" {
  description = "Identifiant du dashboard Cloud Monitoring Golden Signals (0 EUR, Observability-as-Code)."
  value       = length(module.sre_observability) > 0 ? module.sre_observability[0].sre_dashboard_id : null
}
