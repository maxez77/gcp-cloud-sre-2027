# Studio IA Locale Souveraine (`RTX 4070 Ti SUPER · 16 Go VRAM · 0 € Cloud`)

Stack d'inférence locale souveraine tournant sous **Ubuntu WSL 2 + Docker CE** avec zéro fuite réseau, zéro télémétrie et déchargement automatique de la VRAM/RAM pour préserver la workstation.

## Modèles Déployés & Mesures Réelles (RTX 4070 Ti SUPER — 16 Go VRAM)

| Modèle (Ollama) | Taille disque | Rôle principal | Mesure vérifiée sur RTX 4070 Ti SUPER |
| :--- | :---: | :--- | :--- |
| **`gemma4:12b`** | `8,0 Go` | Modèle quotidien multimodal (texte + vision/captures) & mode réflexion natif | Multimodal + FR natif · marge VRAM ~6–7 Go |
| **`deepseek-r1:14b`** | `9,0 Go` | Raisonnement profond Chain-of-Thought (architecture GCP, SRE, SecOps, certifs) | **`54,9 tok/s`** · **`8,82 Go` VRAM** (`> 7 Go` de marge) |

## Durcissement Sécurité & Maîtrise Ressources
- **0 port exposé sur le LAN / Internet** : `Ollama` (`127.0.0.1:11434`) et `Open WebUI` (`127.0.0.1:11490`) écoutent strictement sur la boucle locale `127.0.0.1` (`0` règle entrante pare-feu Windows).
- **Supply Chain** : image `ghcr.io/open-webui/open-webui` épinglée par digest immuable `@sha256`, `CapDrop=[ALL]`, `no-new-privileges:true`, télémétrie désactivée (`ANONYMIZED_TELEMETRY=false`, `DO_NOT_TRACK=true`, `ENABLE_OPENAI_API=false`).
- **Mode Gaming / RAM-Safe** :
  - Déchargement automatique VRAM après 5 min d'inactivité + script `scripts/Free-GpuVram.ps1` (`keep_alive: 0` → `15,06 Go` VRAM libres immédiatement).
  - `.wslconfig` optimisé (`memory=8GB`, `autoMemoryReclaim=dropcache`) + arrêt automatique `vmmemWSL` → `0 Mo` à la fermeture du portail (`scripts/Stop-MaxLab.ps1`).
- **Accès Distant Zero-Trust (MacBook / Mobilité)** : `scripts/Setup-TailscaleRemote.ps1` publie `Open WebUI` (`:443`) et le portail (`:8443`) en HTTPS privé sur le seul Tailnet WireGuard (0 port ouvert sur la box).

## Démarrage Rapide

```bash
# 1. Télécharger les 2 modèles dans Ollama (Ubuntu WSL)
ollama pull gemma4:12b
ollama pull deepseek-r1:14b

# 2. Démarrer Open WebUI en loopback strict (127.0.0.1:11490)
docker compose -f homelab/local-ai/compose.yaml up -d
```
