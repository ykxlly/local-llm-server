[Console]::OutputEncoding = [Text.Encoding]::UTF8
$ErrorActionPreference = 'Continue'
# 電源プランを「高パフォーマンス」に (AC運用前提。戻すときは GUID 381b4222-f694-41f0-9685-ff5bb260df2e)
powercfg /setactive 8c5e7fda-e8bf-4a96-9a85-a6e23a8c635c
'POWER_PLAN:'
powercfg /getactivescheme
# ワーカーを新しい worker.py で再起動
Stop-ScheduledTask -TaskName 'LocalLLMWorker' -ErrorAction SilentlyContinue
Get-Process python -ErrorAction SilentlyContinue | Stop-Process -Force -ErrorAction SilentlyContinue
Start-Sleep -Seconds 2
Start-ScheduledTask -TaskName 'LocalLLMWorker'
Start-Sleep -Seconds 4
'WORKER_STATE=' + (Get-ScheduledTask -TaskName 'LocalLLMWorker').State
Get-Content 'C:\Users\krin6\local-llm-worker\worker.log' -Tail 2
