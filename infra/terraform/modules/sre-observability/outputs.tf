output "notification_channel_name" {
  description = "Canal email Cloud Monitoring."
  value       = google_monitoring_notification_channel.email.name
}
