# ADR-0002 — Compute Cloud Run en socle principal et GKE Autopilot éphémère en M3

- **Statut** : Accepté (`2026-12-27`)
- **Contexte** : Le projet doit démontrer la maîtrise de Cloud Run, de l'observabilité SRE, de l'AI Engineering (ADK) et de Kubernetes/GKE tout en respectant un budget maximal de **15 €/mois**.

## Décision
- **M1–M2** : Déployer `telemetry-api` et `sre-assistant` sur **Cloud Run** (`min-instances=0`, `max-instances=3`, `--no-allow-unauthenticated`), sans VPC permanent, sans Cloud NAT et sans Load Balancer.
- **M3** : Déployer **GKE Autopilot** (Spot Pods, `requests` minimales explicites, Private Nodes, `NetworkPolicy`, Workload Identity) uniquement via un module Terraform **éphémère** créé pour les sessions lab puis détruit (`terraform destroy` + checklist zéro ressource résiduelle).

## Alternatives écartées
- **GKE permanent dès M1** : coût continu des Pods et du réseau (NAT/LB) incompatibles avec un plafond de 15 €/mois.
- **Serverless VPC Access Connector** : VMs `e2-micro` facturées 24/7 ; si un egress VPC devient nécessaire, utiliser **Direct VPC Egress** (coût fixe `0 €`).
