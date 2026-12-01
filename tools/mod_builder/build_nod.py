#!/usr/bin/env python3
"""
Build `dist/CNC_V2.5/Mods/Mod_Nod` (7th standalone faction: Brotherhood of Nod / Nod 兄弟会)
from upstream open-source `ABrandau/Shattered-Paradise-SDK` (Code GPL-3.0, Art CC BY-NC).

Zero overrides of vanilla Allied / Soviet / Yuri / Baku / Scrin / GDI units or buildings.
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
OUT_DIR = ROOT / "dist" / "CNC_V2.5" / "Mods" / "Mod_Nod"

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
        "Mod_Nod for CNC_V2.5\n"
        "====================\n"
        "Upstream source: ABrandau/Shattered-Paradise-SDK\n"
        "Code License: GPL-3.0\n"
        "Art License: CC BY-NC (Non-Commercial Attribution)\n",
        encoding="utf-8",
    )

    # 2. Slice custom Nod buildings into clean 4-frame RA2 SHPs [idle, damaged, idle_shadow, damaged_shadow]
    building_slices = [
        ("ndrefn", "nodref.shp", [0, 1, 35, 36], None, None),
        ("ndweap", "nahfac.shp", [0, 1, 3, 4], "nahfacmk.shp", list(range(0, 25)) + list(range(25, 50))),
        ("ndsam", "ntsam.shp", [0, 1, 3, 4], "ntsammk.shp", list(range(0, 7)) + list(range(7, 14))),
        ("ndmtar", "mtar-nod.shp", [0, 1, 3, 4], "mtarmk-nod.shp", list(range(0, 20)) + list(range(20, 40))),
        ("ndtmpl", "natmpl_loaded.shp", [0, 1, 3, 4], None, None),
    ]
    for stem, src_name, frames, mk_src, mk_frames in building_slices:
        src = sp.get(src_name)
        if not src:
            print(f"[WARN] Missing Nod building SHP: {src_name}")
            continue
        slice_shp_frames(src, OUT_DIR / f"{stem}.shp", frames)
        if mk_src and sp.get(mk_src):
            slice_shp_frames(sp[mk_src], OUT_DIR / f"{stem}mk.shp", mk_frames)

    # 3. Copy & slice Nod vehicles, aircraft, and infantry SHPs
    unit_slices = [
        # 32-facing SHP vehicles (body 0..32 + shadow 32..64)
        ("ndmcv", "nodmcv.shp", None),
        ("ndharv", "nodharv.shp", list(range(0, 32)) + list(range(64, 96))),
        ("ndbike", "attackbike.shp", None),
        ("ndbggy", "bggy.shp", None),
        ("ndtick", "ticktank.shp", list(range(0, 64, 2)) + list(range(200, 264, 2))),
        ("ndstnk", "stnk.shp", None),
        ("ndspec", "specter.shp", None),
        # Aircraft (32-facing SHP)
        ("ndharp", "harpy.shp", None),
        ("ndbans", "scrin.shp", list(range(0, 32))),
        ("ndcerb", "cerberus.shp", None),
        # Infantry (direct copy + verified Sequences from nodseq.yaml)
        ("nde1", "altnode1.shp", None),
        ("ndconf", "nconf.shp", None),
        ("ndbhs", "bhs2.shp", None),
        ("ndshad", "shadteam.shp", None),
        ("ndtmpr", "templar.shp", None),
        ("ndeng", "altengin.shp", None),
    ]
    for stem, src_name, frames in unit_slices:
        src = sp.get(src_name)
        if not src:
            print(f"[WARN] Missing Nod unit SHP: {src_name}")
            continue
        if frames is None:
            shutil.copy2(src, OUT_DIR / f"{stem}.shp")
        else:
            slice_shp_frames(src, OUT_DIR / f"{stem}.shp", frames)

    # 4. Generate 8-bit indexed PCX cameos (60x48) & flag (45x21)
    accent = (198, 28, 34)  # Iconic Nod Crimson
    make_cameo_pcx_from_image(None, OUT_DIR / "ndflagi.pcx", "NOD", accent, target_size=(45, 21))

    cameo_specs = [
        ("ndyardi.pcx", "nodyardicon.shp", "NOD YARD"),
        ("ndrefni.pcx", "nodreficon.shp", "REFINERY"),
        ("ndweapi.pcx", "nahfacicon.shp", "WAR FACT"),
        ("ndairi.pcx", "cerberusicon.shp", "AIR TOWER"),
        ("ndtechi.pcx", "mstlicon.shp", "TECH CTR"),
        ("ndmtari.pcx", "mtarnodicon.shp", "LASER TWR"),
        ("ndobeli.pcx", "npyricon.shp", "OBELISK"),
        ("ndtmpli.pcx", "nodnukeicon.shp", "TEMPLE"),
        ("nde1i.pcx", "crusadericon.shp", "MILITANT"),
        ("ndconfi.pcx", "nconficon.shp", "CONFESSOR"),
        ("ndbhsi.pcx", "bhsicon.shp", "BLACKHND"),
        ("ndshadi.pcx", "shadteamicon.shp", "SHADOW"),
        ("ndtmpri.pcx", "templaricon.shp", "TEMPLAR"),
        ("ndmcvi.pcx", "nodmcvicon.shp", "NOD MCV"),
        ("ndharvi.pcx", "nodharvicon.shp", "HARVESTER"),
        ("ndbikei.pcx", "bikeicon.shp", "ATK BIKE"),
        ("ndbggyi.pcx", "buggyicon.shp", "RAIDER"),
        ("ndticki.pcx", "ticktankcameo.shp", "TICK TNK"),
        ("ndstnki.pcx", "stnkicon2.shp", "STEALTH"),
        ("ndspeci.pcx", "spectericon.shp", "SPECTER"),
        ("ndharpi.pcx", "nodcarryallicon.shp", "HARPY"),
        ("ndbansi.pcx", "cerberusicon.shp", "BANSHEE"),
        ("ndcerbi.pcx", "cerberusicon.shp", "CERBERUS"),
        ("nddropi.pcx", "shadteamicon.shp", "SHADOWS"),
        ("ndnukei.pcx", "nodtibnukeicon.shp", "TIB NUKE"),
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
        "Name=Mod_Nod (7th Faction)\n"
        "Version=1.0\n"
        "Author=ABrandau / Shattered Paradise (ported for CNC_V2.5)\n"
        "About=Standalone 7th faction Brotherhood of Nod (Stealth Tanks, Black Hand, Obelisk, Banshee & Tiberium Nuke). Zero vanilla changes.\n"
        "Terms=Code GPL-3.0, Art CC BY-NC (Non-Commercial Attribution). See CREDITS.txt.\n",
        encoding="utf-8",
    )

    # 6. rules_append.ini (appended as comma-separated values to stock [General] & [AI])
    rules_append = """
[General]
BaseUnit=ND_MCV
PrerequisitePower=ND_POWR
PrerequisiteFactory=ND_WEAP
PrerequisiteBarracks=ND_HAND
PrerequisiteRadar=ND_RADR
PrerequisiteTech=ND_TECH
PrerequisiteProc=ND_REFN

[AI]
BuildConst=ND_YARD
BuildPower=ND_POWR
BuildRefinery=ND_REFN
BuildBarracks=ND_HAND
BuildWeapons=ND_WEAP
BuildTech=ND_TECH
BuildRadar=ND_RADR
BuildDummy=ND_POWR
HarvesterUnit=ND_HARV
"""
    (OUT_DIR / "rules_append.ini").write_text(rules_append.strip() + "\n", encoding="utf-8")

    # 7. rules_ext.ini (balanced against stock Allied / Soviet / Yuri)
    rules_ext = """
; ============================================================================
; Mod_Nod - Standalone 7th Faction (Brotherhood of Nod / Nod 兄弟会)
; Source assets: ABrandau/Shattered-Paradise-SDK (Code GPL-3.0, Art CC BY-NC)
; ============================================================================

[ND_RULES_HEADER]

[Sides]
NodSide=NodCountry

[Countries]
+=NodCountry

[NodSide]
Crew=ND_E1
Engineer=ND_ENG
Technician=ND_E1
DefaultDisguise=ND_E1
SurvivorDivisor=100
AI.BaseDefenses=ND_MTAR,ND_SAM,ND_OBEL
AI.BaseDefenseCounts=5,4,2
ParaDrop.Types=ND_E1,ND_BHS
ParaDrop.Num=5,3
ToolTipColor=235,65,65

[NodCountry]
UIName=Name:NodCountry
Name=NodCountry
Suffix=Soviet
Prefix=N
Color=DarkRed
Multiplay=yes
Side=NodSide
SmartAI=yes
File.Flag=ndflagi.pcx
MenuText.Status=STT:NodCountry
ListIndex=14
RandomSelectionWeight=1
AIRandomSelectionWeight=1

[BuildingTypes]
+=ND_YARD
+=ND_POWR
+=ND_REFN
+=ND_HAND
+=ND_WEAP
+=ND_RADR
+=ND_AIR
+=ND_TECH
+=ND_MTAR
+=ND_SAM
+=ND_OBEL
+=ND_TMPL

[InfantryTypes]
+=ND_E1
+=ND_CONF
+=ND_BHS
+=ND_SHAD
+=ND_TMPR
+=ND_ENG

[VehicleTypes]
+=ND_MCV
+=ND_HARV
+=ND_BIKE
+=ND_BGGY
+=ND_TICK
+=ND_STNK
+=ND_SPEC
+=ND_CERB

[AircraftTypes]
+=ND_HARP
+=ND_BANS

[SuperWeaponTypes]
+=ND_SUP_SHADOW
+=ND_SUP_NUKE

[Warheads]
+=ND_RifleWH
+=ND_FlameWH
+=ND_LaserWH
+=ND_MissileWH
+=ND_ArtilleryWH
+=ND_NukeWH

; ========================
; Nod Structures
; ========================

[ND_YARD]:[NACNST]
UIName=Name:ND_YARD
Name=Nod Construction Yard
Image=NDYARD
Owner=NodCountry
Strength=1000
AIBasePlanningSide=-1

[ND_POWR]:[NAPOWR]
UIName=Name:ND_POWR
Name=Nod Power Plant
Image=NDPOWR
Prerequisite=ND_YARD
Owner=NodCountry
TechLevel=1
Cost=600
Power=150
AIBasePlanningSide=-1

[ND_REFN]:[NAREFN]
UIName=Name:ND_REFN
Name=Nod Tiberium Refinery
Image=NDREFN
Prerequisite=ND_POWR,ND_YARD
Owner=NodCountry
TechLevel=1
Cost=2000
Power=-50
FreeUnit=ND_HARV
AIBasePlanningSide=-1

[ND_HAND]:[NAHAND]
UIName=Name:ND_HAND
Name=Hand of Nod
Image=NDHAND
Prerequisite=ND_POWR,ND_YARD
Owner=NodCountry
TechLevel=1
Cost=500
Power=-10
AIBasePlanningSide=-1

[ND_WEAP]:[NAWEAP]
UIName=Name:ND_WEAP
Name=Nod War Factory
Image=NDWEAP
Prerequisite=ND_REFN,ND_HAND,ND_YARD
Owner=NodCountry
TechLevel=2
Cost=2000
Power=-25
AIBasePlanningSide=-1

[ND_RADR]:[NARADR]
UIName=Name:ND_RADR
Name=Nod Radar Center
Image=NDRADR
Prerequisite=ND_REFN,ND_YARD
Owner=NodCountry
TechLevel=3
Cost=1000
Power=-50
AIBasePlanningSide=-1

[ND_AIR]:[GAAIRC]
UIName=Name:ND_AIR
Name=Nod Air Tower
Image=NDAIR
Prerequisite=ND_RADR,ND_YARD
Owner=NodCountry
TechLevel=4
Cost=1000
Power=-50
NumberOfDocks=4
AIBasePlanningSide=-1

[ND_TECH]:[NATECH]
UIName=Name:ND_TECH
Name=Nod Tech Center
Image=NDTECH
Prerequisite=ND_WEAP,ND_RADR,ND_YARD
Owner=NodCountry
TechLevel=7
Cost=2000
Power=-100
Strength=600
SuperWeapon=ND_SUP_SHADOW
AIBasePlanningSide=-1

[ND_MTAR]:[NALASR]
UIName=Name:ND_MTAR
Name=Nod Laser Turret
Image=NDMTAR
BuildCat=Combat
Prerequisite=ND_HAND,ND_YARD
Owner=NodCountry
TechLevel=2
Cost=600
Strength=450
Power=-25
Powered=yes
Primary=ND_LightLaser
ElitePrimary=ND_LightLaserE
AIBasePlanningSide=-1

[ND_SAM]:[NAFLAK]
UIName=Name:ND_SAM
Name=Nod SAM Site
Image=NDSAM
BuildCat=Combat
Prerequisite=ND_RADR,ND_YARD
Owner=NodCountry
TechLevel=4
Cost=950
Strength=480
Power=-40
Powered=yes
Primary=ND_BikeMissile
AntiAirValue=35
AIBasePlanningSide=-1

[ND_OBEL]:[TESLA]
UIName=Name:ND_OBEL
Name=Obelisk of Light
Image=NDOBEL
BuildCat=Combat
Prerequisite=ND_TECH,ND_YARD
Owner=NodCountry
TechLevel=8
Cost=1650
Strength=620
Power=-100
Powered=yes
Primary=ND_ObeliskLaser
ElitePrimary=ND_ObeliskLaserE
AIBasePlanningSide=-1

[ND_TMPL]:[NAMISL]
UIName=Name:ND_TMPL
Name=Temple of Nod
Image=NDTMPL
BuildCat=Combat
Prerequisite=ND_TECH,ND_YARD
Owner=NodCountry
TechLevel=10
Cost=5000
Power=-200
BuildLimit=1
SuperWeapon=ND_SUP_NUKE
AIBasePlanningSide=-1

; ========================
; Nod Infantry
; ========================

[ND_E1]:[E2]
UIName=Name:ND_E1
Name=Nod Militant
Image=NDE1
Prerequisite=ND_HAND
Owner=NodCountry
TechLevel=1
Cost=110
Strength=120
Speed=4
Primary=ND_Rifle
ElitePrimary=ND_RifleE
ThreatPosed=10

[ND_CONF]:[E2]
UIName=Name:ND_CONF
Name=Nod Confessor
Image=NDCONF
Prerequisite=ND_HAND
Owner=NodCountry
TechLevel=2
Cost=280
Strength=150
Speed=5
Primary=ND_LightLaser
ElitePrimary=ND_LightLaserE
ThreatPosed=18

[ND_BHS]:[SHK]
UIName=Name:ND_BHS
Name=Nod Black Hand Trooper
Image=NDBHS
Prerequisite=ND_HAND,ND_RADR
Owner=NodCountry
TechLevel=4
Cost=480
Strength=210
Speed=4
Primary=ND_Flamethrower
ElitePrimary=ND_FlamethrowerE
ThreatPosed=26

[ND_SHAD]:[JUMPJET]
UIName=Name:ND_SHAD
Name=Nod Shadow Team
Image=NDSHAD
Prerequisite=ND_HAND,ND_RADR
Owner=NodCountry
TechLevel=5
Cost=700
Strength=135
Speed=7
Cloakable=yes
Primary=ND_RifleE
ElitePrimary=ND_RifleE
ThreatPosed=26

[ND_TMPR]:[BRUTE]
UIName=Name:ND_TMPR
Name=Nod Cyber Templar
Image=NDTMPR
Prerequisite=ND_HAND,ND_TECH
Owner=NodCountry
TechLevel=8
Cost=950
Strength=310
Speed=5
Primary=ND_HeavyLaser
ElitePrimary=ND_HeavyLaserE
ThreatPosed=36

[ND_ENG]:[ENGINEER]
UIName=Name:ND_ENG
Name=Nod Saboteur
Image=NDENG
Prerequisite=ND_HAND
Owner=NodCountry
TechLevel=2
Cost=500

; ========================
; Nod Vehicles & Gunship
; ========================

[ND_MCV]:[SMCV]
UIName=Name:ND_MCV
Name=Nod MCV
Image=NDMCV
DeploysInto=ND_YARD
Prerequisite=ND_WEAP
Owner=NodCountry
TechLevel=6
Cost=3000

[ND_HARV]:[HARV]
UIName=Name:ND_HARV
Name=Nod Stealth Harvester
Image=NDHARV
Prerequisite=ND_WEAP,ND_REFN
Owner=NodCountry
TechLevel=2
Cost=1400
Cloakable=yes

[ND_BIKE]:[FV]
UIName=Name:ND_BIKE
Name=Nod Attack Bike
Image=NDBIKE
Prerequisite=ND_WEAP
Owner=NodCountry
TechLevel=2
Cost=550
Strength=175
Speed=10
Passengers=0
Turret=no
Primary=ND_BikeMissile
ElitePrimary=ND_BikeMissile
Secondary=none
ThreatPosed=20

[ND_BGGY]:[HTK]
UIName=Name:ND_BGGY
Name=Nod Raider Buggy
Image=NDBGGY
Prerequisite=ND_WEAP
Owner=NodCountry
TechLevel=2
Cost=500
Strength=200
Armor=light
Speed=9
Passengers=0
Turret=no
Primary=ND_LightLaser
ElitePrimary=ND_LightLaserE
Secondary=none
ThreatPosed=18

[ND_TICK]:[HTNK]
UIName=Name:ND_TICK
Name=Nod Tick Tank
Image=NDTICK
Prerequisite=ND_WEAP
Owner=NodCountry
TechLevel=2
Cost=850
Strength=370
Speed=6
Turret=no
Primary=ND_HeavyLaser
ElitePrimary=ND_HeavyLaserE
ThreatPosed=28

[ND_STNK]:[LTNK]
UIName=Name:ND_STNK
Name=Nod Stealth Tank
Image=NDSTNK
Prerequisite=ND_WEAP,ND_RADR
Owner=NodCountry
TechLevel=5
Cost=1150
Strength=270
Speed=8
Cloakable=yes
Turret=no
Primary=ND_StealthMissile
ElitePrimary=ND_StealthMissileE
ThreatPosed=34

[ND_SPEC]:[V3]
UIName=Name:ND_SPEC
Name=Nod Specter Artillery
Image=NDSPEC
Prerequisite=ND_WEAP,ND_TECH
Owner=NodCountry
TechLevel=8
Cost=1450
Strength=240
Speed=6
Cloakable=yes
Turret=no
Primary=ND_SpecterShell
ElitePrimary=ND_SpecterShellE
ThreatPosed=42

[ND_CERB]:[DISK]
UIName=Name:ND_CERB
Name=Nod Cerberus Gunship
Image=NDCERB
Prerequisite=ND_WEAP,ND_AIR,ND_TECH
Owner=NodCountry
TechLevel=9
Cost=2350
Strength=720
Armor=heavy
Speed=6
Turret=no
TurretSpins=no
Primary=ND_HeavyLaserE
ElitePrimary=ND_HeavyLaserE
Secondary=none
EliteSecondary=none
ThreatPosed=54

; ========================
; Nod Aircraft
; ========================

[ND_HARP]:[ORCA]
UIName=Name:ND_HARP
Name=Nod Harpy Gunship
Image=NDHARP
Prerequisite=ND_AIR
Owner=NodCountry
ForbiddenHouses=none
Dock=ND_AIR
Ammo=6
PreventAttackMove=no
TechLevel=4
Cost=950
Strength=165
Speed=13
Primary=ND_LightLaser
ElitePrimary=ND_LightLaserE
ThreatPosed=24

[ND_BANS]:[ORCA]
UIName=Name:ND_BANS
Name=Nod Banshee Fighter
Image=NDBANS
Prerequisite=ND_AIR,ND_TECH
Owner=NodCountry
ForbiddenHouses=none
Dock=ND_AIR
Ammo=4
PreventAttackMove=no
TechLevel=7
Cost=1350
Strength=205
Speed=15
Primary=ND_HeavyLaser
ElitePrimary=ND_HeavyLaserE
ThreatPosed=34

; ========================
; Nod Superweapons
; ========================

[ND_SUP_SHADOW]
UIName=Name:ND_SUP_SHADOW
Name=Nod Shadow Strike Drop
Type=UnitDelivery
Action=Custom
IsPowered=no
RechargeTime=6
Deliver.Types=ND_SHAD,ND_SHAD,ND_BHS,ND_BHS
SW.Deferment=20
Deliver.Owner=invoker
SidebarPCX=nddropi.pcx
SW.AITargeting=Self

[ND_SUP_NUKE]
UIName=Name:ND_SUP_NUKE
Name=Nod Tiberium Missile
Type=GenericWarhead
Action=Custom
IsPowered=yes
RechargeTime=8
SW.Warhead=ND_NukeWH
SW.Damage=550
SW.Animation=NUKEANIM
SidebarPCX=ndnukei.pcx
SW.AITargeting=Offensive

; ========================
; Nod Weapons & Warheads
; ========================

[ND_Rifle]
Damage=16
ROF=24
Range=4.5
Projectile=InvisibleLow
Speed=100
Warhead=ND_RifleWH
Report=ConscriptAttack

[ND_RifleE]:[ND_Rifle]
Damage=24
ROF=20
Range=5.25
Projectile=InvisibleAll

[ND_Flamethrower]
Damage=52
ROF=42
Range=4.5
Projectile=InvisibleLow
Speed=100
Warhead=ND_FlameWH
Report=DesolatorAttack

[ND_FlamethrowerE]:[ND_Flamethrower]
Damage=72
ROF=34
Range=5.25

[ND_LightLaser]
Damage=34
ROF=38
Range=5.5
Projectile=InvisibleLow
Speed=100
Warhead=ND_LaserWH
Report=InitiateAttack
IsLaser=true
LaserInnerColor=255,130,130
LaserOuterColor=220,20,20
LaserDuration=10

[ND_LightLaserE]:[ND_LightLaser]
Damage=46
ROF=32
Range=6.25

[ND_HeavyLaser]
Damage=82
ROF=60
Range=6
Projectile=InvisibleLow
Speed=100
Warhead=ND_LaserWH
Report=PrismTankAttack
IsLaser=true
LaserInnerColor=255,150,150
LaserOuterColor=230,25,25
LaserDuration=14

[ND_HeavyLaserE]:[ND_HeavyLaser]
Damage=110
ROF=50
Range=6.75

[ND_ObeliskLaser]
Damage=165
ROF=80
Range=7.5
Projectile=InvisibleLow
Speed=100
Warhead=ND_LaserWH
Report=PrismTankAttack
IsLaser=true
LaserInnerColor=255,200,200
LaserOuterColor=255,20,20
LaserDuration=22

[ND_ObeliskLaserE]:[ND_ObeliskLaser]
Damage=210
ROF=68
Range=8.25

[ND_BikeMissile]
Damage=26
ROF=45
Range=6
Burst=2
Projectile=AAHeatSeeker2
Speed=48
Warhead=ND_MissileWH
Report=IFVAttackGround

[ND_StealthMissile]
Damage=48
ROF=58
Range=6.25
Burst=2
Projectile=AAHeatSeeker2
Speed=46
Warhead=ND_MissileWH
Report=IFVAttackGround

[ND_StealthMissileE]:[ND_StealthMissile]
Damage=65
ROF=48
Range=7

[ND_SpecterShell]
Damage=135
ROF=95
Range=11
MinimumRange=3.5
Projectile=Lobbed
Speed=26
Warhead=ND_ArtilleryWH
Report=GrandCannonAttack

[ND_SpecterShellE]:[ND_SpecterShell]
Damage=175
ROF=80
Range=12

[ND_RifleWH]
CellSpread=0.2
PercentAtMax=0.5
Wall=no
Wood=yes
Verses=100%,100%,85%,30%,25%,20%,35%,25%,20%,100%,100%
InfDeath=1

[ND_FlameWH]
CellSpread=1.1
PercentAtMax=0.5
Wall=yes
Wood=yes
Verses=100%,100%,95%,60%,50%,40%,95%,85%,60%,100%,100%
InfDeath=4
AnimList=XGRYMED1

[ND_LaserWH]
CellSpread=0.3
PercentAtMax=0.5
Wall=yes
Wood=yes
Verses=65%,60%,55%,95%,100%,95%,85%,75%,60%,100%,100%
InfDeath=4
AnimList=XGRYSML1

[ND_MissileWH]
CellSpread=0.5
PercentAtMax=0.5
Wall=yes
Wood=yes
Verses=45%,40%,35%,90%,100%,95%,75%,65%,50%,100%,100%
InfDeath=3
AnimList=XGRYSML1

[ND_ArtilleryWH]
CellSpread=1.4
PercentAtMax=0.5
Wall=yes
Wood=yes
Verses=90%,85%,80%,80%,75%,65%,95%,85%,70%,100%,100%
InfDeath=2
AnimList=XGRYMED1

[ND_NukeWH]
CellSpread=3.8
PercentAtMax=0.4
Wall=yes
Wood=yes
Verses=100%,100%,100%,100%,100%,100%,100%,100%,90%,100%,100%
InfDeath=5
AnimList=NUKEANIM
"""
    (OUT_DIR / "rules_ext.ini").write_text(rules_ext.strip() + "\n", encoding="utf-8")

    # 8. art_ext.ini
    art_ext = """
; ============================================================================
; Mod_Nod Art Definitions
; ============================================================================

[ND_ART_HEADER]

[NDYARD]:[NACNST]
Image=NACNST
CameoPCX=ndyardi.pcx

[NDPOWR]:[NAPOWR]
Image=NAPOWR

[NDREFN]
Image=NDREFN
Remapable=yes
Normalized=yes
NewTheater=no
Height=5
Foundation=3x4
CameoPCX=ndrefni.pcx

[NDHAND]:[NAHAND]
Image=NAHAND

[NDWEAP]
Image=NDWEAP
Buildup=NDWEAPMK
Remapable=yes
Normalized=yes
NewTheater=no
DemandLoadBuildup=true
FreeBuildup=true
Height=6
Foundation=3x4
CameoPCX=ndweapi.pcx

[NDRADR]:[NARADR]
Image=NARADR

[NDAIR]:[GAAIRC]
Image=GAAIRC
CameoPCX=ndairi.pcx

[NDTECH]:[NATECH]
Image=NATECH
CameoPCX=ndtechi.pcx

[NDMTAR]
Image=NDMTAR
Buildup=NDMTARMK
Remapable=yes
Normalized=yes
NewTheater=no
DemandLoadBuildup=true
FreeBuildup=true
Height=4
Foundation=2x2
CameoPCX=ndmtari.pcx

[NDSAM]
Image=NDSAM
Buildup=NDSAMMK
Remapable=yes
Normalized=yes
NewTheater=no
DemandLoadBuildup=true
FreeBuildup=true
Height=4
Foundation=1x1
Cameo=FLAKICON

[NDOBEL]:[NATSLA]
Image=NATSLA
CameoPCX=ndobeli.pcx

[NDTMPL]
Image=NDTMPL
Remapable=yes
Normalized=yes
NewTheater=no
Height=8
Foundation=3x3
CameoPCX=ndtmpli.pcx

; --- Nod Infantry Sequences (from nodseq.yaml) ---
[NDE1Sequence]
Ready=0,1,1
Guard=0,1,1
Prone=86,1,6
Walk=8,6,6
Crawl=86,6,6
Idle1=56,15,0,E
Idle2=71,15,0,W
FireUp=164,6,6
FireProne=212,6,6
Die1=134,15,0
Die2=149,15,0

[NDConfSequence]
Ready=0,1,1
Guard=0,1,1
Prone=195,1,6
Walk=8,8,8
Crawl=195,8,8
Idle1=137,34,0,E
Idle2=171,24,0,W
FireUp=8,8,8
FireProne=195,8,8
Die1=0,1,0
Die2=0,1,0

[NDBhsSequence]
Ready=0,1,1
Guard=0,1,1
Prone=0,1,1
Walk=8,6,6
Crawl=8,6,6
Idle1=56,20,0,E
Idle2=76,17,0,W
FireUp=124,1,2
FireProne=124,1,2
Die1=93,15,0
Die2=108,15,0

[NDShadSequence]
Ready=0,1,1
Guard=0,1,1
Prone=86,1,6
Walk=8,6,6
Crawl=86,6,6
Idle1=56,15,0,E
Idle2=71,15,0,W
FireUp=164,6,6
FireProne=212,6,6
Die1=134,15,0
Die2=149,15,0
Hover=8,6,6
Fly=8,6,6
Tumble=8,6,6
FireFly=164,6,6

[NDTmprSequence]
Ready=0,1,1
Guard=0,1,1
Prone=0,1,1
Walk=8,8,8
Crawl=8,8,8
Idle1=141,19,0,E
Idle2=158,23,0,W
FireUp=72,1,8
FireProne=72,1,8
Die1=0,1,0
Die2=0,1,0

[NDE1]:[CONS]
Image=NDE1
Sequence=NDE1Sequence
CameoPCX=nde1i.pcx

[NDCONF]:[CONS]
Image=NDCONF
Sequence=NDConfSequence
CameoPCX=ndconfi.pcx

[NDBHS]:[SHK]
Image=NDBHS
Sequence=NDBhsSequence
CameoPCX=ndbhsi.pcx

[NDSHAD]:[ROCK]
Image=NDSHAD
Sequence=NDShadSequence
CameoPCX=ndshadi.pcx

[NDTMPR]:[BRUTE]
Image=NDTMPR
Sequence=NDTmprSequence
CameoPCX=ndtmpri.pcx

[NDENG]:[ENGINEER]
Image=NDENG
Sequence=NDE1Sequence

; --- Nod 32-facing SHP Vehicles & Aircraft ---
[NDMCV]
Voxel=no
Facings=32
Remapable=yes
CameoPCX=ndmcvi.pcx

[NDHARV]
Voxel=no
Facings=32
Remapable=yes
CameoPCX=ndharvi.pcx

[NDBIKE]
Voxel=no
Facings=32
Remapable=yes
CameoPCX=ndbikei.pcx
PrimaryFireFLH=25,0,20

[NDBGGY]
Voxel=no
Facings=32
Remapable=yes
CameoPCX=ndbggyi.pcx
PrimaryFireFLH=30,0,25

[NDTICK]
Voxel=no
Facings=32
Remapable=yes
CameoPCX=ndticki.pcx
PrimaryFireFLH=40,0,30

[NDSTNK]
Voxel=no
Facings=32
Remapable=yes
CameoPCX=ndstnki.pcx
PrimaryFireFLH=35,0,30

[NDSPEC]
Voxel=no
Facings=32
Remapable=yes
CameoPCX=ndspeci.pcx
PrimaryFireFLH=45,0,35

[NDCERB]
Voxel=no
Facings=32
Remapable=yes
CameoPCX=ndcerbi.pcx
PrimaryFireFLH=50,0,30

[NDHARP]
Voxel=no
Facings=32
Remapable=yes
CameoPCX=ndharpi.pcx
PrimaryFireFLH=30,0,15

[NDBANS]
Voxel=no
Facings=32
Remapable=yes
CameoPCX=ndbansi.pcx
PrimaryFireFLH=35,0,15
"""
    (OUT_DIR / "art_ext.ini").write_text(art_ext.strip() + "\n", encoding="utf-8")

    # 9. ai_ext.ini
    ai_ext = """
[TaskForces]
+=ND_TF_GUARD
+=ND_TF_SCOUT
+=ND_TF_INF
+=ND_TF_ARMOR
+=ND_TF_STEALTH
+=ND_TF_AIR
+=ND_TF_ENG

[ScriptTypes]
+=ND_SCR_ATTACK
+=ND_SCR_HARASS
+=ND_SCR_DEFEND
+=ND_SCR_OIL

[TeamTypes]
+=ND_TM_GUARD
+=ND_TM_SCOUT
+=ND_TM_INF
+=ND_TM_ARMOR
+=ND_TM_STEALTH
+=ND_TM_AIR
+=ND_TM_ENG

[ND_TF_GUARD]
Name=Nod Base Guard Squad
0=3,ND_E1
1=2,ND_CONF
Group=-1

[ND_TF_SCOUT]
Name=Nod Bike Raid
0=3,ND_BIKE
1=2,ND_BGGY
Group=-1

[ND_TF_INF]
Name=Nod Fanatic Wave
0=4,ND_E1
1=2,ND_CONF
2=2,ND_BHS
Group=-1

[ND_TF_ARMOR]
Name=Nod Tick Column
0=4,ND_TICK
1=2,ND_BIKE
Group=-1

[ND_TF_STEALTH]
Name=Nod Stealth Strike
0=3,ND_STNK
1=2,ND_SPEC
2=2,ND_TMPR
Group=-1

[ND_TF_AIR]
Name=Nod Banshee & Cerberus Wing
0=3,ND_BANS
1=1,ND_CERB
Group=-1

[ND_TF_ENG]
Name=Nod Saboteur Capture
0=1,ND_ENG
1=2,ND_E1
Group=-1

[ND_SCR_ATTACK]
Name=Nod Attack
0=0,1
1=11,16
2=0,2

[ND_SCR_HARASS]
Name=Nod Harvester Raid
0=0,3
1=11,16
2=0,1

[ND_SCR_DEFEND]
Name=Nod Base Guard
0=5,60
1=0,1

[ND_SCR_OIL]
Name=Nod Capture Oil
0=46,3
1=0,1

[ND_TM_SCOUT]
Name=Nod Scout Team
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
Priority=14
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
Script=ND_SCR_HARASS
TaskForce=ND_TF_SCOUT
House=NodCountry

[ND_TM_GUARD]:[ND_TM_SCOUT]
Name=Nod Base Guard Team
Priority=18
Max=3
IsBaseDefense=yes
Script=ND_SCR_DEFEND
TaskForce=ND_TF_GUARD

[ND_TM_INF]:[ND_TM_SCOUT]
Name=Nod Infantry Team
Priority=16
Max=3
Script=ND_SCR_ATTACK
TaskForce=ND_TF_INF

[ND_TM_ARMOR]:[ND_TM_SCOUT]
Name=Nod Armor Team
Priority=22
Max=3
Script=ND_SCR_ATTACK
TaskForce=ND_TF_ARMOR

[ND_TM_STEALTH]:[ND_TM_SCOUT]
Name=Nod Stealth Team
Priority=28
Max=3
Script=ND_SCR_HARASS
TaskForce=ND_TF_STEALTH

[ND_TM_AIR]:[ND_TM_SCOUT]
Name=Nod Air Team
Priority=25
Max=2
Script=ND_SCR_ATTACK
TaskForce=ND_TF_AIR

[ND_TM_ENG]:[ND_TM_SCOUT]
Name=Nod Oil Team
Priority=14
Max=1
Script=ND_SCR_OIL
TaskForce=ND_TF_ENG

[AITriggerTypes]
ND_TRG_GUARD=Nod Base Guard,ND_TM_GUARD,NodCountry,1,1,ND_HAND,0100000003000000000000000000000000000000000000000000000000000000,75.000000,30.000000,120.000000,1,0,0,0,<none>,1,1,1
ND_TRG_SCOUT=Nod Scout,ND_TM_SCOUT,NodCountry,1,1,ND_WEAP,0100000003000000000000000000000000000000000000000000000000000000,55.000000,25.000000,80.000000,1,0,0,0,<none>,1,1,1
ND_TRG_INF=Nod Infantry,ND_TM_INF,NodCountry,1,1,ND_HAND,0100000003000000000000000000000000000000000000000000000000000000,55.000000,25.000000,80.000000,1,0,0,0,<none>,1,1,1
ND_TRG_ARMOR=Nod Armor,ND_TM_ARMOR,NodCountry,2,1,ND_WEAP,0100000003000000000000000000000000000000000000000000000000000000,70.000000,35.000000,95.000000,1,0,0,0,<none>,1,1,1
ND_TRG_STEALTH=Nod Stealth,ND_TM_STEALTH,NodCountry,5,1,ND_TECH,0100000003000000000000000000000000000000000000000000000000000000,80.000000,45.000000,100.000000,1,0,0,0,<none>,0,1,1
ND_TRG_AIR=Nod Air,ND_TM_AIR,NodCountry,4,1,ND_AIR,0100000003000000000000000000000000000000000000000000000000000000,65.000000,30.000000,90.000000,1,0,0,0,<none>,0,1,1
ND_TRG_ENG=Nod Oil,ND_TM_ENG,NodCountry,2,1,ND_HAND,0100000003000000000000000000000000000000000000000000000000000000,50.000000,20.000000,75.000000,1,0,0,0,<none>,1,1,1

[AITriggerTypesEnable]
ND_TRG_GUARD=yes
ND_TRG_SCOUT=yes
ND_TRG_INF=yes
ND_TRG_ARMOR=yes
ND_TRG_STEALTH=yes
ND_TRG_AIR=yes
ND_TRG_ENG=yes
"""
    (OUT_DIR / "ai_ext.ini").write_text(ai_ext.strip() + "\n", encoding="utf-8")

    # 10. strings.csf (Chinese UI labels)
    strings = {
        "Name:NodCountry": "Nod 兄弟会",
        "STT:NodCountry": "Nod 兄弟会：隐形坦克、黑手喷火兵、光明石碑、女妖战机与泰伯利亚导弹。",
        "Name:ND_YARD": "Nod 建造场",
        "Name:ND_POWR": "Nod 发电厂",
        "Name:ND_REFN": "Nod 泰伯利亚矿厂",
        "Name:ND_HAND": "Nod 之手兵营",
        "Name:ND_WEAP": "Nod 战车工厂",
        "Name:ND_RADR": "Nod 雷达中心",
        "Name:ND_AIR": "Nod 空军塔",
        "Name:ND_TECH": "Nod 科技中心",
        "Name:ND_MTAR": "Nod 激光炮塔",
        "Name:ND_SAM": "Nod 防空导弹阵地",
        "Name:ND_OBEL": "光明石碑",
        "Name:ND_TMPL": "Nod 神殿",
        "Name:ND_E1": "Nod 狂热步兵",
        "Name:ND_CONF": "Nod 忏悔者",
        "Name:ND_BHS": "Nod 黑手喷火兵",
        "Name:ND_SHAD": "Nod 暗影小队",
        "Name:ND_TMPR": "Nod 圣殿武士",
        "Name:ND_ENG": "Nod 破坏工程师",
        "Name:ND_MCV": "Nod 机动基地车",
        "Name:ND_HARV": "Nod 隐形矿车",
        "Name:ND_BIKE": "Nod 突击摩托",
        "Name:ND_BGGY": "Nod 掠夺者突击车",
        "Name:ND_TICK": "Nod 蜱虫坦克",
        "Name:ND_STNK": "Nod 隐形坦克",
        "Name:ND_SPEC": "Nod 幽灵隐形火炮",
        "Name:ND_CERB": "Nod 地狱犬重型炮艇",
        "Name:ND_HARP": "Nod 鹰身女妖直升机",
        "Name:ND_BANS": "Nod 女妖等离子战机",
        "Name:ND_SUP_SHADOW": "暗影小队空降",
        "Name:ND_SUP_NUKE": "泰伯利亚核弹打击",
    }
    write_csf(OUT_DIR / "strings.csf", strings)

    # 11. ai_archetype.json
    archetype = {
        "country": "NodCountry",
        "side": "NodSide",
        "role_map": {
            "power": ["ND_POWR"],
            "refinery": ["ND_REFN"],
            "barracks": ["ND_HAND"],
            "factory": ["ND_WEAP"],
            "radar": ["ND_RADR"],
            "airfield": ["ND_AIR"],
            "tech": ["ND_TECH"],
            "defense": ["ND_MTAR", "ND_SAM", "ND_OBEL"],
            "harvester": ["ND_HARV"],
            "scout": ["ND_BIKE", "ND_BGGY"],
            "infantry": ["ND_E1", "ND_CONF", "ND_BHS", "ND_SHAD", "ND_TMPR"],
            "armor": ["ND_BIKE", "ND_TICK", "ND_STNK", "ND_SPEC"],
            "air": ["ND_HARP", "ND_BANS", "ND_CERB"],
        },
        "default_build_order": ["ND_POWR", "ND_REFN", "ND_HAND", "ND_WEAP", "ND_REFN", "ND_RADR", "ND_AIR", "ND_TECH"],
        "default_unit_mix": {"ND_E1": 4, "ND_BHS": 3, "ND_BIKE": 3, "ND_TICK": 4, "ND_STNK": 3, "ND_SPEC": 2, "ND_BANS": 2},
    }
    (OUT_DIR / "ai_archetype.json").write_text(json.dumps(archetype, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    print(f"Built Mod_Nod at {OUT_DIR}: {len(building_slices)} custom buildings + {len(unit_slices)} units + {len(cameo_specs) + 1} PCX + INI/CSF/AI.")


if __name__ == "__main__":
    build()
