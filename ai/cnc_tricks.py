#!/usr/bin/env python3
"""CNC_V2.5 human-like tricks ("骚操作") + battle-event detection + persona chatter.

Plugged into the 0.4s tactical executor. Everything here only uses the
Fog-of-War-filtered `/v1/state` brief and ordinary player actions, so it is as
fair as a human player.

Tricks (enabled by the house's playstyle card or `strategy["tricks"]`):
  * sell_dying_buildings - sell a doomed building (<20% HP, enemies adjacent)
  * engineer_steal       - sneak engineers along the map edge, capture a
                           high-value enemy building (tech / factory / yard)
  * feint                - 2 fast units poke the far side while the army hits
  * kite_back            - wounded infantry also fall back (vehicles already do)
  * mono_unit_spam       - one unit type only, for the meme
Events are appended to ai/runtime/events_<house>.jsonl for the LLM brain.
"""

from __future__ import annotations

import random
import time
from typing import Any

from cnc_client import append_event, get_chat, load_memory, send_chat
import cnc_personas

HIGH_VALUE_HINTS = ("TECH", "CNST", "YARD", "WEAP", "ACDM", "SOPS", "AIRC", "RADR", "AIRF")
NOTABLE_THREATS = (
    "ZEP", "APOC", "SREF", "MGTK", "YTNK", "TELE", "YURIPR", "TANY", "BORIS",
    "RV_KITE", "RV_MDISK", "BP_SUP", "NUKEMISL", "GAWEAT", "YAPPET", "YAGNTC",
)


def _dist2(a, b) -> int:
    return (a[0] - b[0]) ** 2 + (a[1] - b[1]) ** 2


def _is_engineer(type_id: str) -> bool:
    return "ENG" in type_id.upper()


class HumanlikeLayer:
    def __init__(self, house: str):
        self.house = house
        self.rng = random.Random(hash(house) ^ time.time_ns())
        self.prev_buildings: dict[int, dict[str, Any]] = {}
        self.prev_harvesters: set[int] = set()
        self.prev_enemy_bldg: dict[int, dict[str, Any]] = {}
        self.last_sell = 0.0
        self.last_feint = 0.0
        self.last_steal = 0.0
        self.last_chat = 0.0
        self.last_base_alarm = 0.0
        self.sw_announced: set[str] = set()
        self.chat_seq = 0
        self.started = False
        self.steal_plan: dict[int, dict[str, Any]] = {}
        self.peak_buildings = 0
        self.mood_reported = ""
        self.used_lines: set[str] = set()
        self.prev_oil_ids: set[int] = set()
        self.first_contact_seen = False
        self.seen_enemy_types: set[str] = set()
        self.army_milestone_reported = 0

    # ------------------------------------------------------------------ chat
    def _say(self, event: str, now: float, strategy: dict[str, Any], force: bool = False,
             scope: str = "all", detail: dict[str, Any] | None = None, log_event: bool = True) -> None:
        card = cnc_personas.card(self.house)
        if log_event:
            ev_payload: dict[str, Any] = {"t": time.time(), "event": event}
            if detail:
                ev_payload.update(detail)
            append_event(self.house, ev_payload)
        if not card or not strategy.get("auto_chat", True):
            return
        # Yield canned fallback lines when the LLM commander is actively chatting itself.
        mem = load_memory(self.house)
        if not force and (time.time() - float(mem.get("llm_last_chat_at") or 0.0)) < 22.0:
            return
        if not force and now - self.last_chat < card["chat_cooldown_s"]:
            return
        if not force and self.rng.random() > card["chat_rate"] * 0.45:
            return
        line = cnc_personas.pick_line(card["persona_id"], event, self.rng, exclude=self.used_lines)
        if not line:
            return
        self.used_lines.add(line)
        self.last_chat = now
        send_chat(line[: card["max_chars"]], self.house, scope=scope, persona=card["persona"])

    def _poll_human_chat(self, now: float, strategy: dict[str, Any]) -> None:
        resp = get_chat(self.house, self.chat_seq)
        if not resp.get("ok"):
            return
        for line in resp.get("lines", []):
            self.chat_seq = max(self.chat_seq, int(line.get("seq", 0)))
            sender_name = str(line.get("name") or "")
            sender_house = str(line.get("house") or "")
            if sender_house == self.house:
                continue
            if line.get("from_llm"):
                # Record other AI chatter so this AI can banter, flame, or back them up!
                append_event(
                    self.house,
                    {
                        "t": time.time(),
                        "event": "ai_said",
                        "from": sender_name or sender_house,
                        "house": sender_house,
                        "scope": line.get("scope", "all"),
                        "text": line.get("text", ""),
                    },
                )
                continue
            append_event(
                self.house,
                {
                    "t": time.time(),
                    "event": "human_said",
                    "from": sender_name,
                    "scope": line.get("scope", "all"),
                    "text": line.get("text", ""),
                },
            )
            text = str(line.get("text", ""))
            card = cnc_personas.card(self.house)
            if card and card["persona_id"] == "fragile" and any(k in text for k in ("加油", "别怕", "没事", "稳住")):
                self._say("comforted", now, strategy, force=True, log_event=False)
            else:
                self._say("human_said", now, strategy, log_event=False)
        self.chat_seq = max(self.chat_seq, int(resp.get("last_seq", self.chat_seq)))

    # ---------------------------------------------------------------- events
    def detect_events(self, state: dict[str, Any], strategy: dict[str, Any], now: float) -> None:
        h = state["house"]
        base = h["base_center"]
        blds = {b["id"]: b for b in state.get("own_buildings", [])}
        harv = {u["id"] for u in state.get("own_units", []) if u.get("is_harvester")}
        combat_cnt = sum(
            1 for u in state.get("own_units", []) if not u.get("is_harvester") and not u.get("is_mcv")
        )
        enemies = state.get("visible_enemies", [])
        e_bldg = {e["id"]: e for e in enemies if e["category"] == "building"}

        if not self.started and blds:
            self.started = True
            self._say("start", now, strategy, force=True)

        # First enemy contact & notable new enemy unit types
        if enemies and not self.first_contact_seen:
            self.first_contact_seen = True
            first_e = enemies[0]
            append_event(
                self.house,
                {
                    "t": time.time(),
                    "event": "first_enemy_contact",
                    "owner": first_e.get("owner"),
                    "type_id": first_e.get("type_id"),
                    "cell": first_e.get("cell"),
                },
            )
        for e in enemies:
            tid = e.get("type_id", "")
            key = f"{e.get('owner')}:{tid}"
            if key not in self.seen_enemy_types and any(tok in tid.upper() for tok in NOTABLE_THREATS):
                self.seen_enemy_types.add(key)
                append_event(
                    self.house,
                    {
                        "t": time.time(),
                        "event": "new_enemy_type_spotted",
                        "owner": e.get("owner"),
                        "type_id": tid,
                        "cell": e.get("cell"),
                    },
                )

        # Army readiness milestones (6 / 12 / 20)
        for ms in (20, 12, 6):
            if combat_cnt >= ms and self.army_milestone_reported < ms:
                self.army_milestone_reported = ms
                append_event(self.house, {"t": time.time(), "event": "army_ready", "count": combat_cnt})
                break

        oil_ids = {i for i, b in blds.items() if b["type_id"] in ("CAOILD", "CAAIRP", "CAHOSP", "CAMACH")}
        if oil_ids - self.prev_oil_ids and self.started:
            self._say("oil_captured", now, strategy)
        self.prev_oil_ids = oil_ids

        own_units = state.get("own_units", [])
        new_smin_cnt = sum(
            1 for u in own_units if u.get("type_id") == "SMIN" and u["id"] not in self.prev_harvesters
        )
        new_yarefn_cnt = sum(
            1 for i, b in blds.items() if b.get("type_id") == "YAREFN" and i not in self.prev_buildings
        )

        # Ignore Yuri Slave Miner packing (YAREFN -> SMIN) and deploying (SMIN -> YAREFN)
        raw_lost_b = [b for i, b in self.prev_buildings.items() if i not in blds]
        lost_b = []
        yarefn_packed_quota = new_smin_cnt
        for b in raw_lost_b:
            if b.get("type_id") == "YAREFN" and yarefn_packed_quota > 0:
                yarefn_packed_quota -= 1
                continue
            lost_b.append(b)
        if lost_b:
            killer = enemies[0].get("owner") if enemies else None
            self._say(
                "own_building_lost",
                now,
                strategy,
                detail={"type_id": lost_b[0]["type_id"], "suspect": killer},
            )
        lost_harv_cnt = max(0, len(self.prev_harvesters - harv) - new_yarefn_cnt)
        if lost_harv_cnt > 0:
            killer = enemies[0].get("owner") if enemies else None
            self._say(
                "harvester_lost",
                now,
                strategy,
                detail={"lost": lost_harv_cnt, "suspect": killer},
            )
        # Enemy building that was low and is now gone while we had eyes nearby.
        for i, e in self.prev_enemy_bldg.items():
            if i not in e_bldg and e["hp"] / max(1, e["max_hp"]) < 0.35:
                self._say(
                    "enemy_building_killed",
                    now,
                    strategy,
                    detail={"type_id": e["type_id"], "owner": e.get("owner")},
                )
                break
        threats = [e for e in enemies if _dist2(e["cell"], base) <= 18 * 18]
        if threats and now - self.last_base_alarm > 25:
            self.last_base_alarm = now
            self._say(
                "own_base_attacked",
                now,
                strategy,
                scope="allies",
                detail={"threats": len(threats), "owner": threats[0].get("owner")},
            )
        for sw in state.get("superweapons", []):
            if sw.get("ready") and sw["type_id"] not in self.sw_announced:
                self.sw_announced.add(sw["type_id"])
                append_event(self.house, {"t": time.time(), "event": "superweapon_ready", "type_id": sw["type_id"]})

        self.peak_buildings = max(self.peak_buildings, len(blds))
        mood = ""
        if self.peak_buildings >= 6 and len(blds) <= self.peak_buildings // 3:
            mood = "losing"
        elif len(e_bldg) == 0 and self.prev_enemy_bldg and len(blds) >= 8:
            mood = ""
        if mood and mood != self.mood_reported:
            self.mood_reported = mood
            self._say(mood, now, strategy, force=True)

        self.prev_buildings = blds
        self.prev_harvesters = harv
        self.prev_enemy_bldg = e_bldg
        self._poll_human_chat(now, strategy)

    # ---------------------------------------------------------------- tricks
    def tricks(self, state: dict[str, Any], strategy: dict[str, Any], now: float,
               combat_units: list[dict[str, Any]]) -> list[dict[str, Any]]:
        card = cnc_personas.card(self.house)
        enabled = set(strategy.get("tricks") or (card["tricks"] if card else []))
        actions: list[dict[str, Any]] = []
        h = state["house"]
        base = h["base_center"]
        enemies = state.get("visible_enemies", [])

        # Everyone sells a doomed building: it is what real players do.
        if strategy.get("sell_dying_buildings", True):
            if now - self.last_sell > 3.0:
                for b in state.get("own_buildings", []):
                    hp = b["hp"] / max(1, b["max_hp"])
                    if hp >= 0.18 or (b.get("is_conyard") and len(state.get("own_buildings", [])) > 1):
                        continue
                    near = [e for e in enemies if _dist2(e["cell"], b["cell"]) <= 7 * 7]
                    if len(near) >= 2:
                        self.last_sell = now
                        actions.append({"type": "sell_building", "building_id": b["id"]})
                        append_event(self.house, {"t": time.time(), "event": "sold_building",
                                                  "type_id": b["type_id"]})
                        break

        if "engineer_steal" in enabled and now - self.last_steal > 6.0:
            self.last_steal = now
            actions += self._engineer_steal(state, strategy, now)

        if "feint" in enabled and now - self.last_feint > 90 and len(combat_units) >= 8:
            fast = sorted(combat_units, key=lambda u: u["max_hp"])[:2]
            sectors = state.get("sectors", [])
            if fast and sectors:
                far = max(sectors, key=lambda s: _dist2(s["center"], base))
                self.last_feint = now
                actions.append({"type": "attack_move", "unit_ids": [u["id"] for u in fast],
                                "cell": far["center"]})
                self._say("feint", now, strategy)

        if "kite_back" in enabled:
            hurt = [u["id"] for u in combat_units
                    if u["category"] == "infantry" and u["hp"] / max(1, u["max_hp"]) < 0.3
                    and _dist2(u["cell"], base) > 100]
            if hurt and self.rng.random() < 0.3:
                actions.append({"type": "move", "unit_ids": hurt[:6], "cell": base})
        return actions

    def _engineer_steal(self, state: dict[str, Any], strategy: dict[str, Any], now: float) -> list[dict[str, Any]]:
        out: list[dict[str, Any]] = []
        engineers = [u for u in state.get("own_units", []) if _is_engineer(u["type_id"])]
        targets = [e for e in state.get("visible_enemies", []) if e["category"] == "building"]
        if not engineers:
            return out
        w, hgt = state.get("map_size", [128, 128])
        base = state["house"]["base_center"]
        if not targets:
            return out
        targets.sort(key=lambda e: (0 if any(k in e["type_id"].upper() for k in HIGH_VALUE_HINTS) else 1,
                                    _dist2(e["cell"], base)))
        target = targets[0]
        for eng in engineers[:2]:
            plan = self.steal_plan.get(eng["id"])
            if plan is None:
                # Detour waypoint: hug the map edge closest to the target.
                tx, ty = target["cell"]
                edges = [(2, ty), (w - 3, ty), (tx, 2), (tx, hgt - 3)]
                wp = min(edges, key=lambda c: _dist2(c, target["cell"]))
                plan = {"stage": "detour", "wp": list(wp), "target": target["id"]}
                self.steal_plan[eng["id"]] = plan
                out.append({"type": "move", "unit_ids": [eng["id"]], "cell": plan["wp"]})
            elif plan["stage"] == "detour" and _dist2(eng["cell"], plan["wp"]) <= 16:
                plan["stage"] = "capture"
                out.append({"type": "capture", "unit_ids": [eng["id"]], "target_id": target["id"]})
                self._say("steal_success", now, strategy)
        return out
