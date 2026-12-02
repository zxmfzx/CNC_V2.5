param(
    [string]$Version = "v2.5.0",
    [string]$Profile = "dist",
    [string]$OutZip = ""
)

$ErrorActionPreference = "Stop"

$root = Split-Path -Parent $PSScriptRoot
$engineDir = Join-Path $root "engine"
$exeSrc = Join-Path $engineDir "target\$Profile\vera20k.exe"
$stageDir = Join-Path $root "dist\CNC_V2.5_CleanRelease"

if ([string]::IsNullOrWhiteSpace($OutZip)) {
    $OutZip = Join-Path $root "dist\CNC_V2.5_${Version}_Windows_x64.zip"
}

if (-not (Test-Path $exeSrc)) {
    Write-Error "Built engine binary not found: $exeSrc"
    exit 1
}

if (Test-Path $stageDir) {
    Remove-Item -LiteralPath $stageDir -Recurse -Force
}
New-Item -ItemType Directory -Force -Path $stageDir, "$stageDir\Terrain", "$stageDir\Maps", "$stageDir\Mods" | Out-Null

# 1. Open-source engine binary, terrain pack, community maps, GPL-3.0 license
Copy-Item -Path $exeSrc -Destination "$stageDir\vera20k.exe" -Force
Copy-Item -Path "$engineDir\Terrain\vera_ice.mix" -Destination "$stageDir\Terrain\" -Force
Copy-Item -Path "$engineDir\Terrain\vera_ice_tiles.ini" -Destination "$stageDir\Terrain\" -Force
if (Test-Path "$engineDir\maps\Arctic_Circle_16_Ice_Passages.map") {
    Copy-Item -Path "$engineDir\maps\Arctic_Circle_16_Ice_Passages.map" -Destination "$stageDir\Maps\" -Force
}
Copy-Item -Path "$engineDir\LICENSE-GPL" -Destination "$stageDir\" -Force

$extraMapsDir = Join-Path $root "assets\maps"
if (Test-Path $extraMapsDir) {
    Get-ChildItem -Path $extraMapsDir -File | ForEach-Object {
        Copy-Item -Path $_.FullName -Destination "$stageDir\Maps\" -Force
    }
}

# 2. Simplified Chinese localization & Autonomous LLM AI Commander toolchain
$i18nDir = Join-Path $root "assets\i18n"
if (Test-Path $i18nDir) {
    Get-ChildItem -Path $i18nDir -File -Filter "vera20k.*" | ForEach-Object {
        Copy-Item -Path $_.FullName -Destination "$stageDir\" -Force
    }
}

$aiSrcDir = Join-Path $root "ai"
$aiDstDir = Join-Path $stageDir "ai"
New-Item -ItemType Directory -Force -Path $aiDstDir | Out-Null
foreach ($aiFile in @("SKILL.md", "cnc_client.py", "cnc_mcp_server.py", "cnc_personas.py", "cnc_skill_cli.py", "cnc_tactical_executor.py", "cnc_tricks.py")) {
    $srcFile = Join-Path $aiSrcDir $aiFile
    if (Test-Path $srcFile) {
        Copy-Item -Path $srcFile -Destination "$aiDstDir\$aiFile" -Force
    }
}

# 3. Clean Vanilla config.toml (BYO retail RA2/YR; zero bundled EA assets, zero third-party mods)
$cfgLines = @(
    "# CNC_V2.5 Clean Vanilla Release Configuration",
    "#",
    "# By default, VERA20K auto-detects your legally owned Steam / EA App installation",
    "# of Command & Conquer: Red Alert 2 - Yuri's Revenge.",
    "# Or uncomment and point ra2_dir to your own local retail folder:",
    "# ra2_dir = `"C:/Program Files (x86)/Steam/steamapps/common/Command & Conquer Red Alert II`"",
    "",
    "[paths]",
    "settings_dir = `".`"",
    "mods = []",
    "",
    "[ini]",
    "profile = `"yr`"",
    "",
    "[graphics]",
    "extra_animations = true",
    "translucent_fog = false",
    "high_terrain_building_lift = false",
    "",
    "[gameplay]",
    "input_delay_ticks = 15",
    "pause_on_focus_loss = false",
    ""
) -join "`r`n"
[System.IO.File]::WriteAllText("$stageDir\config.toml", $cfgLines, [System.Text.UTF8Encoding]::new($false))

# 4. Clean default VERA.INI (GPU Post-Enhance HD sharpening ON, Modern controls, zh-CN)
$veraIni = @(
    "[Intro]",
    "Play=no",
    "[Options]",
    "GameSpeed=1",
    "Difficulty=1",
    "CampDifficulty=1",
    "ScrollMethod=0",
    "ScrollRate=1",
    "AutoScroll=yes",
    "DetailLevel=2",
    "SidebarCameoText=yes",
    "UnitActionLines=yes",
    "ShowHidden=yes",
    "ToolTips=yes",
    "[Audio]",
    "SoundVolume=0.700000",
    "VoiceVolume=0.700000",
    "ScoreVolume=0.250000",
    "InGameMusic=yes",
    "[VERA]",
    "Language=zh-CN",
    "FullScreen=yes",
    "Zoom=200",
    "OriginalShape=no",
    "Sidebar=150",
    "SidebarColumns=2",
    "SkipIntro=yes",
    "ShiftQueue=yes",
    "ShiftQueueCount=5",
    "CommanderFeedback=yes",
    "MouseWheelZoom=yes",
    "RightClickOrders=yes",
    "HouseColorStrength=1",
    "GraphicsAPI=auto",
    "HealthBars=1",
    "Ares=Auto",
    "Kratos=Auto",
    "NPatch=Auto",
    "HdArt=yes",
    "HdRadar=yes",
    "HdMapPreviews=yes",
    "SmoothSidebar=yes",
    "SmoothOnlineMenus=yes",
    "VSync=no",
    "RenderInterpolation=yes",
    "HighRefreshRateInBattle=yes",
    "ConvenienceHelp=yes",
    "TerrainDeformation=yes",
    "PostEnhance=1",
    "[Skirmish]",
    "UnitCount=0",
    "[LAN]",
    "UnitCount=0",
    ""
) -join "`r`n"
[System.IO.File]::WriteAllText("$stageDir\VERA.INI", $veraIni, [System.Text.UTF8Encoding]::new($false))

# 5. Launcher script & bilingual Release README
$batContent = "@echo off`r`ncd /d `"%~dp0`"`r`nstart `"`" `"%~dp0vera20k.exe`"`r`n"
[System.IO.File]::WriteAllText("$stageDir\Launch_CNC_V2.5.bat", $batContent, [System.Text.UTF8Encoding]::new($false))

$readmeText = @(
    "======================================================================",
    "  CNC_V2.5 ($Version) - Clean Vanilla Engine Release (Windows x64)",
    "  https://github.com/zxmfzx/CNC_V2.5",
    "======================================================================",
    "",
    "[ENGLISH]",
    "1. ZERO copyrighted EA / Westwood assets are included in this archive.",
    "2. Make sure you own Command & Conquer: Red Alert 2 - Yuri's Revenge",
    "   (Steam or EA App). Launch vera20k.exe and it will auto-detect your",
    "   retail install, or set ra2_dir in config.toml.",
    "3. Built-in features (Vanilla ready):",
    "   - Modern RTS controls: A + Left-Click (Attack-Move), Shift + Right-Click",
    "     (Waypoints), Z/X/C (Sell/Power/Repair), H (Primary), Space/L (Base/Alert)",
    "   - GPU real-time HD post-enhancement shader (PageDown to toggle)",
    "   - Autonomous LLM AI Commanders (ai/SKILL.md) - zero API keys",
    "   - Serverless IPv4/IPv6 dual-stack P2P direct connect",
    "   - Optional local 4x AI HD upscaler: see scripts/build-hd-pack.py in the repo",
    "     to generate your own local CNC_HD pack from your own retail files.",
    "",
    "[简体中文]",
    "1. 本发布包不含任何 EA / Westwood 正版游戏版权资源，也不含魔改阵营 Mod。",
    "2. 请确保本机已安装正版《红色警戒 2：尤里的复仇》（Steam / EA App），",
    "   直接双击 vera20k.exe 即可自动识别正版目录，或在 config.toml 中手动指定 ra2_dir。",
    "3. 原版开箱即享：",
    "   - 现代 RTS 操控：A+左键移动攻击、Shift+右键路径点、Z/X/C 卖/断电/修、H 设主建筑",
    "   - 内置 GPU 实时高清锐化着色器（按 PageDown 切换）",
    "   - 自主大模型 AI 实时对战（ai/SKILL.md），零 API Key，支持单机与局域网",
    "   - 无服务器 IPv4/IPv6 双栈直连联机 + 完整简体中文界面与字幕",
    "   - 如需本地生成 4x AI 超分高清包（CNC_HD），请使用仓库中的 scripts/build-hd-pack.py",
    "     基于你自己的正版资源在本机生成。",
    ""
) -join "`r`n"
[System.IO.File]::WriteAllText("$stageDir\README.txt", $readmeText, [System.Text.UTF8Encoding]::new($true))

# 6. Create clean ZIP archive
if (Test-Path $OutZip) {
    Remove-Item -LiteralPath $OutZip -Force
}
Compress-Archive -Path "$stageDir\*" -DestinationPath $OutZip -CompressionLevel Optimal

$zipItem = Get-Item $OutZip
Write-Output ("Created clean Vanilla release zip: {0} ({1} MB)" -f $zipItem.FullName, [math]::Round($zipItem.Length / 1MB, 2))
