param(
    [string]$Profile = "dist",
    [string]$Ra2SourceDir = "",
    [switch]$Portable = $true,
    [switch]$CreateZip = $false,
    [switch]$CreatePatchZip = $false,
    [switch]$CreateBase7z = $false,
    [switch]$CreateHdPack7z = $false,
    [string]$ZipPath = "",
    [string]$PatchZipPath = "",
    [string]$Base7zPath = "",
    [string]$HdPack7zPath = ""
)

$ErrorActionPreference = "Stop"

$root = Split-Path -Parent $PSScriptRoot
$engineDir = Join-Path $root "engine"
$distDir = Join-Path $root "dist\CNC_V2.5"
$exeSrc = Join-Path $engineDir "target\$Profile\vera20k.exe"

if ([string]::IsNullOrWhiteSpace($Ra2SourceDir)) {
    $Ra2SourceDir = Join-Path $root "assets\ra2_retail"
}
if ([string]::IsNullOrWhiteSpace($ZipPath)) {
    $ZipPath = Join-Path $root "dist\CNC_V2.5.7z"
}
if ([string]::IsNullOrWhiteSpace($PatchZipPath)) {
    $PatchZipPath = Join-Path $root "dist\CNC_V2.5_升级补丁.7z"
}
if ([string]::IsNullOrWhiteSpace($Base7zPath)) {
    $Base7zPath = Join-Path $root "dist\CNC_V2.5_基础联机版.7z"
}
if ([string]::IsNullOrWhiteSpace($HdPack7zPath)) {
    $HdPack7zPath = Join-Path $root "dist\CNC_HD_高清材质包.7z"
}

if (-not (Test-Path $exeSrc)) {
    Write-Error "Built binary not found: $exeSrc"
    exit 1
}

New-Item -ItemType Directory -Force -Path $distDir, "$distDir\Terrain", "$distDir\Maps", "$distDir\Mods" | Out-Null

# 1. Core engine binary, terrain pack, extra maps, license
Copy-Item -Path $exeSrc -Destination "$distDir\vera20k.exe" -Force
Copy-Item -Path "$engineDir\Terrain\vera_ice.mix" -Destination "$distDir\Terrain\" -Force
Copy-Item -Path "$engineDir\Terrain\vera_ice_tiles.ini" -Destination "$distDir\Terrain\" -Force
if (Test-Path "$engineDir\maps\Arctic_Circle_16_Ice_Passages.map") {
    Copy-Item -Path "$engineDir\maps\Arctic_Circle_16_Ice_Passages.map" -Destination "$distDir\Maps\" -Force
}
Copy-Item -Path "$engineDir\LICENSE-GPL" -Destination "$distDir\" -Force
$extraMapsDir = Join-Path $root "assets\maps"
if (Test-Path $extraMapsDir) { Get-ChildItem -Path $extraMapsDir -File | ForEach-Object { Copy-Item -Path $_.FullName -Destination "$distDir\Maps\" -Force } }

# 2. Localization overrides (Simplified Chinese UI & movie subtitles) + LLM AI toolchain
$i18nDir = Join-Path $root "assets\i18n"
if (Test-Path $i18nDir) {
    Get-ChildItem -Path $i18nDir -File -Filter "vera20k.*" | ForEach-Object {
        Copy-Item -Path $_.FullName -Destination "$distDir\" -Force
    }
}

$aiSrcDir = Join-Path $root "ai"
$aiDstDir = Join-Path $distDir "ai"
if (Test-Path $aiSrcDir) {
    if (Test-Path $aiDstDir) {
        Remove-Item -LiteralPath $aiDstDir -Recurse -Force
    }
    New-Item -ItemType Directory -Force -Path $aiDstDir | Out-Null
    foreach ($aiFile in @("SKILL.md", "cnc_client.py", "cnc_mcp_server.py", "cnc_personas.py", "cnc_skill_cli.py", "cnc_tactical_executor.py", "cnc_tricks.py")) {
        $srcFile = Join-Path $aiSrcDir $aiFile
        if (Test-Path $srcFile) {
            Copy-Item -Path $srcFile -Destination "$aiDstDir\$aiFile" -Force
        }
    }
}

# 3. Bundle retail archives into dist/CNC_V2.5/ra2_retail (read-only copy from source)
if ($Portable) {
    if (-not (Test-Path $Ra2SourceDir)) {
        Write-Error "Retail asset source directory not found: $Ra2SourceDir"
        exit 1
    }
    $bundledRa2 = Join-Path $distDir "ra2_retail"
    Write-Host "Syncing retail game archives into $bundledRa2 ..."
    $null = robocopy $Ra2SourceDir $bundledRa2 /MIR /MT:16 /R:2 /W:1 /NFL /NDL /NJH /NJS
    if ($LASTEXITCODE -ge 8) {
        Write-Error "robocopy failed with exit code $LASTEXITCODE"
        exit 1
    }
    $ra2ConfigValue = "ra2_retail"
} else {
    $ra2ConfigValue = ($Ra2SourceDir -replace '\\', '/')
}

# 4. Write portable relative-path config.toml with pure RA2/YR + unified Romanov's Vengeance mod stack
$configPath = "$distDir\config.toml"
$cfgLines = @(
    "# CNC_V2.5 Portable Configuration (unzip and play anywhere)",
    "",
    "[paths]",
    "ra2_dir = `"$ra2ConfigValue`"",
    "settings_dir = `".`"",
    "mods = [`"CNC_HD`", `"Mod_RomanovsVengeance`", `"Mod_SmartAI`"]",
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
[System.IO.File]::WriteAllText($configPath, $cfgLines, [System.Text.UTF8Encoding]::new($false))

# 5. Clean personal session & test artifacts & write clean default VERA.INI (zh-CN + HD Art ON)
foreach ($transient in @("replays", "MapPreviews", "wasm-storage", "saves", "logs", "SkirmishSetups.ini", "spawn_result.json", "MapLibrary.json", "MapLibrary.etag", "mod-start.txt")) {
    $target = Join-Path $distDir $transient
    if (Test-Path $target) {
        Remove-Item -LiteralPath $target -Recurse -Force
    }
}
Get-ChildItem -Path "$distDir\Maps" -Filter "*.installed" -Force -ErrorAction SilentlyContinue | Remove-Item -Force

$veraIniPath = "$distDir\VERA.INI"
if ($CreateZip -or $CreatePatchZip -or $CreateBase7z -or -not (Test-Path $veraIniPath)) {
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
    [System.IO.File]::WriteAllText($veraIniPath, $veraIni, [System.Text.UTF8Encoding]::new($false))
}

# 6. Write convenient launcher .bat and README
$batPath = Join-Path $distDir "启动游戏.bat"
$batContent = "@echo off`r`ncd /d `"%~dp0`"`r`nstart `"`" `"%~dp0vera20k.exe`"`r`n"
# Save .bat in UTF-8 without BOM (cmd handles ASCII/UTF-8 paths via %~dp0 cleanly)
[System.IO.File]::WriteAllText($batPath, $batContent, [System.Text.UTF8Encoding]::new($false))

$readmePath = Join-Path $distDir "启动与联机说明.txt"
$readmeText = @(
    "============================================================",
    "  红色警戒 2：尤里的复仇 — CNC V2.5 高清整合免安装版",
    "============================================================",
    "",
    "【一、解压即玩】",
    "1. 将整个 CNC_V2.5 文件夹解压到任意位置（无需安装，无需原版环境）。",
    '2. 双击 vera20k.exe（或 启动游戏.bat）即可直接进入游戏。',
    "3. 默认已启用：",
    "   - 简体中文界面与中文字幕（同步 0.4.4 完整词条）",
    "   - CNC_HD 全套高清 2D 建筑/步兵 + 3D 载具 + 高清地形渲染（快捷键 PageUp 切换高清/原版，PageDown 切换画质增强）",
    "   - 统一扩展包 Mod_RomanovsVengeance（16 个可选红警 2 国家：盟军 5 国 / 苏军 4 国 + 越南 / 尤里 5 子派系 / 巴库公约第 4 阵营，纯正原版红警 2 玩法，无技能树与全局升级树）",
    "   - 公平分档智能战术 AI (Mod_SmartAI，零经济/属性作弊，支持 6 种随机指挥官人格)",
    "   - 现代 RTS 键鼠操作：右键移动/攻击、A+左键移动攻击（右键取消并立即移动）、按住 G+右键编队同速齐步（支持单机/局域网/Shift路径点）、Shift+右键路径点贴边吸附、空格回基地、Z/X/C 变卖/断电/维修",
    "   - 大模型 AI 席位联机与单机对战：ai/ 目录内置 MCP 服务器与 CLI 工具，支持单/多席位 AI 随机不重复人格抽签、局域网房主统一驱动与双向聊天",
    "",
    "【二、好友无服务器直连对战（支持公网 IPv6 与局域网 IPv4）】",
    "1. 房主建房：",
    "   - 点击主菜单「网络」->「新建」创建房间。",
    "   - 进房瞬间游戏会自动选出唯一可用的直连地址（优先公网 IPv6，其次局域网 IPv4），",
    "     自动复制到剪贴板并在聊天框显示（也可随时点右侧「复制地址」按钮）。",
    "   - 将该地址发给好友即可。",
    "",
    "2. 好友进房：",
    "   - 点击主菜单「网络」-> 右侧「直连地址」。",
    "   - 点击「粘贴」（或按 Ctrl+V）填入房主发来的地址，点「连接」即可自动进入房间！",
    "   - 注：两名玩家的名字不能相同，若重名可在「网络」大厅左上角修改玩家名字。",
    "",
    "3. 跨外网 IPv6 直连提示：",
    "   - 首次启动若弹出 Windows 防火墙提示，请勾选「专用网络 + 公用网络」允许访问。",
    "   - 若跨宽带通过 IPv6 直连提示无响应，请房主检查家庭光猫/路由器后台是否开启了",
    "     「IPv6 防火墙拦截入站」，放行 UDP 1234 端口或关闭光猫 IPv6 入站拦截即可直连。",
    ""
) -join "`r`n"
[System.IO.File]::WriteAllText($readmePath, $readmeText, [System.Text.UTF8Encoding]::new($true))

Write-Output "Assembled self-contained directory: $distDir"
Get-ChildItem $distDir | Select-Object Name, @{N='Type';E={if($_.PSIsContainer){'Dir'}else{'File'}}} | Format-Table -AutoSize

# 7. Optional upgrade patch .7z (solid LZMA2; excludes ra2_retail, CNC_HD, and VERA.INI)
if ($CreatePatchZip) {
    $sevenZip = Get-Command 7z -ErrorAction SilentlyContinue
    if (-not $sevenZip) {
        Write-Error "7z.exe is required to build .7z archives cleanly."
        exit 1
    }
    if (Test-Path $PatchZipPath) {
        Remove-Item -LiteralPath $PatchZipPath -Force
    }
    Write-Host "Creating upgrade patch 7z archive (LZMA2 solid): $PatchZipPath ..."
    Push-Location $distDir
    try {
        $patchEntries = @(
            "vera20k.exe",
            "vera20k.zh-CN.ini",
            "vera20k.zh-CN.subtitles.txt",
            "config.toml",
            "LICENSE-GPL",
            "启动游戏.bat",
            "启动与联机说明.txt",
            "Mods",
            "ai",
            "Maps",
            "Terrain"
        ) | Where-Object { Test-Path $_ }
        & $sevenZip.Source a -t7z -m0=lzma2 -mx=7 -ms=on -md=64m -mmt=on "-x!Mods\CNC_HD" "-x!Mods\CNC_HD\*" $PatchZipPath @patchEntries
        if ($LASTEXITCODE -ne 0) {
            Write-Error "7z patch archive creation failed with exit code $LASTEXITCODE"
            exit 1
        }
    } finally {
        Pop-Location
    }
    $patchItem = Get-Item $PatchZipPath
    Write-Output ("Created upgrade patch archive: {0} ({1} MB)" -f $patchItem.FullName, [math]::Round($patchItem.Length / 1MB, 2))
}

# 8. Optional base multiplayer .7z (everything except Mods/CNC_HD for ultra-fast download)
if ($CreateBase7z) {
    $sevenZip = Get-Command 7z -ErrorAction SilentlyContinue
    if (-not $sevenZip) {
        Write-Error "7z.exe is required to build .7z archives cleanly."
        exit 1
    }
    if (Test-Path $Base7zPath) {
        Remove-Item -LiteralPath $Base7zPath -Force
    }
    Write-Host "Creating base multiplayer 7z archive (LZMA2 solid, no CNC_HD): $Base7zPath ..."
    & $sevenZip.Source a -t7z -m0=lzma2 -mx=6 -ms=on -md=64m -mmt=on "-x!CNC_V2.5\Mods\CNC_HD" "-x!CNC_V2.5\Mods\CNC_HD\*" $Base7zPath $distDir
    if ($LASTEXITCODE -ne 0) {
        Write-Error "7z base archive creation failed with exit code $LASTEXITCODE"
        exit 1
    }
    $baseItem = Get-Item $Base7zPath
    Write-Output ("Created base multiplayer archive: {0} ({1} GB)" -f $baseItem.FullName, [math]::Round($baseItem.Length / 1GB, 2))
}

# 9. Optional standalone CNC_HD texture pack .7z (drop-in into CNC_V2.5/)
if ($CreateHdPack7z) {
    $sevenZip = Get-Command 7z -ErrorAction SilentlyContinue
    if (-not $sevenZip) {
        Write-Error "7z.exe is required to build .7z archives cleanly."
        exit 1
    }
    if (Test-Path $HdPack7zPath) {
        Remove-Item -LiteralPath $HdPack7zPath -Force
    }
    Write-Host "Creating standalone CNC_HD texture pack 7z archive: $HdPack7zPath ..."
    Push-Location $distDir
    try {
        & $sevenZip.Source a -t7z -m0=lzma2 -mx=6 -ms=on -md=64m -mmt=on $HdPack7zPath "Mods\CNC_HD"
        if ($LASTEXITCODE -ne 0) {
            Write-Error "7z HD pack creation failed with exit code $LASTEXITCODE"
            exit 1
        }
    } finally {
        Pop-Location
    }
    $hdItem = Get-Item $HdPack7zPath
    Write-Output ("Created CNC_HD texture pack archive: {0} ({1} MB)" -f $hdItem.FullName, [math]::Round($hdItem.Length / 1MB, 2))
}

# 10. Optional single-file full .7z packaging (LZMA2 solid, includes optimized CNC_HD)
if ($CreateZip) {
    $sevenZip = Get-Command 7z -ErrorAction SilentlyContinue
    if (-not $sevenZip) {
        Write-Error "7z.exe is required to build .7z archives cleanly."
        exit 1
    }
    if (Test-Path $ZipPath) {
        Remove-Item -LiteralPath $ZipPath -Force
    }
    Write-Host "Creating full distributable 7z archive (LZMA2 solid): $ZipPath ..."
    & $sevenZip.Source a -t7z -m0=lzma2 -mx=6 -ms=on -md=64m -mmt=on $ZipPath $distDir
    if ($LASTEXITCODE -ne 0) {
        Write-Error "7z full archive creation failed with exit code $LASTEXITCODE"
        exit 1
    }
    $zipItem = Get-Item $ZipPath
    Write-Output ("Created full distributable archive: {0} ({1} GB)" -f $zipItem.FullName, [math]::Round($zipItem.Length / 1GB, 2))
}
