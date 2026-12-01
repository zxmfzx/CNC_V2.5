#!/usr/bin/env python3
"""
CNC_V2.5 Real-Time Tactical Executor (Fast Loop ~2.5 Hz).

Runs continuously beside the game, translating the LLM Commander's high-level
strategic directive (`ai/runtime/strategy_<house>.json`) into responsive real-time
economy, building placement, scouting, defense, and combat micro commands.
"""

from __future__ import annotations

import argparse
import json
import math
import os
import signal
import sys
import time
from pathlib import Path
from typing import Any

from cnc_client import (
    executor_status_path,
    get_state,
    get_status,
    load_strategy,
    save_strategy,
    send_actions,
    strategy_path,
    takeover,
)
import cnc_personas
from cnc_tricks import HumanlikeLayer

# Stock RA2 / YR faction archetypes so default openings work for Allied, Soviet, Yuri,
# and any incremental faction mod providing `ai_archetype.json` under `dist/CNC_V2.5/Mods/`.
def _load_mod_archetypes() -> tuple[
    tuple[str, ...],
    tuple[str, ...],
    tuple[str, ...],
    tuple[str, ...],
    tuple[str, ...],
    tuple[str, ...],
    tuple[str, ...],
    tuple[str, ...],
    dict[str, list[str]],
    dict[str, dict[str, int]],
]:
    power = ["GAPOWR", "NAPOWR", "YAPOWR", "NANRCT"]
    ref = ["GAREFN", "NAREFN", "YAREFN"]
    barr = ["GAPILE", "NAHAND", "YABRCK"]
    weap = ["GAWEAP", "NAWEAP", "YAWEAP"]
    radar = ["GAAIRC", "AMRADR", "NARADR", "NAPSIS"]
    tech = ["GATECH", "NATECH", "YATECH"]
    harv = ["CMIN", "HARV", "SMIN"]
    scout = ["ADOG", "DOG", "FV", "HTK", "BRUTE", "E1", "E2", "INIT"]
    opening: dict[str, list[str]] = {
        "GAPOWR": ["GAPOWR", "GAREFN", "GAPILE", "GAWEAP", "GAREFN", "GAAIRC"],
        "NAPOWR": ["NAPOWR", "NAREFN", "NAHAND", "NAWEAP", "NAREFN", "NARADR"],
        "YAPOWR": ["YAPOWR", "YAREFN", "YABRCK", "YAWEAP", "YAREFN", "NAPSIS"],
    }
    mix: dict[str, dict[str, int]] = {
        "GAPOWR": {"ADOG": 2, "E1": 6, "MTNK": 6, "FV": 3},
        "NAPOWR": {"DOG": 2, "E2": 6, "HTNK": 6, "HTK": 3},
        "YAPOWR": {"INIT": 6, "LTNK": 6, "YTNK": 3},
    }
    # Resolve Mods directory across both repo checkout (`dist/CNC_V2.5/Mods`) and
    # standalone/patch deployment (`<GameRoot>/Mods` beside `<GameRoot>/ai/`).
    root_parent = Path(__file__).resolve().parent.parent
    candidate_dirs = []
    if os.environ.get("CNC_MODS_DIR"):
        candidate_dirs.append(Path(os.environ["CNC_MODS_DIR"]))
    candidate_dirs.extend([
        root_parent / "Mods",
        root_parent / "dist" / "CNC_V2.5" / "Mods",
        Path.cwd() / "Mods",
    ])
    mods_dir = next((d for d in candidate_dirs if d.is_dir()), None)
    if mods_dir is not None:
        for arch_file in sorted(mods_dir.glob("*/ai_archetype.json")):
            try:
                data = json.loads(arch_file.read_text(encoding="utf-8"))
                # Support optional `role_map` schema in third-party RA2 faction mods;
                # normalize it to the flat schema used below.
                rm = data.get("role_map")
                if isinstance(rm, dict):
                    data = {
                        "power_plants": rm.get("power", []),
                        "refineries": rm.get("refinery", []),
                        "barracks": rm.get("barracks", []),
                        "war_factories": rm.get("factory", []),
                        "radars": rm.get("radar", []) + rm.get("airfield", []),
                        "tech_centers": rm.get("tech", []),
                        "harvesters": rm.get("harvester", []),
                        "scouts": rm.get("scout", []),
                        "default_opening": data.get("default_build_order", []),
                        "default_mix": data.get("default_unit_mix", {}),
                    }
                for dst, key in [
                    (power, "power_plants"),
                    (ref, "refineries"),
                    (barr, "barracks"),
                    (weap, "war_factories"),
                    (radar, "radars"),
                    (tech, "tech_centers"),
                    (harv, "harvesters"),
                    (scout, "scouts"),
                ]:
                    for item in data.get(key, []):
                        if item not in dst:
                            dst.append(item)
                p_list = data.get("power_plants") or []
                if p_list:
                    primary_p = p_list[0]
                    if data.get("default_opening"):
                        opening[primary_p] = list(data["default_opening"])
                    if data.get("default_mix"):
                        mix[primary_p] = dict(data["default_mix"])
            except Exception:
                continue
    return (
        tuple(power),
        tuple(ref),
        tuple(barr),
        tuple(weap),
        tuple(radar),
        tuple(tech),
        tuple(harv),
        tuple(scout),
        opening,
        mix,
    )


(
    POWER_PLANTS,
    REFINERIES,
    BARRACKS,
    WAR_FACTORIES,
    RADARS,
    TECH_CENTERS,
    HARVESTERS,
    SCOUT_UNITS,
    DEFAULT_OPENING_BY_POWER,
    DEFAULT_MIX_BY_POWER,
) = _load_mod_archetypes()


def dist2(a: list[int], b: list[int]) -> int:
    return (a[0] - b[0]) ** 2 + (a[1] - b[1]) ** 2


def pick_available(candidates: tuple[str, ...], buildable_ids: set[str]) -> str | None:
    for cid in candidates:
        if cid in buildable_ids:
            return cid
    return None


class TacticalExecutor:
    def __init__(self, house: str, interval: float = 0.4):
        self.house = house
        self.interval = interval
        self.running = True
        self.last_scout_time = 0.0
        self.last_attack_time = 0.0
        self.last_defend_time = 0.0
        self.last_retreat_time = 0.0
        self.last_produce_time = 0.0
        self.scout_cursor = 0
        self.retreated_until: dict[int, float] = {}
        self.cycles = 0
        self.human: HumanlikeLayer | None = None

    def step(self) -> dict[str, Any]:
        status = get_status()
        if not status.get("ok") or not status.get("in_match"):
            return {"status": "waiting_for_match", "detail": status.get("error", "no match")}
        if status.get("paused"):
            return {"status": "paused"}

        # Auto-resolve house if "auto"
        target_house = self.house
        if target_house == "auto":
            llm_houses = status.get("llm_houses") or []
            if llm_houses:
                target_house = llm_houses[0]
            else:
                return {"status": "waiting_for_llm_seat"}

        state = get_state(target_house)
        if not state.get("ok") and self.house != "auto" and "not an LLM AI seat" in str(state.get("error", "")):
            # Offline skirmish only: claim the seat, then retry (LAN refuses takeover).
            takeover(target_house, True)
            state = get_state(target_house)
        if not state.get("ok"):
            return {"status": "error", "error": state.get("error")}

        h = state["house"]
        if h.get("defeated"):
            return {"status": "defeated", "house": target_house}

        # Persona / playstyle card: seed the strategy file with the playstyle
        # preset the first time this house is driven.
        if self.human is None or self.human.house != target_house:
            self.human = HumanlikeLayer(target_house)
            card = cnc_personas.card(target_house)
            if card and not strategy_path(target_house).exists():
                save_strategy(target_house, dict(card["strategy_preset"]))

        strategy = load_strategy(target_house)
        actions: list[dict[str, Any]] = []
        now = time.monotonic()

        own_buildings = state.get("own_buildings", [])
        own_units = state.get("own_units", [])
        visible_enemies = state.get("visible_enemies", [])
        visible_ore = state.get("visible_ore", [])
        sectors = state.get("sectors", [])
        buildable = state.get("buildable", [])
        queues = state.get("queues", [])
        ready_buildings = state.get("ready_buildings", [])
        superweapons = state.get("superweapons", [])

        buildable_map = {b["type_id"]: b for b in buildable}
        buildable_ids = set(buildable_map.keys())
        base_center = h["base_center"]
        credits = h["credits"]

        # Count own buildings & units
        b_counts: dict[str, int] = {}
        has_conyard = False
        for b in own_buildings:
            b_counts[b["type_id"]] = b_counts.get(b["type_id"], 0) + 1
            if b.get("is_conyard"):
                has_conyard = True

        u_counts: dict[str, int] = {}
        mcvs = []
        harvesters = []
        combat_units = []
        scouts = []
        for u in own_units:
            tid = u["type_id"]
            u_counts[tid] = u_counts.get(tid, 0) + 1
            if u.get("is_mcv"):
                mcvs.append(u)
            elif u.get("is_harvester"):
                harvesters.append(u)
            else:
                combat_units.append(u)
                if tid in SCOUT_UNITS:
                    scouts.append(u)

        # 1. Deploy MCV if we have no Construction Yard
        if not has_conyard and mcvs:
            actions.append({"type": "deploy_mcv", "unit_id": mcvs[0]["id"]})

        # 2. Place any ready buildings immediately!
        for rb in ready_buildings:
            tid = rb["type_id"]
            cat = rb["category"]
            near = base_center
            if tid in REFINERIES and visible_ore:
                near = visible_ore[0]["cell"]
            elif cat == "Defense" and strategy.get("defense_cell"):
                near = strategy["defense_cell"]
            elif cat == "Defense" and visible_enemies:
                # Place defense leaning slightly toward nearest visible enemy
                nearest_e = min(visible_enemies, key=lambda e: dist2(e["cell"], base_center))
                near = [
                    int(base_center[0] * 0.75 + nearest_e["cell"][0] * 0.25),
                    int(base_center[1] * 0.75 + nearest_e["cell"][1] * 0.25),
                ]
            actions.append({"type": "place_building", "type_id": tid, "near_cell": near})

        # 3. Production planning (throttled to ~1.0s to avoid double-queuing)
        if now - self.last_produce_time >= 1.0:
            self.last_produce_time = now
            queued_by_cat: dict[str, list[str]] = {}
            for q in queues:
                queued_by_cat.setdefault(q["category"], []).append(q["type_id"])

            # Detect faction power plant to pick sensible fallback opening when LLM hasn't set build_order yet
            faction_power = pick_available(POWER_PLANTS, buildable_ids)

            # 3a. Building / Defense queue
            building_busy = bool(queued_by_cat.get("Building")) or any(
                r["category"] == "Building" for r in ready_buildings
            )
            if not building_busy:
                next_building: str | None = None
                # Auto power protection
                power_margin = h["power_generated"] - h["power_drained"]
                if strategy.get("auto_power", True) and (h["is_low_power"] or power_margin < 40):
                    if faction_power and credits >= buildable_map[faction_power]["cost"]:
                        next_building = faction_power

                # Walk LLM build_order (or faction default opening)
                if not next_building:
                    order = strategy.get("build_order") or (
                        DEFAULT_OPENING_BY_POWER.get(faction_power, []) if faction_power else []
                    )
                    # Count required occurrences along build_order
                    needed_so_far: dict[str, int] = {}
                    for raw_tid in order:
                        tid = (
                            "AMRADR"
                            if raw_tid == "GAAIRC" and h.get("country") == "Americans"
                            else ("GAAIRC" if raw_tid == "AMRADR" and h.get("country") != "Americans" else raw_tid)
                        )
                        needed_so_far[tid] = needed_so_far.get(tid, 0) + 1
                        # Yuri's Slave Miner deploys as YAREFN building and packs into SMIN vehicle;
                        # count both so packing up to relocate doesn't trigger redundant refinery builds.
                        have_cnt = b_counts.get(tid, 0) + (
                            u_counts.get("SMIN", 0) if tid == "YAREFN" else 0
                        )
                        if have_cnt < needed_so_far[tid]:
                            if tid in buildable_ids:
                                next_building = tid
                            break

                if next_building and credits >= buildable_map[next_building]["cost"]:
                    actions.append({"type": "produce", "type_id": next_building, "count": 1})

            # 3b. Defense queue (if LLM explicitly put a Defense type in build_order)
            defense_busy = bool(queued_by_cat.get("Defense")) or any(
                r["category"] == "Defense" for r in ready_buildings
            )
            if not defense_busy:
                for tid in strategy.get("build_order") or []:
                    info = buildable_map.get(tid)
                    if info and info["category"] == "Defense":
                        target_cnt = (strategy.get("build_order") or []).count(tid)
                        if b_counts.get(tid, 0) < target_cnt and credits >= info["cost"]:
                            actions.append({"type": "produce", "type_id": tid, "count": 1})
                            break

            # 3c. Unit production (Harvesters + LLM unit_mix)
            reserve = int(strategy.get("reserve_credits_for_buildings") or 0)
            spendable = credits - reserve

            # Harvesters first if below target_harvesters
            harv_type = pick_available(HARVESTERS, buildable_ids)
            target_harv = int(strategy.get("target_harvesters") or 2)
            veh_queued = queued_by_cat.get("Vehicle", [])
            if (
                harv_type
                and len(harvesters) + veh_queued.count(harv_type) < target_harv
                and len(veh_queued) < 2
                and spendable >= buildable_map[harv_type]["cost"]
            ):
                actions.append({"type": "produce", "type_id": harv_type, "count": 1})
                spendable -= buildable_map[harv_type]["cost"]

            # Army mix from LLM (or faction default)
            unit_mix = strategy.get("unit_mix") or (
                DEFAULT_MIX_BY_POWER.get(faction_power, {}) if faction_power else {}
            )
            # Meme playstyle: one unit type only (cheapest buildable combat infantry/vehicle).
            if "mono_unit_spam" in (strategy.get("tricks") or []) or (
                not strategy.get("unit_mix")
                and (cnc_personas.card(target_house) or {}).get("playstyle_id") == "gimmick"
            ):
                cands = [b for b in buildable if b["category"] in ("Infantry", "Vehicle")
                         and b["type_id"] not in HARVESTERS and "ENG" not in b["type_id"].upper()]
                if cands:
                    pick = sorted(cands, key=lambda b: (b["category"] != "Vehicle", b["cost"]))[0]
                    unit_mix = {pick["type_id"]: 30}
            for cat_name in ("Infantry", "Vehicle", "Aircraft", "Ship"):
                cat_queue = queued_by_cat.get(cat_name, [])
                if len(cat_queue) >= 2:
                    continue
                # Find the most under-represented unit type in this category
                best_tid = None
                best_deficit = 0.0
                for tid, target_n in unit_mix.items():
                    info = buildable_map.get(tid)
                    if not info or info["category"] != cat_name or target_n <= 0:
                        continue
                    cur = u_counts.get(tid, 0) + cat_queue.count(tid)
                    if cur < target_n and spendable >= info["cost"]:
                        deficit = (target_n - cur) / float(target_n)
                        if deficit > best_deficit:
                            best_deficit = deficit
                            best_tid = tid
                if best_tid:
                    actions.append({"type": "produce", "type_id": best_tid, "count": 1})
                    spendable -= buildable_map[best_tid]["cost"]

        # 4. Wounded Vehicle Retreat Micro
        if strategy.get("auto_retreat_wounded", True) and now - self.last_retreat_time >= 1.5:
            wounded_ids = []
            for u in combat_units:
                if u["category"] != "vehicle":
                    continue
                hp_ratio = u["hp"] / max(1, u["max_hp"])
                if hp_ratio < 0.28 and dist2(u["cell"], base_center) > 64:
                    wounded_ids.append(u["id"])
                    self.retreated_until[u["id"]] = now + 8.0
            if wounded_ids:
                self.last_retreat_time = now
                actions.append({"type": "move", "unit_ids": wounded_ids, "cell": base_center})

        # Filter out units currently retreating
        active_combat = [
            u for u in combat_units if self.retreated_until.get(u["id"], 0.0) < now
        ]

        # 5. Base Defense (highest tactical priority!)
        base_threats = [e for e in visible_enemies if dist2(e["cell"], base_center) <= 22 * 22]
        if base_threats and active_combat and now - self.last_defend_time >= 2.0:
            self.last_defend_time = now
            closest_threat = min(base_threats, key=lambda e: dist2(e["cell"], base_center))
            defenders = [u["id"] for u in active_combat]
            actions.append(
                {
                    "type": "attack_move",
                    "unit_ids": defenders,
                    "cell": closest_threat["cell"],
                }
            )
        else:
            # 6. Auto Recon / Fog-of-War Scouting
            if strategy.get("auto_scout", True) and now - self.last_scout_time >= 5.0:
                idle_scouts = [
                    u
                    for u in (scouts or active_combat)
                    if u.get("mission") in ("Guard", "AreaGuard", "Sleep", "None", "MissionId(0)", "MissionId(5)", "MissionId(11)")
                ]
                if idle_scouts:
                    preferred_sectors = strategy.get("scout_sectors") or []
                    sector_map = {s["id"]: s for s in sectors}
                    candidates = [
                        sector_map[sid]
                        for sid in preferred_sectors
                        if sid in sector_map and sector_map[sid]["explored_pct"] < 80
                    ]
                    if not candidates:
                        candidates = [
                            s
                            for s in sorted(sectors, key=lambda x: x["explored_pct"])
                            if s["explored_pct"] < 55
                        ]
                    if candidates:
                        self.last_scout_time = now
                        scout_unit = idle_scouts[0]
                        sec = candidates[self.scout_cursor % len(candidates)]
                        self.scout_cursor += 1
                        actions.append(
                            {
                                "type": "attack_move",
                                "unit_ids": [scout_unit["id"]],
                                "cell": sec["center"],
                            }
                        )

            # 7. Offensive Wave / Harass / All-In according to LLM Stance
            stance = strategy.get("stance", "boom")
            threshold = int(strategy.get("attack_threshold") or 6)
            if stance == "all_in":
                threshold = 1
            elif stance == "harass":
                threshold = max(2, threshold // 2)

            if (
                stance in ("attack", "harass", "all_in")
                and len(active_combat) >= threshold
                and now - self.last_attack_time >= 4.0
            ):
                target_cell = strategy.get("attack_cell")
                if not target_cell and strategy.get("attack_sector"):
                    for s in sectors:
                        if s["id"] == strategy["attack_sector"]:
                            target_cell = s["center"]
                            break
                if not target_cell and visible_enemies:
                    # Prefer enemy harvesters in harass mode, else nearest visible enemy
                    if stance == "harass":
                        harv_enemies = [
                            e for e in visible_enemies if e["type_id"] in HARVESTERS
                        ]
                        pool = harv_enemies or visible_enemies
                    else:
                        pool = visible_enemies
                    chosen = min(pool, key=lambda e: dist2(e["cell"], base_center))
                    target_cell = chosen["cell"]
                if not target_cell and sectors:
                    # Probe farthest unexplored sector
                    unexp = [s for s in sectors if s["explored_pct"] < 60]
                    if unexp:
                        chosen_s = max(unexp, key=lambda s: dist2(s["center"], base_center))
                        target_cell = chosen_s["center"]

                if target_cell:
                    self.last_attack_time = now
                    # Keep 1 scout back if we have plenty
                    attackers = [u["id"] for u in active_combat]
                    actions.append(
                        {
                            "type": "attack_move",
                            "unit_ids": attackers,
                            "cell": target_cell,
                        }
                    )

        # 8. Superweapons
        for sw in superweapons:
            if sw.get("ready"):
                sw_cell = strategy.get("superweapon_cell")
                if not sw_cell and visible_enemies:
                    # Pick visible enemy building or densest cluster
                    e_bldgs = [e for e in visible_enemies if e["category"] == "building"]
                    target_e = e_bldgs[0] if e_bldgs else visible_enemies[0]
                    sw_cell = target_e["cell"]
                if sw_cell:
                    actions.append(
                        {
                            "type": "fire_superweapon",
                            "type_id": sw["type_id"],
                            "cell": sw_cell,
                        }
                    )

        # 9. Human-like layer: battle events, persona chatter, tricks (骚操作)
        try:
            self.human.detect_events(state, strategy, now)
            actions.extend(self.human.tricks(state, strategy, now, active_combat))
        except Exception as exc:  # never let flavour break the economy loop
            print(f"  [humanlike error] {exc}", file=sys.stderr, flush=True)

        result = {"status": "ok", "house": target_house, "tick": state["tick"], "actions_sent": len(actions)}
        if actions:
            resp = send_actions(actions, target_house)
            result["bridge_ok"] = resp.get("ok", False)
            result["action_types"] = [a["type"] for a in actions]

        self.cycles += 1
        try:
            executor_status_path(target_house).write_text(
                json.dumps(
                    {
                        "pid": os.getpid(),
                        "house": target_house,
                        "updated_at": time.time(),
                        "cycles": self.cycles,
                        "last_step": result,
                    },
                    indent=2,
                ),
                encoding="utf-8",
            )
        except Exception:
            pass
        return result

    def run_forever(self):
        print(f"[CNC Tactical Executor] Started for house='{self.house}' (interval={self.interval}s)", flush=True)
        while self.running:
            try:
                res = self.step()
                if res.get("actions_sent"):
                    print(
                        f"  [tick={res.get('tick')}] {res.get('house')}: sent {res.get('action_types')}",
                        flush=True,
                    )
            except Exception as exc:
                print(f"  [executor error] {exc}", file=sys.stderr, flush=True)
            time.sleep(self.interval)


def main():
    parser = argparse.ArgumentParser(description="CNC_V2.5 Real-Time Tactical Executor")
    parser.add_argument("--house", default="auto", help="Computer house name (default: auto)")
    parser.add_argument("--interval", type=float, default=0.4, help="Loop interval seconds")
    parser.add_argument("--once", action="store_true", help="Run a single tactical cycle and exit")
    args = parser.parse_args()

    ex = TacticalExecutor(house=args.house, interval=args.interval)

    def _stop(_sig, _frame):
        ex.running = False

    signal.signal(signal.SIGINT, _stop)
    signal.signal(signal.SIGTERM, _stop)

    if args.once:
        print(json.dumps(ex.step(), ensure_ascii=False, indent=2))
    else:
        ex.run_forever()


if __name__ == "__main__":
    main()
