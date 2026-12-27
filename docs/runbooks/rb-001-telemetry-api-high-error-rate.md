# RB-001 — `telemetry-api` : Taux d'erreurs HTTP 5xx élevé (Burn-Rate SLO)

## 1. Alerte & Impact
- **SLI impacté** : Disponibilité HTTP (`requêtes non-5xx / total requêtes valides`).
- **SLO** : `99,5 %` sur 28 jours glissants (**Error Budget** : `201,6 minutes` / 28 j).
- **Déclencheur** : Consommation > `2 %` du budget d'erreur en `1 h` (fast burn) ou > `5 %` en `6 h` (slow burn).

## 2. Vérifications immédiates (Lecture seule — Ubuntu WSL)
> Ne jamais exécuter de mutation avant d'avoir collecté ces preuves.

```bash
PROJECT_ID="<ton-project-id>"
REGION="europe-west9"
SERVICE="telemetry-api"

# 1. Vérifier les révisions actives et la répartition du trafic
gcloud run revisions list \
  --service="$SERVICE" --region="$REGION" --project="$PROJECT_ID" \
  --limit=5 --format="table(metadata.name,status.conditions[0].status,metadata.creationTimestamp)" --quiet

# 2. Lire les 20 dernières erreurs structurées
gcloud logging read \
  'resource.type="cloud_run_revision" AND resource.labels.service_name="telemetry-api" AND severity>=ERROR' \
  --project="$PROJECT_ID" --limit=20 \
  --format="table(timestamp,severity,jsonPayload.component,jsonPayload.message)" --quiet
```

## 3. Hypothèses prioritaires & Mitigations réversibles
1. **Régression sur la dernière révision déployée** :
   - *Mitigation (après validation humaine)* : basculer 100 % du trafic vers la révision saine précédente (`gcloud run services update-traffic ...`).
2. **Chaos endpoint activé par erreur en `dev`** :
   - Vérifier la variable d'environnement `ENABLE_CHAOS` ; la repasser à `false` (impossible en `prod` grâce au garde-fou de démarrage).
3. **Saturation quotas ou mémoire (OOMKilled)** :
   - Vérifier les métriques `container/memory/utilizations` et `max-instances` avant tout ajustement validé en Terraform.

## 4. Critère de résolution
- Taux d'erreurs HTTP 5xx < `0,5 %` stable pendant au moins **15 minutes** consécutives.
- Ouvrir un postmortem blameless si l'incident a consommé > `10 %` de l'Error Budget mensuel.
