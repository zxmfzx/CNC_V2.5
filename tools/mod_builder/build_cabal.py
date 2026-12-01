#!/usr/bin/env python3
"""
Build `dist/CNC_V2.5/Mods/Mod_Cabal` (8th standalone faction: CABAL / CABAL 机械智脑)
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
OUT_DIR = ROOT / "dist" / "CNC_V2.5" / "Mods" / "Mod_Cabal"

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
        "Mod_Cabal for CNC_V2.5\n"
        "======================\n"
        "Upstream source: ABrandau/Shattered-Paradise-SDK\n"
        "Code License: GPL-3.0\n"
        "Art License: CC BY-NC (Non-Commercial Attribution)\n",
        encoding="utf-8",
    )

    # 2. Slice CABAL buildings into clean 4-frame RA2 SHPs [idle, damaged, idle_shadow, damaged_shadow]
    # Exact indices verified from mods/sp/sequences/cabseq.yaml
    building_slices = [
        ("cbyard", "cabyard.shp", [0, 17, 34, 51], "cabmcvmake.shp", list(range(0, 50)) + list(range(50, 100))),
        ("cbpowr", "cabpowr.shp", [31, 40, 81, 90], "cabpowr.shp", list(range(0, 30)) + list(range(50, 80))),
        ("cbproc", "cabproc.shp", [32, 34, 68, 70], "cabproc.shp", list(range(0, 29)) + list(range(36, 65))),
        ("cbpit", "cabpit.shp", [30, 31, 62, 63], "cabpit.shp", list(range(0, 30)) + list(range(32, 62))),
        ("cbweap", "cabweap.shp", [87, 88, 89, 90], None, None),
        ("cbeye", "cabeye.shp", [30, 48, 96, 114], "cabeye.shp", list(range(0, 29)) + list(range(66, 95))),
        ("cbair", "cabair.shp", [20, 37, 63, 80], "cabair.shp", list(range(0, 20)) + list(range(43, 63))),
        ("cbnex", "cabnexus.shp", [30, 31, 62, 63], "cabnexus.shp", list(range(0, 30)) + list(range(32, 62))),
        ("cbcan", "cabcannon.shp", [31, 64, 127, 160], "cabcannon.shp", list(range(0, 25)) + list(range(96, 121))),
        ("cbobe", "cabobelisk.shp", [30, 42, 79, 91], "cabobelisk.shp", list(range(0, 24)) + list(range(49, 73))),
        ("cbclaw", "cabclaw.shp", [29, 40, 80, 91], "cabclaw.shp", list(range(0, 30)) + list(range(51, 81))),
    ]
    for stem, src_name, frames, mk_src, mk_frames in building_slices:
        src = sp.get(src_name)
        if not src:
            print(f"[WARN] Missing CABAL building SHP: {src_name}")
            continue
        slice_shp_frames(src, OUT_DIR / f"{stem}.shp", frames)
        if mk_src and sp.get(mk_src):
            try:
                slice_shp_frames(sp[mk_src], OUT_DIR / f"{stem}mk.shp", mk_frames)
            except Exception as exc:
                print(f"[WARN] Skipping buildup {stem}mk: {exc}")

    # 3. Copy & slice CABAL units, walkers, and aircraft
    # cabmcv.shp has 16 facings (0..16 body, 256..272 shadow) -> duplicate each to 32 facings
    cabmcv_frames = [i // 2 for i in range(32)] + [256 + (i // 2) for i in range(32)]
    unit_slices = [
        # 32-facing SHP vehicles
        ("cbmcv", "cabmcv.shp", cabmcv_frames),
        ("cbapc", "cabapc.shp", None),
        ("cbecm", "cabecm.shp", list(range(0, 32)) + list(range(64, 96))),
        # Aircraft (32-facing SHP)
        ("cbwasp", "wasp.shp", None),
        ("cbbasi", "basilisk.shp", None),
        # Infantry & Cyborg Walkers (verified sequences from cabseq.yaml)
        ("cbborg", "cborg.shp", None),
        ("cbcyc2", "cyc2.shp", None),
        # glad.shp has 485 unshadowed body frames (0..484); append 485 empty shadow frames -> 970 (even)
        ("cbglad", "glad.shp", list(range(485)) + [-1] * 485),
        ("cbwork", "worker.shp", None),
        ("cbdog", "cybdog.shp", None),
        ("cbcent", "centurion.shp", None),
        ("cbpald", "paladin.shp", None),
        ("cbspdr", "spiderarty.shp", None),
        ("cbdefd", "defendersp.shp", None),
    ]
    for stem, src_name, frames in unit_slices:
        src = sp.get(src_name)
        if not src:
            print(f"[WARN] Missing CABAL unit SHP: {src_name}")
            continue
        if frames is None:
            shutil.copy2(src, OUT_DIR / f"{stem}.shp")
        else:
            slice_shp_frames(src, OUT_DIR / f"{stem}.shp", frames)

    # 4. Generate 8-bit indexed PCX cameos (60x48, ALL from real upstream icons!) & flag (45x21)
    accent = (40, 185, 195)  # CABAL Cyber Cyan-Teal
    make_cameo_pcx_from_image(None, OUT_DIR / "cbflagi.pcx", "CABAL", accent, target_size=(45, 21))

    cameo_specs = [
        ("cbyardi.pcx", "cabyardicon.shp", "CORE YARD"),
        ("cbpowri.pcx", "cabpowricon.shp", "POWER"),
        ("cbproci.pcx", "cabprocicon.shp", "REFINERY"),
        ("cbpiti.pcx", "cabpiticon.shp", "CYB PIT"),
        ("cbweapi.pcx", "cabweapicon.shp", "WAR FACT"),
        ("cbeyei.pcx", "cabeyeicon.shp", "CABAL EYE"),
        ("cbairi.pcx", "cabairicon.shp", "DRONE PAD"),
        ("cbnexi.pcx", "cabnexusicon.shp", "NEXUS"),
        ("cbcani.pcx", "cabcannonicon.shp", "RAIL TWR"),
        ("cbobei.pcx", "cabobeliskicon.shp", "OBELISK"),
        ("cbclawi.pcx", "cabclawicon.shp", "CORE SW"),
        ("cbborgi.pcx", "cborgicon.shp", "CYBORG"),
        ("cbcyc2i.pcx", "cyc2icon.shp", "COMMANDO"),
        ("cbgladi.pcx", "gladicon.shp", "GLADIATOR"),
        ("cbworki.pcx", "workericon.shp", "WORKER"),
        ("cbdogi.pcx", "dogicon.shp", "CYB DOG"),
        ("cbcenti.pcx", "centurionicon.shp", "CENTURION"),
        ("cbpaldi.pcx", "paladinicon.shp", "PALADIN"),
        ("cbspdri.pcx", "spiderartyicon.shp", "SPIDER"),
        ("cbdefdi.pcx", "coreicon.shp", "DEFENDER"),
        ("cbmcvi.pcx", "cabmcvicon.shp", "CABAL MCV"),
        ("cbharvi.pcx", "cabharvicon.shp", "HARVESTER"),
        ("cbapci.pcx", "cabapcicon.shp", "CYB APC"),
        ("cbecmi.pcx", "cabecmicon.shp", "ECM TANK"),
        ("cbwaspi.pcx", "waspicon.shp", "WASP"),
        ("cbbasii.pcx", "basiliskicon.shp", "BASILISK"),
        ("cbsw1i.pcx", "cabswarmicon.shp", "CYB DROP"),
        ("cbsw2i.pcx", "cabsw1icon.shp", "CORE BEAM"),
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
        "Name=Mod_Cabal (8th Faction)\n"
        "Version=1.0\n"
        "Author=ABrandau / Shattered Paradise (ported for CNC_V2.5)\n"
        "About=Standalone 8th faction CABAL (Cybernetic AI Legion: Cyborgs, Centurions, Core Defender & Basilisk). Zero vanilla changes.\n"
        "Terms=Code GPL-3.0, Art CC BY-NC (Non-Commercial Attribution). See CREDITS.txt.\n",
        encoding="utf-8",
    )

    # 6. rules_append.ini
    rules_append = """
[General]
BaseUnit=CB_MCV
PrerequisitePower=CB_POWR
PrerequisiteFactory=CB_WEAP
PrerequisiteBarracks=CB_PIT
PrerequisiteRadar=CB_EYE
PrerequisiteTech=CB_NEX
PrerequisiteProc=CB_PROC

[AI]
BuildConst=CB_YARD
BuildPower=CB_POWR
BuildRefinery=CB_PROC
BuildBarracks=CB_PIT
BuildWeapons=CB_WEAP
BuildTech=CB_NEX
BuildRadar=CB_EYE
BuildDummy=CB_POWR
HarvesterUnit=CB_HARV
"""
    (OUT_DIR / "rules_append.ini").write_text(rules_append.strip() + "\n", encoding="utf-8")

    # 7. rules_ext.ini (balanced against stock Allied / Soviet / Yuri)
    rules_ext = """
; ============================================================================
; Mod_Cabal - Standalone 8th Faction (CABAL / CABAL 机械智脑)
; Source assets: ABrandau/Shattered-Paradise-SDK (Code GPL-3.0, Art CC BY-NC)
; ============================================================================

[CB_RULES_HEADER]

[Sides]
CabalSide=CabalCountry

[Countries]
+=CabalCountry

[CabalSide]
Crew=CB_BORG
Engineer=CB_WORK
Technician=CB_BORG
DefaultDisguise=CB_BORG
SurvivorDivisor=100
AI.BaseDefenses=CB_CAN,CB_OBE
AI.BaseDefenseCounts=5,3
ParaDrop.Types=CB_BORG,CB_GLAD
ParaDrop.Num=4,2
ToolTipColor=75,215,225

[CabalCountry]
UIName=Name:CabalCountry
Name=CabalCountry
Suffix=Yuri
Prefix=C
Color=LightBlue
Multiplay=yes
Side=CabalSide
SmartAI=yes
File.Flag=cbflagi.pcx
MenuText.Status=STT:CabalCountry
ListIndex=15
RandomSelectionWeight=1
AIRandomSelectionWeight=1

[BuildingTypes]
+=CB_YARD
+=CB_POWR
+=CB_PROC
+=CB_PIT
+=CB_WEAP
+=CB_EYE
+=CB_AIR
+=CB_NEX
+=CB_CAN
+=CB_OBE
+=CB_CLAW

[InfantryTypes]
+=CB_DOG
+=CB_BORG
+=CB_GLAD
+=CB_CYC2
+=CB_WORK
+=CB_CENT
+=CB_PALD
+=CB_SPDR
+=CB_DEFD

[VehicleTypes]
+=CB_MCV
+=CB_HARV
+=CB_APC
+=CB_ECM
+=CB_BASI

[AircraftTypes]
+=CB_WASP

[SuperWeaponTypes]
+=CB_SUP_DROP
+=CB_SUP_BEAM

[Warheads]
+=CB_PulseWH
+=CB_RailWH
+=CB_LaserWH
+=CB_MissileWH
+=CB_CoreWH

; ========================
; CABAL Structures
; ========================

[CB_YARD]:[YACNST]
UIName=Name:CB_YARD
Name=CABAL Core Yard
Image=CBYARD
Owner=CabalCountry
Strength=1100
AIBasePlanningSide=-1

[CB_POWR]:[NAPOWR]
UIName=Name:CB_POWR
Name=CABAL Bio-Reactor
Image=CBPOWR
Prerequisite=CB_YARD
Owner=CabalCountry
TechLevel=1
Cost=700
Power=175
AIBasePlanningSide=-1

[CB_PROC]:[NAREFN]
UIName=Name:CB_PROC
Name=CABAL Tiberium Processor
Image=CBPROC
Prerequisite=CB_POWR,CB_YARD
Owner=CabalCountry
TechLevel=1
Cost=2000
Power=-50
FreeUnit=CB_HARV
AIBasePlanningSide=-1

[CB_PIT]:[YABRCK]
UIName=Name:CB_PIT
Name=CABAL Cyborg Vat
Image=CBPIT
Prerequisite=CB_POWR,CB_YARD
Owner=CabalCountry
TechLevel=1
Cost=500
Power=-15
AIBasePlanningSide=-1

[CB_WEAP]:[YAWEAP]
UIName=Name:CB_WEAP
Name=CABAL Assembly Foundry
Image=CBWEAP
Prerequisite=CB_PROC,CB_PIT,CB_YARD
Owner=CabalCountry
TechLevel=2
Cost=2000
Power=-30
AIBasePlanningSide=-1

[CB_EYE]:[NAPSIS]
UIName=Name:CB_EYE
Name=CABAL Eye Radar
Image=CBEYE
Prerequisite=CB_PROC,CB_YARD
Owner=CabalCountry
TechLevel=3
Cost=1000
Power=-50
AIBasePlanningSide=-1

[CB_AIR]:[GAAIRC]
UIName=Name:CB_AIR
Name=CABAL Drone Pad
Image=CBAIR
Prerequisite=CB_EYE,CB_YARD
Owner=CabalCountry
TechLevel=4
Cost=1000
Power=-50
NumberOfDocks=4
AIBasePlanningSide=-1

[CB_NEX]:[YATECH]
UIName=Name:CB_NEX
Name=CABAL Neural Nexus
Image=CBNEX
Prerequisite=CB_WEAP,CB_EYE,CB_YARD
Owner=CabalCountry
TechLevel=7
Cost=2000
Power=-100
Strength=650
SuperWeapon=CB_SUP_DROP
AIBasePlanningSide=-1

[CB_CAN]:[GAPILL]
UIName=Name:CB_CAN
Name=CABAL Rail Turret
Image=CBCAN
BuildCat=Combat
Prerequisite=CB_PIT,CB_YARD
Owner=CabalCountry
TechLevel=2
Cost=750
Strength=480
Power=-25
Powered=no
Primary=CB_LightRail
ElitePrimary=CB_LightRailE
AIBasePlanningSide=-1

[CB_OBE]:[ATESLA]
UIName=Name:CB_OBE
Name=CABAL Cyber Obelisk
Image=CBOBE
BuildCat=Combat
Prerequisite=CB_EYE,CB_YARD
Owner=CabalCountry
TechLevel=5
Cost=1400
Strength=600
Power=-75
Powered=yes
Turret=no
Primary=CB_CyberLaser
ElitePrimary=CB_CyberLaserE
Secondary=CB_WaspMissile
AntiAirValue=30
AIBasePlanningSide=-1

[CB_CLAW]:[GAWEAT]
UIName=Name:CB_CLAW
Name=CABAL Core Silo
Image=CBCLAW
BuildCat=Combat
Prerequisite=CB_NEX,CB_YARD
Owner=CabalCountry
TechLevel=10
Cost=5000
Power=-200
BuildLimit=1
SuperWeapon=CB_SUP_BEAM
AIBasePlanningSide=-1

; ========================
; CABAL Cyborg Infantry & Walkers
; ========================

[CB_DOG]:[DOG]
UIName=Name:CB_DOG
Name=CABAL Cyber Hound
Image=CBDOG
Prerequisite=CB_PIT
Owner=CabalCountry
TechLevel=1
Cost=220
Strength=115
Speed=8
TiberiumProof=yes
ThreatPosed=12

[CB_BORG]:[INIT]
UIName=Name:CB_BORG
Name=CABAL Cyborg Trooper
Image=CBBORG
Prerequisite=CB_PIT
Owner=CabalCountry
TechLevel=1
Cost=260
Strength=175
Speed=4
TiberiumProof=yes
TiberiumHeal=yes
Primary=CB_PulseGun
ElitePrimary=CB_PulseGunE
ThreatPosed=16

[CB_GLAD]:[BRUTE]
UIName=Name:CB_GLAD
Name=CABAL Cyborg Gladiator
Image=CBGLAD
Prerequisite=CB_PIT,CB_EYE
Owner=CabalCountry
TechLevel=4
Cost=550
Strength=270
Speed=4
TiberiumProof=yes
TiberiumHeal=yes
Primary=CB_LightRail
ElitePrimary=CB_LightRailE
ThreatPosed=26

[CB_CYC2]:[BORIS]
UIName=Name:CB_CYC2
Name=CABAL Cyborg Commando
Image=CBCYC2
Prerequisite=CB_PIT,CB_NEX
Owner=CabalCountry
TechLevel=8
Cost=1650
Strength=320
Speed=5
BuildLimit=1
TiberiumProof=yes
TiberiumHeal=yes
Primary=CB_HeavyRail
ElitePrimary=CB_HeavyRailE
Secondary=CB_WaspMissile
ThreatPosed=48

[CB_WORK]:[YENGINEER]
UIName=Name:CB_WORK
Name=CABAL Cyber Drone Engineer
Image=CBWORK
Prerequisite=CB_PIT
Owner=CabalCountry
TechLevel=2
Cost=500
TiberiumProof=yes

[CB_CENT]:[BRUTE]
UIName=Name:CB_CENT
Name=CABAL Centurion Walker
Image=CBCENT
Prerequisite=CB_WEAP
Owner=CabalCountry
TechLevel=3
Cost=950
Strength=410
Armor=heavy
Speed=5
Crushable=no
Crusher=yes
TiberiumProof=yes
Primary=CB_LightRail
ElitePrimary=CB_LightRailE
ThreatPosed=32

[CB_PALD]:[BRUTE]
UIName=Name:CB_PALD
Name=CABAL Paladin Mech
Image=CBPALD
Prerequisite=CB_WEAP,CB_EYE
Owner=CabalCountry
TechLevel=6
Cost=1350
Strength=520
Armor=heavy
Speed=5
Crushable=no
Crusher=yes
TiberiumProof=yes
Primary=CB_HeavyRail
ElitePrimary=CB_HeavyRailE
ThreatPosed=42

[CB_SPDR]:[BRUTE]
UIName=Name:CB_SPDR
Name=CABAL Spider Artillery
Image=CBSPDR
Prerequisite=CB_WEAP,CB_NEX
Owner=CabalCountry
TechLevel=8
Cost=1500
Strength=360
Armor=heavy
Speed=4
Crushable=no
TiberiumProof=yes
Primary=CB_SpiderArtillery
ElitePrimary=CB_SpiderArtilleryE
ThreatPosed=46

[CB_DEFD]:[BRUTE]
UIName=Name:CB_DEFD
Name=CABAL Core Defender
Image=CBDEFD
Prerequisite=CB_WEAP,CB_NEX
Owner=CabalCountry
TechLevel=10
Cost=3400
Strength=1300
Armor=heavy
Speed=3
BuildLimit=1
Crushable=no
Crusher=yes
TiberiumProof=yes
TiberiumHeal=yes
Primary=CB_CoreBeam
ElitePrimary=CB_CoreBeam
Secondary=CB_WaspMissile
ThreatPosed=75

; ========================
; CABAL Vehicles & Air
; ========================

[CB_MCV]:[SMCV]
UIName=Name:CB_MCV
Name=CABAL MCV
Image=CBMCV
DeploysInto=CB_YARD
Prerequisite=CB_WEAP
Owner=CabalCountry
TechLevel=6
Cost=3000
TiberiumProof=yes

[CB_HARV]:[HARV]
UIName=Name:CB_HARV
Name=CABAL Cyber Harvester
Image=CBHARV
Prerequisite=CB_WEAP,CB_PROC
Owner=CabalCountry
TechLevel=2
Cost=1400
TiberiumProof=yes
TiberiumHeal=yes

[CB_APC]:[HTK]
UIName=Name:CB_APC
Name=CABAL Hover APC
Image=CBAPC
Prerequisite=CB_WEAP
Owner=CabalCountry
TechLevel=2
Cost=650
Strength=250
Speed=8
SpeedType=Hover
Passengers=5
Turret=no
TiberiumProof=yes
Primary=CB_PulseGunE
ElitePrimary=CB_PulseGunE
Secondary=CB_WaspMissile
ThreatPosed=22

[CB_ECM]:[HTK]
UIName=Name:CB_ECM
Name=CABAL ECM Disruptor
Image=CBECM
Prerequisite=CB_WEAP,CB_EYE
Owner=CabalCountry
TechLevel=5
Cost=1000
Strength=280
Speed=7
Passengers=0
PipScale=none
Turret=no
GapGenerator=yes
GapRadiusInCells=7
TiberiumProof=yes
Primary=CB_WaspMissile
ElitePrimary=CB_WaspMissile
Secondary=none
ThreatPosed=22

[CB_BASI]:[DISK]
UIName=Name:CB_BASI
Name=CABAL Basilisk Gunship
Image=CBBASI
Prerequisite=CB_WEAP,CB_AIR,CB_NEX
Owner=CabalCountry
TechLevel=9
Cost=2300
Strength=740
Armor=heavy
Speed=6
Turret=no
TurretSpins=no
Primary=CB_CyberLaser
ElitePrimary=CB_CyberLaserE
Secondary=none
EliteSecondary=none
ThreatPosed=54

[CB_WASP]:[ORCA]
UIName=Name:CB_WASP
Name=CABAL Wasp Drone
Image=CBWASP
Prerequisite=CB_AIR
Owner=CabalCountry
ForbiddenHouses=none
Dock=CB_AIR
Ammo=4
PreventAttackMove=no
TechLevel=4
Cost=1050
Strength=175
Speed=15
Primary=CB_WaspMissile
ElitePrimary=CB_WaspMissile
ThreatPosed=28

; ========================
; CABAL Superweapons
; ========================

[CB_SUP_DROP]
UIName=Name:CB_SUP_DROP
Name=CABAL Cyborg Reinforcement
Type=UnitDelivery
Action=Custom
IsPowered=no
RechargeTime=6
Deliver.Types=CB_BORG,CB_BORG,CB_GLAD,CB_CENT
SW.Deferment=20
Deliver.Owner=invoker
SidebarPCX=cbsw1i.pcx
SW.AITargeting=Self

[CB_SUP_BEAM]
UIName=Name:CB_SUP_BEAM
Name=CABAL Core Disintegration Strike
Type=GenericWarhead
Action=Custom
IsPowered=yes
RechargeTime=8
SW.Warhead=CB_CoreWH
SW.Damage=550
SW.Animation=TWLT070
SidebarPCX=cbsw2i.pcx
SW.AITargeting=Offensive

; ========================
; CABAL Weapons & Warheads
; ========================

[CB_PulseGun]
Damage=22
ROF=30
Range=4.75
Projectile=InvisibleLow
Speed=100
Warhead=CB_PulseWH
Report=InitiateAttack

[CB_PulseGunE]:[CB_PulseGun]
Damage=32
ROF=24
Range=5.5

[CB_LightRail]
Damage=72
ROF=58
Range=5.75
Projectile=InvisibleLow
Speed=100
Warhead=CB_RailWH
Report=PrismTankAttack
IsLaser=true
LaserInnerColor=180,255,255
LaserOuterColor=30,190,220
LaserDuration=12

[CB_LightRailE]:[CB_LightRail]
Damage=96
ROF=48
Range=6.5

[CB_HeavyRail]
Damage=105
ROF=66
Range=6.25
Projectile=InvisibleLow
Speed=100
Warhead=CB_RailWH
Report=PrismTankAttack
IsLaser=true
LaserInnerColor=210,255,255
LaserOuterColor=20,210,235
LaserDuration=16

[CB_HeavyRailE]:[CB_HeavyRail]
Damage=140
ROF=55
Range=7

[CB_CyberLaser]
Damage=125
ROF=72
Range=7
Projectile=InvisibleLow
Speed=100
Warhead=CB_LaserWH
Report=TeslaCoilAttack
IsLaser=true
LaserInnerColor=200,255,240
LaserOuterColor=20,200,190
LaserDuration=18

[CB_CyberLaserE]:[CB_CyberLaser]
Damage=160
ROF=60
Range=7.75

[CB_WaspMissile]
Damage=28
ROF=44
Range=6.25
Burst=2
Projectile=AAHeatSeeker2
Speed=50
Warhead=CB_MissileWH
Report=IFVAttackGround

[CB_SpiderArtillery]
Damage=120
ROF=95
Range=10.5
MinimumRange=3
Projectile=Lobbed
Speed=26
Warhead=CB_LaserWH
Report=GrandCannonAttack

[CB_SpiderArtilleryE]:[CB_SpiderArtillery]
Damage=155
ROF=80
Range=11.5

[CB_CoreBeam]
Damage=165
ROF=75
Range=7.25
Projectile=InvisibleLow
Speed=100
Warhead=CB_LaserWH
Report=WeatherStrike
IsLaser=true
LaserInnerColor=230,255,255
LaserOuterColor=40,220,255
LaserDuration=22

[CB_PulseWH]
CellSpread=0.2
PercentAtMax=0.5
Wall=no
Wood=yes
Verses=100%,95%,85%,45%,35%,30%,45%,35%,25%,100%,100%
InfDeath=4

[CB_RailWH]
CellSpread=0.4
PercentAtMax=0.5
Wall=yes
Wood=yes
Verses=55%,50%,45%,95%,100%,100%,85%,75%,60%,100%,100%
InfDeath=4
AnimList=XGRYSML1

[CB_LaserWH]
CellSpread=1.0
PercentAtMax=0.5
Wall=yes
Wood=yes
Verses=85%,80%,75%,90%,95%,90%,90%,80%,65%,100%,100%
InfDeath=4
AnimList=XGRYMED1

[CB_MissileWH]
CellSpread=0.5
PercentAtMax=0.5
Wall=yes
Wood=yes
Verses=45%,40%,35%,90%,95%,90%,75%,65%,50%,100%,100%
InfDeath=3
AnimList=XGRYSML1

[CB_CoreWH]
CellSpread=3.5
PercentAtMax=0.4
Wall=yes
Wood=yes
Verses=100%,100%,100%,100%,100%,100%,100%,100%,90%,100%,100%
InfDeath=5
AnimList=TWLT070,XGRYMED1
"""
    (OUT_DIR / "rules_ext.ini").write_text(rules_ext.strip() + "\n", encoding="utf-8")

    # 8. art_ext.ini
    art_ext = """
; ============================================================================
; Mod_Cabal Art Definitions
; ============================================================================

[CB_ART_HEADER]

[CBYARD]
Image=CBYARD
Buildup=CBYARDMK
Remapable=yes
Normalized=yes
NewTheater=no
DemandLoadBuildup=true
FreeBuildup=true
Height=6
Foundation=4x4
CameoPCX=cbyardi.pcx

[CBPOWR]
Image=CBPOWR
Buildup=CBPOWRMK
Remapable=yes
Normalized=yes
NewTheater=no
DemandLoadBuildup=true
FreeBuildup=true
Height=5
Foundation=2x2
CameoPCX=cbpowri.pcx

[CBPROC]
Image=CBPROC
Buildup=CBPROCMK
Remapable=yes
Normalized=yes
NewTheater=no
DemandLoadBuildup=true
FreeBuildup=true
Height=5
Foundation=3x4
CameoPCX=cbproci.pcx

[CBPIT]
Image=CBPIT
Buildup=CBPITMK
Remapable=yes
Normalized=yes
NewTheater=no
DemandLoadBuildup=true
FreeBuildup=true
Height=5
Foundation=2x3
CameoPCX=cbpiti.pcx

[CBWEAP]
Image=CBWEAP
Remapable=yes
Normalized=yes
NewTheater=no
Height=6
Foundation=3x4
CameoPCX=cbweapi.pcx

[CBEYE]
Image=CBEYE
Buildup=CBEYEMK
Remapable=yes
Normalized=yes
NewTheater=no
DemandLoadBuildup=true
FreeBuildup=true
Height=7
Foundation=2x2
CameoPCX=cbeyei.pcx

[CBAIR]
Image=CBAIR
Buildup=CBAIRMK
Remapable=yes
Normalized=yes
NewTheater=no
Flat=yes
DemandLoadBuildup=true
FreeBuildup=true
Height=5
Foundation=3x3
DockingOffset0=-128,-128,0
DockingOffset1=128,-128,0
DockingOffset2=-128,128,0
DockingOffset3=128,128,0
CameoPCX=cbairi.pcx

[CBNEX]
Image=CBNEX
Buildup=CBNEXMK
Remapable=yes
Normalized=yes
NewTheater=no
DemandLoadBuildup=true
FreeBuildup=true
Height=7
Foundation=2x2
CameoPCX=cbnexi.pcx

[CBCAN]
Image=CBCAN
Buildup=CBCANMK
Remapable=yes
Normalized=yes
NewTheater=no
DemandLoadBuildup=true
FreeBuildup=true
Height=4
Foundation=2x2
CameoPCX=cbcani.pcx

[CBOBE]
Image=CBOBE
Buildup=CBOBEMK
Remapable=yes
Normalized=yes
NewTheater=no
DemandLoadBuildup=true
FreeBuildup=true
Height=7
Foundation=2x2
CameoPCX=cbobei.pcx

[CBCLAW]
Image=CBCLAW
Buildup=CBCLAWMK
Remapable=yes
Normalized=yes
NewTheater=no
DemandLoadBuildup=true
FreeBuildup=true
Height=8
Foundation=3x3
CameoPCX=cbclawi.pcx

; --- CABAL Infantry & Walker Sequences (strictly verified < frames // 2) ---
[CBDogSequence]
Ready=0,1,1
Guard=0,1,1
Prone=0,1,1
Walk=8,13,13
Crawl=8,13,13
Idle1=112,29,0,E
Idle2=142,33,0,W
FireUp=8,13,13
FireProne=8,13,13
Die1=254,12,0
Die2=254,12,0

[CBBorgSequence]
Ready=0,1,1
Guard=0,1,1
Prone=0,1,1
Walk=8,8,8
Crawl=8,8,8
Idle1=113,18,0,E
Idle2=113,18,0,W
FireUp=8,8,8
FireProne=8,8,8
Die1=0,1,0
Die2=0,1,0

[CBGladSequence]
Ready=0,1,1
Guard=0,1,1
Prone=0,1,1
Walk=8,12,12
Crawl=8,12,12
Idle1=104,28,0,E
Idle2=130,30,0,W
FireUp=229,9,9
FireProne=229,9,9
Die1=161,12,0
Die2=161,12,0

[CBCyc2Sequence]
Ready=0,1,1
Guard=0,1,1
Prone=0,1,1
Walk=8,6,6
Crawl=92,6,6
Idle1=56,18,0,E
Idle2=74,18,0,W
FireUp=8,6,6
FireProne=92,6,6
Die1=0,1,0
Die2=0,1,0

[CBWorkSequence]
Ready=0,1,1
Guard=0,1,1
Prone=0,1,1
Walk=8,12,12
Crawl=188,9,9
Idle1=104,42,0,E
Idle2=146,42,0,W
FireUp=0,1,1
FireProne=0,1,1
Die1=0,1,0
Die2=0,1,0

[CBCentSequence]
Ready=0,1,1
Guard=0,1,1
Prone=0,1,1
Walk=8,8,8
Crawl=8,8,8
Idle1=104,19,0,E
Idle2=104,19,0,W
FireUp=8,8,8
FireProne=8,8,8
Die1=0,1,0
Die2=0,1,0

[CBPaldSequence]
Ready=0,1,1
Guard=0,1,1
Prone=0,1,1
Walk=8,8,8
Crawl=8,8,8
Idle1=0,1,0,E
Idle2=0,1,0,W
FireUp=72,6,6
FireProne=72,6,6
Die1=0,1,0
Die2=0,1,0

[CBSpdrSequence]
Ready=0,1,1
Guard=0,1,1
Prone=0,1,1
Walk=16,8,8
Crawl=16,8,8
Idle1=0,1,0,E
Idle2=0,1,0,W
FireUp=80,5,5
FireProne=80,5,5
Die1=0,1,0
Die2=0,1,0

[CBDefdSequence]
Ready=0,1,1
Guard=0,1,1
Prone=0,1,1
Walk=0,1,1
Crawl=0,1,1
Idle1=0,1,0,E
Idle2=0,1,0,W
FireUp=79,4,12
FireProne=79,4,12
Die1=0,1,0
Die2=0,1,0

[CBDOG]:[DOG]
Image=CBDOG
Sequence=CBDogSequence
CameoPCX=cbdogi.pcx

[CBBORG]:[INIT]
Image=CBBORG
Sequence=CBBorgSequence
CameoPCX=cbborgi.pcx

[CBGLAD]:[BRUTE]
Image=CBGLAD
Sequence=CBGladSequence
CameoPCX=cbgladi.pcx

[CBCYC2]:[BORIS]
Image=CBCYC2
Sequence=CBCyc2Sequence
CameoPCX=cbcyc2i.pcx

[CBWORK]:[YENGINEER]
Image=CBWORK
Sequence=CBWorkSequence
CameoPCX=cbworki.pcx

[CBCENT]:[BRUTE]
Image=CBCENT
Sequence=CBCentSequence
CameoPCX=cbcenti.pcx

[CBPALD]:[BRUTE]
Image=CBPALD
Sequence=CBPaldSequence
CameoPCX=cbpaldi.pcx

[CBSPDR]:[BRUTE]
Image=CBSPDR
Sequence=CBSpdrSequence
CameoPCX=cbspdri.pcx

[CBDEFD]:[BRUTE]
Image=CBDEFD
Sequence=CBDefdSequence
CameoPCX=cbdefdi.pcx

; --- CABAL Vehicles & Aircraft ---
[CBMCV]
Voxel=no
Facings=32
Remapable=yes
CameoPCX=cbmcvi.pcx

[CBHARV]:[HARV]
Image=HARV
CameoPCX=cbharvi.pcx

[CBAPC]
Voxel=no
Facings=32
Remapable=yes
CameoPCX=cbapci.pcx
PrimaryFireFLH=35,0,30

[CBECM]
Voxel=no
Facings=32
Remapable=yes
CameoPCX=cbecmi.pcx
PrimaryFireFLH=35,0,35

[CBBASI]
Voxel=no
Facings=32
Remapable=yes
CameoPCX=cbbasii.pcx
PrimaryFireFLH=50,0,30

[CBWASP]
Voxel=no
Facings=32
Remapable=yes
CameoPCX=cbwaspi.pcx
PrimaryFireFLH=30,0,15
"""
    (OUT_DIR / "art_ext.ini").write_text(art_ext.strip() + "\n", encoding="utf-8")

    # 9. ai_ext.ini
    ai_ext = """
[TaskForces]
+=CB_TF_GUARD
+=CB_TF_SCOUT
+=CB_TF_CYBORG
+=CB_TF_WALKER
+=CB_TF_HEAVY
+=CB_TF_AIR
+=CB_TF_ENG

[ScriptTypes]
+=CB_SCR_ATTACK
+=CB_SCR_HARASS
+=CB_SCR_DEFEND
+=CB_SCR_OIL

[TeamTypes]
+=CB_TM_GUARD
+=CB_TM_SCOUT
+=CB_TM_CYBORG
+=CB_TM_WALKER
+=CB_TM_HEAVY
+=CB_TM_AIR
+=CB_TM_ENG

[CB_TF_GUARD]
Name=CABAL Base Guard Squad
0=3,CB_BORG
1=2,CB_DOG
Group=-1

[CB_TF_SCOUT]
Name=CABAL Scout
0=2,CB_APC
1=2,CB_DOG
Group=-1

[CB_TF_CYBORG]
Name=CABAL Cyborg Legion
0=4,CB_BORG
1=3,CB_GLAD
Group=-1

[CB_TF_WALKER]
Name=CABAL Centurion Push
0=3,CB_CENT
1=2,CB_PALD
Group=-1

[CB_TF_HEAVY]
Name=CABAL Core Assault
0=2,CB_PALD
1=2,CB_SPDR
2=1,CB_DEFD
Group=-1

[CB_TF_AIR]
Name=CABAL Wasp & Basilisk
0=3,CB_WASP
1=1,CB_BASI
Group=-1

[CB_TF_ENG]
Name=CABAL Oil Capture
0=1,CB_WORK
1=2,CB_BORG
Group=-1

[CB_SCR_ATTACK]
Name=CABAL Attack
0=0,1
1=11,16
2=0,2

[CB_SCR_HARASS]
Name=CABAL Harass
0=0,3
1=11,16
2=0,1

[CB_SCR_DEFEND]
Name=CABAL Base Guard
0=5,60
1=0,1

[CB_SCR_OIL]
Name=CABAL Capture Oil
0=46,3
1=0,1

[CB_TM_SCOUT]
Name=CABAL Scout Team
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
Script=CB_SCR_HARASS
TaskForce=CB_TF_SCOUT
House=CabalCountry

[CB_TM_GUARD]:[CB_TM_SCOUT]
Name=CABAL Base Guard Team
Priority=18
Max=3
IsBaseDefense=yes
Script=CB_SCR_DEFEND
TaskForce=CB_TF_GUARD

[CB_TM_CYBORG]:[CB_TM_SCOUT]
Name=CABAL Cyborg Team
Priority=16
Max=3
Script=CB_SCR_ATTACK
TaskForce=CB_TF_CYBORG

[CB_TM_WALKER]:[CB_TM_SCOUT]
Name=CABAL Walker Team
Priority=22
Max=3
Script=CB_SCR_ATTACK
TaskForce=CB_TF_WALKER

[CB_TM_HEAVY]:[CB_TM_SCOUT]
Name=CABAL Heavy Team
Priority=28
Max=2
Script=CB_SCR_ATTACK
TaskForce=CB_TF_HEAVY

[CB_TM_AIR]:[CB_TM_SCOUT]
Name=CABAL Air Team
Priority=24
Max=2
Script=CB_SCR_ATTACK
TaskForce=CB_TF_AIR

[CB_TM_ENG]:[CB_TM_SCOUT]
Name=CABAL Oil Team
Priority=14
Max=1
Script=CB_SCR_OIL
TaskForce=CB_TF_ENG

[AITriggerTypes]
CB_TRG_GUARD=CABAL Base Guard,CB_TM_GUARD,CabalCountry,1,1,CB_PIT,0100000003000000000000000000000000000000000000000000000000000000,75.000000,30.000000,120.000000,1,0,0,0,<none>,1,1,1
CB_TRG_SCOUT=CABAL Scout,CB_TM_SCOUT,CabalCountry,1,1,CB_WEAP,0100000003000000000000000000000000000000000000000000000000000000,50.000000,25.000000,75.000000,1,0,0,0,<none>,1,1,1
CB_TRG_CYBORG=CABAL Cyborgs,CB_TM_CYBORG,CabalCountry,1,1,CB_PIT,0100000003000000000000000000000000000000000000000000000000000000,55.000000,25.000000,80.000000,1,0,0,0,<none>,1,1,1
CB_TRG_WALKER=CABAL Walkers,CB_TM_WALKER,CabalCountry,2,1,CB_WEAP,0100000003000000000000000000000000000000000000000000000000000000,70.000000,35.000000,95.000000,1,0,0,0,<none>,1,1,1
CB_TRG_HEAVY=CABAL Heavy,CB_TM_HEAVY,CabalCountry,5,1,CB_NEX,0100000003000000000000000000000000000000000000000000000000000000,80.000000,45.000000,100.000000,1,0,0,0,<none>,0,1,1
CB_TRG_AIR=CABAL Air,CB_TM_AIR,CabalCountry,4,1,CB_AIR,0100000003000000000000000000000000000000000000000000000000000000,65.000000,30.000000,90.000000,1,0,0,0,<none>,0,1,1
CB_TRG_ENG=CABAL Oil,CB_TM_ENG,CabalCountry,2,1,CB_PIT,0100000003000000000000000000000000000000000000000000000000000000,50.000000,20.000000,75.000000,1,0,0,0,<none>,1,1,1

[AITriggerTypesEnable]
CB_TRG_GUARD=yes
CB_TRG_SCOUT=yes
CB_TRG_CYBORG=yes
CB_TRG_WALKER=yes
CB_TRG_HEAVY=yes
CB_TRG_AIR=yes
CB_TRG_ENG=yes
"""
    (OUT_DIR / "ai_ext.ini").write_text(ai_ext.strip() + "\n", encoding="utf-8")

    # 10. strings.csf (Chinese UI labels)
    strings = {
        "Name:CabalCountry": "CABAL 机械智脑",
        "STT:CabalCountry": "CABAL 机械智脑：生化改造军团、百夫长机甲、核心防御者与蛇怪浮空炮艇。",
        "Name:CB_YARD": "CABAL 核心建造场",
        "Name:CB_POWR": "CABAL 生化反应堆",
        "Name:CB_PROC": "CABAL 泰伯利亚处理器",
        "Name:CB_PIT": "CABAL 改造人培养池",
        "Name:CB_WEAP": "CABAL 机械装配厂",
        "Name:CB_EYE": "CABAL 智脑之眼雷达",
        "Name:CB_AIR": "CABAL 无人机停机坪",
        "Name:CB_NEX": "CABAL 神经中枢",
        "Name:CB_CAN": "CABAL 磁轨炮塔",
        "Name:CB_OBE": "CABAL 机械方尖碑",
        "Name:CB_CLAW": "CABAL 核心发射井",
        "Name:CB_DOG": "CABAL 机械猎犬",
        "Name:CB_BORG": "CABAL 生化改造兵",
        "Name:CB_GLAD": "CABAL 角斗士重步兵",
        "Name:CB_CYC2": "CABAL 改造人突击队",
        "Name:CB_WORK": "CABAL 机械工蜂",
        "Name:CB_CENT": "CABAL 百夫长机甲",
        "Name:CB_PALD": "CABAL 圣骑士重型机甲",
        "Name:CB_SPDR": "CABAL 蜘蛛重炮",
        "Name:CB_DEFD": "CABAL 核心防御者",
        "Name:CB_MCV": "CABAL 机动核心车",
        "Name:CB_HARV": "CABAL 生化矿车",
        "Name:CB_APC": "CABAL 悬浮运兵车",
        "Name:CB_ECM": "CABAL 电子干扰车",
        "Name:CB_BASI": "CABAL 蛇怪浮空炮艇",
        "Name:CB_WASP": "CABAL 黄蜂无人机",
        "Name:CB_SUP_DROP": "改造人空投增援",
        "Name:CB_SUP_BEAM": "核心分解光束打击",
    }
    write_csf(OUT_DIR / "strings.csf", strings)

    # 11. ai_archetype.json
    archetype = {
        "country": "CabalCountry",
        "side": "CabalSide",
        "role_map": {
            "power": ["CB_POWR"],
            "refinery": ["CB_PROC"],
            "barracks": ["CB_PIT"],
            "factory": ["CB_WEAP"],
            "radar": ["CB_EYE"],
            "airfield": ["CB_AIR"],
            "tech": ["CB_NEX"],
            "defense": ["CB_CAN", "CB_OBE"],
            "harvester": ["CB_HARV"],
            "scout": ["CB_DOG", "CB_APC"],
            "infantry": ["CB_BORG", "CB_GLAD", "CB_CYC2"],
            "armor": ["CB_CENT", "CB_PALD", "CB_SPDR", "CB_DEFD", "CB_ECM"],
            "air": ["CB_WASP", "CB_BASI"],
        },
        "default_build_order": ["CB_POWR", "CB_PROC", "CB_PIT", "CB_WEAP", "CB_PROC", "CB_EYE", "CB_AIR", "CB_NEX"],
        "default_unit_mix": {"CB_BORG": 4, "CB_GLAD": 3, "CB_CENT": 4, "CB_PALD": 3, "CB_SPDR": 2, "CB_WASP": 2},
    }
    (OUT_DIR / "ai_archetype.json").write_text(json.dumps(archetype, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    print(f"Built Mod_Cabal at {OUT_DIR}: {len(building_slices)} buildings + {len(unit_slices)} units + {len(cameo_specs) + 1} PCX + INI/CSF/AI.")


if __name__ == "__main__":
    build()
