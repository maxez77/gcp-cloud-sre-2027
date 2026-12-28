# Mémento Professional Cloud DevOps Engineer & Cloud Security / SecOps Engineer
> **Usage RAG** : À importer dans Open WebUI Knowledge (`Certifs-GCP`) pour réviser SRE, DevSecOps et Cloud Security.

---

## 1. SRE, SLI, SLO & Error Budgets (Cloud DevOps Engineer)
- **SLI (Service Level Indicator)** : ratio mesurable `good_events / valid_events` (disponibilité HTTP hors 4xx, latence p95 `< 300 ms`).
- **SLO (Service Level Objective)** : cible interne (ex. `99,5 %` sur 28 jours glissants = `201,6 minutes` d'Error Budget). Toujours plus strict que le SLA contractuel externe.
- **Error Budget Policy** : si le budget est épuisé, gel des nouvelles features et priorité absolue à la fiabilité/stabilisation.
- **Alerting MWMBR (Multi-Window Multi-Burn-Rate)** :
  - **SEV1 Page** : burn rate `14.4×` sur `1h` ET `5m` (consomme 2 % du budget mensuel en 1 h).
  - **SEV2 Page** : burn rate `6×` sur `6h` ET `30m`.
  - **SEV3 Ticket** : burn rate `1×` sur `3j` ET `6h`.
- **Golden Signals** : Latency, Traffic, Errors, Saturation.
- **Postmortem Blameless** : on corrige le **système**, jamais l'humain (timeline factuelle, root cause, contributing factors, actions correctives assignées avec deadline).

---

## 2. Supply Chain & CI/CD Sécurisé
- **Images immuables** : épinglage systématique par digest `@sha256` (jamais `:latest`), bases distroless / Chainguard (`UID 65532`, `0 HIGH / 0 CRITICAL` sous Trivy).
- **Binary Authorization (GKE / Cloud Run)** : impose une attestation cryptographique (KMS) prouvant qu'une image a été construite et scannée par le pipeline approuvé avant déploiement.
- **Workload Identity Federation (OIDC)** : zéro clé JSON `USER_MANAGED` dans GitHub Actions ou GitLab CI — échange de jeton OIDC éphémère vers un Service Account GCP dédié.
- **Stratégies de déploiement** : Rolling Update, Blue/Green (bascule trafic 0→100 % rapide + rollback instantané), Canary (`5 % → 25 % → 100 %` sur Cloud Deploy / Cloud Run traffic splitting).

---

## 3. Cloud Security & SecOps Remédiation (Risk-Based)
- **Hiérarchie Défense GCP** : Organization Policies (`constraints/iam.disableServiceAccountKeyCreation`, `constraints/compute.vmExternalIpAccess`) > IAM > VPC Firewall / Cloud Armor > **VPC Service Controls (VPC-SC)** contre l'exfiltration de données (BigQuery/GCS/Vertex AI).
- **Secrets & Chiffrement** : Secret Manager (rotation + audit Data Access) ; CMEK (Customer-Managed Encryption Keys dans Cloud KMS) quand le contrôle du cycle de vie de clé est exigé.
- **Priorisation CVE moderne (RBVM — Risk-Based Vulnerability Management)** :
  - Ne jamais trier uniquement au **CVSS** (gravité théorique).
  - Combiner **CISA KEV** (exploitation active confirmée) + **FIRST EPSS** (probabilité d'exploitation à 30 j) + **Exposition réseau** (Internet / SSE / Zscaler) + **Télémétrie EDR** (SentinelOne / Chronicle / Google SecOps).
  - Règle d'or automatisation IA : **détection & triage automatisés OK, action destructive ou patch prod = validation humaine obligatoire (`human_approval_required=True`)**.
