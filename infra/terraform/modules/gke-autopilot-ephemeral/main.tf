# Module M3 — GKE Autopilot Éphémère durci (VPC custom, Private Nodes, Node SA dédié, MAN /32, 0 Cloud NAT, 0 Flow Logs)
# ATTENTION FINOPS : conçu pour des sessions lab courtes (1-2 h max), puis `terraform destroy` obligatoire (RB-002).

# Service Account dédié aux nœuds Autopilot (évite le Compute Engine default SA potentiellement sur-privilégié)
resource "google_service_account" "gke_nodes" {
  project      = var.project_id
  account_id   = "sa-gke-nodes-lab"
  display_name = "Aegis-SRE GKE Lab Nodes (Least Privilege)"
  description  = "Service Account dédié aux nœuds du cluster GKE Autopilot éphémère."
}

resource "google_project_iam_member" "gke_nodes_default_role" {
  project = var.project_id
  role    = "roles/container.defaultNodeServiceAccount"
  member  = "serviceAccount:${google_service_account.gke_nodes.email}"
}

resource "google_artifact_registry_repository_iam_member" "gke_nodes_ar_reader" {
  project    = var.project_id
  location   = var.region
  repository = var.artifact_registry_repo
  role       = "roles/artifactregistry.reader"
  member     = "serviceAccount:${google_service_account.gke_nodes.email}"
}

resource "google_compute_network" "lab_vpc" {
  project                 = var.project_id
  name                    = "${var.cluster_name}-vpc"
  auto_create_subnetworks = false
  routing_mode            = "REGIONAL"
}

resource "google_compute_subnetwork" "gke_nodes" {
  project                  = var.project_id
  name                     = "${var.cluster_name}-nodes-subnet"
  region                   = var.region
  network                  = google_compute_network.lab_vpc.id
  ip_cidr_range            = var.subnet_cidr
  private_ip_google_access = true

  secondary_ip_range {
    range_name    = "gke-pods"
    ip_cidr_range = var.pods_cidr
  }

  secondary_ip_range {
    range_name    = "gke-services"
    ip_cidr_range = var.services_cidr
  }

  # FinOps : VPC Flow Logs désactivés sur le lab éphémère 1-2 h ($0.25/GiB hors Free Tier Cloud Logging)
}

# Règle pare-feu défensive : bloque explicitement tout ingress non autorisé vers les nœuds privés
resource "google_compute_firewall" "deny_all_ingress_default" {
  project   = var.project_id
  name      = "${var.cluster_name}-deny-ingress"
  network   = google_compute_network.lab_vpc.name
  direction = "INGRESS"
  priority  = 65500

  deny {
    protocol = "all"
  }

  source_ranges = ["0.0.0.0/0"]
}

resource "google_container_cluster" "autopilot" {
  project             = var.project_id
  name                = var.cluster_name
  location            = var.region
  enable_autopilot    = true
  deletion_protection = false

  network    = google_compute_network.lab_vpc.id
  subnetwork = google_compute_subnetwork.gke_nodes.id

  networking_mode = "VPC_NATIVE"

  ip_allocation_policy {
    cluster_secondary_range_name  = "gke-pods"
    services_secondary_range_name = "gke-services"
  }

  release_channel {
    channel = "REGULAR"
  }

  cluster_autoscaling {
    auto_provisioning_defaults {
      service_account = google_service_account.gke_nodes.email
    }
  }

  private_cluster_config {
    enable_private_nodes    = true
    enable_private_endpoint = false
    master_ipv4_cidr_block  = var.master_ipv4_cidr_block
  }

  # Verrouillage strict du plan de contrôle sur une IP publique unique /32 (jamais 0.0.0.0/0)
  master_authorized_networks_config {
    gcp_public_cidrs_access_enabled = false

    cidr_blocks {
      cidr_block   = var.authorized_operator_cidr
      display_name = "maxime-workstation-only"
    }
  }

  security_posture_config {
    mode               = "BASIC"
    vulnerability_mode = "VULNERABILITY_DISABLED"
  }

  # FinOps : désactive Managed Prometheus lourd ; conserve les logs système/workloads essentiels
  logging_config {
    enable_components = ["SYSTEM_COMPONENTS", "WORKLOADS"]
  }

  monitoring_config {
    enable_components = ["SYSTEM_COMPONENTS"]
    # Obligatoire sur GKE Autopilot >= 1.25 (0 EUR tant qu'aucun CRD PodMonitoring n'est déployé)
    managed_prometheus {
      enabled = true
    }
  }

  resource_labels = {
    env         = "lab-ephemeral"
    project     = "aegis-sre"
    owner       = "maxime"
    managed_by  = "terraform"
    cost_center = "portfolio-sre"
    lifecycle   = "ephemeral-destroy-after-lab"
  }

  depends_on = [
    google_project_iam_member.gke_nodes_default_role,
    google_artifact_registry_repository_iam_member.gke_nodes_ar_reader,
  ]
}

# Liaison Workload Identity (KSA telemetry-api-sa -> GSA sa-api-runtime-dev) sans aucune clé JSON
# Dépend du cluster qui provisionne le pool <project_id>.svc.id.goog
resource "google_service_account_iam_member" "workload_identity_telemetry_api" {
  service_account_id = var.api_runtime_service_account_name
  role               = "roles/iam.workloadIdentityUser"
  member             = "serviceAccount:${var.project_id}.svc.id.goog[${var.kubernetes_namespace}/${var.kubernetes_service_account}]"

  depends_on = [google_container_cluster.autopilot]
}
