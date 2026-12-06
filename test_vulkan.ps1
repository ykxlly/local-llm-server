[Console]::OutputEncoding = [Text.Encoding]::UTF8
$ErrorActionPreference = 'Continue'
$mode = $args[0]  # 'on' or 'off'
if ($mode -eq 'on') {
  [Environment]::SetEnvironmentVariable('OLLAMA_VULKAN', '1', 'User')
  $env:OLLAMA_VULKAN = '1'
  'VULKAN_SET_ON'
} else {
  [Environment]::SetEnvironmentVariable('OLLAMA_VULKAN', $null, 'User')
  Remove-Item Env:OLLAMA_VULKAN -ErrorAction SilentlyContinue
  'VULKAN_SET_OFF'
}
Stop-ScheduledTask -TaskName 'OllamaServer' -ErrorAction SilentlyContinue
Get-Process -ErrorAction SilentlyContinue | Where-Object { $_.ProcessName -like 'ollama*' } | Stop-Process -Force -ErrorAction SilentlyContinue
Start-Sleep -Seconds 3
Start-ScheduledTask -TaskName 'OllamaServer'
Start-Sleep -Seconds 8
Get-NetTCPConnection -LocalPort 11434 -State Listen -ErrorAction SilentlyContinue | Select-Object LocalAddress,LocalPort | Format-Table -AutoSize | Out-String
# 1回生成してから ollama ps で PROCESSOR を見る
try {
  $body = @{model='llama3.2:3b'; prompt='Count from 1 to 20 in English, comma separated.'; stream=$false} | ConvertTo-Json
  $r = Invoke-RestMethod -Uri 'http://127.0.0.1:11434/api/generate' -Method Post -Body $body -ContentType 'application/json' -TimeoutSec 300
  'EVAL_COUNT=' + $r.eval_count
  'GEN_TOK_PER_SEC=' + [math]::Round($r.eval_count / ($r.eval_duration / 1e9), 1)
  'LOAD_SEC=' + [math]::Round($r.load_duration / 1e9, 1)
} catch { 'GEN_FAILED: ' + $_.Exception.Message }
& 'C:\Users\krin6\AppData\Local\Programs\Ollama\ollama.exe' ps
