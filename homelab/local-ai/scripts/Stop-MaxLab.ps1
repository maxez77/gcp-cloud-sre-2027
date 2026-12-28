<#
.SYNOPSIS
    Arrête proprement MaxLab (Zone Fun + Zone Taff + Ollama VRAM) et libère 100 % de la RAM WSL (vmmemWSL -> 0 Mo).
.NOTES
    Terminal cible : PowerShell Windows
#>
[CmdletBinding()]
param(
    [switch]$ForceWslShutdown
)

$ErrorActionPreference = "SilentlyContinue"

# 1. Décharge immédiatement tout modèle Ollama chargé en VRAM (RTX 4070 Ti SUPER)
try {
    $ps = Invoke-RestMethod -Uri "http://127.0.0.1:11434/api/ps" -Method Get -TimeoutSec 3
    foreach ($m in $ps.models) {
        $body = @{ model = $m.name; keep_alive = 0 } | ConvertTo-Json -Compress
        Invoke-RestMethod -Uri "http://127.0.0.1:11434/api/generate" -Method Post -ContentType "application/json" -Body $body -TimeoutSec 5 | Out-Null
    }
} catch {}

# 2. Arrête proprement les conteneurs Zone Fun et Zone Taff
wsl.exe -d Ubuntu-26.04 -- bash -lc "/home/maxime/homelab-fun/manage.sh stop >/dev/null 2>&1 || true; /home/maxime/homelab-taff/manage.sh stop >/dev/null 2>&1 || true" | Out-Null

# 3. Vérifie si un terminal interactif Ubuntu WSL est ouvert par l'utilisateur avant d'éteindre vmmemWSL
$interactivePts = wsl.exe -d Ubuntu-26.04 -- bash -lc "who 2>/dev/null | grep -c 'pts/' || true"
if ($ForceWslShutdown -or ([string]::IsNullOrWhiteSpace($interactivePts) -or [int]$interactivePts -eq 0)) {
    wsl.exe --shutdown | Out-Null
    Write-Host "[MaxLab] Arrêté — 100 % de la RAM WSL (vmmemWSL) et de la VRAM GPU libérées." -ForegroundColor Green
} else {
    Write-Host "[MaxLab] Conteneurs & VRAM arrêtés (terminal WSL interactif conservé ouvert)." -ForegroundColor Yellow
}
