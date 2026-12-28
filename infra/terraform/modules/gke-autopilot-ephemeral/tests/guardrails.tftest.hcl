# Tests unitaires natifs Terraform (mock_provider — 0 EUR GCP) : GKE Autopilot éphémère durci

mock_provider "google" {}

variables {
  project_id                       = "aegis-sre-dev-test"
  region                           = "europe-west9"
  cluster_name                     = "aegis-sre-lab-gke"
  authorized_operator_cidr         = "198.51.100.10/32"
  api_runtime_service_account_name = "projects/aegis-sre-dev-test/serviceAccounts/sa-api-runtime-dev@aegis-sre-dev-test.iam.gserviceaccount.com"
}

run "valid_ephemeral_gke_autopilot_plan" {
  command = plan

  assert {
    condition     = google_compute_network.lab_vpc.auto_create_subnetworks == false
    error_message = "VPC custom obligatoire (auto_create_subnetworks=false)."
  }

  assert {
    condition     = google_compute_subnetwork.gke_nodes.private_ip_google_access == true
    error_message = "Private Google Access obligatoire (évite Cloud NAT)."
  }

  assert {
    condition     = google_container_cluster.autopilot.enable_autopilot == true
    error_message = "GKE Autopilot doit être activé."
  }

  assert {
    condition     = google_container_cluster.autopilot.private_cluster_config[0].enable_private_nodes == true
    error_message = "Private Nodes obligatoires."
  }

  assert {
    condition     = google_container_cluster.autopilot.master_authorized_networks_config[0].gcp_public_cidrs_access_enabled == false
    error_message = "gcp_public_cidrs_access_enabled doit être false."
  }
}

run "reject_wide_open_cidr" {
  command = plan

  variables {
    authorized_operator_cidr = "0.0.0.0/0"
  }

  expect_failures = [
    var.authorized_operator_cidr,
  ]
}

run "reject_rfc1918_private_cidr" {
  command = plan

  variables {
    authorized_operator_cidr = "192.168.1.10/32"
  }

  expect_failures = [
    var.authorized_operator_cidr,
  ]
}
