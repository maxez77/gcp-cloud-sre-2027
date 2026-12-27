# ADR-0001 — Choix de la région principale `europe-west9` (Paris)

- **Statut** : Accepté (`2026-12-27`)
- **Contexte** : Le projet Aegis-SRE cible une exécution 100 % Google Cloud en Europe avec budget personnel plafonné à **15 €/mois**, faible latence depuis la France et conformité RGPD/résidence des données.

## Décision
Utiliser **`europe-west9` (Paris)** comme région principale unique pour Cloud Run, Artifact Registry, Cloud Build/Deploy, GCS Remote State et GKE Autopilot (M3).

## Conséquences
- **Positives** : Cloud Run Tier 1 (éligible Always Free), latence minimale depuis la France, très faible intensité carbone (~96 % CFE), parité de services complète.
- **Négatives / Points de vigilance** :
  - Le Free Tier Cloud Storage (5 Go) ne s'applique qu'aux régions US : le bucket state en `europe-west9` coûte ~0,01–0,05 €/mois (acceptable pour garder la résidence UE).
  - Certains endpoints Vertex AI régionaux peuvent présenter un surcoût ~10 % vs `global` ou recevoir les modèles preview légèrement plus tard : la région Vertex AI reste paramétrable par variable en `dev`.
