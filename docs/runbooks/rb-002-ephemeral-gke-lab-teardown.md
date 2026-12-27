# RB-002 — Session Lab GKE Autopilot Éphémère & Teardown Obligatoire (0 EUR résiduel)

- **Propriétaire** : Maxime
- **Projet GCP** : `aegis-sre-dev-max27` (`europe-west9`)
- **Règle FinOps absolue** : Ne JAMAIS laisser le cluster GKE Autopilot tourner hors d'une session lab active (**1 à 2 h max**, lancer un minuteur dès le `terraform apply`).
  - **Coût session 2 h (1 Spot Pod `250m/512Mi/64Mi`, 0 NAT, 0 Flow Logs)** : **`~0,01–0,04 €` net** (si 1 seul cluster Autopilot bénéficie du Free Tier control plane `$74.40/mois`), **`~0,20–0,23 €` brut** (le budget `15 €` est configuré en brut `EXCLUDE_ALL_CREDITS`).
  - **Risque si oublié 30 jours** : **`~67–72 €` brut** (et net si un 2ᵉ cluster consomme le Free Tier) → **INTERDIT**.
  - **Arbitrage local d'abord** : valider 90 % du chart Helm, `NetworkPolicy` et `PodSecurity=restricted` sur **`kind` local (`0 €`)** avant toute session GKE.

---

## 1. Prérequis avant `terraform apply` (Terminal Ubuntu WSL)

1. Validation humaine explicite avant d'activer `container.googleapis.com` et d'exécuter `terraform apply`.
2. Vérifier qu'**aucun autre cluster GKE** ne tourne sur le Billing Account (`gcloud container clusters list --project=aegis-sre-dev-max27 --format=json --quiet`).
3. Préparer un répertoire ext4 temporaire synchronisé depuis le dépôt Git (contournement DrvFs `/mnt/c`) et exporter les variables hors Git :
   ```bash
   REPO="/mnt/c/Users/MAXIME/.gemini/antigravity/scratch/gcp-cloud-sre-2027"
   LAB_WORK="$(mktemp -d /tmp/tf_lab_gke.XXXXXX)"
   cp -r "$REPO/infra/terraform" "$LAB_WORK/terraform"

   export TF_VAR_project_id="aegis-sre-dev-max27"
   export TF_VAR_api_runtime_sa_email="sa-api-runtime-dev@aegis-sre-dev-max27.iam.gserviceaccount.com"
   export TF_VAR_authorized_operator_cidr="$(curl -fsS https://ifconfig.me)/32"
   ```
4. Déployer le cluster dans son state isolé (`aegis-sre/lab-gke`), puis supprimer immédiatement le plan binaire :
   ```bash
   terraform -chdir="$LAB_WORK/terraform/envs/lab-gke" init -backend-config="bucket=aegis-sre-tfstate-dev-max27"
   terraform -chdir="$LAB_WORK/terraform/envs/lab-gke" plan -out=lab.tfplan
   terraform -chdir="$LAB_WORK/terraform/envs/lab-gke" apply lab.tfplan
   rm -f "$LAB_WORK/terraform/envs/lab-gke/lab.tfplan"
   ```
5. Déployer `telemetry-api` avec Helm (Spot Pods + digest `@sha256` + `PodSecurity=restricted`) :
   ```bash
   gcloud container clusters get-credentials aegis-sre-lab-gke --region=europe-west9 --project=aegis-sre-dev-max27
   kubectl create namespace aegis-dev --dry-run=client -o yaml | kubectl apply -f -
   kubectl label namespace aegis-dev pod-security.kubernetes.io/enforce=restricted --overwrite
   helm upgrade --install aegis-dev "$REPO/charts/telemetry-api" -n aegis-dev -f "$REPO/charts/telemetry-api/values-gke-spot.yaml"
   ```

---

## 2. Procédure de Teardown Obligatoire (dès fin de session, < 2 h)

1. Désinstaller la release Helm et le namespace (évite tout LoadBalancer ou PVC orphelin) :
   ```bash
   helm uninstall aegis-dev -n aegis-dev || true
   kubectl delete namespace aegis-dev --ignore-not-found=true
   ```
2. Recopier un répertoire propre depuis `$REPO/infra/terraform` si `$LAB_WORK` n'existe plus, initialiser le state distant GCS `aegis-sre/lab-gke` et détruire 100 % du lab (le state `envs/dev` n'est PAS touché) :
   ```bash
   terraform -chdir="$LAB_WORK/terraform/envs/lab-gke" destroy
   rm -rf "$LAB_WORK"
   ```

---

## 3. Checklist Zéro Ressource Résiduelle (PREUVE OBLIGATOIRE — 11 contrôles)

Exécuter ces commandes lecture seule dans **Ubuntu WSL** — les 10 premières doivent retourner `[]` (liste vide), et la 11ᵉ doit montrer **au maximum 1 pipeline** Cloud Deploy actif (Free Tier) :

```bash
gcloud container clusters list --project=aegis-sre-dev-max27 --format=json --quiet
gcloud compute instances list --project=aegis-sre-dev-max27 --format=json --quiet
gcloud compute forwarding-rules list --project=aegis-sre-dev-max27 --format=json --quiet
gcloud compute backend-services list --project=aegis-sre-dev-max27 --format=json --quiet
gcloud compute addresses list --project=aegis-sre-dev-max27 --format=json --quiet
gcloud compute disks list --project=aegis-sre-dev-max27 --format=json --quiet
gcloud compute snapshots list --project=aegis-sre-dev-max27 --format=json --quiet
gcloud compute routers list --project=aegis-sre-dev-max27 --format=json --quiet
gcloud compute firewall-rules list --project=aegis-sre-dev-max27 --filter="network~aegis-sre-lab-gke" --format=json --quiet
gcloud compute networks list --project=aegis-sre-dev-max27 --filter="name~aegis-sre-lab-gke" --format=json --quiet
gcloud deploy delivery-pipelines list --region=europe-west9 --project=aegis-sre-dev-max27 --format="table(name,createTime)" --quiet
```

- **Critère de clôture** : `10/10` listes réseau/compute/GKE vides (`[]`) + `<= 1` pipeline Cloud Deploy actif. Aucun coût horaire ne subsiste après la session.
