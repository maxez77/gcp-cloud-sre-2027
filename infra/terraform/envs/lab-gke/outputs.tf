output "cluster_name" {
  value = module.gke_autopilot_lab.cluster_name
}

output "vpc_name" {
  value = module.gke_autopilot_lab.vpc_name
}

output "get_credentials_hint" {
  value = module.gke_autopilot_lab.get_credentials_hint
}
