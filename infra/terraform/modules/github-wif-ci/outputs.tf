output "workload_identity_provider_name" {
  description = "Nom complet du provider OIDC à injecter dans google-github-actions/auth."
  value       = google_iam_workload_identity_pool_provider.github.name
}

output "workload_identity_pool_name" {
  description = "Nom complet du Workload Identity Pool."
  value       = google_iam_workload_identity_pool.github.name
}
