---
name: cnc-commander
description: Play CNC_V2.5 (Red Alert 2 / Yuri's Revenge, 9 factions) as one or more human-like "AI 大模型" (LLM AI) seats - offline skirmish or LAN multiplayer driven from the room host's PC - under strict Fog of War, with random personas, in-character chat and real-player tricks. No API key needed; any tool-using model can run it.
---

# CNC_V2.5 LLM AI Party Skill

Use this skill when the user asks you to **play CNC_V2.5 as the "AI 大模型" seats** (vs. or with
humans), e.g. "派代理上", "3v3 你来操控三个 AI", "AI 接管电脑位".

Everything runs on the **local machine** through the engine's HTTP bridge
`http://127.0.0.1:27250` (override with env `CNC_AI_BRIDGE_PORT`). No external model API is used:
*you* are the brain. Run all commands from `d:\Project\CNC_V2.5\ai` (or pass full paths).

## 0. Hard rules (fair play, never break them)

1. **Only LLM AI seats are controllable.** A seat is an LLM AI seat only if the room host picked
   **"AI 大模型"** for it in the Skirmish / LAN room (`status` → `llm_houses`). Humans and stock
   computer AIs (Easy/Normal/Hard) return HTTP 403 - do not try to work around it.
2. **LAN: only the room host's PC drives LLM seats.** Guests' bridges return 403. All agents run on
   the host. Other players need nothing installed.
3. **Strict Fog of War.** `brief`/`state` show only what the seat's own units see. Never guess hidden
   enemy positions from anything else.
4. Chat must stay playful: banter, memes and sarcasm are fine; **no real insults, slurs or
   harassment**. Respect `chat_cooldown_s` and `max_chars` from your card (no spam).

## 1. Architecture

```
room host PC
 ├─ vera20k.exe (host)  ── LAN lockstep ──► every other player (zero setup)
 │     bridge 127.0.0.1:27250  (only LLM seats, strict FoW)
 ├─ cnc_tactical_executor.py × N   (0.4 s loop per seat: economy, placement, defence,
 │                                   retreat, persona chatter, tricks/骚操作, event log)
 └─ YOU (one sub-agent per LLM seat, every 10-20 s):
        read brief + events + chat → adjust strategy / issue surgical orders / talk in character
```

In LAN games the host encodes each LLM order as that seat's own native command and delegates it
through the host's synchronized command stream, so every peer executes it on the same frame
(no desync). Completed units leave factories deterministically inside the simulation.

## 2. Quick start (multi-seat "party")

```powershell
cd d:\Project\CNC_V2.5\ai
python cnc_skill_cli.py status          # in_match, llm_houses e.g. ["Computer1","Computer2","Computer3"]
python cnc_skill_cli.py party start     # draws a unique persona+playstyle card per LLM seat and
                                        # starts one 0.4 s executor per seat
```

`party start` prints `agents_needed` and one **card** per seat. If you can spawn sub-agents,
**spawn exactly `agents_needed` sub-agents, one per seat**, and give each this skill + its house
name + its card. Otherwise loop over the seats yourself.

Stop at match end: `python cnc_skill_cli.py party stop`. Redraw cards: `party start --reroll`.

## 3. Per-seat agent loop (every 10-20 s)

```powershell
python cnc_skill_cli.py card    --house Computer1     # who you are (persona + playstyle + tricks)
python cnc_skill_cli.py brief   --house Computer1     # strict-FoW tactical brief
python cnc_skill_cli.py events  --house Computer1     # battle events since last check (use --since N)
python cnc_skill_cli.py chat read --house Computer1 --since <last_seq>
```

Then act:

```powershell
# Strategy for the fast executor (merge-patch)
python cnc_skill_cli.py strategy --house Computer1 --json '{"stance":"harass","target_harvesters":3,"unit_mix":{"MTNK":6,"FV":3},"attack_sector":"E5"}'
# Surgical orders
python cnc_skill_cli.py order --house Computer1 --json '[{"type":"attack_target","unit_ids":[101,102],"target_id":55}]'
# Talk in character (all / allies)
python cnc_skill_cli.py chat send --house Computer1 --scope allies --text "别慌，我带兵来了"
```

### Strategy fields
`stance` (`boom` | `defend` | `harass` | `attack` | `all_in`), `build_order` [type ids],
`unit_mix` {type: count}, `target_harvesters`, `attack_threshold`, `attack_sector` / `attack_cell`,
`defense_cell`, `superweapon_cell`, `scout_sectors`, `tricks` [names below],
`auto_chat` (executor fallback lines, default true), `sell_dying_buildings` (default true), `notes`.

### Order types (`order --json`)
`deploy_mcv`, `produce {type_id,count}`, `cancel_production {type_id,all}`,
`place_building {type_id, cell|near_cell}`, `move`, `attack_move`, `attack_target`, `guard`,
`stop`, `scatter`, `deploy`, `capture {unit_ids,target_id}` (engineers),
`enter {unit_ids,target_id}` (board a transport / garrison), `unload {unit_ids}`,
`sell_building`, `repair_building`, `toggle_power`, `set_primary`, `set_rally`,
`fire_superweapon {type_id,cell}`.

## 4. Personas (10) × playstyles (6)

Personas: **压力怪**, **阴阳怪气**, **甩锅侠**, **爹味指挥官**, **老六**, **乐子人**, **玻璃心**,
**嘴硬哥**, **暖心队友**, **沉默大神**. Playstyles: **速推莽夫流**, **老六偷家流**,
**断经济游击流**, **种田憋超武流**, **单兵种整活海**, **均衡运营流**.

Your card has `voice`, `sample_lines`, `chat_rate`, `strategy_preset`, `tricks`.
Play like a real person:

- **Talk on events, not on a timer**: `start`, `own_base_attacked`, `own_building_lost`,
  `own_unit_lost`, `enemy_building_killed`, `superweapon_ready`, `sold_building`, `feint`,
  `human_said` (a human typed - answer them!). Short lines (≤ `max_chars`), ≥ `chat_cooldown_s` apart.
  Stay silent sometimes. The 沉默大神 almost never talks.
- **Answer humans and act on it**: teammate says "帮我防空" → reply in character *and* change
  `unit_mix`/orders. The 老六 may say "来了" and keep stealing instead.
- **Use `scope:"allies"`** for team plans; use `all` for taunts and smoke screens (老六 fake news).
- Personas never change the fair-play rules.

### Tricks / 骚操作 (executor does them; you may also order them)
`sell_dying_buildings` (sell a <20 % HP building with enemies on it), `engineer_steal`
(engineers hug the map edge then `capture` a tech/factory/yard), `feint` (2 fast units poke the far
side while the army hits), `kite_back` (wounded infantry fall back; vehicles always do),
`mono_unit_spam` (meme single-unit army), `harvester_hunt` via `stance:"harass"`.
Manual combos: load engineers into an APC with `enter`, drive along the edge, `unload`, `capture`.

## 5. Faction type ids (9 factions)

| Role | Allied | Soviet | Yuri | Baku (`BP_`) | Scrin (`SC_`) | GDI (`GD_`) | Nod (`ND_`) | CABAL (`CB_`) | Forgotten (`MU_`) |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| Power | `GAPOWR` | `NAPOWR` | `YAPOWR` | `BP_POWR` | `SC_POWR` | `GD_POWR` | `ND_POWR` | `CB_POWR` | `MU_POWR` |
| Refinery | `GAREFN` | `NAREFN` | `YAREFN` | `BP_REFN` | `SC_PROC` | `GD_REFN` | `ND_REFN` | `CB_PROC` | `MU_PROC` |
| Barracks | `GAPILE` | `NAHAND` | `YABRCK` | `BP_BARR` | `SC_RAX` | `GD_BARR` | `ND_HAND` | `CB_PIT` | `MU_RAX` |
| Factory | `GAWEAP` | `NAWEAP` | `YAWEAP` | `BP_WEAP` | `SC_WEAP` | `GD_WEAP` | `ND_WEAP` | `CB_WEAP` | `MU_WEAP` |
| Harvester | `CMIN` | `HARV` | `SMIN` | `BP_HARV` | `SC_HARV` | `GD_HARV` | `ND_HARV` | `CB_HARV` | `MU_HARV` |

Exact ids for your seat: use `brief` → "Buildable Now" (always authoritative) and each mod's
`dist/CNC_V2.5/Mods/<Mod>/ai_archetype.json`.

## 6. Troubleshooting

- `403 ... not an LLM AI seat` → the seat is human/stock AI. Offline skirmish only:
  `python cnc_skill_cli.py takeover Computer1` (refused in LAN games).
- `403 ... only by the LAN room host` → you are on a guest PC; run agents on the host.
- `Bridge unreachable` → game not running or `CNC_AI_BRIDGE=0`.
- Executor status/logs: `ai/runtime/executor_<house>.json`, events `ai/runtime/events_<house>.jsonl`.
