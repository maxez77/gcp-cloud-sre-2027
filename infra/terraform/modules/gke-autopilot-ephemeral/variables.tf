variable "project_id" {
  description = "Identifiant du projet GCP cible."
  type        = string
}

variable "region" {
  description = "Région GCP (ADR-0001 : europe-west9)."
  type        = string
  default     = "europe-west9"

  validation {
    condition     = var.region == "europe-west9"
    error_message = "ADR-0001 : le cluster lab GKE Autopilot doit rester en europe-west9."
  }
}

variable "cluster_name" {
  description = "Nom du cluster GKE Autopilot éphémère."
  type        = string
  default     = "aegis-sre-lab-gke"

  validation {
    condition     = can(regex("^[a-z][a-z0-9-]{2,38}[a-z0-9]$", var.cluster_name))
    error_message = "cluster_name doit respecter le format DNS GCP."
  }
}

variable "artifact_registry_repo" {
  description = "Nom du dépôt Artifact Registry que le SA des nœuds GKE est autorisé à lire."
  type        = string
  default     = "aegis-sre-dev"
}

variable "subnet_cidr" {
  description = "Plage primaire du sous-réseau des nœuds GKE."
  type        = string
  default     = "10.20.0.0/20"
}

variable "pods_cidr" {
  description = "Plage secondaire dédiée aux Pods GKE."
  type        = string
  default     = "10.21.0.0/16"
}

variable "services_cidr" {
  description = "Plage secondaire dédiée aux Services Kubernetes."
  type        = string
  default     = "10.22.0.0/20"
}

variable "master_ipv4_cidr_block" {
  description = "Plage /28 réservée au control plane privé GKE."
  type        = string
  default     = "172.16.0.0/28"

  validation {
    condition     = endswith(var.master_ipv4_cidr_block, "/28") && can(cidrhost(var.master_ipv4_cidr_block, 0))
    error_message = "master_ipv4_cidr_block doit être un bloc IPv4 /28 valide."
  }
}

variable "authorized_operator_cidr" {
  description = "IP publique unique /32 de l'opérateur autorisé à joindre l'API Kubernetes (jamais 0.0.0.0/0 ni RFC1918)."
  type        = string

  validation {
    condition = (
      endswith(var.authorized_operator_cidr, "/32") &&
      can(cidrhost(var.authorized_operator_cidr, 0)) &&
      !can(regex("^(0\\.|10\\.|127\\.|169\\.254\\.|192\\.168\\.|172\\.(1[6-9]|2[0-9]|3[0-1])\\.)", var.authorized_operator_cidr))
    )
    error_message = "SECURITY_BLOCK : authorized_operator_cidr doit être une IPv4 publique unique /32 valide (ni 0.0.0.0/0 ni RFC1918/loopback)."
  }
}

variable "api_runtime_service_account_name" {
  description = "Resource name complet du GSA sa-api-runtime-dev pour Workload Identity."
  type        = string

  validation {
    condition     = can(regex("^projects/[a-z0-9-]+/serviceAccounts/[a-z0-9-]+@[a-z0-9-]+\\.iam\\.gserviceaccount\\.com$", var.api_runtime_service_account_name))
    error_message = "SECURITY_BLOCK : api_runtime_service_account_name doit être un resource name complet de Service Account GCP."
  }
}

variable "kubernetes_namespace" {
  description = "Namespace Kubernetes cible pour telemetry-api."
  type        = string
  default     = "aegis-dev"
}

variable "kubernetes_service_account" {
  description = "ServiceAccount Kubernetes lié par Workload Identity."
  type        = string
  default     = "telemetry-api-sa"
}
