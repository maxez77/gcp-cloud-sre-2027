output "service_uri" {
  description = "URL HTTPS privée (protégée IAM) du service Cloud Run."
  value       = google_cloud_run_v2_service.this.uri
}

output "service_name" {
  description = "Nom du service Cloud Run."
  value       = google_cloud_run_v2_service.this.name
}
