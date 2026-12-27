# Environnement éphémère M3 — GKE Autopilot (NE PAS LAISSER TOURNER HORS SESSION LAB)
# Prérequis avant apply : activer container.googleapis.com avec validation humaine explicite.
# Obligation après lab : exécuter RB-002 (`terraform destroy` + checklist zéro ressource résiduelle).

module "gke_autopilot_lab" {
  source = "../../modules/gke-autopilot-ephemeral"

  project_id                       = var.project_id
  region                           = var.region
  cluster_name                     = "aegis-sre-lab-gke"
  authorized_operator_cidr         = var.authorized_operator_cidr
  api_runtime_service_account_name = "projects/${var.project_id}/serviceAccounts/${var.api_runtime_sa_email}"
}
