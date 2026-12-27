# GameDay SRE GD-001 — Incident Contrôlé, Burn-Rate SEV1 & Serveur MCP Read-Only (`0 €` GCP)

- **Objectif pédagogique** : pratiquer un cycle complet de réponse à incident SRE (**Baseline → Injection 5xx + Prompt Injection → Diagnostic MCP Read-Only → Mitigation humaine → Recovery**) en local sur Ubuntu WSL sans dépenser un centime sur GCP.
- **Script exécutable** : `scripts/run-gameday.sh`

---

## 1. Exécution du GameDay (Terminal Ubuntu WSL)

```bash
cd /mnt/c/Users/MAXIME/.gemini/antigravity/scratch/gcp-cloud-sre-2027
bash scripts/run-gameday.sh
```

### Ce que le GameDay prouve en 4 phases
1. **Phase 1 — Baseline** : `telemetry-api` tourne sur `127.0.0.1:18089`. Le serveur MCP `aegis-sre-readonly-mcp` lit `GET /v1/metrics` en temps réel (verrouillé anti-SSRF `127.0.0.1`/`localhost`) et calcule un burn-rate `0.0x` → **`OK`**.
2. **Phase 2 — Incident & Attaque** : injection contrôlée de `8` erreurs `HTTP 500` (~28 % d'erreur → burn-rate `> 50x` par rapport au SLO `99,5 %`) + log malveillant simulant une **prompt injection indirecte** et une fuite de token `ya29.`.
3. **Phase 3 — Triage MCP Read-Only** :
   - `evaluate_slo_burn_rate` déclenche **`PAGE_SEV1`** (*gel immédiat des déploiements + `RB-001`*).
   - `query_recent_error_logs` masque le token en `[REDACTED_OAUTH_TOKEN]` et lève `injection_flagged: true`.
   - `delete_cloud_run_service` (mutation non autorisée) est rejeté fail-closed (`OUTIL_REFUSE`, `isError: true`).
4. **Phase 4 — Mitigation & Recovery** : redémarrage durci (`ENABLE_CHAOS=false`), preuve que `POST /v1/chaos/error` renvoie **`HTTP 403`**, et retour du burn-rate à **`OK`** (`0.0x`).

---

## 2. Optionnel : brancher `aegis-sre-readonly-mcp` dans Antigravity Windows

Si tu veux connecter ce serveur MCP local dans Antigravity (`C:\Users\MAXIME\.gemini\config\mcp_config.json`), ajoute l'entrée suivante sous `mcpServers` (zéro secret requis, lecture seule stricte) :

```json
{
  "mcpServers": {
    "aegis-sre-readonly": {
      "command": "wsl.exe",
      "args": [
        "-d", "Ubuntu-26.04",
        "--exec", "env",
        "PYTHONPATH=/mnt/c/Users/MAXIME/.gemini/antigravity/scratch/gcp-cloud-sre-2027/services/sre-assistant/src",
        "python3", "-m", "sre_assistant.mcp_server"
      ]
    }
  }
}
```

### Plan de retrait (Rollback)
Supprimer la clé `"aegis-sre-readonly"` de `C:\Users\MAXIME\.gemini\config\mcp_config.json` pour revenir à `{"mcpServers": {}}`, puis redémarrer Antigravity.
