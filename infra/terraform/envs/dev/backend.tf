# Backend GCS Remote State — à activer après bootstrap du bucket state M0
# Utiliser : terraform init -backend-config="bucket=<TON_BUCKET_STATE>"
terraform {
  backend "gcs" {
    prefix = "aegis-sre/dev"
  }
}
