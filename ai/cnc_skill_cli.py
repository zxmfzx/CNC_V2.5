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
import re
import signal
import subprocess
import sys
import time
from pathlib import Path

from cnc_client import (
    AI_DIR,
    RUNTIME_DIR,
    default_strategy,
    events_path,
    executor_status_path,
    format_battlefield_brief,
    format_delta_brief,
    get_chat,
    get_state,
    get_status,
    load_memory,
    load_strategy,
    memory_path,
    read_events,
    save_memory,
    save_strategy,
    send_actions,
    send_chat,
    snapshot_state,
    strategy_path,
    takeover,
)
import cnc_personas


def _parse_json_relaxed(raw: str):
    """Parse strict JSON, with fallback for PowerShell 5.1 quote-stripped payloads
    like `{stance:attack,auto_chat:false,unit_mix:{HTNK:8}}` or `[{type:deploy_mcv}]`."""
    s = raw.strip()
    try:
        return json.loads(s)
    except json.JSONDecodeError:
        pass
    # Quote bare keys: `{stance:` or `,auto_chat:` -> `{"stance":`
    fixed = re.sub(r'([{\[,]\s*)([A-Za-z_][A-Za-z0-9_\-]*)(\s*:)', r'\1"\2"\3', s)
    # Quote bare non-literal string values (including Unicode/Chinese) after `:` or inside `[` `,`
    def _quote_val(m: re.Match) -> str:
        prefix, tok = m.group(1), m.group(2).strip()
        if not tok or tok[0] in ('"', '{', '['):
            return m.group(0)
        if tok in ("true", "false", "null") or re.fullmatch(r"-?\d+(\.\d+)?", tok):
            return prefix + tok
        return f'{prefix}{json.dumps(tok, ensure_ascii=False)}'
    fixed = re.sub(r'([:\[,]\s*)([^:\[\]{},"][^,\[\]{}"]*)', _quote_val, fixed)
    return json.loads(fixed)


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
    patch = {}
    if getattr(args, "file", None):
        patch.update(json.loads(Path(args.file).read_text(encoding="utf-8")))
    if args.json:
        patch.update(_parse_json_relaxed(args.json))
    if getattr(args, "stance", None):
        patch["stance"] = args.stance
    if getattr(args, "auto_chat", None) is not None:
        patch["auto_chat"] = args.auto_chat == "true"
    if getattr(args, "target_harvesters", None) is not None:
        patch["target_harvesters"] = args.target_harvesters
    if getattr(args, "attack_sector", None):
        patch["attack_sector"] = args.attack_sector
    if patch:
        updated = save_strategy(house, patch)
        print(json.dumps({"ok": True, "house": house, "strategy": updated}, ensure_ascii=False, indent=2))
    else:
        print(json.dumps({"ok": True, "house": house, "strategy": load_strategy(house)}, ensure_ascii=False, indent=2))


def _cmd_order(args):
    raw_txt = Path(args.file).read_text(encoding="utf-8") if getattr(args, "file", None) else args.json
    if not raw_txt:
        print(json.dumps({"ok": False, "error": "--json or --file required"}))
        sys.exit(1)
    raw = _parse_json_relaxed(raw_txt)
    actions = raw if isinstance(raw, list) else [raw]
    resp = send_actions(actions, args.house)
    print(json.dumps(resp, ensure_ascii=False, indent=2))


def _start_executor(house: str, interval: float) -> int:
    script = AI_DIR / "cnc_tactical_executor.py"
    cmd = [sys.executable, str(script), "--house", house, "--interval", str(interval)]
    if os.name == "nt":
        breakaway = getattr(subprocess, "CREATE_BREAKAWAY_FROM_JOB", 0x01000000)
        flags_try = [
            subprocess.CREATE_NEW_PROCESS_GROUP | subprocess.DETACHED_PROCESS | breakaway,
            subprocess.CREATE_NEW_PROCESS_GROUP | subprocess.DETACHED_PROCESS,
        ]
        proc = None
        for flags in flags_try:
            try:
                proc = subprocess.Popen(
                    cmd,
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL,
                    creationflags=flags,
                    cwd=str(AI_DIR),
                )
                break
            except OSError:
                continue
        if proc is None:
            proc = subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, cwd=str(AI_DIR))
    else:
        proc = subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, cwd=str(AI_DIR))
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


def _party_watch(interval: float) -> None:
    """Persistent 0.5s watcher: detects every new match at tick 0, rerolls fresh
    personas, and keeps all tactical executors alive inside this process tree."""
    RUNTIME_DIR.mkdir(parents=True, exist_ok=True)
    ready_file = RUNTIME_DIR / "watcher_new_match.json"
    if ready_file.exists():
        ready_file.unlink()

    def _mkey(st: dict) -> str:
        return f"{st.get('map_size')}|{'/'.join(h['name'] + ':' + h['country'] for h in st.get('houses', []))}"

    def _stop_all(procs: dict[str, subprocess.Popen]) -> None:
        for p in list(procs.values()):
            if p.poll() is None:
                try:
                    p.terminate()
                    p.wait(timeout=2)
                except Exception:
                    try:
                        p.kill()
                    except Exception:
                        pass
        procs.clear()

    init_st = get_status()
    prev_tick = int(init_st.get("tick", 0)) if init_st.get("ok") and init_st.get("in_match") else 0
    prev_key = _mkey(init_st) if init_st.get("ok") and init_st.get("in_match") else ""
    saw_reset = not (init_st.get("ok") and init_st.get("in_match") and prev_tick > 2000)
    print(f"[party watch] Armed! initial in_match={init_st.get('in_match')} tick={prev_tick} waiting_for_restart={not saw_reset}", flush=True)

    procs: dict[str, subprocess.Popen] = {}
    active_match_id = None
    ended_streak = 0
    try:
        while True:
            time.sleep(0.5)
            st = get_status()
            if not st.get("ok"):
                # Transient HTTP timeout/glitch: never kill live executors immediately!
                ended_streak += 1
                if procs and ended_streak >= 12:
                    print("[party watch] Bridge unreachable for 6s -> stopping executors and re-arming.", flush=True)
                    _stop_all(procs)
                    active_match_id = None
                    saw_reset = True
                    prev_tick = 0
                continue
            if not st.get("in_match"):
                ended_streak += 1
                if procs and ended_streak >= 4:
                    print("[party watch] Match ended -> stopping executors and re-arming.", flush=True)
                    _stop_all(procs)
                    active_match_id = None
                if ended_streak >= 4:
                    saw_reset = True
                    prev_tick = 0
                continue
            ended_streak = 0
            tick = int(st.get("tick", 0))
            mkey = _mkey(st)
            llm_houses = list(st.get("llm_houses") or [])
            if tick < prev_tick or (prev_key and mkey != prev_key):
                if procs:
                    _stop_all(procs)
                    active_match_id = None
                saw_reset = True
            prev_tick = tick
            prev_key = mkey
            if not saw_reset or not llm_houses:
                continue
            alive_llms = [h["name"] for h in st.get("houses", []) if h.get("is_llm_ai") and not h.get("defeated")]
            if not alive_llms:
                continue
            if active_match_id is None:
                cnc_personas.assign_party(llm_houses, mkey, reroll=True)
                cards = []
                for h in llm_houses:
                    c = cnc_personas.card(h)
                    if not c:
                        continue
                    strat = default_strategy()
                    strat.update(c.get("strategy_preset", {}))
                    strat["tricks"] = list(c.get("tricks", []))
                    save_strategy(h, strat)
                    ep = events_path(h)
                    if ep.exists():
                        ep.unlink()
                    mp = memory_path(h)
                    if mp.exists():
                        mp.unlink()
                    p = subprocess.Popen(
                        [sys.executable, str(AI_DIR / "cnc_tactical_executor.py"), "--house", h, "--interval", str(interval)],
                        cwd=str(AI_DIR),
                        env=os.environ.copy(),
                    )
                    procs[h] = p
                    cards.append({k: c[k] for k in ("house", "persona", "voice", "playstyle", "playstyle_summary", "tricks", "chat_cooldown_s", "max_chars")} | {"executor_pid": p.pid})
                active_match_id = f"{mkey}@{int(time.time())}"
                payload = {"ok": True, "started_at": time.time(), "start_tick": tick, "match_key": mkey, "houses": st.get("houses", []), "llm_houses": llm_houses, "cards": cards}
                ready_file.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
                print(f"[party watch] LAUNCHED {len(cards)} executors at tick={tick}: {[(c['house'], c['persona'], c['playstyle']) for c in cards]}", flush=True)
            else:
                for h in llm_houses:
                    p = procs.get(h)
                    if p is not None and p.poll() is not None:
                        procs[h] = subprocess.Popen(
                            [sys.executable, str(AI_DIR / "cnc_tactical_executor.py"), "--house", h, "--interval", str(interval)],
                            cwd=str(AI_DIR),
                            env=os.environ.copy(),
                        )
    except KeyboardInterrupt:
        pass
    finally:
        _stop_all(procs)


def _party_next(interval: float, no_executors: bool = False, from_watcher: bool = False) -> None:
    """One-shot match waiter for agent harnesses: blocks until a fresh match with active LLM AI
    seats begins, prints the launch payload as JSON, and exits 0 so the parent agent wakes up
    automatically to spawn sub-agents.
    When `from_watcher=True`, pairs with a persistent `party watch` daemon so executors launch
    at tick=0 with ZERO delay while this command waits for `watcher_new_match.json`."""
    RUNTIME_DIR.mkdir(parents=True, exist_ok=True)
    ready_file = RUNTIME_DIR / "watcher_new_match.json"

    if from_watcher:
        init_started = 0.0
        if ready_file.exists():
            try:
                old_data = json.loads(ready_file.read_text(encoding="utf-8"))
                init_started = float(old_data.get("started_at") or 0.0)
            except Exception:
                init_started = 0.0
        while True:
            if ready_file.exists():
                try:
                    data = json.loads(ready_file.read_text(encoding="utf-8"))
                    if float(data.get("started_at") or 0.0) > init_started and data.get("cards"):
                        print(json.dumps(data, ensure_ascii=False, indent=2), flush=True)
                        return
                except Exception:
                    pass
            time.sleep(0.3)

    def _mkey(st: dict) -> str:
        return f"{st.get('map_size')}|{'/'.join(h['name'] + ':' + h['country'] for h in st.get('houses', []))}"

    init_st = get_status()
    in_old_match = bool(init_st.get("ok") and init_st.get("in_match"))
    prev_tick = int(init_st.get("tick", 0)) if in_old_match else 0
    prev_key = _mkey(init_st) if in_old_match else ""
    init_alive = [
        h["name"] for h in init_st.get("houses", []) if h.get("is_llm_ai") and not h.get("defeated")
    ] if in_old_match else []
    # If already inside an old/late/finished match, wait until it resets to a fresh match
    saw_reset = not (in_old_match and (prev_tick > 1500 or not init_alive))

    while True:
        st = get_status()
        if not st.get("ok") or not st.get("in_match"):
            saw_reset = True
            prev_tick = 0
            time.sleep(0.5)
            continue
        tick = int(st.get("tick", 0))
        mkey = _mkey(st)
        llm_houses = list(st.get("llm_houses") or [])
        if tick < prev_tick or (prev_key and mkey != prev_key):
            saw_reset = True
        prev_tick = tick
        prev_key = mkey
        alive_llms = [h["name"] for h in st.get("houses", []) if h.get("is_llm_ai") and not h.get("defeated")]
        if saw_reset and llm_houses and alive_llms:
            cnc_personas.assign_party(llm_houses, mkey, reroll=True)
            cards = []
            for h in llm_houses:
                c = cnc_personas.card(h)
                if not c:
                    continue
                strat = default_strategy()
                strat.update(c.get("strategy_preset", {}))
                strat["tricks"] = list(c.get("tricks", []))
                save_strategy(h, strat)
                ep = events_path(h)
                if ep.exists():
                    ep.unlink()
                mp = memory_path(h)
                if mp.exists():
                    mp.unlink()
                _stop_executor(h)
                pid = None if no_executors else _start_executor(h, interval)
                cards.append(
                    {k: c[k] for k in ("house", "persona", "voice", "playstyle", "playstyle_summary", "tricks", "chat_cooldown_s", "max_chars")}
                    | ({"executor_pid": pid} if pid is not None else {})
                )
            payload = {
                "ok": True,
                "started_at": time.time(),
                "start_tick": tick,
                "match_key": mkey,
                "agents_needed": len(cards),
                "houses": st.get("houses", []),
                "llm_houses": llm_houses,
                "cards": cards,
            }
            ready_file.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
            print(json.dumps(payload, ensure_ascii=False, indent=2), flush=True)
            return
        time.sleep(0.5)


def _party_run(interval: float) -> None:
    """Foreground supervisor for current match's reflex executors (safe inside Windows Job Objects).
    Runs all LLM seats' `cnc_tactical_executor.py` in-tree, auto-restarts on crash, and exits cleanly
    when the match ends or all LLM seats are defeated."""
    st = get_status()
    if not st.get("ok") or not st.get("in_match"):
        print("[party run] Not in a match; exiting.", flush=True)
        return
    llm_houses = list(st.get("llm_houses") or [])
    if not llm_houses:
        print("[party run] No LLM seats in current match; exiting.", flush=True)
        return

    procs: dict[str, subprocess.Popen] = {}

    def _spawn(h: str) -> subprocess.Popen:
        _stop_executor(h)
        p = subprocess.Popen(
            [sys.executable, str(AI_DIR / "cnc_tactical_executor.py"), "--house", h, "--interval", str(interval)],
            cwd=str(AI_DIR),
            env=os.environ.copy(),
        )
        _pid_file(h).write_text(str(p.pid), encoding="utf-8")
        return p

    def _cleanup() -> None:
        for h, p in list(procs.items()):
            if p.poll() is None:
                try:
                    p.terminate()
                    p.wait(timeout=2)
                except Exception:
                    try:
                        p.kill()
                    except Exception:
                        pass
            _pid_file(h).unlink(missing_ok=True)
        procs.clear()

    try:
        for h in llm_houses:
            procs[h] = _spawn(h)
        print(f"[party run] Supervising {len(procs)} executors: { {h: p.pid for h, p in procs.items()} }", flush=True)
        err_streak = 0
        ended_streak = 0
        dead_streak = 0
        while True:
            time.sleep(1.0)
            cur = get_status()
            if not cur.get("ok"):
                err_streak += 1
                if err_streak >= 10:
                    print("[party run] Bridge unreachable for 10s; stopping executors.", flush=True)
                    break
                continue
            err_streak = 0
            if not cur.get("in_match"):
                ended_streak += 1
                if ended_streak >= 4:
                    print("[party run] Match ended; stopping executors.", flush=True)
                    break
                continue
            ended_streak = 0
            houses_list = cur.get("houses") or []
            if not houses_list:
                continue
            alive = [x["name"] for x in houses_list if x.get("is_llm_ai") and not x.get("defeated")]
            if not alive:
                dead_streak += 1
                if dead_streak >= 5:
                    print("[party run] All LLM seats confirmed defeated (5s); stopping executors.", flush=True)
                    break
                continue
            dead_streak = 0
            for h in alive:
                p = procs.get(h)
                if p is None or p.poll() is not None:
                    print(f"[party run] Restarting crashed executor for {h}...", flush=True)
                    procs[h] = _spawn(h)
    except KeyboardInterrupt:
        pass
    finally:
        _cleanup()


def _cmd_party(args):
    """Detect every LLM AI seat, draw unique persona+playstyle cards, start/stop/watch/next/run executors."""
    if args.action == "watch":
        _party_watch(args.interval)
        return
    if args.action == "next":
        _party_next(
            args.interval,
            no_executors=bool(getattr(args, "no_executors", False)),
            from_watcher=bool(getattr(args, "from_watcher", False)),
        )
        return
    if args.action == "run":
        _party_run(args.interval)
        return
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


HIGH_SALIENCE_EVENTS = {
    "own_base_attacked",
    "harvester_lost",
    "own_building_lost",
    "first_enemy_contact",
    "new_enemy_type_spotted",
    "enemy_building_killed",
    "superweapon_ready",
    "oil_captured",
    "army_ready",
}


def _cmd_wait(args):
    """Event-driven wakeup: block until a high-salience event / chat arrives or timeout elapses,
    then print a unified Delta Brief + New Events + Recent Chat + Own Squad IDs."""
    house = args.house or ((get_status().get("llm_houses") or [None])[0])
    if not house:
        print(json.dumps({"ok": False, "error": "no LLM AI seat available"}))
        sys.exit(1)

    mem = load_memory(house)
    deadline = time.monotonic() + (0.0 if args.immediate else max(0.0, float(args.timeout)))
    wake_reason = "immediate" if args.immediate else "timeout"
    new_events: list[dict] = []

    while True:
        st = get_status()
        if not st.get("ok") or not st.get("in_match"):
            print(json.dumps({"ok": False, "match_ended": True, "reason": st.get("error", "not in match")}, ensure_ascii=False))
            return

        # Poll chat directly too so even without executor delay we wake in <0.4s on human/AI messages
        chat_resp = get_chat(house, int(mem.get("chat_seq") or 0))
        fresh_chat = []
        if chat_resp.get("ok"):
            for line in chat_resp.get("lines", []):
                mem["chat_seq"] = max(int(mem.get("chat_seq") or 0), int(line.get("seq", 0)))
                mem.setdefault("recent_chat", []).append(line)
                if str(line.get("house") or "") != house:
                    fresh_chat.append(line)
            mem["chat_seq"] = max(int(mem.get("chat_seq") or 0), int(chat_resp.get("last_seq", 0)))
            mem["recent_chat"] = mem.get("recent_chat", [])[-12:]

        ev_idx = int(mem.get("event_index") or 0)
        evs = read_events(house, ev_idx)
        if evs:
            mem["event_index"] = int(evs[-1]["index"]) + 1
            new_events.extend(evs)

        salient = [e for e in new_events if e.get("event") in HIGH_SALIENCE_EVENTS]
        if fresh_chat:
            sender = fresh_chat[-1].get("name") or fresh_chat[-1].get("house") or "?"
            tag = "ai_chat" if fresh_chat[-1].get("from_llm") else "human_chat"
            wake_reason = f"{tag}:{sender}"
            break
        if salient:
            wake_reason = str(salient[-1].get("event"))
            break
        if time.monotonic() >= deadline:
            break
        time.sleep(0.4)

    # Update grudge scores from losses/attacks
    grudges = mem.setdefault("grudges", {})
    for ev in new_events:
        etype = ev.get("event")
        who = ev.get("suspect") or ev.get("owner")
        if who and etype in ("harvester_lost", "own_building_lost", "own_base_attacked"):
            grudges[who] = int(grudges.get(who, 0)) + (2 if etype == "harvester_lost" else 1)

    state = get_state(house)
    if not state.get("ok"):
        print(json.dumps(state, ensure_ascii=False, indent=2))
        sys.exit(1)

    strat = load_strategy(house)
    out = format_delta_brief(state, strat, mem, new_events, wake_reason=wake_reason)
    mem["last_snapshot"] = snapshot_state(state)
    save_memory(house, mem)
    print(out)


def _cmd_act(args):
    """Atomic single-call turn action: record plan/reasoning + update strategy + issue surgical orders + chat."""
    house = args.house or ((get_status().get("llm_houses") or [None])[0])
    if not house:
        print(json.dumps({"ok": False, "error": "no LLM AI seat available"}))
        sys.exit(1)

    raw_txt = Path(args.file).read_text(encoding="utf-8") if getattr(args, "file", None) else args.json
    if not raw_txt:
        print(json.dumps({"ok": False, "error": "--json or --file required"}))
        sys.exit(1)
    payload = _parse_json_relaxed(raw_txt)
    if not isinstance(payload, dict):
        print(json.dumps({"ok": False, "error": "act payload must be a JSON object"}))
        sys.exit(1)

    now = time.time()
    mem = load_memory(house)
    receipt: dict = {"ok": True, "house": house}

    # 1. Save LLM's own reasoning & next_goal into rolling memory
    if payload.get("reasoning") or payload.get("next_goal"):
        mem["last_plan"] = {
            "reasoning": str(payload.get("reasoning") or ""),
            "next_goal": str(payload.get("next_goal") or ""),
            "updated_at": now,
        }
        receipt["plan_saved"] = True

    # 2. Update strategy & refresh llm_last_seen heartbeat so executor stays in autonomous reflex mode
    strat_patch = dict(payload.get("strategy") or {})
    strat_patch["llm_last_seen"] = now
    strat_patch.setdefault("control_mode", "autonomous")
    save_strategy(house, strat_patch)
    receipt["strategy_updated"] = list(strat_patch.keys())

    # 3. Execute immediate surgical orders if provided
    orders = payload.get("orders")
    if orders:
        actions = orders if isinstance(orders, list) else [orders]
        resp = send_actions(actions, house)
        receipt["orders_sent"] = len(actions)
        receipt["orders_ok"] = resp.get("ok", False)
        if not resp.get("ok"):
            receipt["orders_error"] = resp.get("error")

    # 4. Send 1-2 punchy in-character chat messages if provided
    chat_field = payload.get("chat")
    if chat_field:
        card = cnc_personas.card(house)
        persona = card["persona"] if card else None
        max_chars = int(card["max_chars"]) if card else 40
        msgs = chat_field if isinstance(chat_field, list) else [chat_field]
        sent_chat = []
        for m in msgs[:2]:
            if isinstance(m, str):
                text, scope = m, "all"
            elif isinstance(m, dict):
                text = str(m.get("text") or "")
                scope = str(m.get("scope") or "all")
            else:
                continue
            text = text.strip()[:max_chars]
            if not text:
                continue
            c_resp = send_chat(text, house, scope=scope, persona=persona)
            sent_chat.append({"text": text, "scope": scope, "ok": c_resp.get("ok", False)})
            mem["llm_last_chat_at"] = now
        receipt["chat_sent"] = sent_chat

    save_memory(house, mem)
    print(json.dumps(receipt, ensure_ascii=False, indent=2))
    if getattr(args, "wait", None) is not None:
        wait_args = argparse.Namespace(house=house, timeout=float(args.wait), immediate=False)
        print("", flush=True)
        _cmd_wait(wait_args)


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
    p_str.add_argument("--json", default=None, help="JSON patch for strategy fields (relaxed quoting supported)")
    p_str.add_argument("--file", default=None, help="Read JSON patch from file")
    p_str.add_argument("--stance", choices=["boom", "defend", "harass", "attack", "all_in"], default=None)
    p_str.add_argument("--auto-chat", choices=["true", "false"], default=None)
    p_str.add_argument("--target-harvesters", type=int, default=None)
    p_str.add_argument("--attack-sector", default=None)
    p_str.set_defaults(func=_cmd_strategy)

    p_ord = sub.add_parser("order", help="Issue immediate player-equivalent orders")
    p_ord.add_argument("--house", default=None)
    p_ord.add_argument("--json", default=None, help="JSON object or array of action objects")
    p_ord.add_argument("--file", default=None, help="Read action JSON from file")
    p_ord.set_defaults(func=_cmd_order)

    p_ex = sub.add_parser("executor", help="Start or stop the 0.25s real-time tactical executor")
    p_ex.add_argument("action", choices=["start", "stop"])
    p_ex.add_argument("--house", default="auto")
    p_ex.add_argument("--interval", type=float, default=0.25)
    p_ex.set_defaults(func=_cmd_executor)

    p_pa = sub.add_parser("party", help="Auto-detect all LLM AI seats, draw persona cards, start/stop/watch/next/run executors")
    p_pa.add_argument("action", choices=["start", "cards", "stop", "watch", "next", "run"])
    p_pa.add_argument("--seed", type=int, default=None)
    p_pa.add_argument("--reroll", action="store_true", help="Redraw cards for this match")
    p_pa.add_argument("--no-executors", action="store_true", help="For `party next`: draw cards & wake coordinator without spawning detached executors (pair with `party run` daemon)")
    p_pa.add_argument("--from-watcher", action="store_true", help="For `party next`: pair with persistent `party watch` daemon for zero-delay tick=0 start")
    p_pa.add_argument("--interval", type=float, default=0.25)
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

    p_wa = sub.add_parser("wait", help="Event-driven wakeup: wait for salient event/chat or timeout and print Delta Brief")
    p_wa.add_argument("--house", default=None)
    p_wa.add_argument("--timeout", type=float, default=8.0, help="Max seconds to wait before waking (default 8s)")
    p_wa.add_argument("--immediate", action="store_true", help="Skip waiting and print Delta Brief immediately")
    p_wa.set_defaults(func=_cmd_wait)

    p_ac = sub.add_parser("act", help="Atomic turn action: save plan + update strategy + issue orders + send chat in 1 call")
    p_ac.add_argument("--house", default=None)
    p_ac.add_argument("--json", default=None, help="Unified JSON action object (relaxed quoting supported)")
    p_ac.add_argument("--file", default=None, help="Read unified JSON action object from file")
    p_ac.add_argument("--wait", type=float, default=None, help="Immediately wait up to N seconds for next salient event & print Delta Brief")
    p_ac.set_defaults(func=_cmd_act)

    args = parser.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
