# Makefile Aegis-SRE (Ubuntu WSL / Linux CI — 0 EUR GCP)
SHELL := /usr/bin/env bash
PYTHONPATH := services/telemetry-api/src:services/sre-assistant/src

.PHONY: help test evals gameday tf-test trivy helm check-all verify-live

help: ## Affiche les cibles disponibles
	@grep -E '^[a-zA-Z0-9_-]+:.*?## ' $(MAKEFILE_LIST) | awk 'BEGIN {FS = ":.*?## "}; {printf "  \033[36m%-14s\033[0m %s\n", $$1, $$2}'

test: ## Lance la suite pytest complète (app, red-team, policy-as-code)
	PYTHONPATH=$(PYTHONPATH) python3 -m pytest -q

evals: ## Lance le harnais AgentOps & AI Security (10 scénarios, 0 EUR)
	python3 scripts/run-agent-evals.py

gameday: ## Exécute le GameDay SRE GD-001 local (MCP + SEV1 + Recovery)
	bash scripts/run-gameday.sh

tf-test: ## Exécute terraform fmt -check + tests unitaires natifs *.tftest.hcl (mock_provider)
	terraform fmt -check -recursive infra/terraform
	@for mod in cloud-run-service gke-autopilot-ephemeral github-wif-ci; do \
	  echo "=== terraform test: $$mod ==="; \
	  WORK=$$(mktemp -d /tmp/tftest_$$mod.XXXXXX); \
	  cp -r infra/terraform/modules/$$mod "$$WORK/mod"; \
	  terraform -chdir="$$WORK/mod" init -backend=false -input=false -no-color >/dev/null; \
	  terraform -chdir="$$WORK/mod" test -no-color; \
	  rm -rf "$$WORK"; \
	done

trivy: ## Scan sécurité IaC Terraform & Helm rendu (0 HIGH / 0 CRITICAL)
	trivy config --severity HIGH,CRITICAL --exit-code 1 -q infra/terraform
	helm lint charts/telemetry-api
	@WORK=$$(mktemp -d /tmp/trivy_k8s.XXXXXX); \
	helm template aegis-dev charts/telemetry-api -f charts/telemetry-api/values-gke-spot.yaml > "$$WORK/telemetry-api.yaml"; \
	trivy config --severity HIGH,CRITICAL --exit-code 1 -q "$$WORK"; \
	rm -rf "$$WORK"

check-all: test evals gameday tf-test trivy ## Exécute toutes les portes qualité/sécurité locales (0 EUR)
	@echo "ALL LOCAL CHECKS PASSED."

verify-live: ## Smoke-test SRE lecture seule contre Cloud Run europe-west9
	bash scripts/verify-live.sh
