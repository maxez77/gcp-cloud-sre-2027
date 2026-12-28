<#
.SYNOPSIS
    Mode Gaming — Décharge immédiatement tous les modèles Ollama de la VRAM (RTX 4070 Ti SUPER) sans couper le service.
.NOTES
    Terminal cible : PowerShell Windows
#>
[CmdletBinding()]
param()

$ErrorActionPreference = "Stop"
$ApiBase = "http://127.0.0.1:11434"

Write-Host "[MaxLab AI] Vérification des modèles chargés en VRAM..." -ForegroundColor Cyan
$ps = Invoke-RestMethod -Uri "$ApiBase/api/ps" -Method Get -TimeoutSec 5

if (-not $ps.models -or $ps.models.Count -eq 0) {
    Write-Host "[MaxLab AI] Aucun modèle en VRAM : ta RTX 4070 Ti SUPER est déjà 100 % libre pour jouer." -ForegroundColor Green
} else {
    foreach ($m in $ps.models) {
        Write-Host "[MaxLab AI] Déchargement de $($m.name)..." -ForegroundColor Yellow
        $body = @{ model = $m.name; keep_alive = 0 } | ConvertTo-Json -Compress
        Invoke-RestMethod -Uri "$ApiBase/api/generate" -Method Post -ContentType "application/json" -Body $body -TimeoutSec 10 | Out-Null
    }
    Start-Sleep -Milliseconds 600
    Write-Host "[MaxLab AI] Tous les modèles sont déchargés — 100 % VRAM libérée." -ForegroundColor Green
}

$gpu = wsl.exe -d Ubuntu-26.04 -- bash -lc "nvidia-smi --query-gpu=name,memory.used,memory.free,memory.total --format=csv,noheader"
Write-Host "[GPU] $gpu" -ForegroundColor White
