# Plan de Préparation 4 Semaines — Google Cloud Associate Cloud Engineer (ACE)
> **Cible** : Examen officiel Google Cloud ACE (`$125`, validité `3 ans`, 50 questions, 2 h)  
> **Usage RAG** : Glisse ce fichier dans **Open WebUI → Workspace → Knowledge → `Certifs-GCP`** pour réviser avec ton IA locale (`gemma4:12b` / `deepseek-r1:14b`) à `0 €`.

---

## Semaine 1 — IAM, Projets, Billing & Commandes `gcloud` (20 % examen)
- **Concepts clés** : Hiérarchie `Organization → Folders → Projects → Resources`, héritage IAM (additif uniquement, Deny policies), rôles Basic (`owner`/`editor`/`viewer` — à éviter en prod) vs Predefined vs Custom, **Service Accounts** + **Workload Identity Federation (OIDC)** vs clés JSON statiques, **IAM Conditions** (préfixe bucket GCS, fenêtre horaire).
- **Ton lab réel déjà construit** : `aegis-sre-dev-max27` (`infra/terraform/modules/iam-service-accounts`, `github-wif-ci`, `finops-budget`).
- **Commandes `gcloud` à maîtriser** :
  - `gcloud projects add-iam-policy-binding PROJECT_ID --member="serviceAccount:..." --role="roles/run.invoker"`
  - `gcloud auth list` / `gcloud config configurations create` / `gcloud config set project`
  - `gcloud billing budgets create` (différence **net** vs **brut `EXCLUDE_ALL_CREDITS`**).
- **Pièges d'examen fréquents** :
  1. Un rôle accordé au niveau Folder **ne peut pas** être retiré par un binding au niveau Project (seule une *IAM Deny Policy* le peut).
  2. Toujours choisir le **rôle prédéfini moindre privilège** (`roles/storage.objectViewer` plutôt que `roles/storage.admin` ou `roles/editor`).
  3. Pour exporter des logs de facturation vers BigQuery : activer **Cloud Billing Export to BigQuery** dans Billing Console.

---

## Semaine 2 — Networking VPC, Load Balancing & Hybride (20 % examen)
- **Concepts clés** : VPC global (sous-réseaux régionaux !), règles pare-feu stateful (Ingress deny-all par défaut, Egress allow-all par défaut, priorité 0 = la plus haute), **Private Google Access (PGA)** pour VM sans IP publique vers GCS/Secret Manager, **Cloud NAT** pour accès Internet sortant sécurisé sans IP publique, **IAP (Identity-Aware Proxy)** pour SSH/RDP sans ouvrir `22`/`3389` sur `0.0.0.0/0`, VPC Peering (non-transitif !) vs Cloud VPN (HA VPN 99,99 %) vs Cloud Interconnect.
- **Choix Load Balancer (classique examen)** :
  - HTTP/HTTPS global → **External Application Load Balancer**
  - TCP/SSL non-HTTP global → **External Proxy Network Load Balancer**
  - UDP / trafic passthrough régional → **External Passthrough Network Load Balancer**
- **Pièges d'examen fréquents** :
  1. **Un sous-réseau peut être agrandi (`expand-ip-range`) sans interruption, jamais rétréci.**
  2. **VPC Peering est non-transitif** : A↔B et B↔C ne permet PAS à A de parler à C.
  3. **Private Google Access** = VM sans IP externe → APIs Google (`storage.googleapis.com`). **Cloud NAT** = VM sans IP externe → Internet externe (ex. `apt`/`github.com`).

---

## Semaine 3 — Compute : GCE, Cloud Run, GKE Autopilot & Storage/Data (35 % examen)
- **Arbre de décision Compute** :
  - Conteneur HTTP stateless scale-to-zero → **Cloud Run** (ton M1/M2 `telemetry-api` & `sre-assistant`).
  - Microservices Kubernetes managés sans gérer les nœuds → **GKE Autopilot** (ton M3 `envs/lab-gke` Spot Private Nodes).
  - Workload VM legacy, licence OS spécifique, GPU dédié longue durée → **Compute Engine (GCE)** + Managed Instance Group (MIG) + Autoscaler.
  - Événement court (trigger GCS/PubSub) → **Cloud Run functions**.
- **Storage & Databases** :
  - **Cloud Storage (GCS)** : classes `Standard` (fréquent), `Nearline` (> 30 j), `Coldline` (> 90 j), `Archive` (> 365 j), Lifecycle Rules, Uniform Bucket-Level Access (UBLA).
  - **Cloud SQL** (relationnel régional Postgres/MySQL) vs **Cloud Spanner** (SQL global fortement cohérent) vs **Firestore** (NoSQL temps réel) vs **Bigtable** (IoT / séries temporelles haute vélocité) vs **BigQuery** (Data Warehouse analytique SQL).
- **Commandes `kubectl` & `gcloud container`** :
  - `gcloud container clusters get-credentials CLUSTER --region=europe-west9`
  - `kubectl rollout undo deployment/app`, `kubectl logs`, `kubectl describe pod`, `kubectl autoscale`.

---

## Semaine 4 — Observabilité, Déploiement CI/CD & Examens Blancs (25 % examen)
- **Observabilité** : Cloud Logging (Log Router → Sinks vers BigQuery/GCS/PubSub, Audit Logs : Admin Activity activé par défaut 400 j, Data Access désactivé par défaut sauf BigQuery), Cloud Monitoring (Ops Agent sur GCE pour RAM/disque, Metrics Explorer, Uptime Checks, Alerting Policies, Dashboards-as-Code).
- **CI/CD & IaC** : Terraform Remote State GCS, Artifact Registry (`immutable_tags`), Cloud Build, Cloud Deploy (`requireApproval: true`).
- **Routine finale (7 jours avant examen)** :
  - 3 examens blancs chronométrés de 50 questions (objectif **≥ 85 %** avant de réserver).
  - Revoir chaque mauvaise réponse avec ton IA locale (`deepseek-r1:14b`) en demandant « pourquoi les 3 autres réponses sont fausses ».
