# GCP CLOUD SRE 2027 — Aegis-SRE

Plateforme portfolio **AI Cloud SRE Assistant & Telemetry Platform** conçue **100 % Google Cloud Platform (GCP)** avec une architecture hybride (Homelab local + GCP `europe-west9`) et une discipline stricte **Sécurité, FinOps (`0 €` hors crédits) et SRE**.

---

## État des Jalons

| Jalon | Périmètre | Statut | Preuve |
| :--- | :--- | :--- | :--- |
| **M0 — Socle GCP** | Projet `aegis-sre-dev-max27` (`europe-west9`), GCS remote state (UBLA/PAP/Versioning), Budget **`15 €/mois` brut (`EXCLUDE_ALL_CREDITS`)**, Artifact Registry **`immutable_tags = true`** (KEEP 5 / DELETE 30 j, Scan OFF), 3 Service Accounts moindre privilège (**0 clé JSON**). | **LIVE** | Terraform state GCS + IAM condition préfixe `aegis-sre/dev/` |
| **M1 — API & SRE** | `telemetry-api` (Chainguard Wolfi **`0 HIGH / 0 CRITICAL`**, UID `65532`, `@sha256`), Cloud Run **IAM-only** (`min=0`, `max=2`, `512Mi`), 5 headers défensifs, `ENABLE_CHAOS=false`, alertes Cloud Monitoring (`CreateServiceAccountKey`, `SetIamPolicy allUsers`, 5xx `RB-001`). | **LIVE** | Anon `HTTP 403` · OIDC `HTTP 200` · Chaos `HTTP 403` |
| **M2 — Agent AI SRE** | `sre-assistant` v0.1.2 (Chainguard **0 CVE**, SA strictement **read-only** + `roles/aiplatform.user`), **Vertex AI EU (`gemini-3.8-flash`, `thinkingLevel=LOW`)** + mode hybride **Ollama local**, anti-prompt injection EN/FR, redaction PII/`ya29.`, rate-limit `6 rpm`, fenêtre Cloud Logging bornée 24 h. | **LIVE** | Anon `HTTP 403` · OIDC `POST /v1/triage` → **`HTTP 200` (`5,43 s`)** rapport AI SRE PROOF |
| **M3 — Platform & GKE** | GitHub Actions **100 % SHA-40** (`trivy-action` `v0.36.0` post-CVE-2026-33634, `auth@v3.1.0` WIF OIDC), module WIF verrouillé par IDs immuables, **Cloud Build (`@sha256`) + Cloud Deploy (`dev` → `prod` `requireApproval: true`)**, module **GKE Autopilot Spot éphémère** (`envs/lab-gke` state isolé, Node SA dédié, `0 NAT`, `RB-002`). | **PRÊT & AUDITÉ (`pro`)** | `32/32 pytest` · `terraform validate` · `helm lint` · **Trivy TF + K8s `0 CVE`** |

---

## Architecture Hybride (Homelab Local + GCP `europe-west9`)

```text
PC Local (Windows 11 + Ubuntu 26.04 WSL — 0 EUR Cloud)
├── Zone Pro : Docker CE, kind K8s (PSA restricted), Helm, Terraform 1.17, Trivy 0.77
└── Zone Fun : Isolée (homelab-fun-net, 0 mount GCP/SSH/docker.sock)

Google Cloud Platform (aegis-sre-dev-max27 — europe-west9 — ~0,40 EUR/mois estimé)
├── Cloud Run (IAM-only, min=0) : telemetry-api (M1) + sre-assistant (M2)
├── Vertex AI Multi-Région EU   : aiplatform.googleapis.com/.../locations/eu/.../gemini-3.8-flash
├── Artifact Registry & GCS     : Digests @sha256, immutable_tags=true, State chiffré + IAM Condition
├── Cloud Monitoring / Logging  : Alertes Audit Logs (SA Key, allUsers) + 5xx + Budget 15 EUR brut
└── Lab GKE Autopilot Éphémère  : envs/lab-gke (Private Nodes, Spot Pods, destroy < 2 h via RB-002)
```

---

## Arborescence du dépôt

```text
gcp-cloud-sre-2027/
├── .github/workflows/          # CI Security, IaC, Helm & WIF OIDC (100 % SHA-40)
├── charts/telemetry-api/       # Chart Helm durci (PSA restricted, NetworkPolicy, values-gke-spot.yaml)
├── ci/                         # Cloud Build (@sha256), Cloud Deploy (dev->prod), Skaffold & Knative YAML
├── docs/
│   ├── adr/                    # Architecture Decision Records (0001 → 0004)
│   └── runbooks/               # RB-001 (5xx telemetry-api) & RB-002 (teardown GKE éphémère)
├── infra/terraform/
│   ├── modules/                # iam-service-accounts, finops-budget, cloud-run-service,
│   │                           # sre-observability, github-wif-ci, gke-autopilot-ephemeral
│   └── envs/                   # dev (socle M0-M2) + lab-gke (GKE éphémère isolé M3)
├── services/
│   ├── telemetry-api/          # API Python stdlib + Chainguard 0-CVE + tests
│   └── sre-assistant/          # Agent SRE read-only Vertex AI EU / Ollama + red-teaming tests
└── tests/                      # Policy-as-Code IaC, Docker, CI/CD & WIF (test_iac_guardrails.py)
```

---

## Commandes de validation locale (Terminal Ubuntu WSL — `0 €` GCP)

```bash
cd /mnt/c/Users/MAXIME/.gemini/antigravity/scratch/gcp-cloud-sre-2027

# 1. Suite complète (unitaires, red-teaming prompt injection, policy-as-code IaC/CI)
PYTHONPATH=services/telemetry-api/src:services/sre-assistant/src python3 -m pytest -q

# 2. Scan sécurité IaC (0 HIGH / 0 CRITICAL)
trivy config --severity HIGH,CRITICAL --exit-code 1 -q infra/terraform

# 3. Validation Helm (chart + valeurs GKE Spot)
helm lint charts/telemetry-api
helm template aegis-dev charts/telemetry-api -f charts/telemetry-api/values-gke-spot.yaml > /dev/null
```

---

## Garde-fous Sécurité & FinOps
- **GCP uniquement** : zéro provider AWS.
- **Zéro secret dans Git** : aucune clé JSON `USER_MANAGED`, aucun `.env`, aucun `.tfvars` réel ; authentification 100 % **IAM / ADC / WIF OIDC**.
- **Règle d'or FinOps (`0 €` hors crédits)** : budget d'alerte dur à **`15 €/mois` brut (`EXCLUDE_ALL_CREDITS`)** sur `36,43 €/mois` offerts, `min-instances=0`, zéro ressource horaire permanente, teardown obligatoire `RB-002` après chaque lab GKE.
