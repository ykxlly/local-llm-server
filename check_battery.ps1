[Console]::OutputEncoding = [Text.Encoding]::UTF8
$b = Get-CimInstance Win32_Battery -ErrorAction SilentlyContinue
if ($b) { 'BatteryStatus=' + $b.BatteryStatus + ' Charge=' + $b.EstimatedChargeRemaining + '% (1=discharging, 2=AC power)' }
'CPULoad=' + (Get-CimInstance Win32_Processor).LoadPercentage + '%'
