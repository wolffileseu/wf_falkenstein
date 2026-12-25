# Thin wrapper around tools/test_server.py using the project venv. Arguments are passed through.
$root = Split-Path -Parent $PSScriptRoot
$py = Join-Path $root "_tools\venv\Scripts\python.exe"
if (-not (Test-Path $py)) { throw "Run tools/setup.ps1 first." }
$a = @($args | ForEach-Object { if ($_ -match "^-[A-Za-z]") { "-" + $_.ToLower() } else { $_ } })
& $py (Join-Path $PSScriptRoot "test_server.py") @a
exit $LASTEXITCODE
