# Tests unitaires natifs Terraform (mock_provider — 0 EUR GCP) : WIF OIDC anti-confused-deputy

mock_provider "google" {}

variables {
  project_id                   = "aegis-sre-dev-test"
  environment                  = "dev"
  github_owner                 = "maxez77"
  github_owner_id              = "114407471"
  github_repo                  = "gcp-cloud-sre-2027"
  github_repo_id               = "1513221027"
  tf_plan_service_account_name = "projects/aegis-sre-dev-test/serviceAccounts/sa-tf-plan-dev@aegis-sre-dev-test.iam.gserviceaccount.com"
}

run "valid_wif_oidc_provider_plan" {
  command = plan

  assert {
    condition     = strcontains(google_iam_workload_identity_pool_provider.github.attribute_condition, "assertion.repository_owner_id == '114407471'")
    error_message = "attribute_condition doit verrouiller repository_owner_id."
  }

  assert {
    condition     = strcontains(google_iam_workload_identity_pool_provider.github.attribute_condition, "assertion.repository_id == '1513221027'")
    error_message = "attribute_condition doit verrouiller repository_id."
  }

  assert {
    condition     = strcontains(google_iam_workload_identity_pool_provider.github.attribute_condition, "assertion.event_name == 'push'")
    error_message = "attribute_condition doit restreindre aux événements push."
  }
}

run "reject_wildcard_repo" {
  command = plan

  variables {
    github_repo = "gcp-*"
  }

  expect_failures = [
    var.github_repo,
  ]
}

run "reject_non_numeric_owner_id" {
  command = plan

  variables {
    github_owner_id = "not-a-number"
  }

  expect_failures = [
    var.github_owner_id,
  ]
}
