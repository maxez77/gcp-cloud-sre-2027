output "notification_channel_name" {
  description = "Canal email Cloud Monitoring."
  value       = google_monitoring_notification_channel.email.name
}

output "sre_dashboard_id" {
  description = "Identifiant du dashboard Cloud Monitoring Golden Signals (Observability-as-Code)."
  value       = google_monitoring_dashboard.aegis_sre_golden_signals.id
}
