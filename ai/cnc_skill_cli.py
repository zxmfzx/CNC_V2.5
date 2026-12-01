#!/usr/bin/env python3
"""
CNC_V2.5 LLM Commander Skill CLI.

Designed to be invoked directly by ANY LLM Agent (Antigravity, Claude Code,
Cursor, Codex, etc.) like a standard Skill tool — no OpenAI API key needed!

Examples:
  python ai/cnc_skill_cli.py status
  python ai/cnc_skill_cli.py brief --house Computer1
  python ai/cnc_skill_cli.py strategy --house Computer1 --json '{"stance":"attack","attack_sector":"E5","unit_mix":{"MTNK":8,"FV":4}}'
  python ai/cnc_skill_cli.py order --house Computer1 --json '[{"type":"deploy_mcv"}]'
  python ai/cnc_skill_cli.py executor start --house auto
  python ai/cnc_skill_cli.py executor stop --house auto
"""

from __future__ import annotations

import argparse
import json
import os
import signal
import subprocess
import sys
from pathlib import Path

from cnc_client import (
    AI_DIR,
    RUNTIME_DIR,
    executor_status_path,
    format_battlefield_brief,
    get_chat,
    get_state,
    get_status,
    load_strategy,
    read_events,
    save_strategy,
    send_actions,
    send_chat,
    strategy_path,
    takeover,
)
import cnc_personas


def _pid_file(house: str) -> Path:
    RUNTIME_DIR.mkdir(parents=True, exist_ok=True)
    safe = "".join(c if c.isalnum() or c in "_-" else "_" for c in house)
    return RUNTIME_DIR / f"executor_{safe}.pid"


def _cmd_status(_args):
    print(json.dumps(get_status(), ensure_ascii=False, indent=2))


def _cmd_takeover(args):
    print(json.dumps(takeover(args.house, enabled=not args.release), ensure_ascii=False, indent=2))


def _cmd_state(args):
    print(json.dumps(get_state(args.house), ensure_ascii=False, indent=2))


def _cmd_brief(args):
    state = get_state(args.house)
    if not state.get("ok"):
        print(json.dumps(state, ensure_ascii=False, indent=2))
        sys.exit(1)
    house = state["house"]["name"]
    strat = load_strategy(house)
    print(format_battlefield_brief(state, strat))
    st_path = executor_status_path(house)
    if st_path.exists():
        try:
            ex = json.loads(st_path.read_text(encoding="utf-8"))
            print(f"Executor: pid={ex.get('pid')} cycles={ex.get('cycles')} last={ex.get('last_step')}")
        except Exception:
            pass


def _cmd_strategy(args):
    house = args.house
    if not house:
        st = get_status()
        llm = st.get("llm_houses") or []
        house = llm[0] if llm else "Computer1"
    if args.json:
        patch = json.loads(args.json)
        updated = save_strategy(house, patch)
        print(json.dumps({"ok": True, "house": house, "strategy": updated}, ensure_ascii=False, indent=2))
    else:
        print(json.dumps({"ok": True, "house": house, "strategy": load_strategy(house)}, ensure_ascii=False, indent=2))


def _cmd_order(args):
    raw = json.loads(args.json)
    actions = raw if isinstance(raw, list) else [raw]
    resp = send_actions(actions, args.house)
    print(json.dumps(resp, ensure_ascii=False, indent=2))


def _start_executor(house: str, interval: float) -> int:
    script = AI_DIR / "cnc_tactical_executor.py"
    creationflags = 0
    if os.name == "nt":
        creationflags = subprocess.CREATE_NEW_PROCESS_GROUP | subprocess.DETACHED_PROCESS
    proc = subprocess.Popen(
        [sys.executable, str(script), "--house", house, "--interval", str(interval)],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        creationflags=creationflags,
        cwd=str(AI_DIR),
    )
    _pid_file(house).write_text(str(proc.pid), encoding="utf-8")
    return proc.pid


def _stop_executor(house: str) -> int | None:
    pid_path = _pid_file(house)
    if not pid_path.exists():
        return None
    pid = int(pid_path.read_text(encoding="utf-8").strip())
    try:
        os.kill(pid, signal.SIGTERM)
    except Exception:
        pass
    pid_path.unlink(missing_ok=True)
    return pid


def _cmd_executor(args):
    house = args.house or "auto"
    if args.action == "start":
        pid = _start_executor(house, args.interval)
        print(json.dumps({"ok": True, "action": "started", "house": house, "pid": pid}))
    elif args.action == "stop":
        pid = _stop_executor(house)
        print(json.dumps({"ok": True, "action": "stopped" if pid else "not_running", "house": house, "pid": pid}))


def _cmd_party(args):
    """Detect every LLM AI seat, draw unique persona+playstyle cards, start one executor each."""
    st = get_status()
    if not st.get("ok") or not st.get("in_match"):
        print(json.dumps({"ok": False, "error": st.get("error", "not in a match")}, ensure_ascii=False))
        sys.exit(1)
    houses = list(st.get("llm_houses") or [])
    if args.action == "stop":
        stopped = {h: _stop_executor(h) for h in houses}
        print(json.dumps({"ok": True, "stopped": stopped}, ensure_ascii=False, indent=2))
        return
    if not houses:
        print(json.dumps({"ok": False, "error": "no LLM AI seat in this match (pick 'AI 大模型' in the room)"},
                         ensure_ascii=False))
        sys.exit(1)
    match_key = f"{st.get('map_size')}|{'/'.join(h['name'] + ':' + h['country'] for h in st.get('houses', []))}"
    data = cnc_personas.assign_party(houses, match_key, seed=args.seed, reroll=args.reroll)
    cards = []
    for house in houses:
        c = cnc_personas.card(house)
        if args.action == "start":
            if not strategy_path(house).exists() or args.reroll:
                save_strategy(house, dict(c["strategy_preset"]))
            _stop_executor(house)
            c["executor_pid"] = _start_executor(house, args.interval)
        cards.append({k: c[k] for k in ("house", "persona", "voice", "playstyle", "playstyle_summary",
                                         "tricks", "chat_cooldown_s", "max_chars")}
                     | ({"executor_pid": c["executor_pid"]} if "executor_pid" in c else {}))
    print(json.dumps({"ok": True, "match_key": data["match_key"], "agents_needed": len(houses), "cards": cards},
                     ensure_ascii=False, indent=2))


def _cmd_card(args):
    house = args.house or ((get_status().get("llm_houses") or [None])[0])
    c = cnc_personas.card(house) if house else None
    print(json.dumps(c or {"ok": False, "error": "no card; run `party start` first"}, ensure_ascii=False, indent=2))


def _cmd_chat(args):
    if args.action == "read":
        print(json.dumps(get_chat(args.house, args.since), ensure_ascii=False, indent=2))
    else:
        if not args.text:
            print(json.dumps({"ok": False, "error": "--text required"}))
            sys.exit(1)
        house = args.house or ((get_status().get("llm_houses") or [None])[0])
        c = cnc_personas.card(house) if house else None
        persona = c["persona"] if c else None
        text = args.text[: (c["max_chars"] if c else 40)]
        print(json.dumps(send_chat(text, house, scope=args.scope, persona=persona), ensure_ascii=False, indent=2))


def _cmd_events(args):
    house = args.house or ((get_status().get("llm_houses") or [None])[0])
    print(json.dumps({"house": house, "events": read_events(house, args.since)[-args.limit:]},
                     ensure_ascii=False, indent=2))


def main():
    parser = argparse.ArgumentParser(description="CNC_V2.5 LLM Commander Skill CLI")
    sub = parser.add_subparsers(dest="cmd", required=True)

    sub.add_parser("status", help="Check match status and LLM AI seats").set_defaults(func=_cmd_status)

    p_to = sub.add_parser("takeover", help="Claim or release a computer house")
    p_to.add_argument("house", help="Computer house name, e.g. Computer1")
    p_to.add_argument("--release", action="store_true", help="Release back to stock AI")
    p_to.set_defaults(func=_cmd_takeover)

    p_st = sub.add_parser("state", help="Get raw Fog-of-War JSON battlefield state")
    p_st.add_argument("--house", default=None)
    p_st.set_defaults(func=_cmd_state)

    p_br = sub.add_parser("brief", help="Get compact LLM-optimized Fog-of-War tactical brief")
    p_br.add_argument("--house", default=None)
    p_br.set_defaults(func=_cmd_brief)

    p_str = sub.add_parser("strategy", help="View or update the live strategic directive for the fast executor")
    p_str.add_argument("--house", default=None)
    p_str.add_argument("--json", default=None, help="JSON patch for strategy fields")
    p_str.set_defaults(func=_cmd_strategy)

    p_ord = sub.add_parser("order", help="Issue immediate player-equivalent orders")
    p_ord.add_argument("--house", default=None)
    p_ord.add_argument("--json", required=True, help="JSON object or array of action objects")
    p_ord.set_defaults(func=_cmd_order)

    p_ex = sub.add_parser("executor", help="Start or stop the 0.4s real-time tactical executor")
    p_ex.add_argument("action", choices=["start", "stop"])
    p_ex.add_argument("--house", default="auto")
    p_ex.add_argument("--interval", type=float, default=0.4)
    p_ex.set_defaults(func=_cmd_executor)

    p_pa = sub.add_parser("party", help="Auto-detect all LLM AI seats, draw persona cards, start/stop executors")
    p_pa.add_argument("action", choices=["start", "cards", "stop"])
    p_pa.add_argument("--seed", type=int, default=None)
    p_pa.add_argument("--reroll", action="store_true", help="Redraw cards for this match")
    p_pa.add_argument("--interval", type=float, default=0.4)
    p_pa.set_defaults(func=_cmd_party)

    p_ca = sub.add_parser("card", help="Show this house's persona + playstyle card (how to role-play it)")
    p_ca.add_argument("--house", default=None)
    p_ca.set_defaults(func=_cmd_card)

    p_ch = sub.add_parser("chat", help="Read visible chat or send an in-character chat line")
    p_ch.add_argument("action", choices=["read", "send"])
    p_ch.add_argument("--house", default=None)
    p_ch.add_argument("--since", type=int, default=0)
    p_ch.add_argument("--text", default=None)
    p_ch.add_argument("--scope", choices=["all", "allies"], default="all")
    p_ch.set_defaults(func=_cmd_chat)

    p_ev = sub.add_parser("events", help="Battle events detected by the executor (for in-character reactions)")
    p_ev.add_argument("--house", default=None)
    p_ev.add_argument("--since", type=int, default=0)
    p_ev.add_argument("--limit", type=int, default=20)
    p_ev.set_defaults(func=_cmd_events)

    args = parser.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
