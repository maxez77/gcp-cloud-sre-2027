# ADR-0004 — Architecture Hybride (Homelab PC + GCP `0 €` hors crédits + Pilotage MacBook)

- **Statut** : Accepté (`2026-12-27`)
- **Contexte** : Maxime dispose de **`36,43 €/mois`** de crédits mensuels Google Developer Program (Google AI Ultra 5x, valables 12 mois) avec une contrainte stricte de **`0 €` de reste à charge réel**, d'un PC puissant local (Ryzen 7 7800X3D, 32 Go RAM, RTX 4070 Ti SUPER 16 Go VRAM, Ubuntu 26.04 WSL 2) et recevra un **MacBook Pro M1 Pro (32 Go)** sous ~1 semaine pour le pilotage distant.

## Décision

### 1. Règle FinOps absolue (`0 €` hors crédits)
- Aucun service payant à l'heure 24/7 sur GCP (zéro Cloud NAT permanent, zéro Load Balancer permanent, zéro Cloud SQL permanent, zéro cluster GKE laissé actif hors session lab).
- Plafond budgétaire d'alerte maintenu à **`15 €/mois`** (41 % du crédit mensuel de `36,43 €`) + coupe-circuits réels (quotas Vertex AI plafonnés, Cloud Run `min-instances=0`, `max-instances<=3`, Artifact Registry `keepCount<=5` + Scanning `OFF`).

### 2. Répartition Hybride Local vs GCP
- **Sur le PC Homelab Local (`0 €` Cloud)** :
  - **Zone Pro (Ingénierie & AI)** : développement, `pytest`, Trivy, cluster Kubernetes local léger (`kind`/`k3d`) pour itérations illimitées Helm/Ingress/NetworkPolicy/Prometheus, et inférence LLM locale sur **RTX 4070 Ti SUPER (16 Go VRAM)** (ex. Gemma 4 12B via Ollama) pour le red-teaming massif.
  - **Zone Fun / Self-Hosted (strictement isolée)** : stack Docker dédiée (ex. Stremio addons / media / outils perso) dans un répertoire et un réseau Docker séparés, sans aucun montage de `~/.config/gcloud`, `.ssh` ou secrets Pro.
- **Sur Google Cloud Platform (`europe-west9`, largement sous les `36,43 €/mois` offerts)** :
  - Vitrine réelle et déployable d'`Aegis-SRE` : IAM/WIF, Cloud Run scale-to-zero, Cloud Logging/Monitoring/SLOs/burn-rate, Vertex AI Gemini (tests d'intégration bornés), Cloud Build/Deploy et sessions courtes GKE Autopilot éphémères détruites en fin de lab.

### 3. Pilotage distant depuis le futur MacBook Pro (prévu à J+7)
- **Zéro port ouvert sur la box Internet** : accès exclusivement via overlay VPN Zero-Trust chiffré (type Tailscale / WireGuard) entre le MacBook Pro et le PC.
- **Pilotage dev/agentique** : SSH vers Ubuntu WSL + **Antigravity Connect over SSH** / **Antigravity Remote Control** (selon le mode de session), sans dupliquer l'installation lourde sur le MacBook.

## Risques identifiés & Mitigations
- **Contamination Pro ↔ Fun** : un conteneur communautaire (ex. addon Stremio) est non fiable → réseau Docker isolé, utilisateur non-root, zéro partage de volumes/credentials avec la zone Pro.
- **Mémoire 32 Go RAM** : plafonner WSL 2 via `%USERPROFILE%\.wslconfig` (`memory=16GB` ou `18GB`) pour préserver Windows 11 et Antigravity.
- **Électricité PC H24** : éviter de laisser le PC allumé inutilement 24/7 ; privilégier allumage à la demande / Wake-on-LAN si accès distant ponctuel.
