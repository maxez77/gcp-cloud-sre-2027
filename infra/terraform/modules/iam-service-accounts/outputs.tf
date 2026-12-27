output "api_runtime_sa_email" {
  description = "Email du Service Account dédié à telemetry-api."
  value       = google_service_account.api_runtime.email
}

output "agent_runtime_sa_email" {
  description = "Email du Service Account read-only dédié à sre-assistant."
  value       = google_service_account.agent_runtime.email
}

output "tf_plan_sa_email" {
  description = "Email du Service Account lecture seule dédié à terraform plan."
  value       = google_service_account.tf_plan.email
}
