param(
  [switch]$Api,
  [switch]$Rust,
  [switch]$Frontend
)

$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot

if (-not $Api -and -not $Rust -and -not $Frontend) { $Api = $true }

if ($Api) {
  Write-Host "Starting DRAVEN cognitive engine on 127.0.0.1:8777" -ForegroundColor Magenta
  Start-Process -FilePath python -ArgumentList "-m","draven.cli","serve" -WorkingDirectory $root -PassThru | Out-Null
}

if ($Rust) {
  Write-Host "Starting DRAVEN neural core on 127.0.0.1:8788" -ForegroundColor Red
  Start-Process -FilePath "$root\rust\target\release\draven-neural-core.exe" -WorkingDirectory "$root\rust" -PassThru | Out-Null
}

if ($Frontend) {
  Write-Host "Starting DRAVEN application engine on 127.0.0.1:5173" -ForegroundColor Cyan
  Start-Process -FilePath "C:\Program Files\nodejs\npm.cmd" -ArgumentList "run","dev" -WorkingDirectory "$root\app" -PassThru | Out-Null
}
