# ADR-0003 — Identité WIF OIDC, zéro clé JSON et Agent SRE strictement Read-Only

- **Statut** : Accepté (`2026-12-27`) — Durci suite à l'audit `security-reviewer`
- **Contexte** : Le compte GCP cible est un compte personnel sans Google Cloud Organization Policies ; l'agent `sre-assistant` ingère des logs techniques potentiellement exposés à de la prompt injection indirecte.

## Décision
1. **Zéro clé statique JSON** (`google_service_account_key` interdit par tests policy-as-code). Authentification humaine par ADC et CI/CD par **Workload Identity Federation (OIDC)** scopée par condition CEL sur le dépôt et la branche.
2. **Séparation stricte CI Terraform** : `sa-tf-plan` exécute `terraform plan -lock=false` en lecture seule (`storage.objectViewer` sur le state, zéro `roles/viewer` global). `sa-tf-apply` est restreint à `refs/heads/main` avec approbation humaine GitHub Environment.
3. **Agent `sre-assistant` strictement read-only** : auth IAM native vers Vertex AI (`roles/aiplatform.user`), lecture seule Cloud Monitoring/Logging/Run, **zéro accès Secret Manager**, redaction PII et bornes déterministes (`max_steps <= 6`, `max_output_tokens <= 2048`).
4. **Contrôles compensatoires sans Organization** : tests automatisés policy-as-code exécutés à chaque PR + alertes Cloud Logging sur `CreateServiceAccountKey` et `SetIamPolicy`.
