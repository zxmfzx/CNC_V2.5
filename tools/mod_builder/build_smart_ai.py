#!/usr/bin/env python3
"""
Build `dist/CNC_V2.5/Mods/Mod_SmartAI` (CNC_V2.5 Fair Skill-Tiered AI & Per-Match Random Personalities).

Design principles:
- ZERO economic or stat cheating (`MultiplayerAICM=0,0,0`, all Easy/Normal/Difficult
  unit multipliers locked to 1.0).
- Difficulty tiers (`Easy / Normal / Hard`) differentiate AI purely like human skill
  levels (Rookie / Regular / Pro): harvester saturation, APM/team pacing, scouting
  accuracy, squad assembly discipline, reactive counter-builds, harvester hunting,
  power/tech sniping, oil-derrick capture, base-defense reserves, and tactical micro.
- 6 hidden per-match random personalities (`[AIPersonalities]` + `[CommanderFeedback]
  AutoRandom=yes`): Rusher, Guerrilla, Steamroller, AirDominance, TurtleTech, Balanced.
  Covers all 5 factions (Allied, Soviet, Yuri, Baku Pact, Scrin) seamlessly whether
  faction expansion mods are enabled or disabled.
"""

from __future__ import annotations

import shutil
from pathlib import Path

ROOT = Path(r"d:\Project\CNC_V2.5")
OUT_DIR = ROOT / "dist" / "CNC_V2.5" / "Mods" / "Mod_SmartAI"


def mask_gte(count: int) -> str:
    """Build RA2/YR 64-hex-char comparison mask for `value >= count` (op=3)."""
    return int(count).to_bytes(4, "little").hex() + (3).to_bytes(4, "little").hex() + ("0" * 48)


MASK_GTE_1 = mask_gte(1)
MASK_GTE_2 = mask_gte(2)
MASK_GTE_3 = mask_gte(3)
MASK_ANY = "0" * 64


def trigger_line(
    tid: str,
    name: str,
    team1: str,
    owner: str,
    tech: int,
    cond: int,
    obj: str,
    mask: str,
    w_init: int,
    w_min: int,
    w_max: int,
    side: int,
    easy: int,
    med: int,
    hard: int,
    team2: str = "<none>",
) -> str:
    return (
        f"{tid}={name},{team1},{owner},{tech},{cond},{obj},{mask},"
        f"{w_init:.6f},{w_min:.6f},{w_max:.6f},1,0,{side},0,{team2},{easy},{med},{hard}"
    )


def team_block(
    tid: str,
    name: str,
    script: str,
    tf: str,
    priority: int = 12,
    max_cnt: int = 2,
    is_base_defense: bool = False,
    full: bool = False,
    aggressive: bool = True,
    avoid_threats: bool = False,
) -> str:
    yn = lambda b: "yes" if b else "no"
    return (
        f"[{tid}]\n"
        f"Name={name}\n"
        f"VeteranLevel=1\n"
        f"MindControlDecision=0\n"
        f"Loadable=no\n"
        f"Full={yn(full)}\n"
        f"Annoyance=no\n"
        f"GuardSlower=no\n"
        f"Recruiter=no\n"
        f"Autocreate=yes\n"
        f"Prebuild=no\n"
        f"Reinforce=no\n"
        f"Droppod=no\n"
        f"UseTransportOrigin=no\n"
        f"Whiner=no\n"
        f"LooseRecruit=no\n"
        f"Aggressive={yn(aggressive)}\n"
        f"Suicide=no\n"
        f"Priority={priority}\n"
        f"Max={max_cnt}\n"
        f"TechLevel=0\n"
        f"Group=-1\n"
        f"OnTransOnly=no\n"
        f"AvoidThreats={yn(avoid_threats)}\n"
        f"IonImmune=no\n"
        f"TransportsReturnOnUnload=no\n"
        f"AreTeamMembersRecruitable=no\n"
        f"IsBaseDefense={yn(is_base_defense)}\n"
        f"OnlyTargetHouseEnemy=no\n"
        f"Script={script}\n"
        f"TaskForce={tf}\n"
    )


def build() -> None:
    if OUT_DIR.exists():
        shutil.rmtree(OUT_DIR)
    OUT_DIR.mkdir(parents=True, exist_ok=True)

    # 1. mod.ini
    (OUT_DIR / "mod.ini").write_text(
        "[Mod]\n"
        "Name=Mod_SmartAI (Fair Skill AI & Random Personalities)\n"
        "Version=1.0\n"
        "Author=CNC_V2.5\n"
        "About=Zero-cheat skill-tiered Skirmish AI (Rookie/Regular/Pro) with 6 hidden per-match random commander personalities, reactive counters, and Pro tactical micro across all 5 factions.\n"
        "Terms=GPL-3.0 Open Source.\n"
        "\n"
        "[Extensions]\n"
        "Ares=yes\n",
        encoding="utf-8",
    )

    # Trigger role groups across all 5 factions (unknown trigger IDs when a faction mod
    # is unchecked are safely stored/ignored by PersonalityDef without warnings).
    rush_trgs = [
        "SA_AL_RUSH", "SA_SV_RUSH", "SA_YR_RUSH",
        "BP_TRG_RUSH", "SC_TRG_RUSH",
    ]
    guerrilla_trgs = [
        "SA_AL_HARV", "SA_AL_SNIPE", "SA_AL_HERO", "SA_AL_OIL",
        "SA_SV_HARV", "SA_SV_SNIPE", "SA_SV_HERO", "SA_SV_OIL",
        "SA_YR_HARV", "SA_YR_SNIPE", "SA_YR_HERO", "SA_YR_OIL",
        "BP_TRG_HARV", "BP_TRG_SNIPE", "BP_TRG_HERO", "BP_TRG_OIL",
        "SC_TRG_HARV", "SC_TRG_SNIPE", "SC_TRG_OIL",
    ]
    steamroller_trgs = [
        "SA_AL_STEAM", "SA_AL_ARMOR",
        "SA_SV_STEAM", "SA_SV_ARMOR",
        "SA_YR_STEAM", "SA_YR_ARMOR",
        "BP_TRG_ARMOR", "BP_TRG_STEAM",
        "SC_TRG_GROUND", "SC_TRG_STEAM",
    ]
    air_trgs = [
        "SA_AL_AIR_JJ", "SA_AM_AIR_JJ", "SA_AL_AIR_ORCA", "SA_AM_AIR_ORCA", "SA_AL_AIR_BEAG",
        "SA_SV_AIR_ZEP", "SA_SV_AIR_SCHP",
        "SA_YR_AIR_DISK",
        "BP_TRG_AA",
        "SC_TRG_AIR", "SC_TRG_FLEET",
    ]
    turtle_trgs = [
        "SA_AL_GUARD", "SA_AL_SIEGE",
        "SA_SV_GUARD", "SA_SV_SIEGE",
        "SA_YR_GUARD", "SA_YR_SIEGE",
        "BP_TRG_GUARD", "BP_TRG_SIEGE",
        "SC_TRG_GUARD", "SC_TRG_SIEGE",
    ]
    counter_trgs = [
        "SA_AL_AA_COUNTER", "SA_AL_AA_AM", "SA_AL_AA_ZEP", "SA_AL_AA_DISK", "SA_AL_AA_JJ",
        "SA_AL_AT_COUNTER", "SA_AL_ANTI_SUPER",
        "SA_SV_AA_COUNTER", "SA_SV_AA_AM", "SA_SV_AA_ZEP", "SA_SV_AA_DISK", "SA_SV_AA_JJ",
        "SA_SV_AT_COUNTER", "SA_SV_ANTI_SUPER",
        "SA_YR_AA_COUNTER", "SA_YR_AA_AM", "SA_YR_AA_ZEP", "SA_YR_AA_DISK", "SA_YR_AA_JJ",
        "SA_YR_AT_COUNTER", "SA_YR_ANTI_SUPER",
        "BP_TRG_AA", "BP_TRG_AA_AM", "BP_TRG_AA_ZEP", "BP_TRG_AA_DISK", "BP_TRG_AA_JJ",
        "SC_TRG_AA", "SC_TRG_AA_AM", "SC_TRG_AA_ZEP", "SC_TRG_AA_DISK", "SC_TRG_AA_JJ",
    ]

    def fmt_weights(boost: list[str], boost_pct: int, damp: list[str], damp_pct: int) -> str:
        lines = []
        seen = set()
        for t in boost:
            if t not in seen:
                lines.append(f"TriggerWeight.{t}={boost_pct}")
                seen.add(t)
        for t in damp:
            if t not in seen:
                lines.append(f"TriggerWeight.{t}={damp_pct}")
                seen.add(t)
        return "\n".join(lines)

    # 2. rules_ext.ini (zero-cheat skill tiers + 6 hidden per-match random personalities)
    rules_ext = f"""
; ============================================================================
; Mod_SmartAI - Fair Skill-Tiered AI & 6 Per-Match Random Personalities
; Zero economic cheating; difficulty scales purely by macro/micro/tactics.
; ============================================================================

[SA_RULES_HEADER]
; Guard section so no real section is first in an included file under Ares

[CommanderFeedback]
Enabled=no
Personalities=yes
AutoRandom=yes
TacticalMicro=yes

[General]
; ZERO economic cheat across all 3 difficulties (Hard, Normal, Easy)
MultiplayerAICM=0,0,0
; Skill-based APM & squad formation cadence (Hard, Normal, Easy)
TeamDelays=680,1300,2600
; Target switch & threat awareness latency
AIHateDelays=20,45,90
; Economy saturation purely through honest mining (harvesters per refinery)
HarvestersPerRefinery=3,2,1
AISlaveMinerNumber=4,2,1
; Multi-front squad capacity & base defense discipline
TotalAITeamCap=35,22,12
MinimumAIDefensiveTeams=2,1,0
MaximumAIDefensiveTeams=4,2,1
; Gather full coordinated teams (Pro) vs trickle attack (Rookie)
FillEarliestTeamProbability=95,65,25
; Defensive superweapon reaction (Iron Curtain / Force Shield)
AISuperDefenseProbability=85,40,10
; Keep wall ring percent at 0 (retail default): Westwood's AI_BuildWalls (0x0050C346)
; returns -1 for any custom Side >= 3 without a ConcreteWalls entry, turning wall
; rings into 20-turret spam and blocking harvesters.
AIPickWallDefensePercent=0,0,0
; Rapid infantry/siege deploy reflexes
AIAutoDeployFrameDelay=15,45,120

[AI]
; Enemy composition read accuracy: Hard +/-5%, Normal +/-25%, Easy +/-70%
AIForcePredictionFudge=5,25,70
ComputerBaseDefenseResponse=4
PowerEmergency=80%
RefineryLimit=5
BarracksLimit=2
WarLimit=3
HelipadLimit=3

; Lock ALL unit stat multipliers to 1.0 (100% fair, zero stat cheating).
; NOTE: Westwood's handicap sections are named from the human campaign perspective,
; so in Skirmish AI `HouseDifficulty::Hard` reads `[Easy]` (row 0), `Normal` reads
; `[Normal]` (row 1), and `HouseDifficulty::Easy` reads `[Difficult]` (row 2)!
[Easy]
Groundspeed=1.0
Airspeed=1.0
BuildTime=1.0
Armor=1.0
ROF=1.0
Cost=1.0
RepairDelay=.01
BuildDelay=.01
BuildSlowdown=yes
DestroyWalls=no
ContentScan=yes

[Normal]
Groundspeed=1.0
Airspeed=1.0
BuildTime=1.0
Armor=1.0
ROF=1.0
Cost=1.0
RepairDelay=.02
BuildDelay=.03
BuildSlowdown=yes
DestroyWalls=no
ContentScan=yes

[Difficult]
Groundspeed=1.0
Airspeed=1.0
BuildTime=1.0
Armor=1.0
ROF=1.0
Cost=1.0
RepairDelay=.05
BuildDelay=.08
BuildSlowdown=yes
DestroyWalls=no
ContentScan=yes

; ============================================================================
; 6 Hidden Per-Match Random Commander Personalities (All 5 Factions)
; ============================================================================

[AIPersonalities]
0=SA_Rusher
1=SA_Guerrilla
2=SA_Steamroller
3=SA_AirDominance
4=SA_TurtleTech
5=SA_Balanced

[SA_Rusher]
TeamDelayPercent=72
TriggerRatio=100
{fmt_weights(rush_trgs, 340, turtle_trgs + steamroller_trgs, 45)}

[SA_Guerrilla]
TeamDelayPercent=85
TriggerRatio=100
{fmt_weights(guerrilla_trgs, 340, steamroller_trgs, 55)}

[SA_Steamroller]
TeamDelayPercent=115
TriggerRatio=100
{fmt_weights(steamroller_trgs, 340, rush_trgs, 45)}

[SA_AirDominance]
TeamDelayPercent=90
TriggerRatio=100
{fmt_weights(air_trgs, 360, rush_trgs, 50)}

[SA_TurtleTech]
TeamDelayPercent=105
TriggerRatio=100
{fmt_weights(turtle_trgs, 320, rush_trgs, 40)}

[SA_Balanced]
TeamDelayPercent=92
TriggerRatio=100
{fmt_weights(counter_trgs, 300, [], 100)}
"""
    (OUT_DIR / "rules_ext.ini").write_text(rules_ext.strip() + "\n", encoding="utf-8")

    # 3. ai_ext.ini (Scripts + TaskForces + TeamTypes + Skill-Tiered Triggers for Allied/Soviet/Yuri)
    task_forces = [
        # --- Allied (Side 1) ---
        ("SA_TF_AL_ROOKIE", "Allied Rookie Patrol", [(4, "E1"), (2, "MTNK")]),
        ("SA_TF_AL_RUSH", "Allied Early Blitz", [(6, "E1"), (3, "GGI"), (3, "FV")]),
        ("SA_TF_AL_OIL", "Allied Oil Capture", [(1, "ENGINEER"), (2, "ADOG")]),
        ("SA_TF_AL_GUARD", "Allied Base Defense", [(3, "MTNK"), (3, "FV"), (3, "GGI")]),
        ("SA_TF_AL_HARV", "Allied Harvester Hunters", [(4, "FV"), (3, "MTNK")]),
        ("SA_TF_AL_SNIPE", "Allied Power Snipers", [(4, "MGTK"), (3, "FV")]),
        ("SA_TF_AL_AA", "Allied Anti-Air Taskforce", [(5, "FV"), (4, "GGI")]),
        ("SA_TF_AL_AT", "Allied Anti-Armor Force", [(4, "SREF"), (4, "MTNK")]),
        ("SA_TF_AL_ARMOR", "Allied Armored Column", [(6, "MTNK"), (3, "SREF"), (2, "FV")]),
        ("SA_TF_AL_SIEGE", "Allied Prism Mirage Siege", [(5, "SREF"), (4, "MGTK"), (2, "BFRT")]),
        ("SA_TF_AL_STEAM_A", "Allied Steamroller Spear", [(6, "MTNK"), (4, "SREF"), (2, "BFRT")]),
        ("SA_TF_AL_STEAM_B", "Allied Steamroller Escort", [(4, "FV"), (3, "MGTK")]),
        ("SA_TF_AL_AIR_JJ", "Allied Rocketeer Wing", [(7, "JUMPJET")]),
        ("SA_TF_AL_AIR_ORCA", "Allied Harrier Wing", [(4, "ORCA")]),
        ("SA_TF_AL_AIR_BEAG", "Korean Black Eagle Wing", [(4, "BEAG")]),
        ("SA_TF_AL_HERO", "Allied Commando Strike", [(1, "TANY"), (3, "CLEG"), (3, "FV")]),
        # --- Soviet (Side 2) ---
        ("SA_TF_SV_ROOKIE", "Soviet Rookie Patrol", [(5, "E2"), (2, "HTNK")]),
        ("SA_TF_SV_RUSH", "Soviet Early Blitz", [(8, "E2"), (3, "HTNK"), (2, "HTK")]),
        ("SA_TF_SV_OIL", "Soviet Oil Capture", [(1, "ENGINEER"), (2, "DOG")]),
        ("SA_TF_SV_GUARD", "Soviet Base Defense", [(4, "HTNK"), (3, "HTK"), (4, "FLAKT")]),
        ("SA_TF_SV_HARV", "Soviet Harvester Hunters", [(4, "HTNK"), (3, "HTK")]),
        ("SA_TF_SV_SNIPE", "Soviet Power Snipers", [(3, "V3"), (3, "HTNK"), (2, "HTK")]),
        ("SA_TF_SV_AA", "Soviet Flak Counter", [(5, "HTK"), (6, "FLAKT")]),
        ("SA_TF_SV_AT", "Soviet Heavy Counter", [(4, "APOC"), (3, "HTNK")]),
        ("SA_TF_SV_ARMOR", "Soviet Rhino Division", [(7, "HTNK"), (3, "HTK")]),
        ("SA_TF_SV_SIEGE", "Soviet V3 Apoc Siege", [(4, "V3"), (3, "APOC"), (3, "HTK")]),
        ("SA_TF_SV_STEAM_A", "Soviet Red Tide Spear", [(5, "APOC"), (5, "HTNK")]),
        ("SA_TF_SV_STEAM_B", "Soviet Red Tide Escort", [(4, "HTK"), (2, "V3")]),
        ("SA_TF_SV_AIR_ZEP", "Soviet Kirov Armada", [(3, "ZEP")]),
        ("SA_TF_SV_AIR_SCHP", "Soviet Siege Chopper Wing", [(5, "SCHP")]),
        ("SA_TF_SV_HERO", "Soviet Boris Commando", [(1, "BORIS"), (4, "SHK"), (2, "HTK")]),
        # --- Yuri (Side 3) ---
        ("SA_TF_YR_ROOKIE", "Yuri Rookie Patrol", [(5, "INIT"), (2, "LTNK")]),
        ("SA_TF_YR_RUSH", "Yuri Early Blitz", [(6, "INIT"), (4, "BRUTE"), (3, "LTNK")]),
        ("SA_TF_YR_OIL", "Yuri Oil Capture", [(1, "YENGINEER"), (2, "INIT")]),
        ("SA_TF_YR_GUARD", "Yuri Base Defense", [(4, "YTNK"), (3, "LTNK"), (3, "BRUTE")]),
        ("SA_TF_YR_HARV", "Yuri Harvester Hunters", [(4, "LTNK"), (4, "YTNK")]),
        ("SA_TF_YR_SNIPE", "Yuri Magnetron Snipers", [(4, "TELE"), (3, "YTNK")]),
        ("SA_TF_YR_AA", "Yuri Gattling Counter", [(6, "YTNK")]),
        ("SA_TF_YR_AT", "Yuri Psychic Counter", [(3, "MIND"), (4, "LTNK"), (3, "YTNK")]),
        ("SA_TF_YR_ARMOR", "Yuri Lasher Division", [(6, "LTNK"), (4, "YTNK")]),
        ("SA_TF_YR_SIEGE", "Yuri Magnetron Siege", [(4, "TELE"), (3, "MIND"), (3, "YTNK")]),
        ("SA_TF_YR_STEAM_A", "Yuri Overlord Spear", [(3, "MIND"), (5, "LTNK"), (3, "TELE")]),
        ("SA_TF_YR_STEAM_B", "Yuri Overlord Escort", [(5, "YTNK"), (4, "BRUTE")]),
        ("SA_TF_YR_AIR_DISK", "Yuri Floating Disc Wing", [(4, "DISK")]),
        ("SA_TF_YR_HERO", "Yuri Psychic Strike", [(3, "YURI"), (4, "VIRUS"), (3, "YTNK")]),
    ]

    scripts_ini = """
[SA_SCR_FRONT]
Name=SmartAI Frontal Assault
0=0,1
1=0,2
2=11,11

[SA_SCR_GATHER_PUSH]
Name=SmartAI Gather and Coordinated Push
0=54,0
1=53,0
2=0,5
3=0,2
4=0,1
5=11,11

[SA_SCR_HARV_HUNT]
Name=SmartAI Harvester Hunter
0=54,0
1=0,3
2=49,0
3=0,9
4=0,1

[SA_SCR_POWER_SNIPE]
Name=SmartAI Power Plant Snipe
0=54,0
1=53,0
2=0,9
3=49,0
4=0,6
5=0,1

[SA_SCR_TECH_SNIPE]
Name=SmartAI Factory and Tech Snipe
0=54,0
1=53,0
2=0,6
3=49,0
4=0,2
5=0,1

[SA_SCR_OIL_CAP]
Name=SmartAI Neutral Oil Derrick Capture
0=46,131143
1=0,6
2=0,1

[SA_SCR_BASE_GUARD]
Name=SmartAI Mobile Base Guard
0=58,1
1=5,10
2=11,11

[SA_SCR_AIR_STRIKE]
Name=SmartAI Air Superiority Strike
0=54,0
1=0,9
2=0,6
3=0,3
4=0,1
"""

    team_specs = [
        # Allied teams
        ("SA_TM_AL_ROOKIE", "Allied Rookie Patrol", "SA_SCR_FRONT", "SA_TF_AL_ROOKIE", 8, 2, False, False, True, False),
        ("SA_TM_AL_RUSH", "Allied Early Blitz", "SA_SCR_FRONT", "SA_TF_AL_RUSH", 16, 2, False, False, True, False),
        ("SA_TM_AL_OIL", "Allied Oil Capture", "SA_SCR_OIL_CAP", "SA_TF_AL_OIL", 22, 1, False, False, False, True),
        ("SA_TM_AL_GUARD", "Allied Base Guard", "SA_SCR_BASE_GUARD", "SA_TF_AL_GUARD", 18, 3, True, False, True, False),
        ("SA_TM_AL_HARV", "Allied Harvester Hunt", "SA_SCR_HARV_HUNT", "SA_TF_AL_HARV", 18, 2, False, True, True, True),
        ("SA_TM_AL_SNIPE", "Allied Power Snipe", "SA_SCR_POWER_SNIPE", "SA_TF_AL_SNIPE", 18, 2, False, True, True, True),
        ("SA_TM_AL_AA", "Allied Anti-Air Counter", "SA_SCR_GATHER_PUSH", "SA_TF_AL_AA", 22, 2, False, False, True, False),
        ("SA_TM_AL_AT", "Allied Anti-Armor Counter", "SA_SCR_GATHER_PUSH", "SA_TF_AL_AT", 22, 2, False, True, True, False),
        ("SA_TM_AL_ARMOR", "Allied Armored Push", "SA_SCR_GATHER_PUSH", "SA_TF_AL_ARMOR", 15, 2, False, True, True, False),
        ("SA_TM_AL_SIEGE", "Allied Prism Siege", "SA_SCR_TECH_SNIPE", "SA_TF_AL_SIEGE", 20, 2, False, True, True, False),
        ("SA_TM_AL_STEAM_A", "Allied Steamroller A", "SA_SCR_GATHER_PUSH", "SA_TF_AL_STEAM_A", 24, 2, False, True, True, False),
        ("SA_TM_AL_STEAM_B", "Allied Steamroller B", "SA_SCR_GATHER_PUSH", "SA_TF_AL_STEAM_B", 24, 2, False, False, True, False),
        ("SA_TM_AL_AIR_JJ", "Allied Rocketeer Wing", "SA_SCR_AIR_STRIKE", "SA_TF_AL_AIR_JJ", 18, 2, False, True, True, True),
        ("SA_TM_AL_AIR_ORCA", "Allied Harrier Wing", "SA_SCR_AIR_STRIKE", "SA_TF_AL_AIR_ORCA", 18, 2, False, False, True, False),
        ("SA_TM_AL_AIR_BEAG", "Korean Black Eagle Wing", "SA_SCR_AIR_STRIKE", "SA_TF_AL_AIR_BEAG", 18, 2, False, False, True, False),
        ("SA_TM_AL_HERO", "Allied Commando Raid", "SA_SCR_TECH_SNIPE", "SA_TF_AL_HERO", 20, 1, False, True, True, True),
        # Soviet teams
        ("SA_TM_SV_ROOKIE", "Soviet Rookie Patrol", "SA_SCR_FRONT", "SA_TF_SV_ROOKIE", 8, 2, False, False, True, False),
        ("SA_TM_SV_RUSH", "Soviet Early Blitz", "SA_SCR_FRONT", "SA_TF_SV_RUSH", 16, 2, False, False, True, False),
        ("SA_TM_SV_OIL", "Soviet Oil Capture", "SA_SCR_OIL_CAP", "SA_TF_SV_OIL", 22, 1, False, False, False, True),
        ("SA_TM_SV_GUARD", "Soviet Base Guard", "SA_SCR_BASE_GUARD", "SA_TF_SV_GUARD", 18, 3, True, False, True, False),
        ("SA_TM_SV_HARV", "Soviet Harvester Hunt", "SA_SCR_HARV_HUNT", "SA_TF_SV_HARV", 18, 2, False, True, True, True),
        ("SA_TM_SV_SNIPE", "Soviet Power Snipe", "SA_SCR_POWER_SNIPE", "SA_TF_SV_SNIPE", 18, 2, False, True, True, True),
        ("SA_TM_SV_AA", "Soviet Flak Counter", "SA_SCR_GATHER_PUSH", "SA_TF_SV_AA", 22, 2, False, False, True, False),
        ("SA_TM_SV_AT", "Soviet Heavy Counter", "SA_SCR_GATHER_PUSH", "SA_TF_SV_AT", 22, 2, False, True, True, False),
        ("SA_TM_SV_ARMOR", "Soviet Rhino Division", "SA_SCR_GATHER_PUSH", "SA_TF_SV_ARMOR", 15, 2, False, True, True, False),
        ("SA_TM_SV_SIEGE", "Soviet V3 Apoc Siege", "SA_SCR_TECH_SNIPE", "SA_TF_SV_SIEGE", 20, 2, False, True, True, False),
        ("SA_TM_SV_STEAM_A", "Soviet Red Tide A", "SA_SCR_GATHER_PUSH", "SA_TF_SV_STEAM_A", 24, 2, False, True, True, False),
        ("SA_TM_SV_STEAM_B", "Soviet Red Tide B", "SA_SCR_GATHER_PUSH", "SA_TF_SV_STEAM_B", 24, 2, False, False, True, False),
        ("SA_TM_SV_AIR_ZEP", "Soviet Kirov Armada", "SA_SCR_AIR_STRIKE", "SA_TF_SV_AIR_ZEP", 20, 2, False, True, True, False),
        ("SA_TM_SV_AIR_SCHP", "Soviet Chopper Wing", "SA_SCR_AIR_STRIKE", "SA_TF_SV_AIR_SCHP", 18, 2, False, True, True, False),
        ("SA_TM_SV_HERO", "Soviet Boris Strike", "SA_SCR_TECH_SNIPE", "SA_TF_SV_HERO", 20, 1, False, True, True, True),
        # Yuri teams
        ("SA_TM_YR_ROOKIE", "Yuri Rookie Patrol", "SA_SCR_FRONT", "SA_TF_YR_ROOKIE", 8, 2, False, False, True, False),
        ("SA_TM_YR_RUSH", "Yuri Early Blitz", "SA_SCR_FRONT", "SA_TF_YR_RUSH", 16, 2, False, False, True, False),
        ("SA_TM_YR_OIL", "Yuri Oil Capture", "SA_SCR_OIL_CAP", "SA_TF_YR_OIL", 22, 1, False, False, False, True),
        ("SA_TM_YR_GUARD", "Yuri Base Guard", "SA_SCR_BASE_GUARD", "SA_TF_YR_GUARD", 18, 3, True, False, True, False),
        ("SA_TM_YR_HARV", "Yuri Harvester Hunt", "SA_SCR_HARV_HUNT", "SA_TF_YR_HARV", 18, 2, False, True, True, True),
        ("SA_TM_YR_SNIPE", "Yuri Power Snipe", "SA_SCR_POWER_SNIPE", "SA_TF_YR_SNIPE", 18, 2, False, True, True, True),
        ("SA_TM_YR_AA", "Yuri Gattling Counter", "SA_SCR_GATHER_PUSH", "SA_TF_YR_AA", 22, 2, False, False, True, False),
        ("SA_TM_YR_AT", "Yuri Psychic Counter", "SA_SCR_GATHER_PUSH", "SA_TF_YR_AT", 22, 2, False, True, True, False),
        ("SA_TM_YR_ARMOR", "Yuri Lasher Division", "SA_SCR_GATHER_PUSH", "SA_TF_YR_ARMOR", 15, 2, False, True, True, False),
        ("SA_TM_YR_SIEGE", "Yuri Magnetron Siege", "SA_SCR_TECH_SNIPE", "SA_TF_YR_SIEGE", 20, 2, False, True, True, False),
        ("SA_TM_YR_STEAM_A", "Yuri Overlord A", "SA_SCR_GATHER_PUSH", "SA_TF_YR_STEAM_A", 24, 2, False, True, True, False),
        ("SA_TM_YR_STEAM_B", "Yuri Overlord B", "SA_SCR_GATHER_PUSH", "SA_TF_YR_STEAM_B", 24, 2, False, False, True, False),
        ("SA_TM_YR_AIR_DISK", "Yuri Disc Armada", "SA_SCR_AIR_STRIKE", "SA_TF_YR_AIR_DISK", 20, 2, False, True, True, False),
        ("SA_TM_YR_HERO", "Yuri Psychic Raid", "SA_SCR_TECH_SNIPE", "SA_TF_YR_HERO", 20, 1, False, True, True, True),
    ]

    triggers = [
        # === Allied (Side 1) ===
        trigger_line("SA_AL_ROOKIE", "Allied Rookie Patrol", "SA_TM_AL_ROOKIE", "<all>", 1, 1, "GAWEAP", MASK_GTE_1, 60, 20, 80, 1, 1, 0, 0),
        trigger_line("SA_AL_RUSH", "Allied Early Blitz", "SA_TM_AL_RUSH", "<all>", 1, 1, "GAPILE", MASK_GTE_1, 65, 20, 110, 1, 0, 1, 1),
        trigger_line("SA_AL_OIL", "Allied Capture Oil", "SA_TM_AL_OIL", "<all>", 1, 7, "CAOILD", MASK_GTE_1, 120, 40, 180, 1, 0, 1, 1),
        trigger_line("SA_AL_GUARD", "Allied Base Guard", "SA_TM_AL_GUARD", "<all>", 2, 1, "GAWEAP", MASK_GTE_1, 75, 30, 120, 1, 0, 1, 1),
        trigger_line("SA_AL_HARV", "Allied Harvester Hunt", "SA_TM_AL_HARV", "<all>", 2, 1, "GAWEAP", MASK_GTE_1, 70, 20, 130, 1, 0, 0, 1),
        trigger_line("SA_AL_SNIPE", "Allied Power Snipe", "SA_TM_AL_SNIPE", "<all>", 5, 1, "GATECH", MASK_GTE_1, 70, 20, 130, 1, 0, 0, 1),
        trigger_line("SA_AL_AA_COUNTER", "Allied Anti-Air Counter", "SA_TM_AL_AA", "<all>", 2, 0, "GAAIRC", MASK_GTE_1, 95, 30, 160, 1, 0, 1, 1),
        trigger_line("SA_AL_AA_AM", "Allied Anti-USAir Counter", "SA_TM_AL_AA", "<all>", 2, 0, "AMRADR", MASK_GTE_1, 95, 30, 160, 1, 0, 1, 1),
        trigger_line("SA_AL_AA_ZEP", "Allied Anti-Kirov Counter", "SA_TM_AL_AA", "<all>", 2, 0, "ZEP", MASK_GTE_1, 115, 40, 180, 1, 0, 1, 1),
        trigger_line("SA_AL_AA_DISK", "Allied Anti-Disc Counter", "SA_TM_AL_AA", "<all>", 2, 0, "DISK", MASK_GTE_1, 115, 40, 180, 1, 0, 1, 1),
        trigger_line("SA_AL_AA_JJ", "Allied Anti-Rocketeer Counter", "SA_TM_AL_AA", "<all>", 2, 0, "JUMPJET", MASK_GTE_3, 100, 35, 170, 1, 0, 1, 1),
        trigger_line("SA_AL_AT_COUNTER", "Allied Anti-Armor Counter", "SA_TM_AL_AT", "<all>", 5, 0, "NATECH", MASK_GTE_1, 95, 30, 160, 1, 0, 1, 1),
        trigger_line("SA_AL_ANTI_SUPER", "Allied Anti-Super Strike", "SA_TM_AL_SIEGE", "<all>", 7, 0, "NAMISL", MASK_GTE_1, 110, 40, 180, 1, 0, 0, 1),
        trigger_line("SA_AL_ARMOR", "Allied Armored Column", "SA_TM_AL_ARMOR", "<all>", 4, 1, "GAWEAP", MASK_GTE_1, 75, 25, 130, 1, 0, 1, 1),
        trigger_line("SA_AL_SIEGE", "Allied Prism Siege", "SA_TM_AL_SIEGE", "<all>", 7, 1, "GATECH", MASK_GTE_1, 80, 30, 140, 1, 0, 1, 1),
        trigger_line("SA_AL_STEAM", "Allied Dual Steamroller", "SA_TM_AL_STEAM_A", "<all>", 7, 1, "GATECH", MASK_GTE_1, 85, 30, 160, 1, 0, 0, 1, "SA_TM_AL_STEAM_B"),
        trigger_line("SA_AL_AIR_JJ", "Allied Rocketeer Wing", "SA_TM_AL_AIR_JJ", "<all>", 3, 1, "GAAIRC", MASK_GTE_1, 65, 20, 120, 1, 0, 1, 1),
        trigger_line("SA_AM_AIR_JJ", "American Rocketeer Wing", "SA_TM_AL_AIR_JJ", "Americans", 3, 1, "AMRADR", MASK_GTE_1, 65, 20, 120, 1, 0, 1, 1),
        trigger_line("SA_AL_AIR_ORCA", "Allied Harrier Wing", "SA_TM_AL_AIR_ORCA", "<all>", 4, 1, "GAAIRC", MASK_GTE_1, 65, 20, 120, 1, 0, 1, 1),
        trigger_line("SA_AM_AIR_ORCA", "American Harrier Wing", "SA_TM_AL_AIR_ORCA", "Americans", 4, 1, "AMRADR", MASK_GTE_1, 65, 20, 120, 1, 0, 1, 1),
        trigger_line("SA_AL_AIR_BEAG", "Korean Black Eagle Wing", "SA_TM_AL_AIR_BEAG", "Alliance", 4, 1, "GAAIRC", MASK_GTE_1, 75, 25, 130, 1, 0, 1, 1),
        trigger_line("SA_AL_HERO", "Allied Commando Strike", "SA_TM_AL_HERO", "<all>", 7, 1, "GATECH", MASK_GTE_1, 65, 20, 120, 1, 0, 0, 1),
        # === Soviet (Side 2) ===
        trigger_line("SA_SV_ROOKIE", "Soviet Rookie Patrol", "SA_TM_SV_ROOKIE", "<all>", 1, 1, "NAWEAP", MASK_GTE_1, 60, 20, 80, 2, 1, 0, 0),
        trigger_line("SA_SV_RUSH", "Soviet Early Blitz", "SA_TM_SV_RUSH", "<all>", 1, 1, "NAHAND", MASK_GTE_1, 65, 20, 110, 2, 0, 1, 1),
        trigger_line("SA_SV_OIL", "Soviet Capture Oil", "SA_TM_SV_OIL", "<all>", 1, 7, "CAOILD", MASK_GTE_1, 120, 40, 180, 2, 0, 1, 1),
        trigger_line("SA_SV_GUARD", "Soviet Base Guard", "SA_TM_SV_GUARD", "<all>", 2, 1, "NAWEAP", MASK_GTE_1, 75, 30, 120, 2, 0, 1, 1),
        trigger_line("SA_SV_HARV", "Soviet Harvester Hunt", "SA_TM_SV_HARV", "<all>", 2, 1, "NAWEAP", MASK_GTE_1, 70, 20, 130, 2, 0, 0, 1),
        trigger_line("SA_SV_SNIPE", "Soviet Power Snipe", "SA_TM_SV_SNIPE", "<all>", 4, 1, "NARADR", MASK_GTE_1, 70, 20, 130, 2, 0, 0, 1),
        trigger_line("SA_SV_AA_COUNTER", "Soviet Anti-Air Counter", "SA_TM_SV_AA", "<all>", 2, 0, "GAAIRC", MASK_GTE_1, 95, 30, 160, 2, 0, 1, 1),
        trigger_line("SA_SV_AA_AM", "Soviet Anti-USAir Counter", "SA_TM_SV_AA", "<all>", 2, 0, "AMRADR", MASK_GTE_1, 95, 30, 160, 2, 0, 1, 1),
        trigger_line("SA_SV_AA_ZEP", "Soviet Anti-Kirov Counter", "SA_TM_SV_AA", "<all>", 2, 0, "ZEP", MASK_GTE_1, 115, 40, 180, 2, 0, 1, 1),
        trigger_line("SA_SV_AA_DISK", "Soviet Anti-Disc Counter", "SA_TM_SV_AA", "<all>", 2, 0, "DISK", MASK_GTE_1, 115, 40, 180, 2, 0, 1, 1),
        trigger_line("SA_SV_AA_JJ", "Soviet Anti-Rocketeer Counter", "SA_TM_SV_AA", "<all>", 2, 0, "JUMPJET", MASK_GTE_3, 100, 35, 170, 2, 0, 1, 1),
        trigger_line("SA_SV_AT_COUNTER", "Soviet Anti-Armor Counter", "SA_TM_SV_AT", "<all>", 6, 0, "GATECH", MASK_GTE_1, 95, 30, 160, 2, 0, 1, 1),
        trigger_line("SA_SV_ANTI_SUPER", "Soviet Anti-Super Strike", "SA_TM_SV_SIEGE", "<all>", 7, 0, "GAWEAT", MASK_GTE_1, 110, 40, 180, 2, 0, 0, 1),
        trigger_line("SA_SV_ARMOR", "Soviet Rhino Division", "SA_TM_SV_ARMOR", "<all>", 3, 1, "NAWEAP", MASK_GTE_1, 75, 25, 130, 2, 0, 1, 1),
        trigger_line("SA_SV_SIEGE", "Soviet V3 Apoc Siege", "SA_TM_SV_SIEGE", "<all>", 7, 1, "NATECH", MASK_GTE_1, 80, 30, 140, 2, 0, 1, 1),
        trigger_line("SA_SV_STEAM", "Soviet Red Tide Push", "SA_TM_SV_STEAM_A", "<all>", 7, 1, "NATECH", MASK_GTE_1, 85, 30, 160, 2, 0, 0, 1, "SA_TM_SV_STEAM_B"),
        trigger_line("SA_SV_AIR_ZEP", "Soviet Kirov Armada", "SA_TM_SV_AIR_ZEP", "<all>", 7, 1, "NATECH", MASK_GTE_1, 65, 20, 120, 2, 0, 1, 1),
        trigger_line("SA_SV_AIR_SCHP", "Soviet Chopper Wing", "SA_TM_SV_AIR_SCHP", "<all>", 4, 1, "NARADR", MASK_GTE_1, 65, 20, 120, 2, 0, 1, 1),
        trigger_line("SA_SV_HERO", "Soviet Boris Strike", "SA_TM_SV_HERO", "<all>", 7, 1, "NATECH", MASK_GTE_1, 65, 20, 120, 2, 0, 0, 1),
        # === Yuri (Side 3) ===
        trigger_line("SA_YR_ROOKIE", "Yuri Rookie Patrol", "SA_TM_YR_ROOKIE", "<all>", 1, 1, "YAWEAP", MASK_GTE_1, 60, 20, 80, 3, 1, 0, 0),
        trigger_line("SA_YR_RUSH", "Yuri Early Blitz", "SA_TM_YR_RUSH", "<all>", 1, 1, "YABRCK", MASK_GTE_1, 65, 20, 110, 3, 0, 1, 1),
        trigger_line("SA_YR_OIL", "Yuri Capture Oil", "SA_TM_YR_OIL", "<all>", 1, 7, "CAOILD", MASK_GTE_1, 120, 40, 180, 3, 0, 1, 1),
        trigger_line("SA_YR_GUARD", "Yuri Base Guard", "SA_TM_YR_GUARD", "<all>", 2, 1, "YAWEAP", MASK_GTE_1, 75, 30, 120, 3, 0, 1, 1),
        trigger_line("SA_YR_HARV", "Yuri Harvester Hunt", "SA_TM_YR_HARV", "<all>", 2, 1, "YAWEAP", MASK_GTE_1, 70, 20, 130, 3, 0, 0, 1),
        trigger_line("SA_YR_SNIPE", "Yuri Magnetron Snipe", "SA_TM_YR_SNIPE", "<all>", 5, 1, "NAPSIS", MASK_GTE_1, 70, 20, 130, 3, 0, 0, 1),
        trigger_line("SA_YR_AA_COUNTER", "Yuri Anti-Air Counter", "SA_TM_YR_AA", "<all>", 2, 0, "GAAIRC", MASK_GTE_1, 95, 30, 160, 3, 0, 1, 1),
        trigger_line("SA_YR_AA_AM", "Yuri Anti-USAir Counter", "SA_TM_YR_AA", "<all>", 2, 0, "AMRADR", MASK_GTE_1, 95, 30, 160, 3, 0, 1, 1),
        trigger_line("SA_YR_AA_ZEP", "Yuri Anti-Kirov Counter", "SA_TM_YR_AA", "<all>", 2, 0, "ZEP", MASK_GTE_1, 115, 40, 180, 3, 0, 1, 1),
        trigger_line("SA_YR_AA_DISK", "Yuri Anti-Disc Counter", "SA_TM_YR_AA", "<all>", 2, 0, "DISK", MASK_GTE_1, 115, 40, 180, 3, 0, 1, 1),
        trigger_line("SA_YR_AA_JJ", "Yuri Anti-Rocketeer Counter", "SA_TM_YR_AA", "<all>", 2, 0, "JUMPJET", MASK_GTE_3, 100, 35, 170, 3, 0, 1, 1),
        trigger_line("SA_YR_AT_COUNTER", "Yuri Anti-Armor Counter", "SA_TM_YR_AT", "<all>", 6, 0, "GATECH", MASK_GTE_1, 95, 30, 160, 3, 0, 1, 1),
        trigger_line("SA_YR_ANTI_SUPER", "Yuri Anti-Super Strike", "SA_TM_YR_SIEGE", "<all>", 7, 0, "GAWEAT", MASK_GTE_1, 110, 40, 180, 3, 0, 0, 1),
        trigger_line("SA_YR_ARMOR", "Yuri Lasher Division", "SA_TM_YR_ARMOR", "<all>", 3, 1, "YAWEAP", MASK_GTE_1, 75, 25, 130, 3, 0, 1, 1),
        trigger_line("SA_YR_SIEGE", "Yuri Magnetron Siege", "SA_TM_YR_SIEGE", "<all>", 7, 1, "YATECH", MASK_GTE_1, 80, 30, 140, 3, 0, 1, 1),
        trigger_line("SA_YR_STEAM", "Yuri Overlord Push", "SA_TM_YR_STEAM_A", "<all>", 7, 1, "YATECH", MASK_GTE_1, 85, 30, 160, 3, 0, 0, 1, "SA_TM_YR_STEAM_B"),
        trigger_line("SA_YR_AIR_DISK", "Yuri Disc Armada", "SA_TM_YR_AIR_DISK", "<all>", 7, 1, "YATECH", MASK_GTE_1, 75, 25, 140, 3, 0, 1, 1),
        trigger_line("SA_YR_HERO", "Yuri Psychic Raid", "SA_TM_YR_HERO", "<all>", 7, 1, "YATECH", MASK_GTE_1, 65, 20, 120, 3, 0, 0, 1),
    ]

    ai_parts = [
        "; ============================================================================",
        "; Mod_SmartAI - Skill-Tiered Tactical Playbook (Allied / Soviet / Yuri)",
        "; ============================================================================",
        "",
        "[SA_AI_HEADER]",
        "; Guard section",
        "",
        "[TaskForces]",
        *[f"+={tf[0]}" for tf in task_forces],
        "",
        "[ScriptTypes]",
        "+=SA_SCR_FRONT",
        "+=SA_SCR_GATHER_PUSH",
        "+=SA_SCR_HARV_HUNT",
        "+=SA_SCR_POWER_SNIPE",
        "+=SA_SCR_TECH_SNIPE",
        "+=SA_SCR_OIL_CAP",
        "+=SA_SCR_BASE_GUARD",
        "+=SA_SCR_AIR_STRIKE",
        "",
        "[TeamTypes]",
        *[f"+={tm[0]}" for tm in team_specs],
        "",
    ]

    for tf_id, tf_name, entries in task_forces:
        ai_parts.append(f"[{tf_id}]")
        ai_parts.append(f"Name={tf_name}")
        for idx, (cnt, unit) in enumerate(entries):
            ai_parts.append(f"{idx}={cnt},{unit}")
        ai_parts.append("Group=-1")
        ai_parts.append("")

    ai_parts.append(scripts_ini.strip())
    ai_parts.append("")

    for spec in team_specs:
        ai_parts.append(team_block(*spec))

    ai_parts.append("[AITriggerTypes]")
    ai_parts.extend(triggers)
    ai_parts.append("")
    ai_parts.append("[AITriggerTypesEnable]")
    for line in triggers:
        tid = line.split("=", 1)[0]
        ai_parts.append(f"{tid}=yes")
    ai_parts.append("")

    (OUT_DIR / "ai_ext.ini").write_text("\n".join(ai_parts), encoding="utf-8")

    (OUT_DIR / "CREDITS.txt").write_text(
        "Mod_SmartAI - Fair Skill-Tiered AI & Per-Match Random Personalities for CNC_V2.5\n"
        "================================================================================\n"
        "Author: CNC_V2.5\n"
        "License: GNU General Public License v3.0 (GPL-3.0)\n"
        "Features: Zero economic/stat cheating, Rookie/Regular/Pro skill differentiation,\n"
        "          6 hidden per-match random commander personalities, reactive counters,\n"
        "          and difficulty-gated tactical micro.\n",
        encoding="utf-8",
    )

    print(
        f"Built Mod_SmartAI at {OUT_DIR}: 6 random personalities + "
        f"{len(task_forces)} TaskForces + {len(triggers)} skill-tiered triggers."
    )


if __name__ == "__main__":
    build()
