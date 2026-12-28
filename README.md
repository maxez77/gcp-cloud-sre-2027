# GCP CLOUD SRE 2027 — Aegis-SRE

[![CI Security, IaC & Platform Gate](https://github.com/maxez77/gcp-cloud-sre-2027/actions/workflows/ci-security-iac.yml/badge.svg)](https://github.com/maxez77/gcp-cloud-sre-2027/actions/workflows/ci-security-iac.yml)
![Cloud](https://img.shields.io/badge/Google_Cloud-europe--west9-4285F4?logo=google-cloud&logoColor=white)
![Security](https://img.shields.io/badge/Trivy-0_HIGH_%2F_0_CRITICAL-1904DA?logo=aquasecurity&logoColor=white)
![FinOps](https://img.shields.io/badge/FinOps-~0.40_EUR%2Fmois-00A86B)
![License](https://img.shields.io/badge/License-MIT-blue.svg)

Plateforme portfolio **AI Cloud SRE Assistant & Telemetry Platform** conçue **100 % Google Cloud Platform (GCP)** avec une architecture hybride (Homelab local + GCP `europe-west9`) et une discipline stricte **Sécurité, FinOps (`0 €` hors crédits) et SRE**.

---

## Architecture Hybride

```mermaid
flowchart LR
  subgraph Local["PC Local (Windows 11 + Ubuntu WSL — 0 EUR Cloud)"]
    Dev["Zone Pro: Docker CE, kind K8s, Helm, Terraform, Trivy"]
    Fun["Zone Fun Isolée (0 accès GCP/SSH/docker.sock)"]
  end

  subgraph CI["CI/CD Supply Chain (GitHub Actions 100% SHA-40)"]
    GHA["Pytest + Red-Team + Trivy TF/K8s/Images"]
    WIF["WIF OIDC (0 clé JSON) -> sa-tf-plan-dev (RO)"]
  end

  subgraph GCP["Google Cloud Platform — europe-west9 (~0,40 EUR/mois)"]
    AR["Artifact Registry (immutable_tags, @sha256)"]
    CR1["Cloud Run: telemetry-api (IAM-only, min=0)"]
    CR2["Cloud Run: sre-assistant (SA Read-Only, min=0)"]
    VAI["Vertex AI Multi-Région EU (gemini-3.8-flash)"]
    OBS["Cloud Logging / Monitoring + Budget 15 EUR brut"]
    GKE["Lab GKE Autopilot Éphémère (envs/lab-gke, RB-002)"]
  end

  Dev -->|Push main| GHA
  GHA --> WIF
  Dev -->|Digest @sha256| AR
  AR --> CR1
  AR --> CR2
  CR2 -->|IAM Metadata Read-Only| OBS
  CR2 -->|IAM Native| VAI
  AR -.->|Session Lab 1-2h puis destroy| GKE
```

---

## État des Jalons

| Jalon | Périmètre | Statut | Preuve |
| :--- | :--- | :--- | :--- |
| **M0 — Socle GCP** | Projet `aegis-sre-dev-max27` (`europe-west9`), GCS remote state (UBLA/PAP/Versioning), Budget **`15 €/mois` brut (`EXCLUDE_ALL_CREDITS`)**, Artifact Registry **`immutable_tags = true`** (KEEP 5 / DELETE 30 j, Scan OFF), 3 Service Accounts moindre privilège (**0 clé JSON**). | **LIVE** | Terraform state GCS + IAM condition préfixe `aegis-sre/dev/` |
| **M1 — API & SRE** | `telemetry-api` `v0.2.0` (Chainguard Wolfi **`0 HIGH / 0 CRITICAL`**, UID `65532`, `@sha256`), Cloud Run **IAM-only** (`min=0`, `max=2`, `512Mi`), 5 headers défensifs, **W3C `traceparent`**, export **Prometheus `/metrics`**, `ENABLE_CHAOS=false`, **Dashboard Cloud Monitoring Golden Signals** (`0 €`) + alertes (`CreateServiceAccountKey`, `SetIamPolicy allUsers`, 5xx `RB-001`). | **LIVE** | Anon `HTTP 403` · OIDC `HTTP 200` · Chaos `HTTP 403` · Dashboard live |
| **M2 — Agent AI SRE** | `sre-assistant` v0.2.0 (Chainguard **0 CVE**, SA strictement **read-only** + `roles/aiplatform.user`), **Vertex AI EU (`gemini-3.8-flash`, `thinkingLevel=LOW`)** + **`POST /v1/slo/evaluate`** + **serveur MCP JSON-RPC 2.0 read-only (`stdio`)** + moteur **SLO MWMBR** + mode hybride **Ollama local**, anti-prompt injection EN/FR, redaction PII/`ya29.`, rate-limit `6 rpm`. | **LIVE** | `verify-live.sh --with-triage` **`7/7 OK`** (Anon `403`, SLO `200`, Vertex AI EU `200`) |
| **M3 — Platform & GKE** | GitHub Actions **100 % SHA-40** (`trivy-action` `v0.36.0` post-CVE-2026-33634, `auth@v3.1.0` **WIF OIDC LIVE**), Dependabot, **Cloud Build (`@sha256`) + Cloud Deploy (`dev` → `prod` `requireApproval: true`)**, **GKE Autopilot Spot éphémère** (`envs/lab-gke`, Private Nodes, Node SA dédié, `0 NAT`, `PodSecurity=restricted`, `RB-002`). | **LIVE PROVED** | **3/3 jobs CI GREEN (WIF OIDC 0 clé JSON)** · GKE Spot Private Node `<none>` + `200/403` + `RB-002` `8/8` détruit (`0` résidu) |
| **M4 — Hybrid Local AI & SecOps Lab** | **Studio IA Locale Souveraine (`RTX 4070 Ti SUPER · 16 Go VRAM`)** : **Ollama (`127.0.0.1:11434`)** + **Open WebUI (`@sha256`, `127.0.0.1:11490`, zéro télémétrie)** avec **`gemma4:12b`** (`8,0 Go`, multimodal) & **`deepseek-r1:14b`** (`9,0 Go`, **`54,9 tok/s`**, `8,82 Go` VRAM), gestion RAM/VRAM `.wslconfig` (`autoMemoryReclaim=dropcache`), accès distant **Tailscale Serve Zero-Trust**, + **Lab SecOps/SRE local (`0 €`)** : Prometheus, Grafana-as-Code, CyberChef & **Moteur de Remédiation DevSecOps (CVSS + CISA KEV + EPSS + EDR/SSE + Pare-feu Prompt Injection indirecte)**. | **LIVE PROVED** | Audit **`0` port exposé hors `127.0.0.1`** · `10/10` conteneurs `CapDrop=ALL` · `6/6` tests SecOps PASS |

---

## Arborescence du dépôt

```text
gcp-cloud-sre-2027/
├── .github/
│   ├── workflows/              # CI Security, IaC, Helm & WIF OIDC (100 % SHA-40)
│   └── dependabot.yml          # Mises à jour sécurité hebdomadaires (Actions, Terraform, Docker)
├── charts/telemetry-api/       # Chart Helm durci (PSA restricted, NetworkPolicy, values-gke-spot.yaml)
├── ci/                         # Cloud Build (@sha256), Cloud Deploy (dev->prod), Skaffold & Knative YAML
├── docs/
│   ├── INTERVIEW_DEFENSE.md    # Guide de défense d'architecture (FinOps, Zero Trust, AI Security, PM-001)
│   ├── adr/                    # Architecture Decision Records (0001 → 0004)
│   ├── gameday/                # GameDay SRE GD-001 (MCP stdio + burn-rate SEV1 + anti-injection)
│   ├── postmortems/            # Postmortem blameless réel (PM-001 Gen2 + Vertex AI EU)
│   ├── runbooks/               # RB-001 (5xx), RB-002 (teardown GKE) & RB-003 (MacBook Zero-Trust SSH)
│   └── slo/                    # Politique SLI/SLO & Error Budget MWMBR (99,5 %)
├── homelab/
│   ├── local-ai/               # Studio IA Locale (Open WebUI @sha256, gemma4:12b, deepseek-r1:14b, scripts VRAM/Tailscale)
│   └── secops-sre-lab/         # Lab local 0 € (Prometheus, Grafana-as-Code, CyberChef, moteur Remédiation KEV/EPSS/EDR)
├── infra/terraform/
│   ├── modules/                # iam-service-accounts, finops-budget, cloud-run-service,
│   │                           # sre-observability, github-wif-ci, gke-autopilot-ephemeral
│   └── envs/                   # dev (socle M0-M2) + lab-gke (GKE éphémère isolé M3)
├── scripts/                    # verify-live.sh, run-gameday.sh (GD-001) & run-agent-evals.py (10/10)
├── services/
│   ├── telemetry-api/          # API Python stdlib + Chainguard 0-CVE + tests
│   └── sre-assistant/          # Agent SRE read-only Vertex AI EU / Ollama + red-teaming tests
├── tests/                      # Policy-as-Code IaC, Docker, CI/CD & WIF (test_iac_guardrails.py)
├── LICENSE                     # MIT
└── SECURITY.md                 # Politique de sécurité et divulgation responsable
```

---

## Commandes de validation locale (Terminal Ubuntu WSL — `0 €` GCP)

```bash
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
