$connection = Get-NetTCPConnection -LocalPort 8765 -State Listen -ErrorAction SilentlyContinue | Select-Object -First 1
if (-not $connection) { Write-Output 'Pulsewire is already stopped.'; return }
$worker = Get-CimInstance Win32_Process -Filter "ProcessId=$($connection.OwningProcess)"
$parent = Get-CimInstance Win32_Process -Filter "ProcessId=$($worker.ParentProcessId)"
$expected = (Resolve-Path -LiteralPath (Join-Path $PSScriptRoot '.venv\Scripts\python.exe')).Path
if ($worker.CommandLine -notmatch 'uvicorn wire.api:app.*8765' -or ($parent.ExecutablePath -ne $expected -and $worker.ExecutablePath -ne $expected)) {
    throw 'Port 8765 is occupied by another service. Nothing was stopped.'
}
Stop-Process -Id $worker.ProcessId
Write-Output 'Stopped the local Pulsewire server.'
