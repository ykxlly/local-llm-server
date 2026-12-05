[Console]::OutputEncoding = [Text.Encoding]::UTF8
$ErrorActionPreference = 'Continue'
'ADMIN=' + ([Security.Principal.WindowsPrincipal][Security.Principal.WindowsIdentity]::GetCurrent()).IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)
'OLLAMA_HOST_USER=' + [Environment]::GetEnvironmentVariable('OLLAMA_HOST','User')
'OLLAMA_KEEP_ALIVE_USER=' + [Environment]::GetEnvironmentVariable('OLLAMA_KEEP_ALIVE','User')
'PROC:'
Get-Process ollama* -ErrorAction SilentlyContinue | Select-Object Id,ProcessName,StartTime | Format-Table -AutoSize | Out-String
'LISTEN:'
Get-NetTCPConnection -LocalPort 11434 -State Listen -ErrorAction SilentlyContinue | Select-Object LocalAddress,LocalPort,OwningProcess | Format-Table -AutoSize | Out-String
'STARTUP_FOLDER:'
$startup = Join-Path $env:APPDATA 'Microsoft\Windows\Start Menu\Programs\Startup'
Get-ChildItem $startup -ErrorAction SilentlyContinue | Select-Object -ExpandProperty Name
'RUN_KEY:'
(Get-ItemProperty 'HKCU:\Software\Microsoft\Windows\CurrentVersion\Run' -ErrorAction SilentlyContinue).PSObject.Properties | Where-Object { $_.Name -notmatch '^PS' } | ForEach-Object { $_.Name + '=' + $_.Value }
'TASKS:'
Get-ScheduledTask -ErrorAction SilentlyContinue | Where-Object { $_.TaskName -match 'ollama' } | Select-Object TaskName,State | Format-Table -AutoSize | Out-String
'FIREWALL:'
Get-NetFirewallRule -ErrorAction SilentlyContinue | Where-Object { $_.DisplayName -match 'Ollama' } | Select-Object DisplayName,Enabled,Direction,Action | Format-Table -AutoSize | Out-String
'POWER_STANDBY_AC_SEC:'
powercfg /query SCHEME_CURRENT SUB_SLEEP STANDBYIDLE
'TS_IP:'
Get-NetIPAddress -AddressFamily IPv4 -ErrorAction SilentlyContinue | Where-Object { $_.IPAddress -like '100.*' } | Select-Object -ExpandProperty IPAddress
