# Installs the complete portable toolchain into _tools/. Safe to re-run.
# Prerequisites: Windows 10+ (curl.exe) and Python 3.10+ on PATH.
$ErrorActionPreference = 'Stop'
$Root  = Split-Path -Parent $PSScriptRoot
$Tools = Join-Path $Root '_tools'
$Dl    = Join-Path $Root 'build\downloads\toolchain'
New-Item -ItemType Directory -Force $Tools, $Dl | Out-Null
$cfg = Get-Content (Join-Path $PSScriptRoot 'toolchain.json') -Raw | ConvertFrom-Json

function Get-Verified($item) {
    $path = Join-Path $Dl $item.file
    if (-not (Test-Path $path)) {
        Write-Host "download $($item.file)"
        & curl.exe -L --fail --retry 3 -sS -o "$path.part" $item.url
        if ($LASTEXITCODE -ne 0) { throw "download failed: $($item.url)" }
        Move-Item "$path.part" $path
    }
    $hash = (Get-FileHash $path -Algorithm SHA256).Hash.ToLower()
    if (-not $item.sha256) { Write-Warning "no pinned hash for $($item.file): $hash" }
    elseif ($hash -ne $item.sha256) { throw "SHA-256 mismatch for $($item.file): $hash" }
    return $path
}

# Fetch everything that is missing in parallel; Get-Verified then checks the hashes.
$missing = @($cfg.downloads | Where-Object { -not (Test-Path (Join-Path $Dl $_.file)) })
if ($missing.Count) {
    $curlArgs = @('-Z', '-L', '--fail', '--retry', '3', '-sS')
    foreach ($m in $missing) { $curlArgs += @('-o', (Join-Path $Dl "$($m.file).part"), $m.url) }
    Write-Host "downloading $($missing.Count) files"
    & curl.exe @curlArgs
    if ($LASTEXITCODE -ne 0) { throw 'parallel download failed; run setup again' }
    foreach ($m in $missing) { Move-Item (Join-Path $Dl "$($m.file).part") (Join-Path $Dl $m.file) }
}

$sevenZip = $null
foreach ($item in $cfg.downloads) {
    $file = Get-Verified $item
    if ($item.id -eq '7zr') { $sevenZip = $file; continue }
    if ($item.dest) {
        $dest = Join-Path $Tools $item.dest
        $stamp = Join-Path $dest '.installed'
        if ((Test-Path $stamp) -and ((Get-Content $stamp) -eq $item.file)) { continue }
        Write-Host "extract $($item.file)"
        & $sevenZip x -y "-o$dest" $file | Out-Null
        if ($LASTEXITCODE -ne 0) { throw "extract failed: $($item.file)" }
        # Flatten archives that contain a single top-level folder.
        $children = @(Get-ChildItem $dest | Where-Object Name -ne '.installed')
        if ($children.Count -eq 1 -and $children[0].PSIsContainer) {
            Get-ChildItem $children[0].FullName -Force | Move-Item -Destination $dest -Force
            Remove-Item $children[0].FullName -Recurse -Force
        }
        Set-Content $stamp $item.file
        if ($item.id -eq '7zip') { $sevenZip = Join-Path $dest '7za.exe' }
    }
    if ($item.copy) {
        $dest = Join-Path $Tools "etlegacy\$($item.copy)"
        New-Item -ItemType Directory -Force $dest | Out-Null
        if (-not (Test-Path (Join-Path $dest $item.file))) { Copy-Item $file $dest }
    }
    if ($item.id -eq '7zip') { $sevenZip = Join-Path $Tools '7zip\7za.exe' }
}

$venvPy = Join-Path $Tools 'venv\Scripts\python.exe'
if (-not (Test-Path $venvPy)) { & python -m venv (Join-Path $Tools 'venv') }
& $venvPy -m pip install --quiet --disable-pip-version-check $cfg.python_packages
if ($LASTEXITCODE -ne 0) { throw 'pip install failed' }

# Reference copies of stock scripts/shaders for lookups (never committed).
$ref = Join-Path $Root 'build\ref'
if (-not (Test-Path (Join-Path $ref 'maps'))) {
    & $sevenZip x -y "-o$ref" (Join-Path $Tools 'etlegacy\etmain\pak0.pk3') 'maps\*.script' 'maps\*.objdata' 'maps\*.shader' 'scripts\*' 'sound\scripts\*' 'textures\*' 'models\mapobjects\*' 'models\multiplayer\*' 'gfx\*' 'levelshots\*' | Out-Null
}
Write-Host 'toolchain ready'
