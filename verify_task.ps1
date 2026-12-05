[Console]::OutputEncoding = [Text.Encoding]::UTF8
$ErrorActionPreference = 'Continue'
'BEFORE:'
Get-Process -ErrorAction SilentlyContinue | Where-Object { $_.ProcessName -like 'ollama*' } | Select-Object Id,ProcessName | Format-Table -AutoSize | Out-String
Get-Process -ErrorAction SilentlyContinue | Where-Object { $_.ProcessName -like 'ollama*' } | Stop-Process -Force -ErrorAction SilentlyContinue
Start-Sleep -Seconds 3
'AFTER_STOP_LISTEN_COUNT=' + @(Get-NetTCPConnection -LocalPort 11434 -State Listen -ErrorAction SilentlyContinue).Count
Start-ScheduledTask -TaskName 'OllamaServer'
Start-Sleep -Seconds 8
'TASK_STATE=' + (Get-ScheduledTask -TaskName 'OllamaServer').State
'TASK_LAST_RESULT=' + (Get-ScheduledTaskInfo -TaskName 'OllamaServer').LastTaskResult
'AFTER_TASK:'
Get-Process -ErrorAction SilentlyContinue | Where-Object { $_.ProcessName -like 'ollama*' } | Select-Object Id,ProcessName,StartTime | Format-Table -AutoSize | Out-String
Get-NetTCPConnection -LocalPort 11434 -State Listen -ErrorAction SilentlyContinue | Select-Object LocalAddress,LocalPort,OwningProcess | Format-Table -AutoSize | Out-String
try {
  $tags = Invoke-RestMethod -Uri 'http://127.0.0.1:11434/api/tags' -TimeoutSec 10
  'MODELS=' + (($tags.models | ForEach-Object { $_.name }) -join ', ')
} catch { 'LOCAL_API_FAILED: ' + $_.Exception.Message }
