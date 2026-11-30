param(
    [switch]$RA2,
    [switch]$NoMod,
    [string[]]$Mods = @()
)

$root = Split-Path -Parent $PSScriptRoot
$distDir = Join-Path $root "dist\CNC_V2.5"
$exe = Join-Path $distDir "vera20k.exe"

if (-not (Test-Path $exe)) {
    Write-Error "vera20k.exe not found at $exe. Run scripts/package-dist.ps1 after building the engine."
    exit 1
}

$argsList = @()
if ($RA2) { $argsList += "-ra2" }
if ($NoMod) {
    $argsList += "--no-mod"
} elseif ($Mods.Count -gt 0) {
    foreach ($m in $Mods) {
        if ($m) { $argsList += @("--mod", $m) }
    }
}

Push-Location $distDir
try {
    & $exe @argsList
} finally {
    Pop-Location
}
