output "cluster_name" {
  description = "Nom du cluster GKE Autopilot éphémère."
  value       = google_container_cluster.autopilot.name
}

output "cluster_location" {
  description = "Région du cluster GKE Autopilot."
  value       = google_container_cluster.autopilot.location
}

output "vpc_name" {
  description = "Nom du VPC custom créé pour le lab."
  value       = google_compute_network.lab_vpc.name
}

output "get_credentials_hint" {
  description = "Commande lecture seule pour connecter kubectl après apply."
  value       = "gcloud container clusters get-credentials ${google_container_cluster.autopilot.name} --region=${var.region} --project=${var.project_id}"
}
