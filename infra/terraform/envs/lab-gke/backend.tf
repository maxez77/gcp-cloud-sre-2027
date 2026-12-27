# State isolé de envs/dev : permet `terraform destroy` complet après chaque session lab (RB-002)
terraform {
  backend "gcs" {
    prefix = "aegis-sre/lab-gke"
  }
}
