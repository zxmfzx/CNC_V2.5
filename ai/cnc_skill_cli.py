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
    get_state,
    get_status,
    load_strategy,
    save_strategy,
    send_actions,
    takeover,
)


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


def _cmd_executor(args):
    house = args.house or "auto"
    pid_path = _pid_file(house)
    if args.action == "start":
        script = AI_DIR / "cnc_tactical_executor.py"
        creationflags = 0
        if os.name == "nt":
            creationflags = subprocess.CREATE_NEW_PROCESS_GROUP | subprocess.DETACHED_PROCESS
        proc = subprocess.Popen(
            [sys.executable, str(script), "--house", house, "--interval", str(args.interval)],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            creationflags=creationflags,
        )
        pid_path.write_text(str(proc.pid), encoding="utf-8")
        print(json.dumps({"ok": True, "action": "started", "house": house, "pid": proc.pid}))
    elif args.action == "stop":
        if not pid_path.exists():
            print(json.dumps({"ok": True, "action": "not_running", "house": house}))
            return
        pid = int(pid_path.read_text(encoding="utf-8").strip())
        try:
            os.kill(pid, signal.SIGTERM)
        except Exception:
            pass
        pid_path.unlink(missing_ok=True)
        print(json.dumps({"ok": True, "action": "stopped", "house": house, "pid": pid}))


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

    args = parser.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
