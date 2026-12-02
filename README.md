<p align="center">
  <strong>English</strong> · <a href="README.zh-CN.md">简体中文</a>
</p>

<h1 align="center">CNC_V2.5</h1>

<p align="center">
  <strong>Command &amp; Conquer: Red Alert 2 — Yuri's Revenge, Reborn for the Modern Era</strong><br>
  <em>Modern RTS Controls · Autonomous LLM AI Commanders · Zero-Cheat Smart AI · 16 Playable Countries · AI-Upscaled HD Art · Serverless IPv4/IPv6 P2P Multiplayer</em>
</p>

<p align="center">
  <img src="https://img.shields.io/badge/Engine-VERA20K%20Fork%20(Rust)-orange?style=flat-square" alt="VERA20K Fork">
  <img src="https://img.shields.io/badge/License-GPL--3.0-blue?style=flat-square" alt="GPL-3.0 License">
  <img src="https://img.shields.io/badge/AI-Autonomous%20LLM%20%2B%20Fair%20Smart%20AI-blueviolet?style=flat-square" alt="LLM AI & Smart AI">
  <img src="https://img.shields.io/badge/Factions-16%20Countries%20%2F%204%20Sides-red?style=flat-square" alt="16 Countries">
  <img src="https://img.shields.io/badge/EA%20Assets-Not%20Included%20(BYO%20Retail)-green?style=flat-square" alt="No EA Assets">
</p>

---

> **⚠️ Legal & Copyright Notice (Read First):**
> This repository contains **ONLY** open-source code, engine patches, AI commander tooling, mod build scripts, localization files, and community maps. **ZERO copyrighted retail assets from Electronic Arts / Westwood Studios** (`.mix`, `.big`, audio, movies, sprites, or binaries) are included or distributed here. To play, you **must** supply your own legally owned copy of *Command & Conquer: Red Alert 2 — Yuri's Revenge* (e.g., from Steam or the EA App).

---

## Why CNC_V2.5?

We love *Red Alert 2: Yuri's Revenge*, but classic 2001 ergonomics, cheating Skirmish AIs, and legacy networking shouldn't hold back one of the greatest RTS games ever made.

Built as an enhanced downstream distribution and open-source fork of **[YuriPlanet/vera20k](https://github.com/YuriPlanet/vera20k)** (the blazing-fast Rust engine capable of 20,000+ units on screen), **CNC_V2.5** transforms the classic battlefield without losing an ounce of its authentic soul:

### 1. Modern RTS Controls — Fluid, Crisp, Tournament-Grade
Say goodbye to clumsy 2001 muscle memory. CNC_V2.5 adds a zero-latency modern RTS control layer on top of the classic engine:

| Action | CNC_V2.5 Hotkey | Why It Feels Better |
| :--- | :--- | :--- |
| **Attack-Move** | `A` + Left-Click *(Tap or Hold)* | True StarCraft / modern RTS feel; Right-Click or `Esc` cancels cleanly |
| **Waypoint Queuing** | `Shift` + Right-Click | Chain multi-point flanks & patrol routes seamlessly (auto-commits on release) |
| **Sell / Toggle Power / Repair** | `Z` / `X` / `C` | Instant left-hand base management without hunting sidebar buttons |
| **Set Primary Factory** | `H` | Reassign your rally factory in a single keystroke |
| **Base / Radar Event Camera** | `Space` / `L` | Snap back to base or jump straight to the latest alert |
| **Scatter Units** | `K` | Dodge Kirov bombs & Prism shots without conflicting with `X` |
| **Select All Combat / Mobile** | `Ctrl+Shift+C` / `Ctrl+Shift+A` | Instant full-army or full-workforce rally across the map |
| **Map Browser & Radar** | Mouse Wheel + Arrow Keys + Radar Zoom | Smoothly scroll huge map lists and zoom your tactical radar |

### 2. Battle Against *Real* Autonomous LLM AI Commanders ("AI 大模型")
Forget predictable scripted bots. CNC_V2.5 ships a first-of-its-kind **lockstep-safe, strict Fog-of-War HTTP/JSON AI Bridge** (`127.0.0.1:27250`) and a full multi-agent AI Commander suite (`ai/`):
- **Truly Autonomous, Human-Like Decisions:** Connect any tool-using AI agent (Antigravity, Claude Code, Codex, Cursor, or MCP clients) with **zero external API keys required** — the agent harness itself becomes your real-time opponent or teammate!
- **Two-Layer Brain + Reflex Architecture:** A `0.25s` local reflex executor handles MCV deploy, brownout safety, wounded unit kiting, and emergency building sells, while the LLM brain runs an event-driven `<0.5s` wakeup loop (`wait` → `act`) to scout, counter-build, flank, capture oil derricks, and coordinate team pushes.
- **100% Fair Play:** Strict Fog of War — the AI only sees what its own units see. Humans and stock AIs are locked out (`HTTP 403`). Works seamlessly in both offline Skirmish and **LAN Multiplayer** (only the room host runs the AI; guests install nothing!).
- **10 Personas × 6 Playstyles + Live In-Game Banter:** Every match rolls fresh hidden personalities and strategies — complete with reactive trash-talk, bluffing, grudge tracking (touch their harvesters at your peril!), and 30-second scrollable in-game chat history (`Enter`).

### 3. Fair, Zero-Cheat Skill-Tiered Smart AI (`Mod_SmartAI`)
Want a pure offline challenge without launching external LLM agents? Our built-in `Mod_SmartAI` throws out traditional RTS AI cheating:
- **Zero Resource or Stat Cheating:** `MultiplayerAICM=0,0,0` — Easy, Normal, and Hard all play under the exact same economy and unit stats as human players.
- **Human-Like Skill Tiers:** Difficulty scales purely through **skill** — harvester saturation, scouting discipline, reactive counter-builds, harvester hunting, power/tech sniping, neutral oil derrick capture, and tactical micro.
- **6 Hidden Random Personalities per Match:** *Rusher*, *Guerrilla*, *Steamroller*, *AirDominance*, *TurtleTech*, and *Balanced* — keeping every skirmish unpredictable across all 4 sides.

### 4. *(Optional)* Expanded 16-Country Battlefield (`Mod_RomanovsVengeance`)
> **Vanilla Works Out of the Box:** All mods are **100% optional**. You can play pure vanilla *Red Alert 2* / *Yuri's Revenge* right away — modern controls, Autonomous LLM AI, Fair Smart AI, IPv4/IPv6 P2P multiplayer, and HD art all work natively in vanilla with **no need to download `Romanovs-Vengeance`**.

Want even more factions? Optionally build `Mod_RomanovsVengeance` — pure classic RA2/YR gameplay (no cluttered commander skill trees or vanilla overrides), expanded to **16 playable countries across 4 distinct sides** ported from the open-source [Romanov's Vengeance](https://github.com/MustaphaTR/Romanovs-Vengeance) (GPL-3.0) project:
- **Allied (5):** Americans, British, French, Germans, Korea
- **Soviet (5):** Russians, Cuba, Libya, Iraq + **Vietnam** *(Kite Napalm Gunship)*
- **Yuri / Psi-Corps (5):** Yurigrad + **Lazarus Corps** *(MagneDisk)*, **Antarctica** *(Yuri Monolith)*, **Fortress of Transylvania** *(Mutant Spider)*, **Lunar Eclipse** *(Lunar Cosmonaut)*
- **Baku Pact (4th Standalone Side):** Full tech tree with 11 buildings, 8 infantry, 7 vehicles/naval units, and 2 faction superweapons.

### 5. AI-Upscaled HD Art & GPU Post-Enhancement Pipeline
- **Offline Full-Game HD Upscaler (`scripts/build-hd-pack.py` & `optimize-hd-pngs.py`):** Extracts your own local retail assets and upscales them into a crisp, optimized `CNC_HD` pack via Real-ESRGAN.
- **Real-Time GPU Post-Enhancement Shader:** Custom WGSL shader (`post_enhance.wgsl`) for razor-sharp sprites and vivid battlefield contrast.
- **Multi-Mod Incremental Stacking:** Stack `CNC_HD`, `Mod_RomanovsVengeance`, and `Mod_SmartAI` simultaneously from the UI or `config.toml`.

### 6. Serverless Dual-Stack IPv4/IPv6 P2P Multiplayer & Full Simplified Chinese Localization
- **Direct P2P Hosting:** Built-in dual-stack IPv4/IPv6 direct connect with one-click room address copy — play with friends over LAN or IPv6 without third-party lobby servers.
- **Complete `zh-CN` Localization (`assets/i18n/`):** Polished Simplified Chinese UI strings and campaign/movie subtitles.
- **35+ Community Skirmish & Co-op Maps (`assets/maps/`):** Curated classic 2P–8P competitive, survival, tower defense, and co-op defense maps.

---

## Upstream Forks & Attribution

CNC_V2.5 stands proudly on the shoulders of the open-source Command & Conquer community. We maintain full transparency and GPL-3.0 compliance with all upstream projects:

| Component | Upstream Repository | License | How CNC_V2.5 Uses It |
| :--- | :--- | :--- | :--- |
| **Core Game Engine** | [YuriPlanet/vera20k](https://github.com/YuriPlanet/vera20k) | GPL-3.0 | Forked at commit `1a69621` (`upstream/main`) on branch `cnc-v2.5`. All 9,500+ lines of CNC_V2.5 engine additions (modern controls, LLM HTTP bridge, multi-mod stacking, HD post-enhance shader, dual-stack P2P, Smart AI micro, chat history) are published cleanly in [`engine-patches/cnc-v2.5-engine.patch`](engine-patches/cnc-v2.5-engine.patch). |
| **16-Country Expansion Mod** | [MustaphaTR/Romanovs-Vengeance](https://github.com/MustaphaTR/Romanovs-Vengeance) | GPL-3.0 | Ported into pure RA2/YR format via [`tools/mod_builder/build_romanovs_vengeance.py`](tools/mod_builder/build_romanovs_vengeance.py). Upstream art/audio assets are **not** committed here; builders clone the upstream repo locally. |
| **Community Maps** | CnCNet & RA2/YR Community Mappers | Community | Custom `.map` / `.yrm` community maps in [`assets/maps/`](assets/maps/) credited to their respective creators. |

---

## Repository Structure

```text
CNC_V2.5/
├── ai/                         # Autonomous LLM AI Commander suite (CLI, MCP server, 0.25s reflex executor, personas, SKILL.md)
├── assets/
│   ├── i18n/                   # Simplified Chinese UI & subtitle overrides (vera20k.zh-CN.*)
│   └── maps/                   # 35 curated community custom maps (.map / .yrm)
├── engine-patches/
│   └── cnc-v2.5-engine.patch   # Complete Git patch on top of YuriPlanet/vera20k@1a69621
├── scripts/                    # Dev runner, HD asset dump/upscale/optimize, and portable dist packager
├── tools/mod_builder/          # Python builders for Mod_RomanovsVengeance and Mod_SmartAI
├── LICENSE                     # GNU General Public License v3.0
├── README.md                   # English documentation (primary)
└── README.zh-CN.md             # 简体中文说明文档
```

> **Note on Excluded Directories (`.gitignore`):** `assets/ra2_retail/`, `assets/hd_dump/`, `packages/`, `dist/`, `tools/realesrgan/`, and `engine/` are intentionally excluded from Git so that zero copyrighted game data or bloated build outputs are ever uploaded.

---

## Quick Start (Build From Source)

### Prerequisites
- **Legally owned copy** of *Command & Conquer: Red Alert 2 — Yuri's Revenge* (Steam or EA App)
- **[Rust](https://rustup.rs/)** (1.97+) & Visual Studio C++ Build Tools (on Windows)
- **Git** & **Python 3.10+**

### 1. Clone CNC_V2.5 & Upstream VERA20K Engine
```powershell
git clone https://github.com/zxmfzx/CNC_V2.5.git
cd CNC_V2.5

# Clone upstream VERA20K engine at the exact base commit and apply CNC_V2.5 patch
git clone https://github.com/YuriPlanet/vera20k.git engine
cd engine
git checkout -b cnc-v2.5 1a69621dbb77c44882282993694054cebb94f28e
git apply ../engine-patches/cnc-v2.5-engine.patch
cargo build --profile dist
cd ..
```

### 2. Supply Your Own Retail Game Files
Copy your legally owned RA2/YR retail files into `assets/ra2_retail/` (never commit this folder).

### 3. Package & Play (Vanilla Ready — All Mods Optional)
```powershell
# Package into dist/CNC_V2.5/
powershell -ExecutionPolicy Bypass -File scripts/package-dist.ps1

# Play pure vanilla RA2 / Yuri's Revenge immediately (no mods required):
powershell -ExecutionPolicy Bypass -File scripts/run-dev.ps1 -NoMod

# (Optional) Build Fair Smart AI mod (zero external repos needed):
python tools/mod_builder/build_smart_ai.py

# (Optional) Only if you want the 16-country expansion mod:
# Clone MustaphaTR/Romanovs-Vengeance into packages/upstream/Romanovs-Vengeance, then run:
python tools/mod_builder/build_romanovs_vengeance.py
```

### 4. Launch Autonomous LLM AI Commanders
In Skirmish or LAN lobby, assign one or more computer slots to **"AI 大模型" (LLM AI)**, start the match, and point your AI agent (Antigravity, Claude Code, Codex, Cursor, etc.) to [`ai/SKILL.md`](ai/SKILL.md) — or run:
```powershell
cd ai
python cnc_skill_cli.py status
python cnc_skill_cli.py party start
```

---

## Legal Disclaimer & Copyright

- *Command & Conquer*, *Red Alert 2*, and *Yuri's Revenge* are registered trademarks and copyrights of **Electronic Arts Inc.**
- **CNC_V2.5** is an unofficial, non-commercial, open-source community project. It is **not** affiliated with, endorsed by, or sponsored by Electronic Arts Inc.
- No retail game files, `.mix` archives, sprites, audio, voice lines, or cutscenes from EA / Westwood Studios are hosted in this repository.
- All original code, patches, and mod scripts in this repository are licensed under the **GNU General Public License v3.0** ([`LICENSE`](LICENSE)).
