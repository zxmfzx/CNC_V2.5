#!/usr/bin/env python3
"""
CNC_V2.5 Model Context Protocol (MCP) stdio Server (zero external pip dependencies).

Allows any MCP-compatible LLM client (Antigravity, Claude Desktop, Claude Code,
Cursor, etc.) to play Red Alert 2 / Yuri's Revenge against a human player under
strict Fog of War using native tool calls.
"""

from __future__ import annotations

import json
import os
import signal
import subprocess
import sys
from pathlib import Path
from typing import Any

from cnc_client import (
    AI_DIR,
    RUNTIME_DIR,
    format_battlefield_brief,
    get_state,
    get_status,
    load_strategy,
    save_strategy,
    send_actions,
    takeover,
)

TOOLS = [
    {
        "name": "cnc_status",
        "description": "Check whether a CNC_V2.5 match is running, current tick, map size, and which computer houses are assigned to LLM AI.",
        "inputSchema": {"type": "object", "properties": {}, "additionalProperties": False},
    },
    {
        "name": "cnc_get_battlefield",
        "description": "Get a compact Fog-of-War-filtered tactical battlefield brief for the LLM AI house (economy, power, buildings, units, buildable tech tree, revealed ore, 6x6 recon sectors, visible enemies, active strategy).",
        "inputSchema": {
            "type": "object",
            "properties": {
                "house": {"type": "string", "description": "Optional computer house name (defaults to active LLM AI house)."},
                "raw_json": {"type": "boolean", "description": "If true, return full structured JSON instead of text brief."},
            },
            "additionalProperties": False,
        },
    },
    {
        "name": "cnc_set_strategy",
        "description": "Update the high-level strategic directive executed continuously at 0.4s cadence by the real-time tactical executor (stance, build_order, unit_mix, target_harvesters, scout_sectors, attack_sector/attack_cell, defense_cell, superweapon_cell).",
        "inputSchema": {
            "type": "object",
            "properties": {
                "house": {"type": "string"},
                "stance": {"type": "string", "enum": ["boom", "defend", "harass", "attack", "all_in"]},
                "target_harvesters": {"type": "integer", "minimum": 0, "maximum": 10},
                "attack_threshold": {"type": "integer", "minimum": 1, "maximum": 50},
                "auto_power": {"type": "boolean"},
                "auto_scout": {"type": "boolean"},
                "auto_retreat_wounded": {"type": "boolean"},
                "build_order": {"type": "array", "items": {"type": "string"}},
                "unit_mix": {"type": "object", "additionalProperties": {"type": "integer"}},
                "scout_sectors": {"type": "array", "items": {"type": "string"}},
                "attack_sector": {"type": ["string", "null"]},
                "attack_cell": {"type": ["array", "null"], "items": {"type": "integer"}},
                "defense_cell": {"type": ["array", "null"], "items": {"type": "integer"}},
                "superweapon_cell": {"type": ["array", "null"], "items": {"type": "integer"}},
                "notes": {"type": "string"},
            },
            "additionalProperties": True,
        },
    },
    {
        "name": "cnc_issue_orders",
        "description": "Send immediate surgical player-equivalent commands (deploy_mcv, produce, cancel_production, place_building, move, attack_move, attack_target, guard, stop, scatter, deploy, capture, sell_building, repair_building, toggle_power, set_primary, set_rally, fire_superweapon).",
        "inputSchema": {
            "type": "object",
            "properties": {
                "house": {"type": "string"},
                "actions": {"type": "array", "items": {"type": "object"}},
            },
            "required": ["actions"],
            "additionalProperties": False,
        },
    },
    {
        "name": "cnc_takeover_house",
        "description": "Dynamically claim or release a computer house for LLM AI control (disables stock RA2 AI on that house).",
        "inputSchema": {
            "type": "object",
            "properties": {
                "house": {"type": "string"},
                "enabled": {"type": "boolean", "default": True},
            },
            "required": ["house"],
            "additionalProperties": False,
        },
    },
    {
        "name": "cnc_executor_control",
        "description": "Start or stop the background 0.4s real-time tactical executor daemon that carries out your strategy while you think.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "action": {"type": "string", "enum": ["start", "stop"]},
                "house": {"type": "string", "default": "auto"},
            },
            "required": ["action"],
            "additionalProperties": False,
        },
    },
]


def _pid_file(house: str) -> Path:
    RUNTIME_DIR.mkdir(parents=True, exist_ok=True)
    safe = "".join(c if c.isalnum() or c in "_-" else "_" for c in house)
    return RUNTIME_DIR / f"executor_{safe}.pid"


def _call_tool(name: str, args: dict[str, Any]) -> str:
    if name == "cnc_status":
        return json.dumps(get_status(), ensure_ascii=False, indent=2)
    if name == "cnc_get_battlefield":
        state = get_state(args.get("house"))
        if args.get("raw_json") or not state.get("ok"):
            return json.dumps(state, ensure_ascii=False, indent=2)
        house = state["house"]["name"]
        return format_battlefield_brief(state, load_strategy(house))
    if name == "cnc_set_strategy":
        house = args.get("house")
        if not house:
            st = get_status()
            llm = st.get("llm_houses") or []
            house = llm[0] if llm else "Computer1"
        patch = {k: v for k, v in args.items() if k != "house"}
        updated = save_strategy(house, patch)
        return json.dumps({"ok": True, "house": house, "strategy": updated}, ensure_ascii=False, indent=2)
    if name == "cnc_issue_orders":
        resp = send_actions(args.get("actions", []), args.get("house"))
        return json.dumps(resp, ensure_ascii=False, indent=2)
    if name == "cnc_takeover_house":
        resp = takeover(args["house"], args.get("enabled", True))
        return json.dumps(resp, ensure_ascii=False, indent=2)
    if name == "cnc_executor_control":
        house = args.get("house", "auto")
        pid_path = _pid_file(house)
        if args["action"] == "start":
            script = AI_DIR / "cnc_tactical_executor.py"
            flags = (
                subprocess.CREATE_NEW_PROCESS_GROUP | subprocess.DETACHED_PROCESS
                if os.name == "nt"
                else 0
            )
            proc = subprocess.Popen(
                [sys.executable, str(script), "--house", house],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                creationflags=flags,
            )
            pid_path.write_text(str(proc.pid), encoding="utf-8")
            return json.dumps({"ok": True, "action": "started", "house": house, "pid": proc.pid})
        if pid_path.exists():
            pid = int(pid_path.read_text(encoding="utf-8").strip())
            try:
                os.kill(pid, signal.SIGTERM)
            except Exception:
                pass
            pid_path.unlink(missing_ok=True)
            return json.dumps({"ok": True, "action": "stopped", "house": house, "pid": pid})
        return json.dumps({"ok": True, "action": "not_running", "house": house})
    return json.dumps({"ok": False, "error": f"unknown tool: {name}"})


def _send(msg: dict[str, Any]):
    sys.stdout.write(json.dumps(msg, ensure_ascii=False) + "\n")
    sys.stdout.flush()


def main():
    for raw in sys.stdin:
        raw = raw.strip()
        if not raw:
            continue
        try:
            req = json.loads(raw)
        except Exception:
            continue
        req_id = req.get("id")
        method = req.get("method", "")
        params = req.get("params") or {}

        if method == "initialize":
            _send(
                {
                    "jsonrpc": "2.0",
                    "id": req_id,
                    "result": {
                        "protocolVersion": "2024-11-05",
                        "capabilities": {"tools": {}},
                        "serverInfo": {"name": "cnc-v25-commander", "version": "1.0.0"},
                    },
                }
            )
        elif method == "notifications/initialized":
            continue
        elif method == "tools/list":
            _send({"jsonrpc": "2.0", "id": req_id, "result": {"tools": TOOLS}})
        elif method == "tools/call":
            tool_name = params.get("name", "")
            tool_args = params.get("arguments") or {}
            text = _call_tool(tool_name, tool_args)
            _send(
                {
                    "jsonrpc": "2.0",
                    "id": req_id,
                    "result": {"content": [{"type": "text", "text": text}]},
                }
            )
        elif req_id is not None:
            _send(
                {
                    "jsonrpc": "2.0",
                    "id": req_id,
                    "error": {"code": -32601, "message": f"Method not found: {method}"},
                }
            )


if __name__ == "__main__":
    main()
