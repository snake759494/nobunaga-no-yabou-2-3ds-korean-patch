# 이 작업폴더에서 실행한 에뮬레이터만 종료
$d = Split-Path $PSScriptRoot
Get-Process azahar -ErrorAction SilentlyContinue | Where-Object { $_.Path -and $_.Path.StartsWith($d) } | Stop-Process -Force -Confirm:$false
