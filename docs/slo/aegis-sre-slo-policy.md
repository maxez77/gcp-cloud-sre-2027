# Politique SLI / SLO & Error Budget — Aegis-SRE (`telemetry-api` & `sre-assistant`)

- **Propriétaire SRE** : Maxime (`maxez77`)
- **Région GCP** : `europe-west9` (Paris)
- **Référence méthodologique** : Google SRE Workbook (chapitre 5 — *Alerting on SLOs*, Multi-Window Multi-Burn-Rate)
- **Implémentation code vérifiée** : `services/sre-assistant/src/sre_assistant/slo.py`

---

## 1. SLI & SLO Contractuels (fenêtre glissante 30 jours = 720 h)

| Service | SLI | SLO Cible | Error Budget (30 j) |
| :--- | :--- | :--- | :--- |
| **`telemetry-api`** | Proportion de requêtes authentifiées OIDC retournant un statut non-`5xx` (hors `/healthz`). | **`99,5 %`** | **`0,5 %`** (~3 h 36 min d'indisponibilité équivalente) |
| **`telemetry-api`** | Latence `p95` sur `/readyz` et `/v1/metrics` (hors cold start). | **`< 250 ms`** | `5 %` des requêtes autorisées au-dessus |
| **`sre-assistant`** | Proportion de triages OIDC `POST /v1/triage` retournant un rapport JSON valide **AI SRE PROOF** (`HTTP 200`, `< 15 s`). | **`99,0 %`** | **`1,0 %`** (dépendance amont Cloud Logging + Vertex AI EU) |

---

## 2. Alerting Multi-Window, Multi-Burn-Rate (MWMBR)

| Niveau | Burn-Rate | Fenêtre longue / courte | Budget 30 j consommé | Action & Sévérité |
| :--- | :--- | :--- | :--- | :--- |
| **Fast Burn** | `>= 14,4x` | `1 h` ET `5 min` | `2 %` en 1 h | **`PAGE_SEV1`** — Gel déploiements + `RB-001` |
| **Medium Burn** | `>= 6,0x` | `6 h` ET `30 min` | `5 %` en 6 h | **`PAGE_SEV2`** — Investigation astreinte + vérif révisions Cloud Run |
| **Slow Burn** | `>= 3,0x` | `24 h` ET `2 h` | `10 %` en 24 h | **`TICKET_SEV3`** — Remédiation planifiée < 24 h |
| **Watch** | `>= 1,0x` | `1 h` ou `5 min` | Rythme nominal atteint | **`WATCH`** — Surveillance renforcée |

---

## 3. Politique d'Error Budget (Gouvernance)
- **Budget restant > 20 %** : déploiements autorisés si tous les contrôles CI (`pytest`, Trivy `0 HIGH / 0 CRITICAL`, `terraform validate`) sont verts.
- **Budget restant <= 20 % ou `PAGE_SEV1` actif** : **gel des nouvelles features** ; seuls les correctifs de fiabilité/sécurité et les rollbacks validés humainement sont autorisés.
- **Incident `SEV1`/`SEV2` ou régression prod** : rédaction obligatoire d'un **postmortem blameless** dans `docs/postmortems/` accompagné d'au moins un test de non-régression automatisé.
