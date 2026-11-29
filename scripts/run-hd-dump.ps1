$ErrorActionPreference = "Stop"

$root = Split-Path -Parent $PSScriptRoot
$distDir = Join-Path $root "dist\CNC_V2.5"
$dumpRoot = Join-Path $root "assets\hd_dump"

New-Item -ItemType Directory -Force -Path "$dumpRoot\shp", "$dumpRoot\terrain", "$dumpRoot\sidebar" | Out-Null

$env:VERA20K_HD_DUMP = "$dumpRoot\shp"
$env:VERA20K_HD_DUMP_TERRAIN = "$dumpRoot\terrain"
$env:VERA20K_HD_DUMP_SIDEBAR = "$dumpRoot\sidebar"

Write-Host "Starting vera20k.exe in HD Dump mode..."
Write-Host "  SHP dump:     $env:VERA20K_HD_DUMP"
Write-Host "  Terrain dump: $env:VERA20K_HD_DUMP_TERRAIN"
Write-Host "  Sidebar dump: $env:VERA20K_HD_DUMP_SIDEBAR"
Write-Host "Play or open any maps you want to upscale, then exit the game and run:"
Write-Host "  python .\scripts\build-hd-pack.py"

Push-Location $distDir
try {
    & ".\vera20k.exe"
} finally {
    Pop-Location
}
