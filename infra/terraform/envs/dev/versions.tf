terraform {
  required_version = ">= 1.9.0, < 2.0.0"

  required_providers {
    google = {
      source  = "hashicorp/google"
      version = "~> 8.12"
    }
  }
}

provider "google" {
  project               = var.project_id
  region                = var.region
  user_project_override = true
  billing_project       = var.project_id

  default_labels = {
    env         = var.environment
    project     = "aegis-sre"
    owner       = "maxime"
    managed_by  = "terraform"
    cost_center = "portfolio-sre"
  }
}
