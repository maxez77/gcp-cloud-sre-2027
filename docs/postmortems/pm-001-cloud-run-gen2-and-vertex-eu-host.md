# Postmortem Blameless PM-001 — Déploiement Cloud Run Gen2 & Diagnostic `/v1/triage` Vertex AI EU

- **Date** : `2026-12-27`
- **Auteur** : Maxime (`maxez77`)
- **Environnement** : `aegis-sre-dev-max27` (`europe-west9`, pré-production portfolio — **impact utilisateur : nul**)
- **Sévérité interne** : `SEV3` (blocage de mise en service M1/M2 détecté lors des tests E2E)
- **Statut** : **Résolu & couvert par tests de non-régression automatisés**

---

## 1. Résumé exécutif

Lors de la mise en ligne initiale des jalons **M1 (`telemetry-api`)** et **M2 (`sre-assistant`)** sur Cloud Run `europe-west9`, trois défauts techniques ont été détectés avant ouverture et corrigés de manière itérative avec preuves live :
1. **Rejet Cloud Run Gen2** : allocation mémoire initiale `256Mi` rejetée par l'API Cloud Run (`Total memory < 512 Mi is not supported with gen2`).
2. **Timeout `5,06 s` sur `POST /v1/triage` (`HTTP 502`)** : requête Cloud Logging `entries:list` sans borne `timestamp >= ...`, provoquant un scan arrière de 30 jours dans le bucket `_Default`.
3. **Erreur `HTTP 400` Vertex AI EU** : construction d'URL vers `eu-aiplatform.googleapis.com` au lieu de l'hôte multi-région officiel `aiplatform.googleapis.com/v1/.../locations/eu/...`.

---

## 2. Chronologie factuelle (UTC+1)

| Heure | Événement & Preuve |
| :--- | :--- |
| `02:08` | `terraform apply` M1 échoue avec `HTTP 400` sur `telemetry-api` : plancher Gen2 fixé à `512Mi`. Correction immédiate (commit `7b206f0`), `telemetry-api` passe en `HTTP 200` OIDC / `HTTP 403` anonyme. |
| `02:18` | Déploiement M2 (`sre-assistant` v0.1.0). `/readyz` répond `HTTP 200`, mais `POST /v1/triage` échoue en `HTTP 502 TimeoutError` après **`5,077 s`** et **`5,026 s`** (relevé exact Cloud Logging). |
| `02:23` | Analyse de `gcp_telemetry.py` : absence de filtre `timestamp>=` dans `entries:list`. Ajout d'une fenêtre bornée **24 h**, timeout `8 s`, et champ `stage` sans fuite de stacktrace dans les réponses `502` (`v0.1.1`). |
| `02:25` | Test live `v0.1.1` : `telemetry_fetch` passe sous `< 1 s`, mais `planner_triage` renvoie `HTTP 502 HTTPError` en `1,05 s`. |
| `02:26` | Sonde diagnostique directe : Vertex AI retourne `HTTP 400 Invalid hostname: eu-aiplatform.googleapis.com`. Validation immédiate en `HTTP 200` sur `https://aiplatform.googleapis.com/v1/.../locations/eu/.../gemini-3.8-flash:generateContent`. |
| `02:27` | Correction `planners.py` (`v0.1.2`, commit `bb6c286`), scan Trivy `0 HIGH / 0 CRITICAL`, `terraform apply` et preuve E2E live : `POST /v1/triage` retourne **`HTTP 200` en `5,43 s`** (cold start inclus) en détectant lui-même dans Cloud Logging l'erreur Gen2 `256Mi` de `02:08` ! |

---

## 3. Causes racines (sans blâme)

1. **Hypothèse non vérifiée sur Gen2 vs Gen1** : les planchers mémoire Cloud Run Gen1 (`256Mi`) ne s'appliquent pas en `EXECUTION_ENVIRONMENT_GEN2` (`>= 512Mi`).
2. **Requête Cloud Logging non bornée dans le temps** : contrairement à `gcloud logging read` (qui applique `--freshness=1d` par défaut), l'API REST `entries:list` parcourt jusqu'à 30 jours en arrière lorsque peu d'erreurs correspondent au filtre.
3. **Convention d'hôte Vertex AI multi-région vs région unitaire** : les multi-régions (`eu`, `us`, `global`) utilisent toutes le hostname `aiplatform.googleapis.com`, tandis que `<region>-aiplatform.googleapis.com` est réservé aux régions unitaires (`europe-west9`).

---

## 4. Actions de remédiation & tests de non-régression

| Action | Fichier / Preuve | Statut |
| :--- | :--- | :--- |
| Fixer le plancher Cloud Run Gen2 à `512Mi` | `infra/terraform/modules/cloud-run-service/main.tf` | **Fait** |
| Imposer une fenêtre `timestamp>=` bornée (24 h) + test unitaire `build_logging_filter` | `services/sre-assistant/src/sre_assistant/gcp_telemetry.py` | **Fait** |
| Router `global`/`eu`/`us` vers `aiplatform.googleapis.com` + test unitaire multi-région & régional | `services/sre-assistant/src/sre_assistant/planners.py` | **Fait** |
| Exposer `stage` (`telemetry_fetch` vs `planner_triage`) dans les `502` sans stacktrace + test unitaire | `services/sre-assistant/src/sre_assistant/server.py` | **Fait** |
| Supprimer les logs stderr répétitifs `/healthz` (`_QuietHealthzHandler`) | `services/sre-assistant/src/sre_assistant/server.py` | **Fait** |
