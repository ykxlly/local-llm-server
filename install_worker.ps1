[Console]::OutputEncoding = [Text.Encoding]::UTF8
$ErrorActionPreference = 'Continue'
$base = 'C:\Users\krin6\local-llm-worker'
foreach ($d in @($base, "$base\queue", "$base\done", "$base\failed")) {
  New-Item -ItemType Directory -Force -Path $d | Out-Null
}
'BASE_OK ' + $base
$python = (Get-Command python -ErrorAction SilentlyContinue).Source
'PYTHON=' + $python
if (-not $python) { 'NO_PYTHON'; exit 1 }
if (-not (Test-Path "$base\worker.py")) { 'NO_WORKER_PY'; exit 1 }

try {
  $action  = New-ScheduledTaskAction -Execute $python -Argument ('"' + $base + '\worker.py"') -WorkingDirectory $base
  $trigger = New-ScheduledTaskTrigger -AtLogOn -User $env:USERNAME
  $settings = New-ScheduledTaskSettingsSet -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries -RestartCount 3 -RestartInterval (New-TimeSpan -Minutes 1) -ExecutionTimeLimit (New-TimeSpan -Seconds 0)
  $principal = New-ScheduledTaskPrincipal -UserId $env:USERNAME -LogonType Interactive -RunLevel Limited
  Register-ScheduledTask -TaskName 'LocalLLMWorker' -Action $action -Trigger $trigger -Settings $settings -Principal $principal -Force -ErrorAction Stop | Out-Null
  'TASK_OK'
} catch { 'TASK_FAILED: ' + $_.Exception.Message }

Start-ScheduledTask -TaskName 'LocalLLMWorker'
Start-Sleep -Seconds 5
'TASK_STATE=' + (Get-ScheduledTask -TaskName 'LocalLLMWorker').State
'PYTHON_PROCS:'
Get-Process python -ErrorAction SilentlyContinue | Select-Object Id,ProcessName,StartTime | Format-Table -AutoSize | Out-String
'LOG_TAIL:'
if (Test-Path "$base\worker.log") { Get-Content "$base\worker.log" -Tail 5 }
