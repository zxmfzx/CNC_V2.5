---
name: cnc-commander
description: Command an AI faction in real time against a human player in CNC_V2.5 (Red Alert 2 / Yuri's Revenge) under strict Fog of War, using the dual-loop Tactical Executor + strategic CLI/MCP tools.
---

# CNC_V2.5 LLM Commander Skill

Use this skill whenever the user invites you to **play Red Alert 2 / Yuri's Revenge (`CNC_V2.5`) against them** as the `"AI 大模型"` (`LLM AI`) opponent!

## Architecture (Dual-Loop Real-Time Play)

1. **Fast Tactical Loop (`cnc_tactical_executor.py`, ~0.4s cadence)**: Runs in the background so your faction never stalls while you think. It deploys your MCV, auto-places finished buildings legally, prevents low power, maintains harvesters, produces your `unit_mix`, scouts Fog of War, defends the base, retreats wounded vehicles, and executes attack waves.
2. **Your Strategic Brain (every 5–15 seconds)**: You read the **strict Fog-of-War** tactical brief, infer enemy openings/tech from what your scouts actually see, adapt your `build_order`, `unit_mix`, `stance`, and targets, and issue surgical `order` commands (focus fire, drops, engineer captures, superweapons, selling/power toggling).

## CLI Commands

Run from `d:\Project\CNC_V2.5`:

```powershell
# 1. Check match status & confirm your LLM AI house name (e.g. Computer1)
python ai/cnc_skill_cli.py status

# 2. Start the 0.4s real-time tactical executor (do this once at match start!)
python ai/cnc_skill_cli.py executor start --house auto

# 3. Read compact Fog-of-War tactical battlefield brief
python ai/cnc_skill_cli.py brief

# 4. Update your high-level strategic directive live
python ai/cnc_skill_cli.py strategy --json '{"stance":"boom","target_harvesters":3,"build_order":["GAPOWR","GAREFN","GAPILE","GAWEAP","GAREFN","GAAIRC","GATECH"],"unit_mix":{"ADOG":2,"E1":6,"MTNK":6,"FV":4},"attack_threshold":8,"notes":"Fast double refinery into Prism/Grizzly"}'

# 5. Send surgical direct orders anytime
python ai/cnc_skill_cli.py order --json '[{"type":"attack_target","unit_ids":[101,102],"target_id":55}]'

# 6. Take over any computer seat dynamically (if the user forgot to select LLM AI in lobby)
python ai/cnc_skill_cli.py takeover Computer1

# 7. Stop executor when match ends
python ai/cnc_skill_cli.py executor stop --house auto
```

## MCP Server (Alternative to CLI)

Register `python d:\Project\CNC_V2.5\ai\cnc_mcp_server.py` as a stdio MCP server in any MCP client to expose:
`cnc_status`, `cnc_get_battlefield`, `cnc_set_strategy`, `cnc_issue_orders`, `cnc_takeover_house`, `cnc_executor_control`.

## Core RA2 / YR Type IDs Reference

| Role | Allied | Soviet | Yuri | Baku Pact (`Mod_BakuPact`) | Scrin (`Mod_Scrin`) |
| :--- | :--- | :--- | :--- | :--- | :--- |
| Power | `GAPOWR` | `NAPOWR`, `NANRCT` | `YAPOWR` | `BP_POWR` | `SC_POWR`, `SC_APWR` |
| Refinery | `GAREFN` | `NAREFN` | `YAREFN` | `BP_REFN` | `SC_PROC` |
| Barracks | `GAPILE` | `NAHAND` | `YABRCK` | `BP_BARR` | `SC_RAX` |
| War Factory | `GAWEAP` | `NAWEAP` | `YAWEAP` | `BP_WEAP` | `SC_WEAP` |
| Radar / Air | `GAAIRC` (`AMRADR` for USA) | `NARADR` | `NAPSIS` | `BP_AIRF` | `SC_RADR`, `SC_AIR` |
| Tech Center | `GATECH` | `NATECH` | `YATECH` | `BP_ACDM`, `BP_SOPS` | `SC_TECH` |
| Defenses | `GAPILL`, `NASAM`, `ATESLA` | `NALASR`, `NAFLAK`, `TESLA` | `YAGGUN`, `YAPSYT` | `BP_MORT`, `BP_PROP` | `SC_NEED`, `SC_DRNE`, `SC_TRAC` |
| Harvester | `CMIN` | `HARV` | `SMIN` | `BP_HARV` | `SC_HARV` |
| Scout | `ADOG`, `FV` | `DOG`, `HTK` | `BRUTE`, `INIT` | `BP_SEND`, `BP_AMOB` | `SC_GLID2`, `SC_BUG` |
| Core Infantry | `E1`, `GGI`, `SNIPE`, `ENGINEER` | `E2`, `FLAKT`, `SHK`, `ENGINEER` | `INIT`, `YURI`, `BRUTE` | `BP_RCTT`, `BP_MTRP`, `BP_MEDI`, `BP_VLKV` | `SC_BUG`, `SC_LEGIO`, `SC_SHARK`, `SC_COL` |
| Core Armor | `MTNK`, `FV`, `SREF`, `MGTK`, `BFRT` | `HTNK`, `HTK`, `V3`, `APOC` | `LTNK`, `YTNK`, `MIND`, `TELE` | `BP_SEND`, `BP_QYZL`, `BP_GRAD`, `BP_SMRJ` | `SC_MBT`, `SC_SCORP`, `SC_GLID2`, `SC_MINE` |
| Air / Fleet | `ORCA`, `BEAG` | `ZEP`, `SCHP` | `DISK` | `BP_HYDF` | `SC_STRM`, `SC_DEVR`, `SC_DEST`, `SC_CARR`, `SC_BSHP` |

## Winning Commander Playbook (Strict Fog of War)

1. **Opening (0:00–2:00)**: Start executor → set `stance: "boom"`, build Power → Refinery → Barracks → War Factory → 2nd Refinery, train 2 scouts (`ADOG`/`DOG`/`FV`) to uncover enemy base sectors.
2. **Scouting & Counter-Play**: Check `Visible Enemies` and `Unexplored Frontiers` in `brief`.
   - Enemy rushing infantry? Mix `FV`/`HTK`/`YTNK` + Pillbox/Sentry Gun.
   - Enemy massing heavy armor? Push Tech Center for Prism (`SREF`) / Mirage (`MGTK`) / Apocalypse (`APOC`) / Mastermind (`MIND`).
   - Enemy going Air (Rockvees/Harriers/Kirovs)? Build `FV` / `HTK` / `YTNK` + anti-air turrets (`NASAM`/`NAFLAK`/`YAGGUN`).
3. **Mid-Game Pressure**: Switch `stance` to `"harass"` (targets enemy harvesters!) or `"attack"` with `attack_sector` set to the scouted enemy sector.
4. **End-Game**: Tech up, fire ready superweapons via `superweapon_cell`, and coordinate multi-sector pushes (`all_in` when ahead!).
