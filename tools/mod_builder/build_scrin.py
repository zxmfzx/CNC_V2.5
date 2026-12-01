#!/usr/bin/env python3
"""
Build `dist/CNC_V2.5/Mods/Mod_Scrin` (5th standalone faction: Scrin / 思金人)
from upstream open-source `ABrandau/Shattered-Paradise-SDK` (Code GPL-3.0, Art CC BY-NC).

Key engineering adaptations for VERA20K (RA2/YR + Ares):
- Slices Shattered Paradise's combined building SHPs using exact frame indices
  from `mods/sp/sequences/scrseq.yaml` into clean 4-frame RA2/YR building SHPs
  (`[idle, damaged, idle_shadow, damaged_shadow]`) + buildup `*mk.shp`.
- Uses VERA20K's native Ares per-type `Palette=unitscrin` and high-facing SHP
  vehicle/aircraft art (`Voxel=no`, `Facings=32`) with zero VXL conversion loss.
- Converts Scrin cameos (`*icon.shp` + `cameoscrin.pal`) to 60x48 8-bit indexed PCX.
- Sets `TiberiumProof=yes` / `TiberiumHeal=yes` on Scrin bio units so they
  automatically heal in Tiberium when `Mod_TiberiumVeins` is also enabled!
"""

from __future__ import annotations

import json
import shutil
import sys
from pathlib import Path

ROOT = Path(r"d:\Project\CNC_V2.5")
SP_ROOT = ROOT / "packages" / "upstream" / "Shattered-Paradise-SDK"
SP_BITS = SP_ROOT / "mods" / "sp" / "bits"
OUT_DIR = ROOT / "dist" / "CNC_V2.5" / "Mods" / "Mod_Scrin"

sys.path.insert(0, str(ROOT / "tools" / "mod_builder"))
from common import (
    extract_shp_frame0_pcx,
    make_cameo_pcx_from_image,
    read_shp_info,
    slice_shp_frames,
    write_csf,
)


def index_files(root: Path) -> dict[str, Path]:
    return {p.name.lower(): p for p in root.rglob("*") if p.is_file()}


def build() -> None:
    if not SP_BITS.is_dir():
        raise SystemExit(f"Upstream SP bits not found: {SP_BITS}")

    sp = index_files(SP_BITS)
    if OUT_DIR.exists():
        shutil.rmtree(OUT_DIR)
    OUT_DIR.mkdir(parents=True, exist_ok=True)

    # 1. Emit Scrin custom palette for all 6 YR theaters (`Palette=scrin` -> `scrin{tem,sno,urb,des,ubn,lun}.pal`)
    unit_pal = sp["unitscrin.pal"]
    cameo_pal = sp["cameoscrin.pal"]
    for ext in ("tem", "sno", "urb", "des", "ubn", "lun"):
        shutil.copy2(unit_pal, OUT_DIR / f"scrin{ext}.pal")

    # 2. Slice Scrin building SHPs into clean RA2/YR [idle, damaged, shadow, shadow_damaged] + buildup *mk.shp
    # Exact frame numbers verified from `mods/sp/sequences/scrseq.yaml`.
    building_slices = [
        # (out_stem, src_shp, idle_f, dmg_f, make_len, shadow_idle, shadow_dmg)
        ("scyard", "drached.shp", 35, 35, 0, 71, 71),
        ("scpowr", "scrpowr.shp", 31, 41, 30, -1, -1),
        ("scapwr", "scradvpowr.shp", 31, 41, 30, -1, -1),
        ("scrax", "scrrax.shp", 40, 41, 38, -1, -1),
        ("scproc", "scrproc.shp", 30, 31, 30, 64, 66),
        ("scweap", "scrweap.shp", 49, 60, 39, -1, -1),
        ("scradr", "scrradr.shp", 30, 47, 29, -1, -1),
        ("scair", "scrair.shp", 30, 53, 29, -1, -1),
        ("sctech", "scrtech.shp", 30, 31, 29, -1, -1),
        ("scneed", "scrneedler.shp", 92, 93, 25, 186, 187),
        ("scdrne", "scrdrone.shp", 29, 30, 28, -1, -1),
        ("sctrac", "scrtractor.shp", 31, 64, 25, 128, 161),
        ("scsw1", "scrsw1.shp", 30, 41, 29, -1, -1),
    ]
    sliced_count = 0
    for stem, src_name, idle_f, dmg_f, make_len, sh_idle, sh_dmg in building_slices:
        src = sp.get(src_name)
        if not src:
            print(f"[WARN] Missing SP building SHP: {src_name}")
            continue
        info = read_shp_info(src)
        half = info["frames"] // 2
        if sh_idle < 0:
            sh_idle = idle_f + half if idle_f + half < info["frames"] else -1
        if sh_dmg < 0:
            sh_dmg = dmg_f + half if dmg_f + half < info["frames"] else -1
        slice_shp_frames(src, OUT_DIR / f"{stem}.shp", [idle_f, dmg_f, sh_idle, sh_dmg])
        if make_len > 0:
            make_frames = list(range(make_len))
            make_shadows = [i + half if i + half < info["frames"] else -1 for i in make_frames]
            slice_shp_frames(src, OUT_DIR / f"{stem}mk.shp", make_frames + make_shadows)
        sliced_count += 1

    # Also copy drachedmake.shp as scyardmk.shp if present
    if "drachedmake.shp" in sp:
        shutil.copy2(sp["drachedmake.shp"], OUT_DIR / "scyardmk.shp")

    # 3. Copy & slice Scrin SHP vehicles, aircraft, and infantry
    # Vehicles/aircraft with clean 32-facing body (+ optional 32 shadow)
    unit_slices = [
        # (out_stem, src_shp, frame_list_or_None_for_direct_copy)
        ("scdrach", "drache.shp", list(range(1, 33)) + list(range(37, 69))),
        ("scharv", "scrharv.shp", None),       # 64 frames (32 body + 32 shadow)
        ("scmbt", "scrmbt2.shp", list(range(0, 32)) + list(range(64, 96))),
        ("scscorp", "scrscorpion.shp", list(range(0, 32)) + list(range(128, 160))),
        ("scmine", "scrmobmine.shp", None),    # 64 frames (32 body + 32 shadow)
        ("scglid2", "scrglyder.shp", list(range(32, 64)) + list(range(96, 128))),
        ("scstrm", "stormrider.shp", None),    # 32 frames
        ("scdest", "scrdestroyer.shp", None),  # 32 frames
        ("sccarr", "scrcarrier.shp", None),    # 32 frames
        ("scbshp", "scrbattleship.shp", None), # 32 frames
        ("scdevr", "devourer.shp", list(range(0, 32))),
        # Infantry SHPs (direct copy + explicit Sequences in art_ext.ini)
        ("scbug", "bug.shp", None),
        ("sclegio", "legio.shp", None),
        ("scshark", "shark.shp", None),
        ("scfloat", "float.shp", None),
        ("sccol", "colossi.shp", None),
        ("sceng", "mastermind.shp", None),
    ]
    for stem, src_name, frames in unit_slices:
        src = sp.get(src_name)
        if not src:
            print(f"[WARN] Missing SP unit SHP: {src_name}")
            continue
        if frames is None:
            shutil.copy2(src, OUT_DIR / f"{stem}.shp")
        else:
            slice_shp_frames(src, OUT_DIR / f"{stem}.shp", frames)

    # 4. Generate 8-bit indexed PCX cameos (60x48) & flag (45x21)
    accent = (125, 75, 225)  # Scrin alien violet-blue
    make_cameo_pcx_from_image(None, OUT_DIR / "scflagi.pcx", "SCRIN", accent, target_size=(45, 21))

    cameo_specs = [
        ("scyardi.pcx", "drachedicon.shp", "HIVE YARD"),
        ("scpowri.pcx", "scrpowricon.shp", "REACTOR"),
        ("scapwri.pcx", "scradvpowricon.shp", "ADV REACT"),
        ("scraxi.pcx", "scrraxicon.shp", "PORTAL"),
        ("scproci.pcx", "scrprocicon.shp", "EXTRACTOR"),
        ("scweapi.pcx", "scrweapicon.shp", "WARP SPHR"),
        ("scradri.pcx", "scrradricon.shp", "NERVE CTR"),
        ("scairi.pcx", "scrairicon.shp", "GRAV STAB"),
        ("sctechi.pcx", "scrtechicon.shp", "TECH ASMB"),
        ("scneedi.pcx", "scrneedlericon.shp", "NEEDLER"),
        ("scdrnei.pcx", "scrdroneicon.shp", "DRONE TWR"),
        ("sctraci.pcx", "scrtractoricon.shp", "STORM COL"),
        ("scsw1i.pcx", "scrsw1icon.shp", "RIFT GEN"),
        ("scmcvi.pcx", "drachedicon.shp", "DRACHE"),
        ("scharvi.pcx", "scrharvicon.shp", "HARVESTER"),
        ("scmbti.pcx", "scrmbticon.shp", "SEEKER"),
        ("scscorpi.pcx", "scrscorpionicon.shp", "SCORPION"),
        ("scminei.pcx", "scrmobmineicon.shp", "SPORE"),
        ("scglid2i.pcx", "glider2icon.shp", "GLIDER"),
        ("scstrmi.pcx", "stormridericon.shp", "STORMRDR"),
        ("scdevri.pcx", "devourericon.shp", "DEVOURER"),
        ("scdesti.pcx", "scrdestroyericon.shp", "DESTROYER"),
        ("sccarri.pcx", "scrcarriericon.shp", "CARRIER"),
        ("scbshpi.pcx", "scrbattleshipicon.shp", "MOTHERSHP"),
        ("scbugi.pcx", "bugicon.shp", "SWARM"),
        ("sclegioi.pcx", "scrlegio.shp", "LEGION"),
        ("scsharki.pcx", "sharkicon.shp", "RIPPER"),
        ("scfloati.pcx", "scrfloater.shp", "FLOATER"),
        ("sccoli.pcx", "colossiicon.shp", "COLOSSUS"),
        ("scengi.pcx", "mastermindicon.shp", "ASSIMILTR"),
        ("scsdrpi.pcx", "bugicon.shp", "WARP SWARM"),
        ("scsrfri.pcx", "scrsw1icon.shp", "ION STORM"),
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
        "Name=Mod_Scrin (5th Faction)\n"
        "Version=1.0\n"
        "Author=ABrandau / Shattered Paradise (ported for CNC_V2.5)\n"
        "About=Standalone 5th faction Scrin (Alien Tiberium Air & Bio Armada). Zero vanilla changes.\n"
        "Terms=Code GPL-3.0, Art CC BY-NC (Non-Commercial Attribution). See CREDITS.txt.\n"
        "\n"
        "[Extensions]\n"
        "Ares=yes\n",
        encoding="utf-8",
    )

    # 6. rules_append.ini (additive comma-list keys)
    (OUT_DIR / "rules_append.ini").write_text(
        "[General]\n"
        "BaseUnit=SC_MCV\n"
        "PrerequisitePower=SC_POWR,SC_APWR\n"
        "PrerequisiteFactory=SC_WEAP\n"
        "PrerequisiteBarracks=SC_RAX\n"
        "PrerequisiteRadar=SC_RADR\n"
        "PrerequisiteTech=SC_TECH\n"
        "PrerequisiteProc=SC_PROC\n"
        "\n"
        "[AI]\n"
        "BuildConst=SC_YARD\n"
        "BuildPower=SC_POWR\n"
        "BuildRefinery=SC_PROC\n"
        "BuildBarracks=SC_RAX\n"
        "BuildWeapons=SC_WEAP\n"
        "BuildTech=SC_TECH\n"
        "BuildRadar=SC_RADR\n"
        "BuildDummy=SC_POWR\n"
        "HarvesterUnit=SC_HARV\n",
        encoding="utf-8",
    )

    # 7. rules_ext.ini (100% additive SC_* namespace)
    rules_ext = """
; ============================================================================
; Mod_Scrin - Standalone 5th Faction (Scrin / 思金人)
; Source assets: ABrandau/Shattered-Paradise-SDK (Code GPL-3.0, Art CC BY-NC)
; ============================================================================

[SC_RULES_HEADER]
; Guard section so no real section is first in an included file under Ares

[Sides]
ScrinSide=ScrinCountry

[Countries]
+=ScrinCountry

[ScrinSide]
Crew=SC_BUG
Engineer=SC_ENG
Technician=SC_BUG
DefaultDisguise=SC_BUG
SurvivorDivisor=100
AI.BaseDefenses=SC_NEED,SC_DRNE,SC_TRAC
AI.BaseDefenseCounts=6,4,2
ParaDrop.Types=SC_LEGIO,SC_BUG
ParaDrop.Num=4,4
ToolTipColor=190,140,255

[ScrinCountry]
UIName=Name:ScrinCountry
Name=ScrinCountry
Suffix=Yuri
Prefix=Y
Color=Purple
Multiplay=yes
Side=ScrinSide
SmartAI=yes
File.Flag=scflagi.pcx
MenuText.Status=STT:ScrinCountry
ListIndex=12
RandomSelectionWeight=1
AIRandomSelectionWeight=1

[BuildingTypes]
+=SC_YARD
+=SC_POWR
+=SC_APWR
+=SC_PROC
+=SC_RAX
+=SC_WEAP
+=SC_RADR
+=SC_AIR
+=SC_TECH
+=SC_NEED
+=SC_DRNE
+=SC_TRAC
+=SC_SW1

[InfantryTypes]
+=SC_BUG
+=SC_LEGIO
+=SC_SHARK
+=SC_FLOAT
+=SC_COL
+=SC_ENG

[VehicleTypes]
+=SC_MCV
+=SC_HARV
+=SC_MBT
+=SC_SCORP
+=SC_MINE
+=SC_GLID2
+=SC_DEVR
+=SC_DEST
+=SC_CARR
+=SC_BSHP

[AircraftTypes]
+=SC_STRM

[SuperWeaponTypes]
+=SC_SUP_SWARM
+=SC_SUP_STORM

[Warheads]
+=SC_PlasmaWH
+=SC_IonWH
+=SC_AcidWH

; ========================
; Scrin Buildings
; ========================

[SC_YARD]:[YACNST]
UIName=Name:SC_YARD
Name=Scrin Drone Ship Hive
Image=SCYARD
TechLevel=-1
AIBasePlanningSide=-1
UndeploysInto=SC_MCV
Owner=ScrinCountry
Strength=1200
AIBuildThis=yes

[SC_POWR]:[YAPOWR]
UIName=Name:SC_POWR
Name=Scrin Bio Reactor
Image=SCPOWR
Prerequisite=SC_YARD
Owner=ScrinCountry
Power=180
Cost=600
AIBasePlanningSide=-1

[SC_APWR]:[NANRCT]
UIName=Name:SC_APWR
Name=Scrin Advanced Reactor
Image=SCAPWR
Prerequisite=SC_YARD,SC_RADR
Owner=ScrinCountry
TechLevel=5
Power=500
Cost=1100
AIBasePlanningSide=-1

[SC_PROC]:[GAREFN]
UIName=Name:SC_PROC
Name=Scrin Tiberium Extractor
Image=SCPROC
Prerequisite=SC_POWR,SC_YARD
FreeUnit=SC_HARV
Owner=ScrinCountry
Cost=2000
Adjacent=4
AIBasePlanningSide=-1

[SC_RAX]:[YABRCK]
UIName=Name:SC_RAX
Name=Scrin Spawning Portal
Image=SCRAX
Prerequisite=SC_POWR,SC_YARD
Owner=ScrinCountry
Cost=500
AIBasePlanningSide=-1

[SC_WEAP]:[YAWEAP]
UIName=Name:SC_WEAP
Name=Scrin Warp Sphere
Image=SCWEAP
Prerequisite=SC_PROC,SC_RAX,SC_YARD
Owner=ScrinCountry
Cost=2000
Adjacent=4
AIBasePlanningSide=-1

[SC_RADR]:[NAPSIS]
UIName=Name:SC_RADR
Name=Scrin Nerve Center
Image=SCRADR
Prerequisite=SC_PROC,SC_YARD
Owner=ScrinCountry
TechLevel=4
Cost=1000
Power=-50
SuperWeapon=none
AIBasePlanningSide=-1

[SC_AIR]:[GAAIRC]
UIName=Name:SC_AIR
Name=Scrin Gravity Stabilizer
Image=SCAIR
Prerequisite=SC_RADR,SC_YARD
Owner=ScrinCountry
ForbiddenHouses=none
TechLevel=5
Cost=1200
Power=-50
NumberOfDocks=4
AIBasePlanningSide=-1

[SC_TECH]:[YATECH]
UIName=Name:SC_TECH
Name=Scrin Technology Assembler
Image=SCTECH
Prerequisite=SC_WEAP,SC_RADR,SC_YARD
Owner=ScrinCountry
TechLevel=7
Cost=2000
Power=-100
Strength=850
SuperWeapon=SC_SUP_SWARM
SuperWeapon2=SC_SUP_STORM
AIBasePlanningSide=-1

[SC_NEED]:[ATESLA]
UIName=Name:SC_NEED
Name=Scrin Needle Turret
Image=SCNEED
BuildCat=Combat
Prerequisite=SC_RAX,SC_YARD
Owner=ScrinCountry
TechLevel=2
Cost=750
Strength=420
Power=-25
Powered=no
Turret=no
Primary=SC_PlasmaBeam
ElitePrimary=SC_PlasmaBeamE
Secondary=none
AIBasePlanningSide=-1

[SC_DRNE]:[ATESLA]
UIName=Name:SC_DRNE
Name=Scrin Drone Defense
Image=SCDRNE
BuildCat=Combat
Prerequisite=SC_RADR,SC_YARD
Owner=ScrinCountry
TechLevel=4
Cost=1000
Strength=500
Power=-40
Powered=yes
Turret=no
Primary=SC_IonPulse
ElitePrimary=SC_IonPulse
Secondary=none
AntiAirValue=30
AIBasePlanningSide=-1

[SC_TRAC]:[ATESLA]
UIName=Name:SC_TRAC
Name=Scrin Storm Column
Image=SCTRAC
BuildCat=Combat
Prerequisite=SC_TECH,SC_YARD
Owner=ScrinCountry
TechLevel=8
Cost=1750
Strength=650
Power=-100
Powered=yes
Turret=no
Primary=SC_StormBolt
ElitePrimary=SC_StormBolt
Secondary=none
AIBasePlanningSide=-1

[SC_SW1]:[GAWEAT]
UIName=Name:SC_SW1
Name=Scrin Rift Generator
Image=SCSW1
BuildCat=Combat
Prerequisite=SC_TECH,SC_YARD
Owner=ScrinCountry
TechLevel=10
Cost=5000
Power=-200
BuildLimit=1
SuperWeapon=SC_SUP_STORM
AIBasePlanningSide=-1

; ========================
; Scrin Infantry (TiberiumProof + TiberiumHeal synergize with Mod_TiberiumVeins)
; ========================

[SC_BUG]:[INIT]
UIName=Name:SC_BUG
Name=Scrin Swarm Drone
Image=SCBUG
Prerequisite=SC_RAX
Owner=ScrinCountry
TechLevel=1
Cost=200
Strength=110
Speed=5
TiberiumProof=yes
TiberiumHeal=yes
Primary=SC_AcidSpit
ElitePrimary=SC_AcidSpitE
ThreatPosed=15

[SC_LEGIO]:[INIT]
UIName=Name:SC_LEGIO
Name=Scrin Shock Legionnaire
Image=SCLEGIO
Prerequisite=SC_RAX
Owner=ScrinCountry
TechLevel=2
Cost=350
Strength=135
Speed=5
TiberiumProof=yes
TiberiumHeal=yes
Primary=SC_PlasmaRifle
ElitePrimary=SC_PlasmaRifleE
ThreatPosed=20

[SC_SHARK]:[BRUTE]
UIName=Name:SC_SHARK
Name=Scrin Tiberium Ripper
Image=SCSHARK
Prerequisite=SC_RAX,SC_RADR
Owner=ScrinCountry
TechLevel=4
Cost=550
Strength=240
Speed=5
TiberiumProof=yes
TiberiumHeal=yes
Primary=SC_AcidSpitE
ThreatPosed=28

[SC_FLOAT]:[JUMPJET]
UIName=Name:SC_FLOAT
Name=Scrin Plasma Floater
Image=SCFLOAT
Prerequisite=SC_RAX,SC_RADR
Owner=ScrinCountry
TechLevel=5
Cost=650
Strength=135
Speed=6
TiberiumProof=yes
TiberiumHeal=yes
Primary=SC_IonPulse
ThreatPosed=25

[SC_COL]:[BRUTE]
UIName=Name:SC_COL
Name=Scrin Colossus
Image=SCCOL
Prerequisite=SC_RAX,SC_TECH
Owner=ScrinCountry
TechLevel=8
Cost=1350
Strength=360
Speed=4
TiberiumProof=yes
TiberiumHeal=yes
Primary=SC_HeavyPlasma
ThreatPosed=45

[SC_ENG]:[YENGINEER]
UIName=Name:SC_ENG
Name=Scrin Assimilator
Image=SCENG
Prerequisite=SC_RAX
Owner=ScrinCountry
TechLevel=2
Cost=500
TiberiumProof=yes
TiberiumHeal=yes

; ========================
; Scrin Vehicles (32-facing SHP)
; ========================

[SC_MCV]:[PCV]
UIName=Name:SC_MCV
Name=Scrin Drache MCV
Image=SCDRACH
DeploysInto=SC_YARD
Prerequisite=SC_WEAP
Owner=ScrinCountry
TechLevel=6
Cost=3000
TiberiumProof=yes

[SC_HARV]:[CMIN]
UIName=Name:SC_HARV
Name=Scrin Tiberium Harvester
Image=SCHARV
Prerequisite=SC_WEAP,SC_PROC
Owner=ScrinCountry
TechLevel=2
Cost=1400
TiberiumProof=yes
TiberiumHeal=yes

[SC_MBT]:[LTNK]
UIName=Name:SC_MBT
Name=Scrin Seeker Tank
Image=SCMBT
Prerequisite=SC_WEAP
Owner=ScrinCountry
TechLevel=2
Cost=850
Strength=330
Speed=6
Turret=no
TiberiumProof=yes
Primary=SC_PlasmaBeam
ElitePrimary=SC_PlasmaBeamE
ThreatPosed=25

[SC_SCORP]:[LTNK]
UIName=Name:SC_SCORP
Name=Scrin Scorpion Walker
Image=SCSCORP
Prerequisite=SC_WEAP,SC_RADR
Owner=ScrinCountry
TechLevel=5
Cost=1200
Strength=410
Speed=5
Turret=no
TiberiumProof=yes
Primary=SC_HeavyPlasma
ElitePrimary=SC_HeavyPlasmaE
ThreatPosed=35

[SC_GLID2]:[HTK]
UIName=Name:SC_GLID2
Name=Scrin Hover Glider
Image=SCGLID2
Prerequisite=SC_WEAP
Owner=ScrinCountry
TechLevel=3
Cost=750
Strength=210
Speed=8
Passengers=0
PipScale=none
Category=AFV
SpeedType=Hover
Turret=no
TiberiumProof=yes
Primary=SC_IonPulse
ElitePrimary=SC_IonPulse
Secondary=none
EliteSecondary=none
ThreatPosed=20

[SC_MINE]:[DTRUCK]
UIName=Name:SC_MINE
Name=Scrin Mobile Spore Mine
Image=SCMINE
Prerequisite=SC_WEAP,SC_RADR
Owner=ScrinCountry
RequiredHouses=ScrinCountry
TechLevel=5
Cost=1000
Strength=175
Speed=7
TiberiumProof=yes

; ========================
; Scrin Air Armada (32-facing SHP)
; ========================

[SC_STRM]:[ORCA]
UIName=Name:SC_STRM
Name=Scrin Stormrider
Image=SCSTRM
Prerequisite=SC_AIR
Owner=ScrinCountry
ForbiddenHouses=none
Dock=SC_AIR
Ammo=4
PreventAttackMove=no
TechLevel=5
Cost=1200
Strength=180
Speed=14
Primary=SC_PlasmaBeam
ElitePrimary=SC_PlasmaBeamE
ThreatPosed=30

[SC_DEVR]:[DISK]
UIName=Name:SC_DEVR
Name=Scrin Devourer Gunship
Image=SCDEVR
Prerequisite=SC_WEAP,SC_AIR,SC_TECH
Owner=ScrinCountry
TechLevel=7
Cost=1800
Strength=480
Speed=7
Turret=no
TurretSpins=no
Primary=SC_HeavyPlasma
ElitePrimary=SC_HeavyPlasmaE
Secondary=none
EliteSecondary=none
ThreatPosed=45

[SC_DEST]:[DISK]
UIName=Name:SC_DEST
Name=Scrin Destroyer Cruiser
Image=SCDEST
Prerequisite=SC_WEAP,SC_AIR,SC_TECH
Owner=ScrinCountry
TechLevel=8
Cost=2200
Strength=620
Armor=heavy
Speed=6
Turret=no
TurretSpins=no
Primary=SC_StormBolt
ElitePrimary=SC_StormBolt
Secondary=none
EliteSecondary=none
ThreatPosed=50

[SC_CARR]:[DISK]
UIName=Name:SC_CARR
Name=Scrin Planetary Assault Carrier
Image=SCCARR
Prerequisite=SC_WEAP,SC_AIR,SC_TECH
Owner=ScrinCountry
TechLevel=9
Cost=2700
Strength=800
Armor=heavy
Speed=5
Turret=no
TurretSpins=no
Primary=SC_StormBolt
ElitePrimary=SC_StormBolt
Secondary=none
EliteSecondary=none
ThreatPosed=60

[SC_BSHP]:[ZEP]
UIName=Name:SC_BSHP
Name=Scrin Mothership Dreadnought
Image=SCBSHP
Prerequisite=SC_WEAP,SC_AIR,SC_TECH
Owner=ScrinCountry
TechLevel=10
Cost=3800
Strength=1350
Speed=3
BuildLimit=1
Primary=SC_MothershipBeam
ElitePrimary=SC_MothershipBeam
ThreatPosed=80

; ========================
; Scrin High-Tech Sidebar Skills (No Skill Tree)
; ========================

[SC_SUP_SWARM]
UIName=Name:SC_SUP_SWARM
Name=Scrin Warp Swarm Drop
Type=UnitDelivery
Action=Custom
IsPowered=no
RechargeTime=6
Deliver.Types=SC_LEGIO,SC_BUG,SC_BUG,SC_MBT
SW.Deferment=20
Deliver.Owner=invoker
SidebarPCX=scsdrpi.pcx
SW.AITargeting=Self

[SC_SUP_STORM]
UIName=Name:SC_SUP_STORM
Name=Scrin Ion Rift Strike
Type=GenericWarhead
Action=Custom
IsPowered=no
RechargeTime=7
SW.Warhead=SC_IonWH
SW.Damage=280
SW.Animation=TWLT070
SidebarPCX=scsrfri.pcx
SW.AITargeting=Offensive

; ========================
; Scrin Weapons & Warheads
; ========================

[SC_AcidSpit]
Damage=20
ROF=40
Range=4.5
Projectile=InvisibleLow
Speed=100
Warhead=SC_AcidWH
Report=DesolatorAttack

[SC_AcidSpitE]:[SC_AcidSpit]
Damage=30
ROF=32
Range=5

[SC_PlasmaRifle]
Damage=25
ROF=45
Range=5
Projectile=InvisibleLow
Speed=100
Warhead=SC_PlasmaWH
Report=InitiateAttack
IsLaser=true
LaserInnerColor=210,130,255
LaserOuterColor=110,40,220
LaserDuration=10

[SC_PlasmaRifleE]:[SC_PlasmaRifle]
Damage=36
ROF=36
Range=5.5

[SC_PlasmaBeam]
Damage=50
ROF=55
Range=5.5
Projectile=InvisibleLow
Speed=100
Warhead=SC_PlasmaWH
Report=PrismTankAttack
IsLaser=true
LaserInnerColor=200,150,255
LaserOuterColor=90,40,240
LaserDuration=14

[SC_PlasmaBeamE]:[SC_PlasmaBeam]
Damage=70
ROF=45
Range=6.25

[SC_HeavyPlasma]
Damage=90
ROF=70
Range=6.25
Projectile=InvisibleLow
Speed=100
Warhead=SC_PlasmaWH
Report=PrismTankAttack
IsLaser=true
LaserInnerColor=230,170,255
LaserOuterColor=130,30,255
LaserDuration=18

[SC_HeavyPlasmaE]:[SC_HeavyPlasma]
Damage=120
ROF=58
Range=7

[SC_IonPulse]
Damage=24
ROF=45
Range=6
Projectile=AAHeatSeeker2
Speed=55
Warhead=SC_IonWH
Report=SentryGunAttack
Burst=2

[SC_StormBolt]
Damage=110
ROF=75
Range=7
Projectile=InvisibleLow
Speed=100
Warhead=SC_IonWH
Report=TeslaCoilAttack
IsElectricBolt=true

[SC_MothershipBeam]
Damage=175
ROF=95
Range=7.5
Projectile=InvisibleLow
Speed=100
Warhead=SC_IonWH
Report=WeatherStrike
IsLaser=true
LaserInnerColor=255,220,255
LaserOuterColor=150,60,255
LaserDuration=25

[SC_PlasmaWH]
CellSpread=0.4
PercentAtMax=0.5
Wall=yes
Wood=yes
Verses=65%,60%,55%,90%,90%,85%,80%,70%,55%,100%,100%
InfDeath=4
AnimList=XGRYSML1

[SC_IonWH]
CellSpread=1.0
PercentAtMax=0.5
Wall=yes
Wood=yes
Verses=75%,70%,65%,85%,90%,85%,80%,70%,55%,100%,100%
InfDeath=5
AnimList=TWLT070,XGRYMED1

[SC_AcidWH]
CellSpread=0.6
PercentAtMax=0.5
Wall=no
Wood=yes
Verses=100%,100%,90%,60%,50%,40%,50%,40%,30%,100%,100%
InfDeath=6
AnimList=XGRYSML1
"""
    (OUT_DIR / "rules_ext.ini").write_text(rules_ext.strip() + "\n", encoding="utf-8")

    # 8. art_ext.ini (custom palette `scrin` -> `scrin{tem,sno,urb,des,ubn,lun}.pal` + 32-facing SHP + clean standalone buildings)
    art_ext = """
; ============================================================================
; Mod_Scrin Art Definitions (Native Ares Palette=scrin + 32-facing SHP)
; ============================================================================

[SC_ART_HEADER]
; Guard section so the first real building section always inherits cleanly under Ares

[SCYARD]
Image=SCYARD
Buildup=SCYARDMK
Palette=scrin
Remapable=yes
Normalized=yes
NewTheater=no
DemandLoadBuildup=true
FreeBuildup=true
Height=6
Foundation=4x4
CameoPCX=scyardi.pcx

[SCPOWR]
Image=SCPOWR
Buildup=SCPOWRMK
Palette=scrin
Remapable=yes
Normalized=yes
NewTheater=no
DemandLoadBuildup=true
FreeBuildup=true
Height=4
Foundation=2x2
CameoPCX=scpowri.pcx

[SCAPWR]
Image=SCAPWR
Buildup=SCAPWRMK
Palette=scrin
Remapable=yes
Normalized=yes
NewTheater=no
DemandLoadBuildup=true
FreeBuildup=true
Height=6
Foundation=3x3
CameoPCX=scapwri.pcx

[SCPROC]
Image=SCPROC
Buildup=SCPROCMK
Palette=scrin
Remapable=yes
Normalized=yes
NewTheater=no
DemandLoadBuildup=true
FreeBuildup=true
Height=5
Foundation=3x4
CameoPCX=scproci.pcx

[SCRAX]
Image=SCRAX
Buildup=SCRAXMK
Palette=scrin
Remapable=yes
Normalized=yes
NewTheater=no
DemandLoadBuildup=true
FreeBuildup=true
Height=6
Foundation=3x2
CameoPCX=scraxi.pcx

[SCWEAP]
Image=SCWEAP
Buildup=SCWEAPMK
Palette=scrin
Remapable=yes
Normalized=yes
NewTheater=no
DemandLoadBuildup=true
FreeBuildup=true
Height=6
Foundation=3x4
CameoPCX=scweapi.pcx

[SCRADR]
Image=SCRADR
Buildup=SCRADRMK
Palette=scrin
Remapable=yes
Normalized=yes
NewTheater=no
DemandLoadBuildup=true
FreeBuildup=true
Height=7
Foundation=2x2
CameoPCX=scradri.pcx

[SCAIR]
Image=SCAIR
Buildup=SCAIRMK
Palette=scrin
Remapable=yes
Normalized=yes
NewTheater=no
Flat=yes
DemandLoadBuildup=true
FreeBuildup=true
Height=6
Foundation=3x3
DockingOffset0=-128,-128,0
DockingOffset1=128,-128,0
DockingOffset2=-128,128,0
DockingOffset3=128,128,0
CameoPCX=scairi.pcx

[SCTECH]
Image=SCTECH
Buildup=SCTECHMK
Palette=scrin
Remapable=yes
Normalized=yes
NewTheater=no
DemandLoadBuildup=true
FreeBuildup=true
Height=8
Foundation=2x2
CameoPCX=sctechi.pcx

[SCNEED]
Image=SCNEED
Buildup=SCNEEDMK
Palette=scrin
Remapable=yes
Normalized=yes
NewTheater=no
DemandLoadBuildup=true
FreeBuildup=true
Height=4
PrimaryFireFLH=60,0,120
Foundation=1x1
CameoPCX=scneedi.pcx

[SCDRNE]
Image=SCDRNE
Buildup=SCDRNEMK
Palette=scrin
Remapable=yes
Normalized=yes
NewTheater=no
DemandLoadBuildup=true
FreeBuildup=true
Height=4
PrimaryFireFLH=60,0,140
Foundation=1x1
CameoPCX=scdrnei.pcx

[SCTRAC]
Image=SCTRAC
Buildup=SCTRACMK
Palette=scrin
Remapable=yes
Normalized=yes
NewTheater=no
DemandLoadBuildup=true
FreeBuildup=true
Height=6
PrimaryFireFLH=0,0,260
Foundation=1x1
CameoPCX=sctraci.pcx

[SCSW1]
Image=SCSW1
Buildup=SCSW1MK
Palette=scrin
Remapable=yes
Normalized=yes
NewTheater=no
DemandLoadBuildup=true
FreeBuildup=true
Height=6
Foundation=3x3
CameoPCX=scsw1i.pcx

; --- Scrin Infantry Sequences (mapped from scrseq.yaml) ---
[SCBugSequence]
Ready=0,1,1
Guard=0,1,1
Walk=8,8,8
Idle1=71,14,0,E
Idle2=86,13,0,W
FireUp=98,5,5
Die1=138,11,0
Die2=149,10,0
Crawl=8,8,8
Prone=0,1,1
FireProne=98,5,5

[SCLegioSequence]
Ready=0,1,1
Guard=0,1,1
Walk=8,8,8
Idle1=72,13,0,E
Idle2=85,16,0,W
FireUp=101,6,6
Prone=149,1,1
Crawl=157,8,8
FireProne=221,7,7
Die1=277,7,0
Die2=285,7,0

[SCSharkSequence]
Ready=145,1,1
Guard=145,1,1
Walk=153,16,16
Idle1=0,23,0,E
Idle2=23,25,0,W
FireUp=281,18,18
Die1=130,8,0
Die2=138,7,0
Crawl=153,16,16
Prone=145,1,1
FireProne=281,18,18

[SCFloatSequence]
Ready=0,1,1
Guard=0,1,1
Prone=0,1,1
Walk=8,6,6
Crawl=8,6,6
Idle1=56,19,0,E
Idle2=73,33,0,W
FireUp=109,9,9
FireProne=109,9,9
Die1=180,11,0
Die2=180,11,0

[SCColSequence]
Ready=0,1,1
Guard=0,1,1
Prone=0,1,1
Walk=8,8,8
Crawl=8,8,8
Idle1=136,44,0,E
Idle2=180,27,0,W
FireUp=72,8,8
FireProne=72,8,8
Die1=209,9,0
Die2=218,6,0

[SCEngSequence]
Ready=0,1,1
Guard=0,1,1
Prone=0,1,1
Walk=8,20,20
Crawl=8,20,20
Idle1=256,20,0,E
Idle2=276,21,0,W
FireUp=168,11,11
FireProne=168,11,11
Die1=312,15,0
Die2=312,15,0

[SCBUG]:[INIT]
Image=SCBUG
Palette=scrin
Sequence=SCBugSequence
CameoPCX=scbugi.pcx

[SCLEGIO]:[INIT]
Image=SCLEGIO
Palette=scrin
Sequence=SCLegioSequence
CameoPCX=sclegioi.pcx

[SCSHARK]:[BRUTE]
Image=SCSHARK
Palette=scrin
Sequence=SCSharkSequence
CameoPCX=scsharki.pcx

[SCFLOAT]:[ROCK]
Image=SCFLOAT
Palette=scrin
Sequence=SCFloatSequence
CameoPCX=scfloati.pcx

[SCCOL]:[BRUTE]
Image=SCCOL
Palette=scrin
Sequence=SCColSequence
CameoPCX=sccoli.pcx

[SCENG]:[YENGINEER]
Image=SCENG
Palette=scrin
Sequence=SCEngSequence
CameoPCX=scengi.pcx

; --- Scrin 32-facing SHP Vehicles & Aircraft ---
[SCDRACH]
Voxel=no
Facings=32
Remapable=yes
Palette=scrin
CameoPCX=scmcvi.pcx

[SCHARV]
Voxel=no
Facings=32
Remapable=yes
Palette=scrin
CameoPCX=scharvi.pcx

[SCMBT]
Voxel=no
Facings=32
Remapable=yes
Palette=scrin
CameoPCX=scmbti.pcx
PrimaryFireFLH=40,0,40

[SCSCORP]
Voxel=no
Facings=32
Remapable=yes
Palette=scrin
CameoPCX=scscorpi.pcx
PrimaryFireFLH=45,0,45

[SCGLID2]
Voxel=no
Facings=32
Remapable=yes
Palette=scrin
CameoPCX=scglid2i.pcx
PrimaryFireFLH=35,0,35

[SCMINE]
Voxel=no
Facings=32
Remapable=yes
Palette=scrin
CameoPCX=scminei.pcx

[SCSTRM]
Voxel=no
Facings=32
Remapable=yes
Palette=scrin
CameoPCX=scstrmi.pcx
PrimaryFireFLH=40,0,20

[SCDEVR]
Voxel=no
Facings=32
Remapable=yes
Palette=scrin
CameoPCX=scdevri.pcx
PrimaryFireFLH=50,0,30

[SCDEST]
Voxel=no
Facings=32
Remapable=yes
Palette=scrin
CameoPCX=scdesti.pcx
PrimaryFireFLH=55,0,35

[SCCARR]
Voxel=no
Facings=32
Remapable=yes
Palette=scrin
CameoPCX=sccarri.pcx
PrimaryFireFLH=60,0,40

[SCBSHP]
Voxel=no
Facings=32
Remapable=yes
Palette=scrin
CameoPCX=scbshpi.pcx
PrimaryFireFLH=80,0,50
"""
    (OUT_DIR / "art_ext.ini").write_text(art_ext.strip() + "\n", encoding="utf-8")

    # 9. ai_ext.ini (full 12-trigger skill-tiered Skirmish AI integrated with Mod_SmartAI personalities)
    ai_ext = """
; ============================================================================
; Mod_Scrin Built-in Skirmish AI (Skill-Tiered Rookie / Regular / Pro)
; ============================================================================

[SC_AI_HEADER]
; Guard section

[TaskForces]
+=SC_TF_SWARM
+=SC_TF_RUSH
+=SC_TF_OIL
+=SC_TF_GUARD
+=SC_TF_HARV
+=SC_TF_SNIPE
+=SC_TF_AA
+=SC_TF_GROUND
+=SC_TF_SIEGE
+=SC_TF_AIR
+=SC_TF_FLEET
+=SC_TF_STEAM_A
+=SC_TF_STEAM_B

[ScriptTypes]
+=SC_SCR_ATTACK
+=SC_SCR_GATHER_PUSH
+=SC_SCR_HARV_HUNT
+=SC_SCR_POWER_SNIPE
+=SC_SCR_OIL_CAP
+=SC_SCR_BASE_GUARD
+=SC_SCR_AIR_STRIKE

[TeamTypes]
+=SC_TM_SWARM
+=SC_TM_RUSH
+=SC_TM_OIL
+=SC_TM_GUARD
+=SC_TM_HARV
+=SC_TM_SNIPE
+=SC_TM_AA
+=SC_TM_GROUND
+=SC_TM_SIEGE
+=SC_TM_AIR
+=SC_TM_FLEET
+=SC_TM_STEAM_A
+=SC_TM_STEAM_B

[SC_TF_SWARM]
Name=Scrin Bio Swarm
0=5,SC_BUG
1=4,SC_LEGIO
Group=-1

[SC_TF_RUSH]
Name=Scrin Early Bio Blitz
0=6,SC_BUG
1=4,SC_LEGIO
2=2,SC_SHARK
Group=-1

[SC_TF_OIL]
Name=Scrin Oil Assimilation
0=1,SC_ENG
1=2,SC_BUG
Group=-1

[SC_TF_GUARD]
Name=Scrin Hive Base Guard
0=3,SC_MBT
1=3,SC_GLID2
2=3,SC_LEGIO
Group=-1

[SC_TF_HARV]
Name=Scrin Harvester Hunters
0=4,SC_GLID2
1=3,SC_MBT
Group=-1

[SC_TF_SNIPE]
Name=Scrin Power and Tech Snipers
0=3,SC_FLOAT
1=3,SC_SCORP
2=2,SC_GLID2
Group=-1

[SC_TF_AA]
Name=Scrin Anti-Air Swarm
0=5,SC_GLID2
1=4,SC_FLOAT
Group=-1

[SC_TF_GROUND]
Name=Scrin Ground Assault
0=4,SC_MBT
1=4,SC_SCORP
2=2,SC_GLID2
Group=-1

[SC_TF_SIEGE]
Name=Scrin Colossus Siege
0=3,SC_COL
1=4,SC_SCORP
2=2,SC_MINE
Group=-1

[SC_TF_AIR]
Name=Scrin Stormrider Wing
0=4,SC_STRM
Group=-1

[SC_TF_FLEET]
Name=Scrin Sky Armada
0=3,SC_DEVR
1=2,SC_DEST
2=1,SC_CARR
3=1,SC_BSHP
Group=-1

[SC_TF_STEAM_A]
Name=Scrin Overlord Spear
0=4,SC_SCORP
1=2,SC_DEST
2=1,SC_BSHP
Group=-1

[SC_TF_STEAM_B]
Name=Scrin Overlord Escort
0=4,SC_MBT
1=4,SC_GLID2
2=3,SC_COL
Group=-1

[SC_SCR_ATTACK]
Name=Scrin Frontal Attack
0=0,1
1=0,2
2=11,11

[SC_SCR_GATHER_PUSH]
Name=Scrin Gather and Push
0=54,0
1=53,0
2=0,5
3=0,2
4=0,1
5=11,11

[SC_SCR_HARV_HUNT]
Name=Scrin Harvester Hunt
0=54,0
1=0,3
2=49,0
3=0,9
4=0,1

[SC_SCR_POWER_SNIPE]
Name=Scrin Power and Tech Snipe
0=54,0
1=53,0
2=0,9
3=49,0
4=0,6
5=0,1

[SC_SCR_OIL_CAP]
Name=Scrin Neutral Oil Capture
0=46,131143
1=0,6
2=0,1

[SC_SCR_BASE_GUARD]
Name=Scrin Hive Guard
0=58,1
1=5,10
2=11,11

[SC_SCR_AIR_STRIKE]
Name=Scrin Air Strike
0=54,0
1=0,9
2=0,6
3=0,3
4=0,1

[SC_TM_SWARM]
Name=Scrin Swarm Team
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
Priority=10
Max=3
TechLevel=0
Group=-1
OnTransOnly=no
AvoidThreats=no
IonImmune=no
TransportsReturnOnUnload=no
AreTeamMembersRecruitable=no
IsBaseDefense=no
OnlyTargetHouseEnemy=no
Script=SC_SCR_ATTACK
TaskForce=SC_TF_SWARM
House=ScrinCountry

[SC_TM_RUSH]:[SC_TM_SWARM]
Name=Scrin Early Blitz Team
Priority=16
Max=2
TaskForce=SC_TF_RUSH

[SC_TM_OIL]:[SC_TM_SWARM]
Name=Scrin Oil Capture Team
Priority=22
Max=1
Aggressive=no
AvoidThreats=yes
Script=SC_SCR_OIL_CAP
TaskForce=SC_TF_OIL

[SC_TM_GUARD]:[SC_TM_SWARM]
Name=Scrin Base Guard Team
Priority=18
Max=3
IsBaseDefense=yes
Script=SC_SCR_BASE_GUARD
TaskForce=SC_TF_GUARD

[SC_TM_HARV]:[SC_TM_SWARM]
Name=Scrin Harvester Hunt Team
Priority=18
Max=2
Full=yes
AvoidThreats=yes
Script=SC_SCR_HARV_HUNT
TaskForce=SC_TF_HARV

[SC_TM_SNIPE]:[SC_TM_SWARM]
Name=Scrin Power Snipe Team
Priority=18
Max=2
Full=yes
AvoidThreats=yes
Script=SC_SCR_POWER_SNIPE
TaskForce=SC_TF_SNIPE

[SC_TM_AA]:[SC_TM_SWARM]
Name=Scrin Anti-Air Team
Priority=22
Max=2
Script=SC_SCR_GATHER_PUSH
TaskForce=SC_TF_AA

[SC_TM_GROUND]:[SC_TM_SWARM]
Name=Scrin Ground Team
Priority=15
Full=yes
Script=SC_SCR_GATHER_PUSH
TaskForce=SC_TF_GROUND

[SC_TM_SIEGE]:[SC_TM_SWARM]
Name=Scrin Colossus Siege Team
Priority=20
Max=2
Full=yes
Script=SC_SCR_POWER_SNIPE
TaskForce=SC_TF_SIEGE

[SC_TM_AIR]:[SC_TM_SWARM]
Name=Scrin Stormrider Team
Priority=18
Max=2
Script=SC_SCR_AIR_STRIKE
TaskForce=SC_TF_AIR

[SC_TM_FLEET]:[SC_TM_SWARM]
Name=Scrin Sky Armada Team
Priority=22
Max=2
Full=yes
Script=SC_SCR_AIR_STRIKE
TaskForce=SC_TF_FLEET

[SC_TM_STEAM_A]:[SC_TM_SWARM]
Name=Scrin Overlord Spear
Priority=24
Max=2
Full=yes
Script=SC_SCR_GATHER_PUSH
TaskForce=SC_TF_STEAM_A

[SC_TM_STEAM_B]:[SC_TM_SWARM]
Name=Scrin Overlord Escort
Priority=24
Max=2
Script=SC_SCR_GATHER_PUSH
TaskForce=SC_TF_STEAM_B

[AITriggerTypes]
SC_TRG_SWARM=Scrin Swarm Patrol,SC_TM_SWARM,ScrinCountry,1,1,SC_RAX,0100000003000000000000000000000000000000000000000000000000000000,55.000000,20.000000,80.000000,1,0,0,0,<none>,1,1,0
SC_TRG_RUSH=Scrin Early Blitz,SC_TM_RUSH,ScrinCountry,1,1,SC_RAX,0100000003000000000000000000000000000000000000000000000000000000,65.000000,20.000000,110.000000,1,0,0,0,<none>,0,1,1
SC_TRG_OIL=Scrin Capture Oil,SC_TM_OIL,ScrinCountry,1,7,CAOILD,0100000003000000000000000000000000000000000000000000000000000000,120.000000,40.000000,180.000000,1,0,0,0,<none>,0,1,1
SC_TRG_GUARD=Scrin Base Guard,SC_TM_GUARD,ScrinCountry,2,1,SC_WEAP,0100000003000000000000000000000000000000000000000000000000000000,75.000000,30.000000,120.000000,1,0,0,0,<none>,0,1,1
SC_TRG_HARV=Scrin Harvester Hunt,SC_TM_HARV,ScrinCountry,2,1,SC_WEAP,0100000003000000000000000000000000000000000000000000000000000000,70.000000,20.000000,130.000000,1,0,0,0,<none>,0,0,1
SC_TRG_SNIPE=Scrin Power Snipe,SC_TM_SNIPE,ScrinCountry,5,1,SC_RADR,0100000003000000000000000000000000000000000000000000000000000000,70.000000,20.000000,130.000000,1,0,0,0,<none>,0,0,1
SC_TRG_AA=Scrin Anti-Air Counter,SC_TM_AA,ScrinCountry,3,0,GAAIRC,0100000003000000000000000000000000000000000000000000000000000000,95.000000,30.000000,160.000000,1,0,0,0,<none>,0,1,1
SC_TRG_AA_AM=Scrin Anti-USAir Counter,SC_TM_AA,ScrinCountry,3,0,AMRADR,0100000003000000000000000000000000000000000000000000000000000000,95.000000,30.000000,160.000000,1,0,0,0,<none>,0,1,1
SC_TRG_AA_ZEP=Scrin Anti-Kirov Counter,SC_TM_AA,ScrinCountry,3,0,ZEP,0100000003000000000000000000000000000000000000000000000000000000,115.000000,40.000000,180.000000,1,0,0,0,<none>,0,1,1
SC_TRG_AA_DISK=Scrin Anti-Disc Counter,SC_TM_AA,ScrinCountry,3,0,DISK,0100000003000000000000000000000000000000000000000000000000000000,115.000000,40.000000,180.000000,1,0,0,0,<none>,0,1,1
SC_TRG_AA_JJ=Scrin Anti-Rocketeer Counter,SC_TM_AA,ScrinCountry,3,0,JUMPJET,0300000003000000000000000000000000000000000000000000000000000000,100.000000,35.000000,170.000000,1,0,0,0,<none>,0,1,1
SC_TRG_GROUND=Scrin Ground Push,SC_TM_GROUND,ScrinCountry,3,1,SC_WEAP,0100000003000000000000000000000000000000000000000000000000000000,75.000000,25.000000,130.000000,1,0,0,0,<none>,1,1,1
SC_TRG_SIEGE=Scrin Colossus Siege,SC_TM_SIEGE,ScrinCountry,7,1,SC_TECH,0100000003000000000000000000000000000000000000000000000000000000,80.000000,30.000000,140.000000,1,0,0,0,<none>,0,1,1
SC_TRG_AIR=Scrin Stormrider Wing,SC_TM_AIR,ScrinCountry,5,1,SC_AIR,0100000003000000000000000000000000000000000000000000000000000000,75.000000,25.000000,130.000000,1,0,0,0,<none>,0,1,1
SC_TRG_FLEET=Scrin Sky Armada,SC_TM_FLEET,ScrinCountry,8,1,SC_TECH,0100000003000000000000000000000000000000000000000000000000000000,85.000000,30.000000,160.000000,1,0,0,0,<none>,0,1,1
SC_TRG_STEAM=Scrin Dual Steamroller,SC_TM_STEAM_A,ScrinCountry,8,1,SC_TECH,0100000003000000000000000000000000000000000000000000000000000000,85.000000,30.000000,160.000000,1,0,0,0,SC_TM_STEAM_B,0,0,1

[AITriggerTypesEnable]
SC_TRG_SWARM=yes
SC_TRG_RUSH=yes
SC_TRG_OIL=yes
SC_TRG_GUARD=yes
SC_TRG_HARV=yes
SC_TRG_SNIPE=yes
SC_TRG_AA=yes
SC_TRG_AA_AM=yes
SC_TRG_AA_ZEP=yes
SC_TRG_AA_DISK=yes
SC_TRG_AA_JJ=yes
SC_TRG_GROUND=yes
SC_TRG_SIEGE=yes
SC_TRG_AIR=yes
SC_TRG_FLEET=yes
SC_TRG_STEAM=yes
"""
    (OUT_DIR / "ai_ext.ini").write_text(ai_ext.strip() + "\n", encoding="utf-8")

    # 10. strings.csf
    csf_entries = {
        "Name:ScrinCountry": "思金人 (Scrin)",
        "STT:ScrinCountry": "思金人异星军团：泰伯利亚生物科技与重型空天舰队（第5独立阵营）",
        "Name:SC_YARD": "思金人母巢建造场",
        "Name:SC_POWR": "思金人生物反应炉",
        "Name:SC_APWR": "思金人高阶反应炉",
        "Name:SC_PROC": "思金人矿石萃取厂",
        "Name:SC_RAX": "思金人孵化传送门",
        "Name:SC_WEAP": "思金人曲速战车球",
        "Name:SC_RADR": "思金人神经控制中心",
        "Name:SC_AIR": "思金人重力稳定空港",
        "Name:SC_TECH": "思金人科技组装中枢 (高科)",
        "Name:SC_NEED": "思金人离子针塔",
        "Name:SC_DRNE": "思金人防空蜂巢塔",
        "Name:SC_TRAC": "思金人风暴柱",
        "Name:SC_SW1": "思金人裂隙发生器",
        "Name:SC_MCV": "思金人德拉赫基地车",
        "Name:SC_HARV": "思金人矿石收割者",
        "Name:SC_BUG": "异形蜂群工虫",
        "Name:SC_LEGIO": "思金人震荡军团兵",
        "Name:SC_SHARK": "泰伯利亚撕裂者",
        "Name:SC_FLOAT": "等离子浮游兵",
        "Name:SC_COL": "思金人巨像重步兵",
        "Name:SC_ENG": "思金人同化者",
        "Name:SC_MBT": "探寻者主战坦克",
        "Name:SC_SCORP": "异形蝎式步战车",
        "Name:SC_GLID2": "思金人悬浮滑翔车",
        "Name:SC_MINE": "机动孢子自爆雷",
        "Name:SC_STRM": "风暴骑手战机",
        "Name:SC_DEVR": "吞噬者炮艇",
        "Name:SC_DEST": "思金人毁灭者巡洋舰",
        "Name:SC_CARR": "行星突击航母",
        "Name:SC_BSHP": "思金人母舰战列舰",
        "Name:SC_SUP_SWARM": "曲速虫群折跃",
        "Name:SC_SUP_STORM": "离子风暴裂隙打击",
    }
    write_csf(OUT_DIR / "strings.csf", csf_entries)

    # 11. External LLM AI archetype metadata
    archetype = {
        "faction": "ScrinCountry",
        "power_plants": ["SC_POWR", "SC_APWR"],
        "refineries": ["SC_PROC"],
        "barracks": ["SC_RAX"],
        "war_factories": ["SC_WEAP"],
        "radars": ["SC_RADR"],
        "tech_centers": ["SC_TECH"],
        "harvesters": ["SC_HARV"],
        "scouts": ["SC_GLID2", "SC_BUG"],
        "default_opening": ["SC_POWR", "SC_PROC", "SC_RAX", "SC_WEAP", "SC_PROC", "SC_RADR"],
        "default_mix": {"SC_LEGIO": 5, "SC_MBT": 5, "SC_SCORP": 3, "SC_STRM": 3},
    }
    (OUT_DIR / "ai_archetype.json").write_text(json.dumps(archetype, indent=2, ensure_ascii=False), encoding="utf-8")

    # 12. License & Attribution
    lic_src = SP_ROOT / "COPYING"
    if lic_src.is_file():
        shutil.copy2(lic_src, OUT_DIR / "LICENSE")
    (OUT_DIR / "CREDITS.txt").write_text(
        "Mod_Scrin - Standalone 5th Faction for CNC_V2.5\n"
        "===============================================\n"
        "Upstream Project: Shattered Paradise (ABrandau/Shattered-Paradise-SDK)\n"
        "URL: https://github.com/ABrandau/Shattered-Paradise-SDK\n"
        "Code License: GNU General Public License v3.0 (GPL-3.0)\n"
        "Art License: Creative Commons Attribution-NonCommercial (CC BY-NC)\n"
        "Usage: Non-commercial open-source incremental faction expansion with attribution.\n",
        encoding="utf-8",
    )

    print(f"Built Mod_Scrin at {OUT_DIR}: {sliced_count} sliced buildings + {len(unit_slices)} units + {len(cameo_specs) + 1} PCX + INI/CSF/AI.")


if __name__ == "__main__":
    build()
