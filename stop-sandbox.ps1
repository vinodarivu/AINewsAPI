[CmdletBinding()]
param()
$ErrorActionPreference='Stop'
$listener=Get-NetTCPConnection -LocalAddress 127.0.0.1 -LocalPort 8787 -State Listen -ErrorAction SilentlyContinue | Select-Object -First 1
if (-not $listener) { Write-Output 'No sandbox listener.'; return }
$process=Get-CimInstance Win32_Process -Filter "ProcessId=$($listener.OwningProcess)"
$parent=Get-CimInstance Win32_Process -Filter "ProcessId=$($process.ParentProcessId)"
$venv=(Resolve-Path -LiteralPath (Join-Path $PSScriptRoot '.venv\Scripts\python.exe')).Path
if (($process.ExecutablePath -ne $venv -and $parent.ExecutablePath -ne $venv) -or $process.CommandLine -notmatch 'uvicorn commercial\.api:app --host 127\.0\.0\.1 --port 8787\b') {
    throw 'Unrecognized process on 8787. Nothing was stopped.'
}
Stop-Process -Id $process.ProcessId
Write-Output 'Stopped the local customer sandbox.'
