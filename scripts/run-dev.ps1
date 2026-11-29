param(
    [switch]$RA2,
    [string]$Mod = ""
)

$engineDir = Join-Path $PSScriptRoot "..\engine"
$exe = Join-Path $engineDir "target\fast\vera20k.exe"

if (-not (Test-Path $exe)) {
    Write-Error "vera20k.exe not found at $exe. Please build the engine first."
    exit 1
}

$argsList = @()
if ($RA2) { $argsList += "-ra2" }
if ($Mod) { $argsList += @("--mod", $Mod) }

Push-Location $engineDir
try {
    & $exe @argsList
} finally {
    Pop-Location
}
