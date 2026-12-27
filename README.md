# GCP CLOUD SRE 2027 — Aegis-SRE

Plateforme portfolio **AI Cloud SRE Assistant & Telemetry Platform** conçue **100 % Google Cloud Platform (GCP)** avec une discipline stricte **Sécurité, FinOps et SRE**.

## Architecture & Jalons

| Jalon | Périmètre | Statut |
| :--- | :--- | :--- |
| **Sprint 0 (Local)** | Structure repo, ADRs, Terraform M0 (IAM/FinOps), `telemetry-api` Python + tests `pytest` & policy-as-code (`0 €` GCP). | En cours |
| **M0 — Socle GCP** | Projet `aegis-sre-dev` (`europe-west9`), Billing + Budget `15 €/mois` (50/80/100 %), quotas, bucket GCS state, WIF OIDC GitHub. | En attente validation Billing |
| **M1 — API & SRE** | Déploiement Cloud Run privé (`min-instances=0`), observabilité Cloud Logging/Monitoring/Trace, SLI/SLO `99,5 %`, alertes burn-rate. | Planifié |
| **M2 — Agent AI SRE** | `sre-assistant` (Google ADK + Vertex AI Gemini, outils MCP read-only), évals déterministes & red-teaming prompt injection. | Planifié |
| **M3 — Platform & GKE** | Cloud Build + Cloud Deploy (`dev` → `prod` avec approbation), module Terraform **GKE Autopilot Spot éphémère** (teardown systématique). | Planifié |

## Arborescence

```text
gcp-cloud-sre-2027/
├── .agents/rules/              # Règles locales spécifiques au projet
├── docs/
│   ├── adr/                    # Architecture Decision Records (0001 → 0003)
│   └── runbooks/               # Runbooks SRE exécutables
├── infra/terraform/
│   ├── modules/                # Modules GCP réutilisables (IAM, FinOps Budget)
│   └── envs/dev/               # Environnement dev (europe-west9, 15 €/mois max)
├── services/telemetry-api/     # API Python instrumentée + Dockerfile non-root + tests pytest
└── tests/                      # Tests policy-as-code sur l'IaC Terraform
```

## Exécution locale des tests (Ubuntu WSL, `0 €` GCP)

```bash
cd /mnt/c/Users/MAXIME/.gemini/antigravity/scratch/gcp-cloud-sre-2027
PYTHONPATH=services/telemetry-api/src pytest -v
```

## Règles de sécurité & FinOps du dépôt
- **GCP uniquement** : zéro provider AWS.
- **Zéro secret dans Git** : aucune clé JSON `USER_MANAGED`, aucun `.env`, aucun `.tfvars` réel.
- **Budget mensuel cible** : **`15 €/mois`** en **`europe-west9` (Paris)**, avec coupe-circuits Quotas + `min-instances=0` + Artifact Analysis Scanning `OFF`.
- **Chaos endpoints verrouillés** : `ENABLE_CHAOS=false` par défaut, refus de démarrage strict si `APP_ENV=prod`.
