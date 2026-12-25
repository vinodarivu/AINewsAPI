[CmdletBinding()]
param([switch]$Build,[switch]$Offline)
$ErrorActionPreference='Stop'
Set-Location -LiteralPath $PSScriptRoot
$python=Join-Path $PSScriptRoot '.venv\Scripts\python.exe'
if (-not (Test-Path -LiteralPath $python)) {
    python -m venv .venv
    if ($LASTEXITCODE -ne 0) { throw 'Python 3.12 is required' }
    $Build=$true
}
if ($Build) {
    & $python -m pip install -r requirements.lock
    if ($LASTEXITCODE -ne 0) { throw 'Python dependency install failed' }
}
if ($Build -or -not (Test-Path -LiteralPath 'dist\index.html')) {
    npm.cmd ci --no-audit --no-fund
    if ($LASTEXITCODE -ne 0) { throw 'npm ci failed' }
    npm.cmd run build
    if ($LASTEXITCODE -ne 0) { throw 'UI build failed' }
}
if ($Offline) { $env:WIRE_OFFLINE='1' }
Write-Output 'Pulsewire opens at http://127.0.0.1:8765/ . Operator key is in data\operator.key .'
& $python -m uvicorn wire.api:app --host 127.0.0.1 --port 8765 --no-access-log
