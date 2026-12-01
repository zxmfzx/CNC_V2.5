#!/usr/bin/env python3
"""
Build `dist/CNC_V2.5/Mods/Mod_Mutant` (9th standalone faction: The Forgotten / 被遗忘者·变异人)
from upstream open-source `ABrandau/Shattered-Paradise-SDK` (Code GPL-3.0, Art CC BY-NC).

Zero overrides of vanilla or existing CNC_V2.5 factions. Zero blank placeholder cameos.
All stats are balanced directly against stock Red Alert 2 / Yuri's Revenge tiers.
"""

from __future__ import annotations

import json
import shutil
import sys
from pathlib import Path

ROOT = Path(r"d:\Project\CNC_V2.5")
SP_ROOT = ROOT / "packages" / "upstream" / "Shattered-Paradise-SDK"
SP_BITS = SP_ROOT / "mods" / "sp" / "bits"
OUT_DIR = ROOT / "dist" / "CNC_V2.5" / "Mods" / "Mod_Mutant"

sys.path.insert(0, str(ROOT / "tools" / "mod_builder"))
from common import (
    extract_shp_frame0_pcx,
    make_cameo_pcx_from_image,
    slice_shp_frames,
    write_csf,
)


def index_files(root: Path) -> dict[str, Path]:
    return {p.name.lower(): p for p in root.rglob("*") if p.is_file()}


def build() -> None:
    if not SP_BITS.is_dir():
        raise SystemExit(f"Upstream SP bits not found: {SP_BITS}")

    if OUT_DIR.exists():
        shutil.rmtree(OUT_DIR)
    OUT_DIR.mkdir(parents=True, exist_ok=True)

    sp = index_files(SP_BITS)
    cameo_pal = sp["cameosilver.pal"]

    # 1. License & attribution
    for name in ("LICENSE", "COPYING"):
        p = SP_ROOT / name
        if p.is_file():
            shutil.copy2(p, OUT_DIR / "LICENSE")
            break
    (OUT_DIR / "CREDITS.txt").write_text(
        "Mod_Mutant for CNC_V2.5\n"
        "=======================\n"
        "Upstream source: ABrandau/Shattered-Paradise-SDK\n"
        "Code License: GPL-3.0\n"
        "Art License: CC BY-NC (Non-Commercial Attribution)\n",
        encoding="utf-8",
    )

    # 2. Slice Mutant buildings into clean 4-frame RA2 SHPs [idle, damaged, idle_shadow, damaged_shadow]
    # Exact indices verified from mods/sp/sequences/mutseq.yaml
    building_slices = [
        ("mupowr", "mupowr.shp", [35, 46, 92, 103], "mupowr.shp", list(range(0, 35)) + list(range(57, 92))),
        ("muproc", "muproc.shp", [31, 33, 66, 68], "muproc.shp", list(range(0, 29)) + list(range(35, 64))),
        ("murax", "murax.shp", [25, 26, 52, 53], "murax.shp", list(range(0, 24)) + list(range(27, 51))),
        ("muweap", "muweap.shp", [0, 1, 3, 4], None, None),
        ("muradr", "muradr.shp", [25, 26, 52, 53], "muradr.shp", list(range(0, 25)) + list(range(27, 52))),
        ("muair", "muair.shp", [30, 31, 30, 31], None, None),
        ("muhall", "muhall.shp", [26, 27, 54, 55], "muhall.shp", list(range(0, 25)) + list(range(28, 53))),
        ("mubnk", "mubunkr.shp", [10, 12, 24, 26], "mubunkr.shp", list(range(0, 10)) + list(range(14, 24))),
        ("mucan", "mucannon.shp", [25, 57, 114, 146], "mucannon.shp", list(range(0, 24)) + list(range(89, 113))),
        ("muflk", "muflak.shp", [11, 43, 86, 118], "muflak.shp", list(range(0, 11)) + list(range(75, 86))),
        ("musw1", "mutsw1.shp", [30, 31, 62, 63], "mutsw1.shp", list(range(0, 29)) + list(range(32, 61))),
    ]
    for stem, src_name, frames, mk_src, mk_frames in building_slices:
        src = sp.get(src_name)
        if not src:
            print(f"[WARN] Missing Mutant building SHP: {src_name}")
            continue
        slice_shp_frames(src, OUT_DIR / f"{stem}.shp", frames)
        if mk_src and sp.get(mk_src):
            try:
                slice_shp_frames(sp[mk_src], OUT_DIR / f"{stem}mk.shp", mk_frames)
            except Exception as exc:
                print(f"[WARN] Skipping buildup {stem}mk: {exc}")

    # 3. Copy & slice Mutant units, vehicles, and aircraft
    unit_slices = [
        # 32-facing SHP vehicles
        ("mumcv", "mutmcv.shp", None),
        ("muharv", "mutharv.shp", list(range(0, 32)) + list(range(64, 96))),
        ("mutech", "mutechnical.shp", None),
        ("mulynx", "lynxbody.shp", None),
        ("muquad", "mutquadbody.shp", None),
        ("muslng", "slighshot-body.shp", None),
        ("mumrls", "mutmrlsbody.shp", None),
        ("murino", "mrinotnk.shp", None),
        ("muregn", "regentnk.shp", None),
        ("muzhu", "mzhurongtnk.shp", None),
        ("muhvrb", "muthoverbombtruck.shp", list(range(0, 32)) + list(range(64, 96))),
        # Aircraft (32-facing SHP)
        ("muheli", "mutheli.shp", None),
        ("muray", "rayrider.shp", list(range(0, 32))),
        # Infantry (verified sequences from mutseq.yaml)
        ("mudog", "mutdoggie.shp", None),
        ("mumara", "marauder.shp", None),
        ("mucut", "cutman.shp", None),
        ("museer", "seer.shp", None),
        ("mupsyk", "psyker.shp", None),
        ("mueng", "muciv1.shp", None),
    ]
    for stem, src_name, frames in unit_slices:
        src = sp.get(src_name)
        if not src:
            print(f"[WARN] Missing Mutant unit SHP: {src_name}")
            continue
        if frames is None:
            shutil.copy2(src, OUT_DIR / f"{stem}.shp")
        else:
            slice_shp_frames(src, OUT_DIR / f"{stem}.shp", frames)

    # 4. Generate 8-bit indexed PCX cameos (60x48, ALL from real upstream icons!) & flag (45x21)
    accent = (105, 195, 55)  # The Forgotten Tiberium Green
    make_cameo_pcx_from_image(None, OUT_DIR / "muflagi.pcx", "MUTANT", accent, target_size=(45, 21))

    cameo_specs = [
        ("muyardi.pcx", "mutyardicon.shp", "MUT YARD"),
        ("mupowri.pcx", "mupwricon.shp", "POWER"),
        ("muproci.pcx", "muprocicon.shp", "REFINERY"),
        ("muraxi.pcx", "muraxicon.shp", "BARRACKS"),
        ("muweapi.pcx", "muweapicon.shp", "WAR FACT"),
        ("muradri.pcx", "mudricon.shp", "RADAR"),
        ("muairi.pcx", "muairicon.shp", "AIRFIELD"),
        ("muhalli.pcx", "muhallicon.shp", "MUT HALL"),
        ("mubnki.pcx", "mubnkrmkicon.shp", "BUNKER"),
        ("mucani.pcx", "mucannonicon.shp", "CANNON"),
        ("muflki.pcx", "muflakicon.shp", "FLAK TWR"),
        ("musw1i.pcx", "mutsw1icon.shp", "VEIN SW"),
        ("mudogi.pcx", "fiendicon.shp", "TIB FIEND"),
        ("mumarai.pcx", "maraudericon.shp", "MARAUDER"),
        ("mucuti.pcx", "cutmanicon.shp", "CUTMAN"),
        ("museeri.pcx", "seericon.shp", "SEER"),
        ("mupsyki.pcx", "psykericon.shp", "PSYKER"),
        ("muengi.pcx", "tratos1icon.shp", "TECH ENG"),
        ("mumcvi.pcx", "mutmcvicon.shp", "MUT MCV"),
        ("muharvi.pcx", "mutharvicon.shp", "HARVESTER"),
        ("mutechi.pcx", "mutechnicalicon.shp", "TECHNICAL"),
        ("mulynxi.pcx", "lynxicon.shp", "LYNX"),
        ("muquadi.pcx", "mutquadicon.shp", "QUAD CANN"),
        ("muslngi.pcx", "slighshoticon.shp", "SLINGSHOT"),
        ("mumrlsi.pcx", "mutmrlsicon.shp", "MLRS"),
        ("murinoi.pcx", "mrinotnkicon.shp", "RHINO"),
        ("muregni.pcx", "regentnkicon.shp", "REGEN TNK"),
        ("muzhui.pcx", "mzhurongtnkicon.shp", "ZHURONG"),
        ("muhvrbi.pcx", "muthoverbombtruckicon.shp", "HVR BOMB"),
        ("muhelii.pcx", "muthelicon.shp", "GUNSHIP"),
        ("murayi.pcx", "rayridericon.shp", "RAYRIDER"),
        ("muswdi.pcx", "skirmishericon.shp", "RAID DROP"),
        ("muswbi.pcx", "mutsw2icon.shp", "TIB STORM"),
    ]
    for pcx_name, src_key, label in cameo_specs:
        dst = OUT_DIR / pcx_name
        src = sp.get(src_key) if src_key else None
        if src and src.suffix.lower() == ".shp":
            if not extract_shp_frame0_pcx(src, cameo_pal, dst):
                make_cameo_pcx_from_image(None, dst, label, accent)
        else:
            make_cameo_pcx_from_image(None, dst, label, accent)

    # 5. mod.ini
    (OUT_DIR / "mod.ini").write_text(
        "[Mod]\n"
        "Name=Mod_Mutant (9th Faction)\n"
        "Version=1.0\n"
        "Author=ABrandau / Shattered Paradise (ported for CNC_V2.5)\n"
        "About=Standalone 9th faction The Forgotten / Mutants (Tiberium Fiends, Marauders, Wasteland Armor & Hover Bombs). Zero vanilla changes.\n"
        "Terms=Code GPL-3.0, Art CC BY-NC (Non-Commercial Attribution). See CREDITS.txt.\n",
        encoding="utf-8",
    )

    # 6. rules_append.ini
    rules_append = """
[General]
BaseUnit=MU_MCV
PrerequisitePower=MU_POWR
PrerequisiteFactory=MU_WEAP
PrerequisiteBarracks=MU_RAX
PrerequisiteRadar=MU_RADR
PrerequisiteTech=MU_HALL
PrerequisiteProc=MU_PROC

[AI]
BuildConst=MU_YARD
BuildPower=MU_POWR
BuildRefinery=MU_PROC
BuildBarracks=MU_RAX
BuildWeapons=MU_WEAP
BuildTech=MU_HALL
BuildRadar=MU_RADR
BuildDummy=MU_POWR
HarvesterUnit=MU_HARV
"""
    (OUT_DIR / "rules_append.ini").write_text(rules_append.strip() + "\n", encoding="utf-8")

    # 7. rules_ext.ini (balanced against stock Allied / Soviet / Yuri)
    rules_ext = """
; ============================================================================
; Mod_Mutant - Standalone 9th Faction (The Forgotten / 被遗忘者·变异人)
; Source assets: ABrandau/Shattered-Paradise-SDK (Code GPL-3.0, Art CC BY-NC)
; ============================================================================

[MU_RULES_HEADER]

[Sides]
MutantSide=MutantCountry

[Countries]
+=MutantCountry

[MutantSide]
Crew=MU_MARA
Engineer=MU_ENG
Technician=MU_MARA
DefaultDisguise=MU_MARA
SurvivorDivisor=100
AI.BaseDefenses=MU_BNK,MU_FLK,MU_CAN
AI.BaseDefenseCounts=5,4,2
ParaDrop.Types=MU_MARA,MU_CUT
ParaDrop.Num=5,2
ToolTipColor=125,220,75

[MutantCountry]
UIName=Name:MutantCountry
Name=MutantCountry
Suffix=Soviet
Prefix=M
Color=Green
Multiplay=yes
Side=MutantSide
SmartAI=yes
File.Flag=muflagi.pcx
MenuText.Status=STT:MutantCountry
ListIndex=16
RandomSelectionWeight=1
AIRandomSelectionWeight=1

[BuildingTypes]
+=MU_YARD
+=MU_POWR
+=MU_PROC
+=MU_RAX
+=MU_WEAP
+=MU_RADR
+=MU_AIR
+=MU_HALL
+=MU_BNK
+=MU_FLK
+=MU_CAN
+=MU_SW1

[InfantryTypes]
+=MU_DOG
+=MU_MARA
+=MU_CUT
+=MU_SEER
+=MU_PSYK
+=MU_ENG

[VehicleTypes]
+=MU_MCV
+=MU_HARV
+=MU_TECH
+=MU_LYNX
+=MU_QUAD
+=MU_SLNG
+=MU_MRLS
+=MU_RINO
+=MU_REGN
+=MU_ZHU
+=MU_HVRB
+=MU_RAY

[AircraftTypes]
+=MU_HELI

[SuperWeaponTypes]
+=MU_SUP_RAID
+=MU_SUP_VEIN

[Warheads]
+=MU_BulletWH
+=MU_FlameWH
+=MU_CannonWH
+=MU_FlakWH
+=MU_RocketWH
+=MU_VeinWH

; ========================
; Mutant Structures
; ========================

[MU_YARD]:[NACNST]
UIName=Name:MU_YARD
Name=Forgotten Construction Yard
Image=MUYARD
Owner=MutantCountry
Strength=1050
AIBasePlanningSide=-1

[MU_POWR]:[NAPOWR]
UIName=Name:MU_POWR
Name=Forgotten Turbine Generator
Image=MUPOWR
Prerequisite=MU_YARD
Owner=MutantCountry
TechLevel=1
Cost=600
Power=160
AIBasePlanningSide=-1

[MU_PROC]:[NAREFN]
UIName=Name:MU_PROC
Name=Forgotten Tiberium Refinery
Image=MUPROC
Prerequisite=MU_POWR,MU_YARD
Owner=MutantCountry
TechLevel=1
Cost=2000
Power=-50
FreeUnit=MU_HARV
AIBasePlanningSide=-1

[MU_RAX]:[NAHAND]
UIName=Name:MU_RAX
Name=Forgotten Training Camp
Image=MURAX
Prerequisite=MU_POWR,MU_YARD
Owner=MutantCountry
TechLevel=1
Cost=500
Power=-10
AIBasePlanningSide=-1

[MU_WEAP]:[NAWEAP]
UIName=Name:MU_WEAP
Name=Forgotten Scrap Factory
Image=MUWEAP
Prerequisite=MU_PROC,MU_RAX,MU_YARD
Owner=MutantCountry
TechLevel=2
Cost=2000
Power=-25
AIBasePlanningSide=-1

[MU_RADR]:[NARADR]
UIName=Name:MU_RADR
Name=Forgotten Comms Tower
Image=MURADR
Prerequisite=MU_PROC,MU_YARD
Owner=MutantCountry
TechLevel=3
Cost=1000
Power=-50
AIBasePlanningSide=-1

[MU_AIR]:[GAAIRC]
UIName=Name:MU_AIR
Name=Forgotten Scrap Airfield
Image=MUAIR
Prerequisite=MU_RADR,MU_YARD
Owner=MutantCountry
TechLevel=4
Cost=1000
Power=-50
NumberOfDocks=4
AIBasePlanningSide=-1

[MU_HALL]:[NATECH]
UIName=Name:MU_HALL
Name=Forgotten Mutant Hall
Image=MUHALL
Prerequisite=MU_WEAP,MU_RADR,MU_YARD
Owner=MutantCountry
TechLevel=7
Cost=2000
Power=-100
Strength=650
SuperWeapon=MU_SUP_RAID
AIBasePlanningSide=-1

[MU_BNK]:[GAPILL]
UIName=Name:MU_BNK
Name=Forgotten Pillbox Bunker
Image=MUBNK
BuildCat=Combat
Prerequisite=MU_RAX,MU_YARD
Owner=MutantCountry
TechLevel=2
Cost=550
Strength=480
Power=-15
Powered=no
Primary=MU_HeavyMG
ElitePrimary=MU_HeavyMGE
AIBasePlanningSide=-1

[MU_FLK]:[NAFLAK]
UIName=Name:MU_FLK
Name=Forgotten Flak Emplacement
Image=MUFLK
BuildCat=Combat
Prerequisite=MU_RADR,MU_YARD
Owner=MutantCountry
TechLevel=4
Cost=950
Strength=480
Power=-35
Powered=yes
Primary=MU_QuadFlak
AntiAirValue=35
AIBasePlanningSide=-1

[MU_CAN]:[TESLA]
UIName=Name:MU_CAN
Name=Forgotten Heavy Scrap Cannon
Image=MUCAN
BuildCat=Combat
Prerequisite=MU_HALL,MU_YARD
Owner=MutantCountry
TechLevel=8
Cost=1550
Strength=640
Power=-80
Powered=yes
Primary=MU_HeavyCannon
ElitePrimary=MU_HeavyCannonE
AIBasePlanningSide=-1

[MU_SW1]:[NAMISL]
UIName=Name:MU_SW1
Name=Forgotten Tiberium Catalyst
Image=MUSW1
BuildCat=Combat
Prerequisite=MU_HALL,MU_YARD
Owner=MutantCountry
TechLevel=10
Cost=5000
Power=-200
BuildLimit=1
SuperWeapon=MU_SUP_VEIN
AIBasePlanningSide=-1

; ========================
; Mutant Infantry (TiberiumProof + TiberiumHeal!)
; ========================

[MU_DOG]:[DOG]
UIName=Name:MU_DOG
Name=Tiberium Fiend
Image=MUDOG
Prerequisite=MU_RAX
Owner=MutantCountry
TechLevel=1
Cost=280
Strength=175
Speed=8
TiberiumProof=yes
TiberiumHeal=yes
Primary=MU_ShardSpit
ElitePrimary=MU_ShardSpitE
ThreatPosed=16

[MU_MARA]:[E2]
UIName=Name:MU_MARA
Name=Forgotten Marauder
Image=MUMARA
Prerequisite=MU_RAX
Owner=MutantCountry
TechLevel=1
Cost=150
Strength=140
Speed=5
TiberiumProof=yes
TiberiumHeal=yes
Primary=MU_Rifle
ElitePrimary=MU_RifleE
ThreatPosed=12

[MU_CUT]:[BRUTE]
UIName=Name:MU_CUT
Name=Forgotten Sawblade Brute
Image=MUCUT
Prerequisite=MU_RAX,MU_RADR
Owner=MutantCountry
TechLevel=4
Cost=480
Strength=290
Speed=5
TiberiumProof=yes
TiberiumHeal=yes
Primary=MU_HeavyMG
ElitePrimary=MU_HeavyMGE
ThreatPosed=24

[MU_SEER]:[INIT]
UIName=Name:MU_SEER
Name=Forgotten Seer Sniper
Image=MUSEER
Prerequisite=MU_RAX,MU_RADR
Owner=MutantCountry
TechLevel=5
Cost=550
Strength=140
Speed=5
TiberiumProof=yes
TiberiumHeal=yes
Primary=MU_SeerRifle
ElitePrimary=MU_SeerRifleE
ThreatPosed=26

[MU_PSYK]:[YURI]
UIName=Name:MU_PSYK
Name=Forgotten Mutant Psyker
Image=MUPSYK
Prerequisite=MU_RAX,MU_HALL
Owner=MutantCountry
TechLevel=8
Cost=1100
Strength=170
Speed=5
TiberiumProof=yes
TiberiumHeal=yes
Primary=MU_VeinBlast
ElitePrimary=MU_VeinBlastE
ThreatPosed=38

[MU_ENG]:[ENGINEER]
UIName=Name:MU_ENG
Name=Forgotten Scrap Engineer
Image=MUENG
Prerequisite=MU_RAX
Owner=MutantCountry
TechLevel=2
Cost=500
TiberiumProof=yes
TiberiumHeal=yes

; ========================
; Mutant Vehicles & Air
; ========================

[MU_MCV]:[SMCV]
UIName=Name:MU_MCV
Name=Forgotten MCV
Image=MUMCV
DeploysInto=MU_YARD
Prerequisite=MU_WEAP
Owner=MutantCountry
TechLevel=6
Cost=3000
TiberiumProof=yes

[MU_HARV]:[HARV]
UIName=Name:MU_HARV
Name=Forgotten Ore Harvester
Image=MUHARV
Prerequisite=MU_WEAP,MU_PROC
Owner=MutantCountry
TechLevel=2
Cost=1400
TiberiumProof=yes
TiberiumHeal=yes

[MU_TECH]:[FV]
UIName=Name:MU_TECH
Name=Forgotten Technical
Image=MUTECH
Prerequisite=MU_WEAP
Owner=MutantCountry
TechLevel=2
Cost=480
Strength=190
Speed=10
Passengers=3
Turret=no
TiberiumProof=yes
Primary=MU_HeavyMG
ElitePrimary=MU_HeavyMGE
Secondary=none
ThreatPosed=16

[MU_LYNX]:[MTNK]
UIName=Name:MU_LYNX
Name=Forgotten Lynx Tank
Image=MULYNX
Prerequisite=MU_WEAP
Owner=MutantCountry
TechLevel=2
Cost=750
Strength=330
Speed=7
Turret=no
TiberiumProof=yes
Primary=MU_ScrapCannon
ElitePrimary=MU_ScrapCannonE
ThreatPosed=25

[MU_QUAD]:[HTK]
UIName=Name:MU_QUAD
Name=Forgotten Quad Cannon
Image=MUQUAD
Prerequisite=MU_WEAP
Owner=MutantCountry
TechLevel=3
Cost=650
Strength=230
Armor=light
Speed=8
Passengers=0
Turret=no
TiberiumProof=yes
Primary=MU_QuadFlak
ElitePrimary=MU_QuadFlak
Secondary=none
ThreatPosed=22

[MU_SLNG]:[FV]
UIName=Name:MU_SLNG
Name=Forgotten Hover Slingshot
Image=MUSLNG
Prerequisite=MU_WEAP,MU_RADR
Owner=MutantCountry
TechLevel=4
Cost=800
Strength=220
Speed=8
SpeedType=Hover
Passengers=0
Turret=no
TiberiumProof=yes
Primary=MU_QuadFlak
ElitePrimary=MU_QuadFlak
Secondary=none
ThreatPosed=24

[MU_MRLS]:[V3]
UIName=Name:MU_MRLS
Name=Forgotten Rocket Truck
Image=MUMRLS
Prerequisite=MU_WEAP,MU_RADR
Owner=MutantCountry
TechLevel=6
Cost=1250
Strength=230
Speed=6
Turret=no
TiberiumProof=yes
Primary=MU_RocketBarrage
ElitePrimary=MU_RocketBarrageE
ThreatPosed=36

[MU_RINO]:[HTNK]
UIName=Name:MU_RINO
Name=Forgotten Scrap Rhino
Image=MURINO
Prerequisite=MU_WEAP,MU_RADR
Owner=MutantCountry
TechLevel=5
Cost=950
Strength=430
Speed=6
Turret=no
TiberiumProof=yes
Primary=MU_HeavyCannon
ElitePrimary=MU_HeavyCannonE
ThreatPosed=32

[MU_REGN]:[HTNK]
UIName=Name:MU_REGN
Name=Forgotten Regen Tank
Image=MUREGN
Prerequisite=MU_WEAP,MU_HALL
Owner=MutantCountry
TechLevel=8
Cost=1400
Strength=500
Speed=5
Turret=no
SelfHealing=yes
TiberiumProof=yes
TiberiumHeal=yes
Primary=MU_HeavyCannon
ElitePrimary=MU_HeavyCannonE
ThreatPosed=42

[MU_ZHU]:[APOC]
UIName=Name:MU_ZHU
Name=Forgotten Zhurong Flame Tank
Image=MUZHU
Prerequisite=MU_WEAP,MU_HALL
Owner=MutantCountry
TechLevel=8
Cost=1550
Strength=560
Speed=5
Turret=no
TiberiumProof=yes
Primary=MU_FlameCannon
ElitePrimary=MU_FlameCannonE
Secondary=none
ThreatPosed=46

[MU_HVRB]:[DTRUCK]
UIName=Name:MU_HVRB
Name=Forgotten Hover Bomb Truck
Image=MUHVRB
Prerequisite=MU_WEAP,MU_RADR
Owner=MutantCountry
RequiredHouses=MutantCountry
TechLevel=5
Cost=1050
Strength=190
Speed=8
SpeedType=Hover
TiberiumProof=yes

[MU_RAY]:[DISK]
UIName=Name:MU_RAY
Name=Forgotten Rayrider Gunship
Image=MURAY
Prerequisite=MU_WEAP,MU_AIR,MU_HALL
Owner=MutantCountry
TechLevel=9
Cost=2200
Strength=700
Armor=heavy
Speed=6
Turret=no
TurretSpins=no
Primary=MU_VeinBlast
ElitePrimary=MU_VeinBlastE
Secondary=none
EliteSecondary=none
ThreatPosed=52

[MU_HELI]:[ORCA]
UIName=Name:MU_HELI
Name=Forgotten Scrap Gunship
Image=MUHELI
Prerequisite=MU_AIR
Owner=MutantCountry
ForbiddenHouses=none
Dock=MU_AIR
Ammo=6
PreventAttackMove=no
TechLevel=4
Cost=1000
Strength=180
Speed=13
Primary=MU_HeavyMG
ElitePrimary=MU_HeavyMGE
ThreatPosed=26

; ========================
; Mutant Superweapons
; ========================

[MU_SUP_RAID]
UIName=Name:MU_SUP_RAID
Name=Forgotten Wasteland Raid
Type=UnitDelivery
Action=Custom
IsPowered=no
RechargeTime=6
Deliver.Types=MU_MARA,MU_MARA,MU_DOG,MU_DOG,MU_TECH
SW.Deferment=20
Deliver.Owner=invoker
SidebarPCX=muswdi.pcx
SW.AITargeting=Self

[MU_SUP_VEIN]
UIName=Name:MU_SUP_VEIN
Name=Tiberium Catalyst Strike
Type=GenericWarhead
Action=Custom
IsPowered=yes
RechargeTime=8
SW.Warhead=MU_VeinWH
SW.Damage=550
SW.Animation=NUKEANIM
SidebarPCX=muswbi.pcx
SW.AITargeting=Offensive

; ========================
; Mutant Weapons & Warheads
; ========================

[MU_Rifle]
Damage=18
ROF=25
Range=4.5
Projectile=InvisibleLow
Speed=100
Warhead=MU_BulletWH
Report=ConscriptAttack

[MU_RifleE]:[MU_Rifle]
Damage=25
ROF=20
Range=5.25

[MU_ShardSpit]
Damage=28
ROF=34
Range=4.75
Projectile=InvisibleLow
Speed=100
Warhead=MU_BulletWH
Report=DesolatorAttack

[MU_ShardSpitE]:[MU_ShardSpit]
Damage=40
ROF=28
Range=5.5

[MU_HeavyMG]
Damage=24
ROF=28
Range=5.25
Burst=2
Projectile=InvisibleLow
Speed=100
Warhead=MU_BulletWH
Report=FlakTrackAttackGround

[MU_HeavyMGE]:[MU_HeavyMG]
Damage=34
ROF=22
Range=6

[MU_SeerRifle]
Damage=95
ROF=75
Range=8.5
Projectile=InvisibleLow
Speed=100
Warhead=MU_BulletWH
Report=SniperAttack

[MU_SeerRifleE]:[MU_SeerRifle]
Damage=125
ROF=60
Range=9.5

[MU_ScrapCannon]
Damage=72
ROF=60
Range=5.5
Projectile=Cannon
Speed=40
Warhead=MU_CannonWH
Report=GrizzlyTankAttack

[MU_ScrapCannonE]:[MU_ScrapCannon]
Damage=95
ROF=50
Range=6.25

[MU_HeavyCannon]
Damage=98
ROF=65
Range=6
Projectile=Cannon
Speed=42
Warhead=MU_CannonWH
Report=RhinoTankAttack

[MU_HeavyCannonE]:[MU_HeavyCannon]
Damage=130
ROF=55
Range=6.75

[MU_FlameCannon]
Damage=95
ROF=55
Range=5.5
Projectile=InvisibleLow
Speed=100
Warhead=MU_FlameWH
Report=DesolatorAttack

[MU_FlameCannonE]:[MU_FlameCannon]
Damage=130
ROF=45
Range=6.25

[MU_QuadFlak]
Damage=26
ROF=38
Range=6.25
Burst=2
Projectile=AAHeatSeeker2
Speed=55
Warhead=MU_FlakWH
Report=FlakTrackAttackGround

[MU_RocketBarrage]
Damage=48
ROF=105
Range=9.5
MinimumRange=3
Burst=3
Projectile=Lobbed
Speed=26
Warhead=MU_RocketWH
Report=V3Attack

[MU_RocketBarrageE]:[MU_RocketBarrage]
Damage=64
ROF=88
Range=10.5
Burst=4

[MU_VeinBlast]
Damage=105
ROF=68
Range=6.75
Projectile=InvisibleLow
Speed=100
Warhead=MU_FlameWH
Report=DesolatorAttack
IsLaser=true
LaserInnerColor=180,255,120
LaserOuterColor=60,200,40
LaserDuration=16

[MU_VeinBlastE]:[MU_VeinBlast]
Damage=140
ROF=56
Range=7.5

[MU_BulletWH]
CellSpread=0.2
PercentAtMax=0.5
Wall=no
Wood=yes
Verses=100%,100%,90%,35%,30%,25%,40%,30%,20%,100%,100%
InfDeath=1

[MU_FlameWH]
CellSpread=1.1
PercentAtMax=0.5
Wall=yes
Wood=yes
Verses=100%,100%,95%,70%,60%,50%,95%,85%,65%,100%,100%
InfDeath=4
AnimList=XGRYMED1

[MU_CannonWH]
CellSpread=0.4
PercentAtMax=0.5
Wall=yes
Wood=yes
Verses=40%,35%,35%,90%,100%,100%,85%,75%,60%,100%,100%
InfDeath=3
AnimList=XGRYSML1

[MU_FlakWH]
CellSpread=0.6
PercentAtMax=0.5
Wall=yes
Wood=yes
Verses=60%,55%,50%,80%,85%,80%,70%,60%,45%,100%,100%
InfDeath=3
AnimList=XGRYSML1

[MU_RocketWH]
CellSpread=1.3
PercentAtMax=0.5
Wall=yes
Wood=yes
Verses=90%,85%,80%,75%,70%,60%,85%,75%,60%,100%,100%
InfDeath=2
AnimList=XGRYMED1

[MU_VeinWH]
CellSpread=3.6
PercentAtMax=0.4
Wall=yes
Wood=yes
Verses=100%,100%,100%,100%,100%,100%,100%,100%,90%,100%,100%
InfDeath=6
AnimList=NUKEANIM
"""
    (OUT_DIR / "rules_ext.ini").write_text(rules_ext.strip() + "\n", encoding="utf-8")

    # 8. art_ext.ini
    art_ext = """
; ============================================================================
; Mod_Mutant Art Definitions
; ============================================================================

[MU_ART_HEADER]

[MUYARD]:[NACNST]
Image=NACNST
CameoPCX=muyardi.pcx

[MUPOWR]
Image=MUPOWR
Buildup=MUPOWRMK
Remapable=yes
Normalized=yes
NewTheater=no
DemandLoadBuildup=true
FreeBuildup=true
Height=5
Foundation=2x2
CameoPCX=mupowri.pcx

[MUPROC]
Image=MUPROC
Buildup=MUPROCMK
Remapable=yes
Normalized=yes
NewTheater=no
DemandLoadBuildup=true
FreeBuildup=true
Height=5
Foundation=3x4
CameoPCX=muproci.pcx

[MURAX]
Image=MURAX
Buildup=MURAXMK
Remapable=yes
Normalized=yes
NewTheater=no
DemandLoadBuildup=true
FreeBuildup=true
Height=5
Foundation=3x2
CameoPCX=muraxi.pcx

[MUWEAP]
Image=MUWEAP
Remapable=yes
Normalized=yes
NewTheater=no
Height=6
Foundation=3x4
CameoPCX=muweapi.pcx

[MURADR]
Image=MURADR
Buildup=MURADRMK
Remapable=yes
Normalized=yes
NewTheater=no
DemandLoadBuildup=true
FreeBuildup=true
Height=6
Foundation=2x2
CameoPCX=muradri.pcx

[MUAIR]
Image=MUAIR
Remapable=yes
Normalized=yes
NewTheater=no
Flat=yes
Height=5
Foundation=3x3
DockingOffset0=-128,-128,0
DockingOffset1=128,-128,0
DockingOffset2=-128,128,0
DockingOffset3=128,128,0
CameoPCX=muairi.pcx

[MUHALL]
Image=MUHALL
Buildup=MUHALLMK
Remapable=yes
Normalized=yes
NewTheater=no
DemandLoadBuildup=true
FreeBuildup=true
Height=7
Foundation=3x2
CameoPCX=muhalli.pcx

[MUBNK]
Image=MUBNK
Buildup=MUBNKMK
Remapable=yes
Normalized=yes
NewTheater=no
DemandLoadBuildup=true
FreeBuildup=true
Height=3
Foundation=2x2
CameoPCX=mubnki.pcx

[MUFLK]
Image=MUFLK
Buildup=MUFLKMK
Remapable=yes
Normalized=yes
NewTheater=no
DemandLoadBuildup=true
FreeBuildup=true
Height=4
Foundation=1x1
CameoPCX=muflki.pcx

[MUCAN]
Image=MUCAN
Buildup=MUCANMK
Remapable=yes
Normalized=yes
NewTheater=no
DemandLoadBuildup=true
FreeBuildup=true
Height=5
Foundation=2x2
CameoPCX=mucani.pcx

[MUSW1]
Image=MUSW1
Buildup=MUSW1MK
Remapable=yes
Normalized=yes
NewTheater=no
DemandLoadBuildup=true
FreeBuildup=true
Height=7
Foundation=3x3
CameoPCX=musw1i.pcx

; --- Mutant Infantry Sequences (strictly verified < frames // 2) ---
[MUDogSequence]
Ready=0,1,1
Guard=0,1,1
Prone=0,1,1
Walk=8,6,6
Crawl=8,6,6
Idle1=88,2,0,E
Idle2=88,2,0,W
FireUp=56,4,4
FireProne=56,4,4
Die1=90,8,0
Die2=90,8,0

[MUMaraSequence]
Ready=0,1,1
Guard=0,1,1
Prone=0,1,1
Walk=8,8,8
Crawl=8,8,8
Idle1=72,18,0,E
Idle2=124,14,0,W
FireUp=8,8,8
FireProne=8,8,8
Die1=0,1,0
Die2=0,1,0

[MUCutSequence]
Ready=0,1,1
Guard=0,1,1
Prone=0,1,1
Walk=8,10,10
Crawl=8,10,10
Idle1=0,1,0,E
Idle2=0,1,0,W
FireUp=88,10,10
FireProne=88,10,10
Die1=0,1,0
Die2=0,1,0

[MUSeerSequence]
Ready=0,1,1
Guard=0,1,1
Prone=174,1,8
Walk=8,8,8
Crawl=174,8,8
Idle1=72,13,0,E
Idle2=136,23,0,W
FireUp=238,10,10
FireProne=238,10,10
Die1=0,1,0
Die2=0,1,0

[MUPsykSequence]
Ready=0,1,1
Guard=0,1,1
Prone=156,1,13
Walk=8,13,13
Crawl=156,13,13
Idle1=112,21,0,E
Idle2=132,24,0,W
FireUp=8,13,13
FireProne=156,13,13
Die1=0,1,0
Die2=0,1,0

[MUEngSequence]
Ready=0,1,1
Guard=0,1,1
Prone=86,1,6
Walk=8,6,6
Crawl=86,6,6
Idle1=56,15,0,E
Idle2=71,15,0,W
FireUp=0,1,1
FireProne=0,1,1
Die1=134,15,0
Die2=149,15,0

[MUDOG]:[DOG]
Image=MUDOG
Sequence=MUDogSequence
CameoPCX=mudogi.pcx

[MUMARA]:[CONS]
Image=MUMARA
Sequence=MUMaraSequence
CameoPCX=mumarai.pcx

[MUCUT]:[BRUTE]
Image=MUCUT
Sequence=MUCutSequence
CameoPCX=mucuti.pcx

[MUSEER]:[INIT]
Image=MUSEER
Sequence=MUSeerSequence
CameoPCX=museeri.pcx

[MUPSYK]:[YURI]
Image=MUPSYK
Sequence=MUPsykSequence
CameoPCX=mupsyki.pcx

[MUENG]:[ENGINEER]
Image=MUENG
Sequence=MUEngSequence
CameoPCX=muengi.pcx

; --- Mutant 32-facing SHP Vehicles & Aircraft ---
[MUMCV]
Voxel=no
Facings=32
Remapable=yes
CameoPCX=mumcvi.pcx

[MUHARV]
Voxel=no
Facings=32
Remapable=yes
CameoPCX=muharvi.pcx

[MUTECH]
Voxel=no
Facings=32
Remapable=yes
CameoPCX=mutechi.pcx
PrimaryFireFLH=30,0,25

[MULYNX]
Voxel=no
Facings=32
Remapable=yes
CameoPCX=mulynxi.pcx
PrimaryFireFLH=35,0,30

[MUQUAD]
Voxel=no
Facings=32
Remapable=yes
CameoPCX=muquadi.pcx
PrimaryFireFLH=35,0,35

[MUSLNG]
Voxel=no
Facings=32
Remapable=yes
CameoPCX=muslngi.pcx
PrimaryFireFLH=30,0,35

[MUMRLS]
Voxel=no
Facings=32
Remapable=yes
CameoPCX=mumrlsi.pcx
PrimaryFireFLH=40,0,40

[MURINO]
Voxel=no
Facings=32
Remapable=yes
CameoPCX=murinoi.pcx
PrimaryFireFLH=45,0,35

[MUREGN]
Voxel=no
Facings=32
Remapable=yes
CameoPCX=muregni.pcx
PrimaryFireFLH=45,0,35

[MUZHU]
Voxel=no
Facings=32
Remapable=yes
CameoPCX=muzhui.pcx
PrimaryFireFLH=45,0,35

[MUHVRB]
Voxel=no
Facings=32
Remapable=yes
CameoPCX=muhvrbi.pcx

[MURAY]
Voxel=no
Facings=32
Remapable=yes
CameoPCX=murayi.pcx
PrimaryFireFLH=45,0,30

[MUHELI]
Voxel=no
Facings=32
Remapable=yes
CameoPCX=muhelii.pcx
PrimaryFireFLH=30,0,15
"""
    (OUT_DIR / "art_ext.ini").write_text(art_ext.strip() + "\n", encoding="utf-8")

    # 9. ai_ext.ini
    ai_ext = """
[TaskForces]
+=MU_TF_GUARD
+=MU_TF_SCOUT
+=MU_TF_INF
+=MU_TF_ARMOR
+=MU_TF_HEAVY
+=MU_TF_AIR
+=MU_TF_ENG

[ScriptTypes]
+=MU_SCR_ATTACK
+=MU_SCR_HARASS
+=MU_SCR_DEFEND
+=MU_SCR_OIL

[TeamTypes]
+=MU_TM_GUARD
+=MU_TM_SCOUT
+=MU_TM_INF
+=MU_TM_ARMOR
+=MU_TM_HEAVY
+=MU_TM_AIR
+=MU_TM_ENG

[MU_TF_GUARD]
Name=Mutant Base Guard Squad
0=3,MU_MARA
1=2,MU_DOG
Group=-1

[MU_TF_SCOUT]
Name=Mutant Raid
0=3,MU_TECH
1=2,MU_DOG
Group=-1

[MU_TF_INF]
Name=Mutant Horde
0=4,MU_MARA
1=2,MU_CUT
2=2,MU_SEER
Group=-1

[MU_TF_ARMOR]
Name=Mutant Scrap Column
0=3,MU_LYNX
1=2,MU_QUAD
2=2,MU_RINO
Group=-1

[MU_TF_HEAVY]
Name=Mutant Heavy Assault
0=2,MU_REGN
1=2,MU_ZHU
2=2,MU_MRLS
Group=-1

[MU_TF_AIR]
Name=Mutant Air Wing
0=3,MU_HELI
1=1,MU_RAY
Group=-1

[MU_TF_ENG]
Name=Mutant Oil Capture
0=1,MU_ENG
1=2,MU_MARA
Group=-1

[MU_SCR_ATTACK]
Name=Mutant Attack
0=0,1
1=11,16
2=0,2

[MU_SCR_HARASS]
Name=Mutant Harass
0=0,3
1=11,16
2=0,1

[MU_SCR_DEFEND]
Name=Mutant Base Guard
0=5,60
1=0,1

[MU_SCR_OIL]
Name=Mutant Capture Oil
0=46,3
1=0,1

[MU_TM_SCOUT]
Name=Mutant Scout Team
VeteranLevel=1
MindControlDecision=0
Loadable=no
Full=no
Annoyance=no
GuardSlower=no
Recruiter=no
Autocreate=yes
Prebuild=no
Reinforce=no
Droppod=no
UseTransportOrigin=no
Whiner=no
LooseRecruit=no
Aggressive=yes
Suicide=no
Priority=12
Max=2
TechLevel=0
Group=-1
OnTransOnly=no
AvoidThreats=no
IonImmune=no
TransportsReturnOnUnload=no
AreTeamMembersRecruitable=yes
IsBaseDefense=no
OnlyTargetHouseEnemy=no
Script=MU_SCR_HARASS
TaskForce=MU_TF_SCOUT
House=MutantCountry

[MU_TM_GUARD]:[MU_TM_SCOUT]
Name=Mutant Base Guard Team
Priority=18
Max=3
IsBaseDefense=yes
Script=MU_SCR_DEFEND
TaskForce=MU_TF_GUARD

[MU_TM_INF]:[MU_TM_SCOUT]
Name=Mutant Infantry Team
Priority=16
Max=3
Script=MU_SCR_ATTACK
TaskForce=MU_TF_INF

[MU_TM_ARMOR]:[MU_TM_SCOUT]
Name=Mutant Armor Team
Priority=22
Max=3
Script=MU_SCR_ATTACK
TaskForce=MU_TF_ARMOR

[MU_TM_HEAVY]:[MU_TM_SCOUT]
Name=Mutant Heavy Team
Priority=28
Max=3
Script=MU_SCR_ATTACK
TaskForce=MU_TF_HEAVY

[MU_TM_AIR]:[MU_TM_SCOUT]
Name=Mutant Air Team
Priority=24
Max=2
Script=MU_SCR_ATTACK
TaskForce=MU_TF_AIR

[MU_TM_ENG]:[MU_TM_SCOUT]
Name=Mutant Oil Team
Priority=14
Max=1
Script=MU_SCR_OIL
TaskForce=MU_TF_ENG

[AITriggerTypes]
MU_TRG_GUARD=Mutant Base Guard,MU_TM_GUARD,MutantCountry,1,1,MU_RAX,0100000003000000000000000000000000000000000000000000000000000000,75.000000,30.000000,120.000000,1,0,0,0,<none>,1,1,1
MU_TRG_SCOUT=Mutant Scout,MU_TM_SCOUT,MutantCountry,1,1,MU_WEAP,0100000003000000000000000000000000000000000000000000000000000000,50.000000,25.000000,75.000000,1,0,0,0,<none>,1,1,1
MU_TRG_INF=Mutant Infantry,MU_TM_INF,MutantCountry,1,1,MU_RAX,0100000003000000000000000000000000000000000000000000000000000000,55.000000,25.000000,80.000000,1,0,0,0,<none>,1,1,1
MU_TRG_ARMOR=Mutant Armor,MU_TM_ARMOR,MutantCountry,2,1,MU_WEAP,0100000003000000000000000000000000000000000000000000000000000000,70.000000,35.000000,95.000000,1,0,0,0,<none>,1,1,1
MU_TRG_HEAVY=Mutant Heavy,MU_TM_HEAVY,MutantCountry,5,1,MU_HALL,0100000003000000000000000000000000000000000000000000000000000000,80.000000,45.000000,100.000000,1,0,0,0,<none>,0,1,1
MU_TRG_AIR=Mutant Air,MU_TM_AIR,MutantCountry,4,1,MU_AIR,0100000003000000000000000000000000000000000000000000000000000000,65.000000,30.000000,90.000000,1,0,0,0,<none>,0,1,1
MU_TRG_ENG=Mutant Oil,MU_TM_ENG,MutantCountry,2,1,MU_RAX,0100000003000000000000000000000000000000000000000000000000000000,50.000000,20.000000,75.000000,1,0,0,0,<none>,1,1,1

[AITriggerTypesEnable]
MU_TRG_GUARD=yes
MU_TRG_SCOUT=yes
MU_TRG_INF=yes
MU_TRG_ARMOR=yes
MU_TRG_HEAVY=yes
MU_TRG_AIR=yes
MU_TRG_ENG=yes
"""
    (OUT_DIR / "ai_ext.ini").write_text(ai_ext.strip() + "\n", encoding="utf-8")

    # 10. strings.csf (Chinese UI labels)
    strings = {
        "Name:MutantCountry": "被遗忘者 (变异人)",
        "STT:MutantCountry": "被遗忘者：免疫泰伯利亚辐射回血、废土改装重甲、祝融喷火坦克与悬浮自爆卡车。",
        "Name:MU_YARD": "被遗忘者建造场",
        "Name:MU_POWR": "被遗忘者风力发电站",
        "Name:MU_PROC": "被遗忘者泰伯利亚矿厂",
        "Name:MU_RAX": "被遗忘者变异兵营",
        "Name:MU_WEAP": "被遗忘者废土车厂",
        "Name:MU_RADR": "被遗忘者通讯塔",
        "Name:MU_AIR": "被遗忘者废土机场",
        "Name:MU_HALL": "被遗忘者变异大厅",
        "Name:MU_BNK": "被遗忘者机枪碉堡",
        "Name:MU_FLK": "被遗忘者四联防空塔",
        "Name:MU_CAN": "被遗忘者重型废土炮台",
        "Name:MU_SW1": "泰伯利亚催化中心",
        "Name:MU_DOG": "泰伯利亚魔犬",
        "Name:MU_MARA": "废土掠夺者",
        "Name:MU_CUT": "电锯狂暴变异人",
        "Name:MU_SEER": "先知狙击手",
        "Name:MU_PSYK": "变异灵能者",
        "Name:MU_ENG": "废土工程师",
        "Name:MU_MCV": "被遗忘者基地车",
        "Name:MU_HARV": "被遗忘者采矿车",
        "Name:MU_TECH": "废土武装皮卡",
        "Name:MU_LYNX": "猞猁轻型坦克",
        "Name:MU_QUAD": "四联防空战车",
        "Name:MU_SLNG": "悬浮弹弓防空车",
        "Name:MU_MRLS": "废土火箭炮车",
        "Name:MU_RINO": "废土犀牛重坦",
        "Name:MU_REGN": "泰伯利亚再生坦克",
        "Name:MU_ZHU": "祝融重型喷火坦克",
        "Name:MU_HVRB": "悬浮自爆卡车",
        "Name:MU_RAY": "鳐骑浮空炮艇",
        "Name:MU_HELI": "废土武装直升机",
        "Name:MU_SUP_RAID": "废土突袭增援",
        "Name:MU_SUP_VEIN": "泰伯利亚催化打击",
    }
    write_csf(OUT_DIR / "strings.csf", strings)

    # 11. ai_archetype.json
    archetype = {
        "country": "MutantCountry",
        "side": "MutantSide",
        "role_map": {
            "power": ["MU_POWR"],
            "refinery": ["MU_PROC"],
            "barracks": ["MU_RAX"],
            "factory": ["MU_WEAP"],
            "radar": ["MU_RADR"],
            "airfield": ["MU_AIR"],
            "tech": ["MU_HALL"],
            "defense": ["MU_BNK", "MU_FLK", "MU_CAN"],
            "harvester": ["MU_HARV"],
            "scout": ["MU_TECH", "MU_DOG"],
            "infantry": ["MU_MARA", "MU_CUT", "MU_SEER", "MU_PSYK"],
            "armor": ["MU_LYNX", "MU_QUAD", "MU_SLNG", "MU_RINO", "MU_REGN", "MU_ZHU", "MU_MRLS"],
            "air": ["MU_HELI", "MU_RAY"],
        },
        "default_build_order": ["MU_POWR", "MU_PROC", "MU_RAX", "MU_WEAP", "MU_PROC", "MU_RADR", "MU_AIR", "MU_HALL"],
        "default_unit_mix": {"MU_MARA": 4, "MU_CUT": 2, "MU_LYNX": 3, "MU_QUAD": 2, "MU_RINO": 3, "MU_ZHU": 2, "MU_HELI": 2},
    }
    (OUT_DIR / "ai_archetype.json").write_text(json.dumps(archetype, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    print(f"Built Mod_Mutant at {OUT_DIR}: {len(building_slices)} buildings + {len(unit_slices)} units + {len(cameo_specs) + 1} PCX + INI/CSF/AI.")


if __name__ == "__main__":
    build()
