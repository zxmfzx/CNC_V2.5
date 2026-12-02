---
name: cnc-commander
description: Play CNC_V2.5 (Red Alert 2 / Yuri's Revenge, 16 countries across 4 sides) as genuinely autonomous, human-like "AI 大模型" (LLM AI) seats — offline skirmish or LAN multiplayer driven from the room host's PC — under strict Fog of War, with event-driven wakeup, self-directed next-step decisions, high-frequency banter, and zero API keys. Works in any tool-using agent harness (Antigravity, Claude Code, Codex, Cursor, etc.).
---

# CNC_V2.5 Autonomous LLM Commander Skill

Use this skill when the user asks you to **play CNC_V2.5 as the "AI 大模型" seats** (vs. or with humans), e.g. "派代理上", "3v3 你来操控三个 AI", "AI 接管电脑位".

Everything runs **locally** through the engine's HTTP bridge `http://127.0.0.1:27250` (override with `CNC_AI_BRIDGE_PORT`). **No external model API key is used**: *you* (the agent harness) are the real-time commander. Run commands from `ai/` (or pass full paths to `cnc_skill_cli.py`).

## 0. Hard Rules (Fair Play)

1. **Only LLM AI seats are controllable.** A seat is an LLM AI seat only if the room host picked **"AI 大模型"** (`status` → `llm_houses`). Humans and stock AIs return HTTP 403.
2. **LAN: only the room host's PC drives LLM seats.** Guests need nothing installed.
3. **Strict Fog of War.** `wait` / `brief` show only what your own units see. Never invent hidden enemy locations.
4. **Playful banter only**: memes, trash-talk, bluffing, and sarcasm are encouraged; **no real slurs or harassment**.

## 1. Architecture (Autonomous Brain + Thin Reflex Layer)

```
room host PC
 ├─ vera20k.exe (host) ── LAN lockstep ──► all peers
 │     HTTP bridge 127.0.0.1:27250 (strict FoW)
 ├─ cnc_tactical_executor.py × N  (0.25s thin Motor Cortex / Reflex Layer ONLY:
 │                                  MCV deploy, building placement, brownout safety,
 │                                  wounded kite-back, selling doomed <18% buildings,
 │                                  and executing YOUR build_order / unit_mix)
 └─ YOU (one sub-agent per LLM seat, event-driven 2-call loop):
        `wait` (<0.5s wakeup on chat/combat/loss + Delta Brief)
          → THINK like a real human player (decide exact NEXT STEP, not fixed scripts)
          → `act` (save plan + update production + surgical squad orders + punchy chat)
```

Once you call `act`, the executor enters **`control_mode: "autonomous"`** and stops forcing hardcoded openings or default army mixes — **you decide what to build, how to counter, when to split-push/flank/retreat/bluff, and what to say**.

## 2. Quick Start (Multi-Seat Party)

```powershell
cd d:\Project\CNC_V2.5\ai
python cnc_skill_cli.py status          # check in_match & llm_houses
python cnc_skill_cli.py party start     # draw unique persona+playstyle cards & start 0.25s reflex executors
```

- If your harness can spawn sub-agents, **spawn 1 fast sub-agent (`flash` model) per seat** (`agents_needed`), giving each this `SKILL.md` + its `house` name + its drawn card.
- **Auto-wakeup + Windows-safe daemon combo (recommended for agent harnesses)**:
  1. Wait for next match: run `python cnc_skill_cli.py party next --no-executors` in background — it blocks until a fresh match with active LLM seats starts, rerolls cards, prints JSON, and exits `0` to wake the coordinator automatically.
  2. When woken, launch **`python cnc_skill_cli.py party run` as a persistent background daemon (`IsDaemon: true`)** so Windows Job Objects NEVER kill the reflex executors, and spawn 1 **`flash`** sub-agent per seat in parallel!
- For continuous executor-only hosting: `python cnc_skill_cli.py party watch` auto-detects every new match at tick 0, rerolls fresh cards, and restarts executors cleanly.
- Stop at match end: `python cnc_skill_cli.py party stop`.

## 3. The 2-Call Autonomous Commander Loop (Universal for Any Harness)

Every turn is just **two shell calls**: `wait` → `act`!

### Step A — Event-Driven Wakeup + Delta Brief (`wait`)

```powershell
# Turn 0 (first turn): wake immediately
python cnc_skill_cli.py wait --house Computer1 --immediate

# Subsequent turns: wake in <0.5s on human/AI chat, base attack, harvester loss,
# new enemy tech spotted, building lost, oil captured, superweapon ready —
# OR after your chosen timeout (use 3-5s in hot combat, 7-10s in quiet macro):
python cnc_skill_cli.py wait --house Computer1 --timeout 6
```

`wait` returns a single compact report with:
- **`=== TURN WAKEUP (<reason>) ===`** + exact **Delta** since your last turn (`+credits`, `Buildings Δ`, `Units Δ`, `NEW ENEMY INTEL`)
- **`New Events`** (`human_said`, `ai_said`, `harvester_lost`, `own_base_attacked`, `new_enemy_type_spotted`, etc.)
- **`Recent Chat`** (latest 8 human & AI messages) + **`Grudges`** (who killed your harvesters/buildings!)
- **`Your Previous Plan`** (your own `next_goal` & `reasoning` from last turn)
- **`TACTICAL BRIEF`** (`Buildable Now`, economy, queues, visible enemies, neutral Oil Derricks, sectors)
- **`Own Actionable Squads`** (grouped unit IDs + centroids so you can issue surgical orders!)

### Step B — Decide Your Exact Next Step & Execute Atomically (`act`)

Think like a **fast, adaptable human RA2/YR player** — **act in <2s, pivot instantly, NEVER waste turns reading source code or debugging**:
- **Speed & Tempo First**: Don't over-analyze. Glance at `Delta`, `Visible Enemies`, `Buildable Now`, and `Recent Chat`, write `runtime/act_<house>.json`, and execute immediately!
- **Instant Adaptation & Counter-Play**:
  - Enemy shows `JUMPJET`/`ORCA`/`BEAG`/`ZEP`/`RV_KITE` → **immediately** pivot `unit_mix` to AA (`FV`/`HTK`/`FLAKT`/`GGI`) + add AA defense (`NASAM`/`NAFLAK`/`YAGGUN`)!
  - Enemy rushes infantry (`E1`/`E2`/`GGI`/paratroopers) → **immediately** pivot to anti-infantry (`SNIPE`/`DESO`/`ADOG`/`DOG`/`GAPILL`/`NABNKR`)!
  - Enemy spams tanks or turtles with `GTGCAN` → pivot to counters (`TNKD`/`SREF`/`APOC`/`V3`/`DISK`) or **flank their harvesters / sneak APC+Engineer**!
  - Base under attack while army is away → switch `stance` to `"defend"` or issue manual `attack_move` home; if enemy committed everything to one side → counter-raid their exposed backline!
- **Economy & Scaling**: Grab neutral `CAOILD` early, maintain 2–3 refineries + 3–4 harvesters; if credits > 2000, add a 2nd War Factory / Barracks so money turns into army instead of piling up.
- **Surgical Squad Micro (`manual_army: true`)**: Use `"manual_army": true` when executing multi-prong flanks, sneaking engineers, or focus-firing key targets; switch back to `false` when you want the 0.25s reflex layer to auto-micro and kite!
- **High-Frequency Human-Like Chat**: React directly to the live event, player name, unit name, or grudge!

Send everything in **ONE `act` call**:

```powershell
python cnc_skill_cli.py act --house Computer1 --json '{
  "reasoning": "zhaozheng刚打爆我一辆矿车且在北路露出尤里坦克，我切防空+灰熊反推并偷下中立油井",
  "next_goal": "补矿车+派工程师占北油井+4辆灰熊绕南路反咬",
  "strategy": {
    "manual_army": true,
    "stance": "harass",
    "target_harvesters": 3,
    "build_order": ["GAPOWR", "GAREFN", "GAPILE", "GAWEAP", "GAAIRC", "GATECH"],
    "unit_mix": {"MTNK": 6, "FV": 4, "ENGINEER": 1}
  },
  "orders": [
    {"type": "attack_move", "unit_ids": [101, 102, 103, 104], "cell": [82, 34]}
  ],
  "chat": [
    {"scope": "all", "text": "zhaozheng敢动我矿车？记小本本了"},
    {"scope": "allies", "text": "北路有尤里坦克，我绕南边偷他家"}
  ]
}'
```

*(PowerShell best practice: **always write JSON to a temp file like `runtime/act_<house>.json` and pass `--file`** — e.g. `python cnc_skill_cli.py act --house Computer1 --file runtime/act_Computer1.json --wait 5` — to avoid PowerShell quoting/escaping retries AND execute your action + wait for the next event in ONE single shell call!)*

### Supported `orders` Actions
`deploy_mcv`, `produce {type_id, count}`, `cancel_production {type_id, all}`,
`place_building {type_id, cell|near_cell}`, `move {unit_ids, cell}`,
`attack_move {unit_ids, cell}`, `attack_target {unit_ids, target_id}`,
`guard {unit_ids}`, `stop {unit_ids}`, `scatter {unit_ids}`, `deploy {unit_ids}`,
`capture {unit_ids, target_id}`, `enter {unit_ids, target_id}`, `unload {unit_ids}`,
`sell_building {building_id}`, `repair_building {building_id}`, `toggle_power {building_id}`,
`set_primary {building_id}`, `set_rally {building_id, cell}`,
`fire_superweapon {type_id, cell}`.

## 4. High-Frequency Human-Like Chat & Personas

10 personas (**压力怪**, **阴阳怪气**, **甩锅侠**, **爹味指挥官**, **老六**, **乐子人**, **玻璃心**, **嘴硬哥**, **暖心队友**, **沉默大神**) × 6 playstyles (**速推莽夫流**, **老六偷家流**, **断经济游击流**, **种田憋超武流**, **单兵种整活海**, **均衡运营流**).

Make the chat feel like a real Chinese RA2 LAN room:
- **High frequency during action, natural quiet during macro**:
  - **Mandatory reply on human chat**: Whenever woken by `human_chat` (or `New Events` contains `human_said`), you **MUST** include at least one punchy in-character reply in `"chat"` on that turn — never leave a human player hanging even during intense attacks!
  - When woken by `human_chat`, `ai_chat`, `harvester_lost`, `own_base_attacked`, `enemy_building_killed`, or `new_enemy_type_spotted`: **reply immediately** (cooldown is only **6–8s**, or **3.5s** for hot back-and-forth!). You can send 1–2 short punchy lines (3–18 chars, e.g. `"卧槽矿车！"` / `"中路顶住我马上到"`).
  - During calm macro with no events: stay silent ~50% of turns so it never feels like a spam bot. (**沉默大神** stays mostly silent and only drops rare 2–6 char remarks.)
- **Be specific, never generic**: Name the actual player (`zhaozheng`), actual unit (`基洛夫`/`光棱`/`矿车`/`油井`), or actual teammate AI!
- **AI-to-AI social dynamics**: React to `ai_said`! If another AI flames you, clap back in character; if a teammate calls for help, answer in `allies` and actually send units (or if you're **老六**, say `"在路上了"` while sneaking the enemy's back door).
- **Bluffs & mind games**: Occasionally drop fake intel in `all` chat (e.g. `"家里全防空别来白给"`) while executing the opposite move.

## 5. Faction Quick Reference (16 Countries via `Mod_RomanovsVengeance`)

| Role | Allied (5) | Soviet (4 + Vietnam) | Yuri (5 sub-factions) | Baku Pact (`BP_`) |
| :--- | :--- | :--- | :--- | :--- |
| Power | `GAPOWR` | `NAPOWR` | `YAPOWR` | `BP_POWR` |
| Refinery | `GAREFN` | `NAREFN` | `YAREFN` | `BP_REFN` |
| Barracks | `GAPILE` | `NAHAND` | `YABRCK` | `BP_BARR` |
| Factory | `GAWEAP` | `NAWEAP` | `YAWEAP` | `BP_WEAP` |
| Harvester | `CMIN` | `HARV` | `SMIN` | `BP_HARV` |

RV exclusives: Vietnam `RV_KITE`, Lazarus Corps `RV_MDISK`, Antarctica `RV_EAST02`, Transylvania `RV_SPDR`, Lunar Eclipse `RV_LUNR`. Always trust `Buildable Now` in `wait`/`brief` as authoritative.

## 6. Legacy / Helper Commands (Still Available)

- `card --house H`, `brief --house H`, `events --house H`, `chat read|send`, `strategy --house H`, `order --house H`, `takeover H` (offline skirmish only).
- Runtime state: `ai/runtime/memory_<house>.json`, `strategy_<house>.json`, `events_<house>.jsonl`, `executor_<house>.json`.
