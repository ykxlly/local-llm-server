[Console]::OutputEncoding = [Text.Encoding]::UTF8
$base = 'C:\Users\krin6\local-llm-worker'
Remove-Item "$base\bench_out.txt" -ErrorAction SilentlyContinue
Remove-Item "$base\bench_err.txt" -ErrorAction SilentlyContinue
$python = (Get-Command python).Source
Start-Process -FilePath $python -ArgumentList 'bench.py' -WorkingDirectory $base -RedirectStandardOutput "$base\bench_out.txt" -RedirectStandardError "$base\bench_err.txt" -WindowStyle Hidden
'BENCH_STARTED'
