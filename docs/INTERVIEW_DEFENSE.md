# Guide de Défense d'Architecture — Entretiens AI Cloud SRE & Platform Engineering

Ce mémo synthétise les décisions techniques vérifiées du projet **Aegis-SRE (`gcp-cloud-sre-2027`)** pour répondre avec précision et preuves concrètes aux questions d'un Staff SRE, Principal Cloud Architect ou Responsable Sécurité.

---

## 1. Architecture Cloud & Arbitrage FinOps (`0 €` hors crédits)

**Question type : « Pourquoi Cloud Run en socle principal et GKE Autopilot en lab éphémère, plutôt que tout sur Kubernetes 24/7 ? »**
- **Réponse (ADR-0002 & ADR-0004)** :
  - Un cluster GKE permanent + Cloud NAT + Load Balancer coûte rapidement `> 70–100 €/mois` hors Free Tier — inutile pour une plateforme portfolio à trafic intermittent.
  - **Cloud Run (`min=0`)** offre du vrai scale-to-zero, l'authentification **IAM OIDC native** (`invoker_iam_disabled = false`) et `0 €` au repos, tout en conservant exactement les mêmes images durcies **Chainguard Wolfi (`0 CVE`)**.
  - **GKE Autopilot** est isolé dans un second environnement Terraform (`envs/lab-gke`, state GCS séparé `aegis-sre/lab-gke`) : **Private Nodes** + **Private Google Access** permettent de tirer les images privées depuis Artifact Registry **sans Cloud NAT** (`0 €` NAT). Un lab complet Spot Pod (`250m/512Mi/64Mi`) + validation live `kubectl` + `terraform destroy` (`RB-002`) dure ~15 min (`~0,001 €` net / `~0,02 €` brut), suivi de 11 contrôles zéro ressource résiduelle.
  - Le budget GCP est configuré en **brut (`EXCLUDE_ALL_CREDITS`)** à `15 €/mois` afin qu'un crédit mensuel offert ne masque jamais une dérive réelle.

---

## 2. Sécurité Zero Trust, IAM & Supply Chain CI/CD

**Question type : « Comment garantis-tu qu'aucune clé statique ni faille supply chain ne passe en production ? »**
- **Identité sans secret (ADR-0003)** :
  - **0 clé JSON `USER_MANAGED`** (vérifié en Policy-as-Code `test_iac_guardrails.py` + alerte Audit Log temps réel sur `CreateServiceAccountKey` + contrôle live `gcloud iam service-accounts keys list`).
  - **GitHub Actions ↔ GCP via WIF OIDC** : `attribute_condition` verrouillée par **IDs numériques immuables** (`repository_owner_id`, `repository_id` — protection anti-rename/reclaim), `refs/heads/main`, `event_name == 'push'` et `job_workflow_ref` exact.
  - **IAM Condition GCS** sur `sa-tf-plan-dev` : limite la lecture du state au seul préfixe `aegis-sre/dev/` (zéro lecture sur `aegis-sre/lab-gke` et zéro accès Cloud Billing).
- **Supply Chain durcie** :
  - **100 % des GitHub Actions épinglées par commit SHA-40** (a permis de bloquer dès l'audit la compromission `CVE-2026-33634` sur `aquasecurity/trivy-action 0.0.1–0.34.2` et de passer sur `v0.36.0` + `google-github-actions/auth@v3.1.0` Node 24).
  - **Images runtime Chainguard Wolfi** épinglées par `@sha256`, `UID 65532`, `readOnlyRootFilesystem`, **`0 HIGH / 0 CRITICAL`** sous Trivy (`distroless/python3-debian12` avait 136 CVEs lors du benchmark).
  - **Artifact Registry** avec `immutable_tags = true` et nettoyage automatique (`KEEP 5` + `DELETE > 30 j`, taille mesurée `28,51 Mo`).

---

## 3. AI Engineering, AgentOps & Sécurité des Agents IA

**Question type : « Comment empêches-tu ton agent IA SRE d'halluciner, d'exécuter une action destructive ou de se faire piéger par une prompt injection dans les logs ? »**
- **Principe fondamental : le code calcule, le LLM synthétise.**
  1. **Service Account strictement READ-ONLY** (`sa-agent-runtime-dev`) : uniquement `logging.viewer`, `monitoring.viewer`, `run.viewer`, `aiplatform.user`, `logging.logWriter` — **zéro accès Secret Manager**, **zéro droit d'écriture infra**.
  2. **Maths SRE déterministes avant le LLM** : `slo.py` calcule le burn-rate multi-fenêtre Google SRE (MWMBR : `14,4x` → `PAGE_SEV1`, `6x` → `PAGE_SEV2`, `3x` → `TICKET_SEV3`) avant l'appel à **Vertex AI EU (`gemini-3.8-flash`, `thinkingLevel=LOW`, `responseSchema`)**.
  3. **Défense en profondeur anti-prompt injection** :
     - Les logs sont encapsulés dans `<untrusted_telemetry_json>`, assainis (`security.py`), les tokens `ya29.` / PII sont masqués en `[REDACTED_OAUTH_TOKEN]`, et tout motif d'injection EN/FR lève `prompt_injection_detected = true`.
     - Registre d'outils **fail-closed** (`OUTIL_REFUSE` sur toute mutation comme `delete_cloud_run_service`), boucle bornée à `max_steps = 6`, rate-limit FinOps `6 rpm` (`HTTP 429`), payload max `4 KiB` (`HTTP 413`).
     - Prouvé à chaque commit par `38` tests `pytest` (red-team inclus) et le **GameDay SRE automatisé `GD-001`** sur le serveur MCP JSON-RPC 2.0 `aegis-sre-readonly-mcp`.

---

## 4. Retour d'expérience réel (Postmortem Blameless `PM-001`)

**Question type : « Parle-moi d'un vrai bug de production / pré-production que tu as diagnostiqué de bout en bout. »**
- **Situation** : Lors de la mise en ligne Cloud Run M1/M2, trois blocages réels ont été rencontrés et résolus avec preuves (`docs/postmortems/pm-001-cloud-run-gen2-and-vertex-eu-host.md`) :
  1. **Cloud Run Gen2** rejette `< 512Mi` (`256Mi` était valide en Gen1) → corrigé à `512Mi`.
  2. **Cloud Logging `entries:list`** sans filtre `timestamp >= ...` scannait 30 jours en arrière et expirait à exactement `5,06 s` → ajout d'une fenêtre bornée `24 h` (latence passée sous `< 1 s`) + exposition propre du `stage` dans les `502` sans fuite de stacktrace.
  3. **Vertex AI multi-région EU** : l'endpoint officiel pour `locations/eu` est `aiplatform.googleapis.com/v1/.../locations/eu/...` (et non `eu-aiplatform.googleapis.com` qui retourne `HTTP 400`).
- **Résultat** : `POST /v1/triage` répond `HTTP 200` en `5,43 s` (cold start inclus) en détectant tout seul dans Cloud Logging l'erreur Gen2 initiale, et chaque cause racine est désormais couverte par un test unitaire de non-régression.
