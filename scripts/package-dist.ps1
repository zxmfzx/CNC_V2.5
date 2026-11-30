param(
    [string]$Profile = "fast",
    [string]$Ra2Dir = "d:/Project/CNC_V2.5/assets/ra2_retail"
)

$ErrorActionPreference = "Stop"

$root = Split-Path -Parent $PSScriptRoot
$engineDir = Join-Path $root "engine"
$distDir = Join-Path $root "dist\CNC_V2.5"
$exeSrc = Join-Path $engineDir "target\$Profile\vera20k.exe"

if (-not (Test-Path $exeSrc)) {
    Write-Error "Built binary not found: $exeSrc"
    exit 1
}

New-Item -ItemType Directory -Force -Path $distDir, "$distDir\Terrain", "$distDir\Maps", "$distDir\Mods" | Out-Null

Copy-Item -Path $exeSrc -Destination "$distDir\vera20k.exe" -Force
Copy-Item -Path "$engineDir\Terrain\vera_ice.mix" -Destination "$distDir\Terrain\" -Force
Copy-Item -Path "$engineDir\Terrain\vera_ice_tiles.ini" -Destination "$distDir\Terrain\" -Force
if (Test-Path "$engineDir\maps\Arctic_Circle_16_Ice_Passages.map") {
    Copy-Item -Path "$engineDir\maps\Arctic_Circle_16_Ice_Passages.map" -Destination "$distDir\Maps\" -Force
}
Copy-Item -Path "$engineDir\LICENSE-GPL" -Destination "$distDir\" -Force

$i18nDir = Join-Path $root "assets\i18n"
if (Test-Path $i18nDir) {
    Get-ChildItem -Path $i18nDir -File -Filter "vera20k.*" | ForEach-Object {
        Copy-Item -Path $_.FullName -Destination "$distDir\" -Force
    }
}

$configPath = "$distDir\config.toml"
if (-not (Test-Path $configPath)) {
    $cfg = Get-Content "$engineDir\config.toml.example" -Encoding UTF8 -Raw
    $cfg = $cfg -replace 'ra2_dir = "C:/Westwood/RA2"', "ra2_dir = `"$Ra2Dir`""
    $cfg = $cfg -replace '# settings_dir = "\."', 'settings_dir = "."'
    $cfg = $cfg -replace '# mod = "MyMod"', 'mods = ["CNC_HD", "Mod_BakuPact", "Mod_Scrin", "Mod_TechPowers", "Mod_TiberiumVeins", "Mod_SmartAI"]'
    [System.IO.File]::WriteAllText($configPath, $cfg, [System.Text.UTF8Encoding]::new($false))
}

Write-Output "Assembled runnable directory: $distDir"
Get-ChildItem $distDir | Select-Object Name, @{N='Type';E={if($_.PSIsContainer){'Dir'}else{'File'}}} | Format-Table -AutoSize
