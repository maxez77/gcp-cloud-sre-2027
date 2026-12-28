# Tests unitaires natifs Terraform (mock_provider — 0 EUR GCP) : Cloud Run IAM-only, digest @sha256 & FinOps

mock_provider "google" {}

variables {
  project_id            = "aegis-sre-dev-test"
  region                = "europe-west9"
  service_name          = "telemetry-api"
  image_digest_uri      = "europe-west9-docker.pkg.dev/aegis-sre-dev-test/aegis-sre-dev/telemetry-api@sha256:0123456789abcdef0123456789abcdef0123456789abcdef0123456789abcdef"
  service_account_email = "sa-api-runtime-dev@aegis-sre-dev-test.iam.gserviceaccount.com"
  allowed_invokers      = ["user:operator@example.com"]
  environment           = "dev"
  max_instance_count    = 2
  timeout_seconds       = 15
}

run "valid_hardened_cloud_run_plan" {
  command = plan

  assert {
    condition     = google_cloud_run_v2_service.this.invoker_iam_disabled == false
    error_message = "Cloud Run doit exiger l'authentification IAM (invoker_iam_disabled=false)."
  }

  assert {
    condition     = google_cloud_run_v2_service.this.template[0].scaling[0].min_instance_count == 0
    error_message = "FinOps : min_instance_count doit être 0 (scale-to-zero)."
  }

  assert {
    condition     = google_cloud_run_v2_service_iam_binding.invokers.role == "roles/run.invoker"
    error_message = "Seul roles/run.invoker doit être attribué."
  }
}

run "reject_all_users_public_exposure" {
  command = plan

  variables {
    allowed_invokers = ["allUsers"]
  }

  expect_failures = [
    var.allowed_invokers,
  ]
}

run "reject_mutable_tag_without_sha256_digest" {
  command = plan

  variables {
    image_digest_uri = "europe-west9-docker.pkg.dev/aegis-sre-dev-test/aegis-sre-dev/telemetry-api:latest"
  }

  expect_failures = [
    var.image_digest_uri,
  ]
}

run "reject_excessive_max_instances_finops" {
  command = plan

  variables {
    max_instance_count = 10
  }

  expect_failures = [
    var.max_instance_count,
  ]
}
