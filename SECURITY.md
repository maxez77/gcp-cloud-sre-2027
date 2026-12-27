# Security Policy — Aegis-SRE (`gcp-cloud-sre-2027`)

## Architecture de sécurité appliquée

Ce dépôt applique une approche **Security by Default** et **Zero Trust** vérifiée automatiquement en CI :

- **Identité & Accès (IAM)** : zéro clé JSON statique (`google_service_account_key` interdit par policy-as-code), authentification par **IAM natif / ADC / Workload Identity Federation (OIDC)** verrouillée sur IDs GitHub numériques immuables, **IAM Condition** GCS restreignant le state reader au seul préfixe `aegis-sre/dev/`.
- **Exposition réseau** : Cloud Run strictement **IAM-only** (`invoker_iam_disabled = false`, zéro `allUsers`), endpoints chaos verrouillés (`ENABLE_CHAOS=false`, blocage de démarrage en `prod`), GKE Autopilot éphémère en **Private Nodes** + `Master Authorized Networks` sur IP publique `/32` unique + `NetworkPolicy` par défaut.
- **Supply Chain & Conteneurs** : images runtime **Chainguard Wolfi** épinglées `@sha256`, `USER 65532:65532`, Artifact Registry `immutable_tags = true`, GitHub Actions **100 % épinglées par commit SHA-40**, builders Cloud Build épinglés `@sha256`, portes **Trivy (`0 HIGH / 0 CRITICAL`)** sur Terraform, Kubernetes (Helm rendu) et conteneurs.
- **AI Security (Agent SRE)** : Service Account strictement **read-only** + `roles/aiplatform.user` (zéro Secret Manager), défense anti-prompt injection indirecte (EN/FR), redaction automatique PII / tokens `ya29.`, allowlist de services, rate-limiting FinOps et sorties JSON structurées vérifiées.

## Signalement d'une vulnérabilité

Si vous identifiez une faille ou une mauvaise configuration dans ce dépôt :
1. **N'ouvrez pas d'issue publique** contenant un PoC exploitable.
2. Utilisez l'onglet **Security → Advisories → Report a vulnerability** de GitHub (Private Vulnerability Reporting) ou contactez le mainteneur via [LinkedIn](https://www.linkedin.com/in/maxime-le-baut/).
