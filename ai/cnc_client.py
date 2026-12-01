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
        "notes": "Default opening: expand economy, scout fog-of-war, build balanced force.",
    }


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
