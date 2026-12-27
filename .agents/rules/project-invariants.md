---
trigger: always_on
description: Invariants stricts du projet Aegis-SRE (GCP europe-west9, budget 15 EUR/mois, IAM moindre privilège, chaos interdit en prod, tests obligatoires).
---

# Invariants Projet — Aegis-SRE (`gcp-cloud-sre-2027`)

- **Région par défaut** : `europe-west9` (Paris). Toute exception (ex. endpoint Vertex AI `global` en `dev`) doit être justifiée dans un ADR.
- **Règle d'or FinOps (`0 €` hors crédits)** : ne JAMAIS dépasser les crédits mensuels Google Cloud offerts (`36,43 €/mois` vérifiés, valables 12 mois). Le plafond d'alerte dur reste à **`15 €/mois`** (41 % du crédit, alertes `50 % / 80 % / 100 %`) couplé à de vrais coupe-circuits (quotas Vertex AI, Cloud Run `min-instances=0`, zéro ressource horaire permanente sur GCP, Artifact Analysis Scanning `OFF`).
- **Architecture Hybride** : les charges permanentes, Kubernetes d'entraînement quotidien, LLM locaux (RTX 4070 Ti SUPER) et services personnels/fun tournent sur le **homelab local (PC)** à `0 €` Cloud, avec isolation stricte entre la **zone Pro** et la **zone Fun**.
- **IAM & Secrets** : zéro `google_service_account_key`, zéro `roles/owner` / `roles/editor`, zéro `allUsers` / `allAuthenticatedUsers`. `sa-agent-runtime` est strictement **read-only** et sans accès Secret Manager.
- **Terraform** : `sa-tf-plan` opère en lecture seule (`-lock=false`, `storage.objectViewer`). Jamais `terraform apply` ou `destroy` sans revue de plan et autorisation explicite.
- **Sécurité applicative** : `ENABLE_CHAOS=false` par défaut dans `telemetry-api` ; le service doit refuser de démarrer si `APP_ENV=prod` et `ENABLE_CHAOS=true`.
- **Validation obligatoire** : exécuter `PYTHONPATH=services/telemetry-api/src pytest -v` (Ubuntu WSL) après tout changement de code ou d'IaC.
