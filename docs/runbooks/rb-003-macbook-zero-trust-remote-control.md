# RB-003 — Pilotage Distant Zero-Trust depuis MacBook Pro M1 (Tailscale + SSH WSL, 0 port box)

- **Propriétaire** : Maxime (`maxez77`)
- **Cible** : PC Fixe Principal (Windows 11 Pro + Ubuntu 26.04 WSL 2, Ryzen 7 7800X3D, 32 Go RAM, RTX 4070 Ti SUPER)
- **Client distant (J+7)** : MacBook Pro M1 Pro (32 Go RAM, 1 To SSD)
- **Coût** : **`0,00 €`** (Tailscale Personal Free Tier jusqu'à 100 appareils / 3 utilisateurs, zéro port ouvert sur la box Internet).

---

## 1. Architecture Zero-Trust (zéro NAT / zéro port ouvert sur la box)

```text
MacBook Pro M1 (macOS — n'importe où)
   │  Tunnel WireGuard chiffré de bout en bout (Tailscale + MFA)
   ▼
PC Fixe Windows 11 (Tailscale IP 100.x.y.z)
   ├── SSH durci (clés Ed25519 uniquement, PasswordAuthentication no)
   ├── Zone Pro (Ubuntu 26.04 WSL) : Antigravity Remote SSH, Git, Terraform, Docker, kind, MCP
   └── Zone Fun (127.0.0.1:11470)  : Tunnel SSH local uniquement (`ssh -L 11470:127.0.0.1:11470`)
                                     → Stremio JAMAIS exposé sur le LAN ni sur Internet
```

### Principes de sécurité non négociables
1. **Zéro port ouvert sur la box Internet** (pas de redirection TCP 22, pas de DDNS exposé).
2. **Clés SSH `ed25519` uniquement** (passphrase obligatoire, stockage Keychain macOS), zéro mot de passe SSH, zéro connexion `root`.
3. **Cloisonnement strict Zone Pro / Zone Fun** : `fun-stremio-server` reste lié à `127.0.0.1:11470` (`CapDrop=ALL`, `no-new-privileges`, `homelab-fun-net`) et n'est accessible depuis le Mac que via port-forwarding SSH ponctuel.
4. **Révocation instantanée** : en cas de perte/vol du MacBook, 1 clic dans la console Tailscale (*Revoke / Delete device*) + retrait de la clé publique dans `~/.ssh/authorized_keys` coupent 100 % des accès immédiatement.

---

## 2. Préparation côté PC Fixe (Windows 11 + Ubuntu WSL — à exécuter à J+7)

### A. Installer Tailscale sur Windows 11 (PowerShell Windows)
```powershell
winget install --id Tailscale.Tailscale --exact
```
- Se connecter au compte Tailscale (avec MFA activé) et relever l'IP privée WireGuard `100.x.y.z` (ou le nom MagicDNS `pc-homelab`).
- Activer **Tailscale SSH** ou utiliser OpenSSH Windows/WSL uniquement sur l'interface Tailscale.

### B. Configurer OpenSSH durci dans Ubuntu 26.04 WSL (Terminal Ubuntu WSL)
```bash
sudo apt-get update && sudo apt-get install -y openssh-server
sudo tee /etc/ssh/sshd_config.d/99-aegis-hardening.conf >/dev/null <<'EOF'
Port 2222
PermitRootLogin no
PasswordAuthentication no
KbdInteractiveAuthentication no
PubkeyAuthentication yes
AuthenticationMethods publickey
AllowUsers maxime
X11Forwarding no
AllowAgentForwarding no
MaxAuthTries 3
ClientAliveInterval 300
ClientAliveCountMax 2
EOF
sudo sshd -t
sudo systemctl enable --now ssh
```

### C. Relayer uniquement l'interface Tailscale Windows → WSL port 2222 (PowerShell Windows Administrateur)
*(À ne PAS lier sur `0.0.0.0` : utiliser l'IP exacte Tailscale `100.x.y.z` du PC Windows !)*
```powershell
$TailscaleIP = (tailscale ip -4).Trim()
$WslIP = (wsl.exe -d Ubuntu-26.04 -- hostname -I).Trim().Split(" ")[0]
netsh interface portproxy add v4tov4 listenaddress=$TailscaleIP listenport=2222 connectaddress=$WslIP connectport=2222
New-NetFirewallRule -DisplayName "Aegis SSH WSL Tailscale Only" -Direction Inbound -Protocol TCP -LocalAddress $TailscaleIP -LocalPort 2222 -Action Allow
```
*(Note : si l'IP interne WSL change après un reboot, ré-exécuter le `portproxy`, ou activer `networkingMode=mirrored` dans `C:\Users\MAXIME\.wslconfig`.)*

---

## 3. Configuration côté MacBook Pro M1 (Terminal macOS — à J+7)

1. Installer **Tailscale** (`brew install --cask tailscale` ou App Store) et rejoindre le même Tailnet.
2. Générer une clé SSH `ed25519` dédiée au MacBook (avec passphrase) :
   ```bash
   ssh-keygen -t ed25519 -C "maxime-mbp-m1-homelab" -f ~/.ssh/id_ed25519_homelab
   ```
3. Copier la clé publique `~/.ssh/id_ed25519_homelab.pub` dans `/home/maxime/.ssh/authorized_keys` (`chmod 700 ~/.ssh && chmod 600 ~/.ssh/authorized_keys`) sur Ubuntu WSL.
4. Ajouter l'alias `~/.ssh/config` sur le MacBook :
   ```sshconfig
   Host homelab-pro
       HostName <TAILSCALE_IP_OU_MAGICDNS_PC>
       Port 2222
       User maxime
       IdentityFile ~/.ssh/id_ed25519_homelab
       IdentitiesOnly yes

   Host homelab-fun-stremio
       HostName <TAILSCALE_IP_OU_MAGICDNS_PC>
       Port 2222
       User maxime
       IdentityFile ~/.ssh/id_ed25519_homelab
       IdentitiesOnly yes
       LocalForward 127.0.0.1:11470 127.0.0.1:11470
       RequestTTY no
   ```

---

## 4. Utilisation quotidienne depuis le MacBook Pro M1

- **Travail Pro / Antigravity / Docker / Terraform** :
  ```bash
  ssh homelab-pro
  ```
- **Accès Zone Fun Stremio (tunnel local chiffré uniquement)** :
  ```bash
  ssh -N homelab-fun-stremio
  # Puis ouvrir Stremio sur le Mac avec l'URL serveur http://127.0.0.1:11470
  ```
- **Réveil PC à distance (optionnel)** : activer Wake-on-LAN dans le BIOS si besoin de réveiller le PC fixe éteint depuis le réseau local ou un petit relais LAN.

---

## 5. Checklist de validation sécurité (J+7)

- [ ] `ssh -o PubkeyAuthentication=no homelab-pro` est **refusé** (`Permission denied (publickey)`).
- [ ] Aucun port ouvert sur la box Internet (vérifié via l'interface admin de la box).
- [ ] `ss -tlnp` dans Ubuntu WSL ne montre toujours `127.0.0.1:11470` (Stremio) et `127.0.0.1:11434` (Ollama) que sur loopback.
- [ ] MFA activé sur le compte Tailscale + ACL Tailscale verrouillée sur les seuls appareils de Maxime.
