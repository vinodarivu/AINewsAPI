[CmdletBinding()]
param([switch]$Build,[switch]$Worker,[switch]$SeparateWorker)
$ErrorActionPreference='Stop'
Set-Location -LiteralPath $PSScriptRoot
$python=Join-Path $PSScriptRoot '.venv\Scripts\python.exe'
if (-not (Test-Path -LiteralPath $python)) { python -m venv .venv; $Build=$true }
if ($Build) {
 & $python -m pip install -r requirements.lock
 if ($LASTEXITCODE) { throw 'Python dependencies failed' }
 if (-not (Test-Path node_modules)) {npm.cmd ci --no-audit --no-fund}
}
if ($Build -or -not (Test-Path portal-dist/index.html)) {
 npm.cmd run build:portal
 if ($LASTEXITCODE) { throw 'Portal build failed' }
}
if ($Worker) { & $python -m commercial.worker; return }
if ($SeparateWorker) { $env:PULSE_EXTERNAL_WORKER='1' } else { $env:PULSE_EXTERNAL_WORKER='0' }
Write-Output 'Synthetic customer portal http://127.0.0.1:8787/ · Ctrl+C stops'
& $python -m uvicorn commercial.api:app --host 127.0.0.1 --port 8787 --no-access-log --no-proxy-headers
