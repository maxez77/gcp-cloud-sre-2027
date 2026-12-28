<#
.SYNOPSIS
    Active l'accès distant Zero-Trust (Tailscale Serve HTTPS privé) vers MaxLab AI (Open WebUI 127.0.0.1:11490)
    pour piloter l'IA locale RTX 4070 Ti SUPER depuis le MacBook M1 Pro et l'iPhone (y compris depuis le Japon).
.NOTES
    Terminal cible : PowerShell Windows (exécuter une fois pour installer/connecter Tailscale)
    Sécurité : 0 port ouvert sur la box, chiffrage WireGuard bout-en-bout, accès restreint au seul Tailnet privé de Maxime.
#>
[CmdletBinding()]
param(
    [switch]$Disable
)

$ErrorActionPreference = "Stop"

function Find-Tailscale {
    @(
        "$env:ProgramFiles\Tailscale\tailscale.exe",
        "$env:ProgramFiles (x86)\Tailscale\tailscale.exe"
    ) | Where-Object { Test-Path $_ } | Select-Object -First 1
}

$ts = Find-Tailscale
if (-not $ts) {
    Write-Host "[Tailscale] Installation officielle via WinGet (une fenêtre UAC Windows peut apparaître)..." -ForegroundColor Cyan
    winget install --id Tailscale.Tailscale -e --source winget --accept-package-agreements --accept-source-agreements
    $ts = Find-Tailscale
    if (-not $ts) {
        throw "Tailscale introuvable après installation. Relance ce script après l'assistant Windows."
    }
}

if ($Disable) {
    & $ts serve reset
    Write-Host "[Tailscale] Accès distant MaxLab AI désactivé (serve reset)." -ForegroundColor Yellow
    return
}

Write-Host "[Tailscale] Vérification de l'authentification Tailnet..." -ForegroundColor Cyan
$statusOut = & $ts status 2>&1
if ($LASTEXITCODE -ne 0) {
    Write-Host "[Tailscale] Connecte ton compte Tailscale dans le navigateur qui va s'ouvrir :" -ForegroundColor Yellow
    & $ts up
}

Write-Host "[Tailscale] Publication HTTPS PRIVÉE (Tailnet uniquement) :" -ForegroundColor Cyan
Write-Host "  - https://<ton-pc>.ts.net        -> MaxLab AI (Open WebUI 127.0.0.1:11490)" -ForegroundColor White
Write-Host "  - https://<ton-pc>.ts.net:8443   -> Portail MaxLab (127.0.0.1:11480)" -ForegroundColor White
& $ts serve --bg --https=443 http://127.0.0.1:11490
& $ts serve --bg --https=8443 http://127.0.0.1:11480
& $ts serve status

Write-Host "`n[OK] Sur ton MacBook M1 Pro ou ton iPhone au Japon :" -ForegroundColor Green
Write-Host "  1. Installe l'app Tailscale et connecte le même compte." -ForegroundColor White
Write-Host "  2. MaxLab AI (IA Locale) : https://<nom-de-ton-pc>.ts.net" -ForegroundColor White
Write-Host "  3. Portail MaxLab        : https://<nom-de-ton-pc>.ts.net:8443" -ForegroundColor White
Write-Host "  4. Pour couper tout accès distant : .\Setup-TailscaleRemote.ps1 -Disable" -ForegroundColor DarkGray
