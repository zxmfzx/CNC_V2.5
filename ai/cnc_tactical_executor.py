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
import random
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


ENGINEER_TYPES = ("ENGINEER", "SENGINEER", "YENGINEER", "BP_MENG")
DOG_TYPES = ("ADOG", "DOG")
CAPTURE_CARRIERS = ("FV", "APC", "HTK", "BFRT")
HOME_GUARD_TYPES = ("ADOG", "DOG", "BRUTE", "DESO", "E1", "E2", "INIT", "FV", "HTK")
KEY_BUILDING_TYPES = set(WAR_FACTORIES) | set(TECH_CENTERS) | set(REFINERIES) | {"CAOILD"}
MCV_NUDGE_OFFSETS = ((3, 0), (-3, 0), (0, 3), (0, -3), (5, 5), (-5, 5), (5, -5), (-5, -5), (7, 0), (0, 7))
NEUTRAL_TECH_PRIORITY = ("CAOILD", "CAAIRP", "CAHOSP", "CAMACH", "CAOUTP", "CASLAB")
IDLE_MISSIONS = ("Guard", "AreaGuard", "Sleep", "None", "MissionId(0)", "MissionId(5)", "MissionId(11)")
DEFENSIVE_BASE_SW = ("ForceShieldSpecial",)
SELF_DROP_SW = ("BP_SUP_DROP", "ParaDropSpecial", "AmerParaDropSpecial")
SELF_ARMY_SW = ("IronCurtainSpecial",)
RECON_SW = ("SpyPlaneSpecial", "PsychicRevealSpecial")
PLACE_JITTER_OFFSETS = ((0, 0), (5, 0), (-5, 0), (0, 5), (0, -5), (8, 8), (-8, -8))


def dist2(a: list[int], b: list[int]) -> int:
    return (a[0] - b[0]) ** 2 + (a[1] - b[1]) ** 2


def pick_available(candidates: tuple[str, ...], buildable_ids: set[str]) -> str | None:
    for cid in candidates:
        if cid in buildable_ids:
            return cid
    return None


class TacticalExecutor:
    def __init__(self, house: str, interval: float = 0.25):
        self.house = house
        self.interval = interval
        self.running = True
        self.last_scout_time = 0.0
        self.last_attack_time = 0.0
        self.last_skirmish_time = 0.0
        self.last_defend_time = 0.0
        self.last_anti_cap_time = 0.0
        self.last_retreat_time = 0.0
        self.last_produce_time = 0.0
        self.last_oil_capture_time = 0.0
        self.last_sw_fire: dict[str, float] = {}
        self.sw_retry_backoff: dict[str, float] = {}
        self.sold_buildings: set[int] = set()
        self.place_fail_counts: dict[str, int] = {}
        self.blocked_buildings_until: dict[str, float] = {}
        self.engineer_targets: dict[int, int] = {}
        self.mcv_deploy_tries = 0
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
        llm_active = (
            strategy.get("control_mode", "autonomous") == "autonomous"
            and (time.time() - float(strategy.get("llm_last_seen") or 0.0)) < 45.0
        )
        manual_army = bool(strategy.get("manual_army")) and llm_active

        own_buildings = state.get("own_buildings", [])
        own_units = state.get("own_units", [])
        visible_enemies = state.get("visible_enemies", [])
        visible_neutral_tech = state.get("visible_neutral_tech", [])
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
        engineers = []
        combat_units = []
        scouts = []
        for u in own_units:
            tid = u["type_id"]
            u_counts[tid] = u_counts.get(tid, 0) + 1
            if u.get("is_mcv"):
                mcvs.append(u)
            elif u.get("is_harvester"):
                harvesters.append(u)
            elif tid in ENGINEER_TYPES or "ENG" in tid.upper():
                engineers.append(u)
            else:
                combat_units.append(u)
                if tid in SCOUT_UNITS:
                    scouts.append(u)

        # 1. Deploy MCV if we have no Construction Yard (spiral nudge aggressively if blocked!)
        if not has_conyard and mcvs:
            self.mcv_deploy_tries += 1
            mcv = mcvs[0]
            if self.mcv_deploy_tries >= 2 and self.mcv_deploy_tries % 2 == 0:
                dx, dy = MCV_NUDGE_OFFSETS[(self.mcv_deploy_tries // 2 - 1) % len(MCV_NUDGE_OFFSETS)]
                cx, cy = mcv["cell"]
                actions.append({"type": "move", "unit_ids": [mcv["id"]], "cell": [max(2, cx + dx), max(2, cy + dy)]})
            else:
                actions.append({"type": "deploy_mcv", "unit_id": mcv["id"]})
        elif has_conyard:
            self.mcv_deploy_tries = 0

        # 2. Place any ready buildings (jitter near_cell on retries; auto-cancel if permanently blocked!)
        ready_ids = {rb["type_id"] for rb in ready_buildings}
        for stale_tid in list(self.place_fail_counts):
            if stale_tid not in ready_ids:
                self.place_fail_counts.pop(stale_tid, None)
        for rb in ready_buildings:
            tid = rb["type_id"]
            cat = rb["category"]
            tries = self.place_fail_counts.get(tid, 0)
            if tries >= len(PLACE_JITTER_OFFSETS):
                # Avoid deadlocking the Building/Defense queue on tight islands!
                actions.append({"type": "cancel_production", "type_id": tid, "all": True})
                self.place_fail_counts.pop(tid, None)
                self.blocked_buildings_until[tid] = now + 60.0
                continue
            near = base_center
            if tid in REFINERIES and visible_ore:
                near = visible_ore[0]["cell"]
            elif cat == "Defense" and strategy.get("defense_cell"):
                near = strategy["defense_cell"]
            elif cat == "Defense" and visible_enemies:
                nearest_e = min(visible_enemies, key=lambda e: dist2(e["cell"], base_center))
                near = [
                    int(base_center[0] * 0.75 + nearest_e["cell"][0] * 0.25),
                    int(base_center[1] * 0.75 + nearest_e["cell"][1] * 0.25),
                ]
            ox, oy = PLACE_JITTER_OFFSETS[tries]
            near = [max(2, near[0] + ox), max(2, near[1] + oy)]
            self.place_fail_counts[tid] = tries + 1
            actions.append({"type": "place_building", "type_id": tid, "near_cell": near})

        # 2b. Neutral Oil Derrick & Tech Building Capture (auto-dispatch idle engineers!)
        nearby_neutral_tech = [
            n
            for n in visible_neutral_tech
            if dist2(n["cell"], base_center) <= 34 * 34
        ]
        nearby_neutral_tech.sort(
            key=lambda n: (
                NEUTRAL_TECH_PRIORITY.index(n["type_id"])
                if n["type_id"] in NEUTRAL_TECH_PRIORITY
                else len(NEUTRAL_TECH_PRIORITY),
                dist2(n["cell"], base_center),
            )
        )
        # Drop stale engineer assignments
        live_neutral_ids = {n["id"] for n in nearby_neutral_tech}
        live_eng_ids = {e["id"] for e in engineers}
        self.engineer_targets = {
            eid: tid
            for eid, tid in self.engineer_targets.items()
            if eid in live_eng_ids and tid in live_neutral_ids
        }
        if nearby_neutral_tech and engineers and now - self.last_oil_capture_time >= 1.5:
            claimed = set(self.engineer_targets.values())
            for eng in engineers:
                if eng["id"] in self.engineer_targets:
                    continue
                if eng.get("mission") not in IDLE_MISSIONS:
                    continue
                tgt = next((n for n in nearby_neutral_tech if n["id"] not in claimed), None)
                if tgt is None:
                    break
                self.engineer_targets[eng["id"]] = tgt["id"]
                claimed.add(tgt["id"])
                self.last_oil_capture_time = now
                actions.append({"type": "capture", "unit_ids": [eng["id"]], "target_id": tgt["id"]})

        # 3. Production planning (human-jittered ~0.6-0.9s cadence)
        if now - self.last_produce_time >= 0.6 + random.uniform(0.0, 0.3):
            self.last_produce_time = now
            queued_by_cat: dict[str, list[str]] = {}
            for q in queues:
                queued_by_cat.setdefault(q["category"], []).append(q["type_id"])

            # Detect faction power plant for emergency low-power protection (or opening fallback before LLM wakes up)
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

                # Walk LLM build_order (only use faction default opening if LLM hasn't taken over yet)
                if not next_building:
                    llm_bo = strategy.get("build_order")
                    order = (
                        llm_bo
                        if (llm_bo or llm_active)
                        else (DEFAULT_OPENING_BY_POWER.get(faction_power, []) if faction_power else [])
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
                                if self.blocked_buildings_until.get(tid, 0.0) > now:
                                    continue
                                # Avoid starving economy with a $2000 tech center while below 2 harvesters
                                eff_h = len(harvesters) + (b_counts.get("YAREFN", 0) if faction_power == "YAPOWR" else 0)
                                if tid in TECH_CENTERS and eff_h < 2 and credits < 2600:
                                    break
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

            # 3c. Unit production (Neutral Tech Engineers + Harvesters + LLM unit_mix)
            reserve = int(strategy.get("reserve_credits_for_buildings") or 0)
            spendable = credits - reserve

            # Train 1 Engineer automatically when a nearby neutral Oil Derrick / Tech Building is unclaimed!
            unclaimed_neutral = [
                n for n in nearby_neutral_tech if n["id"] not in self.engineer_targets.values()
            ]
            inf_queued = queued_by_cat.get("Infantry", [])
            eng_type = pick_available(ENGINEER_TYPES, buildable_ids)
            if (
                unclaimed_neutral
                and eng_type
                and len(engineers) + sum(1 for q in inf_queued if q in ENGINEER_TYPES) < min(2, len(nearby_neutral_tech))
                and len(inf_queued) < 2
                and credits >= buildable_map[eng_type]["cost"]
            ):
                actions.append({"type": "produce", "type_id": eng_type, "count": 1})
                spendable -= buildable_map[eng_type]["cost"]

            # Harvesters first if below target_harvesters
            # (For Yuri, deployed Slave Miners become YAREFN buildings, so count both!)
            harv_type = pick_available(HARVESTERS, buildable_ids)
            target_harv = int(strategy.get("target_harvesters") or strategy.get("target_harv") or 2)
            veh_queued = queued_by_cat.get("Vehicle", [])
            effective_harv = len(harvesters) + (b_counts.get("YAREFN", 0) if harv_type == "SMIN" else 0)
            if (
                harv_type
                and effective_harv + veh_queued.count(harv_type) < target_harv
                and len(veh_queued) < 2
                and spendable >= buildable_map[harv_type]["cost"]
            ):
                actions.append({"type": "produce", "type_id": harv_type, "count": 1})
                spendable -= buildable_map[harv_type]["cost"]

            # Army mix from LLM (only fall back to faction default when LLM is not actively driving)
            llm_mix = strategy.get("unit_mix")
            if llm_mix or llm_active:
                unit_mix = llm_mix or {}
            else:
                unit_mix = DEFAULT_MIX_BY_POWER.get(faction_power, {}) if faction_power else {}
            # Meme playstyle fallback: only when LLM hasn't taken autonomous control yet.
            # Never spam attack dogs (they can't damage buildings/vehicles).
            if not llm_active and not strategy.get("unit_mix") and (
                "mono_unit_spam" in (strategy.get("tricks") or [])
                or (cnc_personas.card(target_house) or {}).get("playstyle_id") == "gimmick"
            ):
                cands = [
                    b
                    for b in buildable
                    if b["category"] in ("Infantry", "Vehicle")
                    and b["type_id"] not in HARVESTERS
                    and b["type_id"] not in DOG_TYPES
                    and "ENG" not in b["type_id"].upper()
                ]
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

        # 4.5 Anti-Engineer / Anti-Capture Reflex (0.25s instant response)
        capture_threats = [
            e
            for e in visible_enemies
            if (
                e.get("type_id") in ENGINEER_TYPES
                or "ENG" in str(e.get("type_id", "")).upper()
                or e.get("type_id") in CAPTURE_CARRIERS
            )
        ]
        if capture_threats and own_buildings:
            key_buildings = [
                b
                for b in own_buildings
                if b.get("is_conyard") or b.get("type_id") in KEY_BUILDING_TYPES
            ]
            for b in key_buildings:
                b_cell = b["cell"]
                near_capturers = [
                    e for e in capture_threats if dist2(e["cell"], b_cell) <= 12 * 12
                ]
                if not near_capturers:
                    continue
                # Prioritize actual engineers over carriers
                closest_cap = min(
                    near_capturers,
                    key=lambda e: (
                        0
                        if (e.get("type_id") in ENGINEER_TYPES or "ENG" in str(e.get("type_id", "")).upper())
                        else 1,
                        dist2(e["cell"], b_cell),
                    ),
                )
                is_actual_eng = (
                    closest_cap.get("type_id") in ENGINEER_TYPES
                    or "ENG" in str(closest_cap.get("type_id", "")).upper()
                )
                near_defenders = [
                    u for u in active_combat if dist2(u["cell"], b_cell) <= 24 * 24
                ]
                immediate_saviors = [
                    u for u in near_defenders if dist2(u["cell"], b_cell) <= 10 * 10
                ]
                if (
                    is_actual_eng
                    and not immediate_saviors
                    and dist2(closest_cap["cell"], b_cell) <= 3 * 3
                    and b.get("id") not in self.sold_buildings
                    and b.get("type_id") != "CAOILD"
                ):
                    self.sold_buildings.add(b["id"])
                    actions.append({"type": "sell_building", "building_id": b["id"]})
                    break
                if near_defenders and now - self.last_anti_cap_time >= 1.2:
                    self.last_anti_cap_time = now
                    actions.append(
                        {
                            "type": "attack_target",
                            "unit_ids": [u["id"] for u in near_defenders],
                            "target_id": closest_cap["id"],
                        }
                    )
                    break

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
            # 6. Auto Recon / Fog-of-War Scouting (faster 3.0s cadence)
            if strategy.get("auto_scout", True) and now - self.last_scout_time >= 3.0:
                idle_scouts = [
                    u for u in (scouts or active_combat) if u.get("mission") in IDLE_MISSIONS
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

            # 7. Offensive Wave / Harass / All-In (skipped when LLM owns squad tactics via `manual_army: true`)
            stance = strategy.get("stance", "boom")
            threshold = int(strategy.get("attack_threshold") or 6)
            if stance == "all_in":
                threshold = 1
            elif stance == "harass":
                threshold = max(2, threshold // 2)

            if (
                not manual_army
                and stance in ("attack", "harass", "all_in")
                and len(active_combat) >= threshold
                and now - self.last_attack_time >= 2.5 + random.uniform(0.0, 0.5)
            ):
                target_cell = strategy.get("attack_cell")
                if not target_cell and strategy.get("attack_sector"):
                    for s in sectors:
                        if s["id"] == strategy["attack_sector"]:
                            target_cell = s["center"]
                            break
                if not target_cell and visible_enemies:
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
                    unexp = [s for s in sectors if s["explored_pct"] < 60]
                    if unexp:
                        chosen_s = max(unexp, key=lambda s: dist2(s["center"], base_center))
                        target_cell = chosen_s["center"]

                if target_cell:
                    self.last_attack_time = now
                    # Reserve up to 2 close-to-base anti-infantry guards so the base isn't completely empty
                    home_guard_ids: set[int] = set()
                    if stance != "all_in" and len(active_combat) >= 5:
                        guard_cands = sorted(
                            [
                                u
                                for u in active_combat
                                if u.get("type_id") in HOME_GUARD_TYPES
                                and dist2(u["cell"], base_center) <= 18 * 18
                            ],
                            key=lambda u: dist2(u["cell"], base_center),
                        )
                        home_guard_ids = {u["id"] for u in guard_cands[:2]}
                    attackers = [u["id"] for u in active_combat if u["id"] not in home_guard_ids]
                    if attackers:
                        actions.append(
                            {
                                "type": "attack_move",
                                "unit_ids": attackers,
                                "cell": target_cell,
                            }
                        )
            elif (
                not manual_army
                and stance != "defend"
                and active_combat
                and now - self.last_skirmish_time >= 3.5 + random.uniform(0.0, 0.5)
            ):
                # Proactive skirmish: don't let idle combat units stand frozen while building up!
                # Keep dogs at home / scouting rather than feeding them 1-by-1 into enemy tanks/pillboxes.
                idle_combat = [
                    u
                    for u in active_combat
                    if u.get("mission") in IDLE_MISSIONS and u.get("type_id") not in DOG_TYPES
                ]
                if idle_combat and visible_enemies:
                    self.last_skirmish_time = now
                    nearest_e = min(visible_enemies, key=lambda e: dist2(e["cell"], base_center))
                    actions.append(
                        {
                            "type": "attack_move",
                            "unit_ids": [u["id"] for u in idle_combat[:3]],
                            "cell": nearest_e["cell"],
                        }
                    )

        # 8. Superweapons (exponential backoff if firing fails so we don't spam every 5s)
        ready_sw_ids = {sw["type_id"] for sw in superweapons if sw.get("ready")}
        for old_sw in list(self.sw_retry_backoff):
            if old_sw not in ready_sw_ids:
                self.sw_retry_backoff.pop(old_sw, None)
        for sw in superweapons:
            if not sw.get("ready"):
                continue
            sw_id = sw["type_id"]
            cooldown = self.sw_retry_backoff.get(sw_id, 5.0)
            if now - self.last_sw_fire.get(sw_id, 0.0) < cooldown:
                continue
            sw_cell = strategy.get("superweapon_cell")
            if sw_id in DEFENSIVE_BASE_SW:
                # ForceShield: ONLY cast on own base when enemies are actually attacking it!
                if base_threats:
                    sw_cell = base_center
                else:
                    continue
            elif sw_id in SELF_ARMY_SW:
                # IronCurtain: ONLY cast on own combat cluster when fighting enemies!
                if len(active_combat) >= 3 and visible_enemies:
                    sw_cell = active_combat[0]["cell"]
                else:
                    continue
            elif sw_id in SELF_DROP_SW:
                # UnitDelivery / ParaDrop: reinforce near own base (or LLM-specified cell)
                sw_cell = sw_cell or base_center
            elif sw_id in RECON_SW:
                # Recon: reveal unexplored sector if no enemy buildings visible
                if not sw_cell:
                    unexp = [s for s in sectors if s["explored_pct"] < 40]
                    if unexp:
                        sw_cell = max(unexp, key=lambda s: dist2(s["center"], base_center))["center"]
                    elif visible_enemies:
                        sw_cell = visible_enemies[0]["cell"]
            else:
                # Offensive superweapons (Nuke, Lightning Storm, Psychic Dominator, Genetic Mutator, Grad Barrage)
                if not sw_cell and visible_enemies:
                    e_bldgs = [e for e in visible_enemies if e["category"] == "building"]
                    target_e = e_bldgs[0] if e_bldgs else visible_enemies[0]
                    sw_cell = target_e["cell"]
            if sw_cell:
                self.last_sw_fire[sw_id] = now
                self.sw_retry_backoff[sw_id] = min(30.0, self.sw_retry_backoff.get(sw_id, 5.0) * 2.0)
                actions.append(
                    {
                        "type": "fire_superweapon",
                        "type_id": sw_id,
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
    parser.add_argument("--interval", type=float, default=0.25, help="Loop interval seconds")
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
