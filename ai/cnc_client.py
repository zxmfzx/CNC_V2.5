#!/usr/bin/env python3
"""Lightweight zero-dependency HTTP client for the CNC_V2.5 LLM AI Bridge."""

from __future__ import annotations

import json
import os
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any

DEFAULT_HOST = os.environ.get("CNC_AI_BRIDGE_HOST", "127.0.0.1")
DEFAULT_PORT = int(os.environ.get("CNC_AI_BRIDGE_PORT", "27250"))
AI_DIR = Path(__file__).resolve().parent
RUNTIME_DIR = AI_DIR / "runtime"


def bridge_url(path: str, host: str = DEFAULT_HOST, port: int = DEFAULT_PORT) -> str:
    return f"http://{host}:{port}{path}"


def _request(
    method: str,
    path: str,
    payload: dict[str, Any] | None = None,
    timeout: float = 2.0,
) -> dict[str, Any]:
    url = bridge_url(path)
    data = json.dumps(payload).encode("utf-8") if payload is not None else None
    headers = {"Content-Type": "application/json"} if data is not None else {}
    req = urllib.request.Request(url, data=data, headers=headers, method=method)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        body = exc.read().decode("utf-8", errors="replace")
        try:
            return json.loads(body)
        except Exception:
            return {"ok": False, "error": f"HTTP {exc.code}: {body}"}
    except Exception as exc:
        return {"ok": False, "error": f"Bridge unreachable ({url}): {exc}"}


def get_status() -> dict[str, Any]:
    return _request("GET", "/v1/status")


def get_state(house: str | None = None) -> dict[str, Any]:
    q = f"?house={urllib.parse.quote(house)}" if house else ""
    return _request("GET", f"/v1/state{q}")


def takeover(house: str, enabled: bool = True) -> dict[str, Any]:
    return _request("POST", "/v1/takeover", {"house": house, "enabled": enabled})


def send_actions(actions: list[dict[str, Any]], house: str | None = None) -> dict[str, Any]:
    body: dict[str, Any] = {"actions": actions}
    if house:
        body["house"] = house
    return _request("POST", "/v1/actions", body)


def get_chat(house: str | None = None, since: int = 0) -> dict[str, Any]:
    q = {"since": str(since)}
    if house:
        q["house"] = house
    return _request("GET", "/v1/chat?" + urllib.parse.urlencode(q))


def send_chat(text: str, house: str | None = None, scope: str = "all",
              persona: str | None = None) -> dict[str, Any]:
    body: dict[str, Any] = {"text": text, "scope": scope}
    if house:
        body["house"] = house
    if persona:
        body["persona"] = persona
    return _request("POST", "/v1/chat", body)


def events_path(house: str) -> Path:
    RUNTIME_DIR.mkdir(parents=True, exist_ok=True)
    safe = "".join(c if c.isalnum() or c in "_-" else "_" for c in house)
    return RUNTIME_DIR / f"events_{safe}.jsonl"


def append_event(house: str, event: dict[str, Any]) -> None:
    try:
        with events_path(house).open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(event, ensure_ascii=False) + "\n")
    except Exception:
        pass


def read_events(house: str, since_index: int = 0) -> list[dict[str, Any]]:
    p = events_path(house)
    if not p.exists():
        return []
    out = []
    for i, line in enumerate(p.read_text(encoding="utf-8").splitlines()):
        if i < since_index or not line.strip():
            continue
        try:
            ev = json.loads(line)
            ev["index"] = i
            out.append(ev)
        except Exception:
            pass
    return out


def strategy_path(house: str) -> Path:
    RUNTIME_DIR.mkdir(parents=True, exist_ok=True)
    safe = "".join(c if c.isalnum() or c in "_-" else "_" for c in house)
    return RUNTIME_DIR / f"strategy_{safe}.json"


def memory_path(house: str) -> Path:
    RUNTIME_DIR.mkdir(parents=True, exist_ok=True)
    safe = "".join(c if c.isalnum() or c in "_-" else "_" for c in house)
    return RUNTIME_DIR / f"memory_{safe}.json"


def load_memory(house: str) -> dict[str, Any]:
    p = memory_path(house)
    if p.exists():
        try:
            return json.loads(p.read_text(encoding="utf-8"))
        except Exception:
            pass
    return {
        "event_index": 0,
        "chat_seq": 0,
        "last_snapshot": None,
        "last_plan": {},
        "grudges": {},
        "recent_chat": [],
        "llm_last_chat_at": 0.0,
    }


def save_memory(house: str, mem: dict[str, Any]) -> None:
    memory_path(house).write_text(
        json.dumps(mem, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )


def executor_status_path(house: str) -> Path:
    RUNTIME_DIR.mkdir(parents=True, exist_ok=True)
    safe = "".join(c if c.isalnum() or c in "_-" else "_" for c in house)
    return RUNTIME_DIR / f"executor_{safe}.json"


def load_strategy(house: str) -> dict[str, Any]:
    p = strategy_path(house)
    if p.exists():
        try:
            return json.loads(p.read_text(encoding="utf-8"))
        except Exception:
            pass
    return default_strategy()


def save_strategy(house: str, strategy: dict[str, Any]) -> dict[str, Any]:
    merged = default_strategy()
    merged.update(strategy)
    strategy_path(house).write_text(
        json.dumps(merged, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    return merged


def default_strategy() -> dict[str, Any]:
    return {
        "control_mode": "autonomous",  # autonomous (LLM drives next step) | hybrid (legacy fallback)
        "manual_army": False,  # When True, executor does NOT run fixed-threshold blob attack waves
        "llm_last_seen": 0.0,  # Epoch timestamp of last LLM `act` / `strategy` update
        "stance": "boom",  # boom | defend | harass | attack | all_in
        "auto_power": True,
        "auto_scout": True,
        "auto_retreat_wounded": True,
        "target_harvesters": 2,
        "attack_threshold": 6,
        "reserve_credits_for_buildings": 0,
        "build_order": [],  # Ordered list of building type_ids to reach
        "unit_mix": {},  # Target counts per unit type_id, e.g. {"MTNK": 6, "FV": 3, "E1": 6}
        "scout_sectors": [],  # Preferred sectors like ["B5", "E2"]
        "attack_sector": None,  # Sector id like "E5"
        "attack_cell": None,  # Explicit [rx, ry]
        "defense_cell": None,  # Rally/defense point [rx, ry]
        "superweapon_cell": None,  # Explicit [rx, ry]
        "notes": "Autonomous LLM commander: decide each next step from live delta brief.",
    }


def snapshot_state(state: dict[str, Any]) -> dict[str, Any]:
    h = state.get("house") or {}
    b_counts: dict[str, int] = {}
    for b in state.get("own_buildings", []):
        tid = b["type_id"]
        b_counts[tid] = b_counts.get(tid, 0) + 1
    u_counts: dict[str, int] = {}
    harv = 0
    for u in state.get("own_units", []):
        tid = u["type_id"]
        u_counts[tid] = u_counts.get(tid, 0) + 1
        if u.get("is_harvester"):
            harv += 1
    e_types: dict[str, list[str]] = {}
    for e in state.get("visible_enemies", []):
        own = e.get("owner", "?")
        e_types.setdefault(own, [])
        if e["type_id"] not in e_types[own]:
            e_types[own].append(e["type_id"])
    return {
        "tick": int(state.get("tick", 0)),
        "credits": int(h.get("credits", 0)),
        "harvesters": harv,
        "buildings": b_counts,
        "units": u_counts,
        "enemy_types": e_types,
    }


def compute_delta(prev: dict[str, Any] | None, cur: dict[str, Any]) -> list[str]:
    if not prev:
        return ["First turn of match (no previous snapshot yet)."]
    lines: list[str] = []
    dt_s = max(0, (cur["tick"] - prev.get("tick", 0)) // 30)
    d_cred = cur["credits"] - prev.get("credits", 0)
    d_harv = cur["harvesters"] - prev.get("harvesters", 0)
    lines.append(
        f"Elapsed: +{dt_s}s | Credits: {'+' if d_cred >= 0 else ''}${d_cred} | Harvesters: {'+' if d_harv >= 0 else ''}{d_harv}"
    )

    prev_b = prev.get("buildings") or {}
    b_diffs = []
    for k in sorted(set(prev_b) | set(cur["buildings"])):
        d = cur["buildings"].get(k, 0) - prev_b.get(k, 0)
        if d:
            b_diffs.append(f"{'+' if d > 0 else ''}{d} {k}")
    if b_diffs:
        lines.append("Buildings Δ: " + ", ".join(b_diffs))

    prev_u = prev.get("units") or {}
    u_diffs = []
    for k in sorted(set(prev_u) | set(cur["units"])):
        d = cur["units"].get(k, 0) - prev_u.get(k, 0)
        if d:
            u_diffs.append(f"{'+' if d > 0 else ''}{d} {k}")
    if u_diffs:
        lines.append("Units Δ: " + ", ".join(u_diffs))

    prev_e = prev.get("enemy_types") or {}
    new_threats = []
    for own, types in cur["enemy_types"].items():
        seen = set(prev_e.get(own, []))
        fresh = [t for t in types if t not in seen]
        if fresh:
            new_threats.append(f"{own} revealed {', '.join(fresh)}")
    if new_threats:
        lines.append("NEW ENEMY INTEL: " + "; ".join(new_threats))
    return lines


def format_delta_brief(
    state: dict[str, Any],
    strategy: dict[str, Any] | None,
    memory: dict[str, Any],
    new_events: list[dict[str, Any]],
    wake_reason: str = "timeout",
) -> str:
    cur_snap = snapshot_state(state)
    delta_lines = compute_delta(memory.get("last_snapshot"), cur_snap)
    out = [f"=== TURN WAKEUP ({wake_reason}) ==="]
    out.extend(delta_lines)

    if new_events:
        ev_strs = []
        for ev in new_events[-10:]:
            etype = ev.get("event", "?")
            detail = {k: v for k, v in ev.items() if k not in ("t", "event", "index")}
            ev_strs.append(f"{etype}({json.dumps(detail, ensure_ascii=False)})" if detail else etype)
        out.append("New Events: " + " | ".join(ev_strs))

    recent_chat = memory.get("recent_chat") or []
    if recent_chat:
        out.append("Recent Chat (latest 8):")
        for c in recent_chat[-8:]:
            tag = "[AI]" if c.get("from_llm") else "[HUMAN]"
            scope = c.get("scope", "all")
            out.append(f"  - {tag} {c.get('name', '?')} ({scope}): {c.get('text', '')}")

    grudges = memory.get("grudges") or {}
    if grudges:
        top_g = sorted(grudges.items(), key=lambda kv: -kv[1])[:4]
        out.append("Grudges: " + ", ".join(f"{k}={v}" for k, v in top_g))

    last_plan = memory.get("last_plan") or {}
    if last_plan:
        out.append(
            f"Your Previous Plan: goal={last_plan.get('next_goal', '-')} | reasoning={last_plan.get('reasoning', '-')}"
        )

    out.append("")
    out.append(format_battlefield_brief(state, strategy))

    # Append actionable own combat unit IDs grouped by type so LLM can issue surgical squad orders!
    by_type: dict[str, list[dict[str, Any]]] = {}
    for u in state.get("own_units", []):
        if u.get("is_harvester") or u.get("is_mcv"):
            continue
        by_type.setdefault(u["type_id"], []).append(u)
    if by_type:
        out.append("Own Actionable Squads (for surgical `orders`):")
        for tid, items in sorted(by_type.items()):
            ids = [u["id"] for u in items[:10]]
            cx = sum(u["cell"][0] for u in items) // len(items)
            cy = sum(u["cell"][1] for u in items) // len(items)
            more = f"+{len(items) - 10} more" if len(items) > 10 else ""
            out.append(f"  - {tid} x{len(items)} @[{cx},{cy}] ids={ids}{more}")
    return "\n".join(out)


def format_battlefield_brief(state: dict[str, Any], strategy: dict[str, Any] | None = None) -> str:
    """Produce a compact, high-signal tactical report optimized for LLM reasoning."""
    if not state.get("ok"):
        return f"ERROR: {state.get('error', 'unknown')}"

    h = state["house"]
    tick = state["tick"]
    secs = tick // 30
    mm, ss = divmod(secs, 60)

    # Summarize own buildings & units by type
    b_counts: dict[str, int] = {}
    for b in state.get("own_buildings", []):
        k = f"{b['type_id']}({b['name']})"
        b_counts[k] = b_counts.get(k, 0) + 1

    u_counts: dict[str, int] = {}
    u_idle = 0
    harvesters = 0
    mcvs = 0
    for u in state.get("own_units", []):
        k = f"{u['type_id']}({u['name']})"
        u_counts[k] = u_counts.get(k, 0) + 1
        if u.get("is_harvester"):
            harvesters += 1
        if u.get("is_mcv"):
            mcvs += 1
        if u.get("mission") in (
            "Guard",
            "AreaGuard",
            "Sleep",
            "None",
            "MissionId(0)",
            "MissionId(5)",
            "MissionId(11)",
        ):
            u_idle += 1

    # Summarize visible enemies (STRICTLY FOG-OF-WAR FILTERED)
    e_by_owner: dict[str, dict[str, int]] = {}
    e_positions: list[str] = []
    for e in state.get("visible_enemies", []):
        own = e["owner"]
        e_by_owner.setdefault(own, {})
        k = f"{e['type_id']}({e['category']})"
        e_by_owner[own][k] = e_by_owner[own].get(k, 0) + 1
        if len(e_positions) < 12:
            hp_pct = int(100 * e["hp"] / max(1, e["max_hp"]))
            e_positions.append(
                f"#{e['id']} {e['type_id']}@{e['cell']}({hp_pct}%)"
            )

    neutral_tech_lines = [
        f"#{n['id']} {n['type_id']}({n['name']})@{n['cell']}"
        for n in state.get("visible_neutral_tech", [])[:8]
    ]

    # Build compact 6x6 sector map
    sectors = state.get("sectors", [])
    explored_avg = (
        sum(s["explored_pct"] for s in sectors) // max(1, len(sectors))
        if sectors
        else 0
    )
    hot_sectors = [
        f"{s['id']}@{s['center']}(exp={s['explored_pct']}%,own={s['own_units']}+{s['own_buildings']}B,en={s['visible_enemies']},ore={s['visible_ore']})"
        for s in sectors
        if s["visible_enemies"] > 0 or s["own_buildings"] > 0 or s["visible_ore"] >= 4
    ]
    unexplored = [
        f"{s['id']}@{s['center']}({s['explored_pct']}%)"
        for s in sorted(sectors, key=lambda x: x["explored_pct"])[:6]
        if s["explored_pct"] < 50
    ]

    buildable_by_cat: dict[str, list[str]] = {}
    for item in state.get("buildable", []):
        cat = item["category"]
        buildable_by_cat.setdefault(cat, []).append(f"{item['type_id']}({item['cost']})")

    lines = [
        f"=== CNC_V2.5 TACTICAL BRIEF [{mm:02d}:{ss:02d} | tick={tick}] ===",
        f"House: {h['name']} | Country: {h['country']} | LLM_Controlled: {h['is_llm_ai']} | Map: {state['map_size']} | Fog: STRICT",
        f"Economy: ${h['credits']} | Power: {h['power_generated']}/{h['power_drained']} ({'LOW POWER!' if h['is_low_power'] else 'OK'}) | Base: {h['base_center']} | Harvesters: {harvesters} | MCVs: {mcvs}",
        f"Own Buildings ({len(state.get('own_buildings', []))}): "
        + (", ".join(f"{k}x{v}" for k, v in sorted(b_counts.items())) or "NONE"),
        f"Own Units ({len(state.get('own_units', []))}, idle={u_idle}): "
        + (", ".join(f"{k}x{v}" for k, v in sorted(u_counts.items())) or "NONE"),
        f"Queues: "
        + (", ".join(f"{q['type_id']}[{q['state']}]" for q in state.get("queues", [])) or "empty")
        + (
            " | READY_TO_PLACE: "
            + ", ".join(r["type_id"] for r in state.get("ready_buildings", []))
            if state.get("ready_buildings")
            else ""
        ),
        f"Superweapons: "
        + (
            ", ".join(
                f"{sw['type_id']}({'READY' if sw['ready'] else str(sw['remaining_ticks']) + 't'})"
                for sw in state.get("superweapons", [])
            )
            or "none"
        ),
        f"Visible Enemies (Fog-of-War): {len(state.get('visible_enemies', []))} spotted",
    ]
    if neutral_tech_lines:
        lines.append("Neutral Tech (Capturable): " + "; ".join(neutral_tech_lines))
    if e_by_owner:
        for own, counts in e_by_owner.items():
            lines.append(
                f"  - {own}: " + ", ".join(f"{k}x{v}" for k, v in sorted(counts.items()))
            )
        lines.append("  - Samples: " + "; ".join(e_positions))
    else:
        lines.append("  - None currently in sight (send scouts into unexplored sectors!)")

    lines.append(
        f"Map Recon ({explored_avg}% explored) | Key Sectors: "
        + (", ".join(hot_sectors[:10]) or "none")
    )
    if unexplored:
        lines.append("  - Unexplored Frontiers: " + ", ".join(unexplored))

    lines.append("Buildable Now:")
    for cat, items in buildable_by_cat.items():
        lines.append(f"  - {cat}: {', '.join(items[:14])}")

    if strategy:
        lines.append(
            f"Active Strategy: stance={strategy.get('stance')}, target_harv={strategy.get('target_harvesters')}, "
            f"attack_threshold={strategy.get('attack_threshold')}, build_order={strategy.get('build_order')}, "
            f"unit_mix={strategy.get('unit_mix')}, attack_sector={strategy.get('attack_sector')}, notes={strategy.get('notes')}"
        )

    return "\n".join(lines)
