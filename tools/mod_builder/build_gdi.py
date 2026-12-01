#!/usr/bin/env python3
"""
Build `dist/CNC_V2.5/Mods/Mod_GDI` (6th standalone faction: GDI / 全球防卫组织)
from upstream open-source `ABrandau/Shattered-Paradise-SDK` (Code GPL-3.0, Art CC BY-NC).

Zero overrides of vanilla Allied / Soviet / Yuri / Baku / Scrin units or buildings.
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
OUT_DIR = ROOT / "dist" / "CNC_V2.5" / "Mods" / "Mod_GDI"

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
        "Mod_GDI for CNC_V2.5\n"
        "====================\n"
        "Upstream source: ABrandau/Shattered-Paradise-SDK\n"
        "Code License: GPL-3.0\n"
        "Art License: CC BY-NC (Non-Commercial Attribution)\n",
        encoding="utf-8",
    )

    # 2. Slice custom GDI buildings into clean 4-frame RA2 SHPs [idle, damaged, idle_shadow, damaged_shadow]
    building_slices = [
        ("gdrefn", "gdiref.shp", [0, 1, 37, 38], None, None),
        ("gdradr", "ggdvcomp.shp", [0, 1, 3, 4], None, None),
        ("gdsonc", "gasonc.shp", [31, 32, 96, 97], None, None),
        ("gdmtar", "mtar.shp", [0, 1, 3, 4], "mtarmk.shp", list(range(0, 20)) + list(range(20, 40))),
    ]
    for stem, src_name, frames, mk_src, mk_frames in building_slices:
        src = sp.get(src_name)
        if not src:
            print(f"[WARN] Missing GDI building SHP: {src_name}")
            continue
        slice_shp_frames(src, OUT_DIR / f"{stem}.shp", frames)
        if mk_src and sp.get(mk_src):
            slice_shp_frames(sp[mk_src], OUT_DIR / f"{stem}mk.shp", mk_frames)

    # 3. Copy & slice GDI vehicles, aircraft, and infantry SHPs
    unit_slices = [
        # 32-facing SHP vehicles (body 0..32 + shadow 32..64)
        ("gdmcv", "gdimcv.shp", None),
        ("gdharv", "gdiharv.shp", list(range(0, 32)) + list(range(64, 96))),
        ("gdhumv", "gdihumvee.shp", None),
        ("gdapc", "apc.shp", None),
        ("gdhvr", "hvr-body.shp", None),
        ("gdpred", "predator.shp", None),
        ("gdsont", "sonic2.shp", None),
        # Aircraft (32-facing SHP)
        ("gdorca", "orca.shp", list(range(0, 32))),
        ("gdorcb", "orcab.shp", list(range(0, 32))),
        ("gdkodk", "kodcruiser.shp", None),
        # Infantry & Mechs (direct copy + verified Sequences from gdiseq.yaml)
        ("gde1", "gdie1.shp", None),
        ("gdgren", "grenadier.shp", None),
        ("gdjump", "jumpjet1.shp", None),
        ("gdtitn", "titan.shp", None),
        ("gdjug", "jug.shp", None),
    ]
    for stem, src_name, frames in unit_slices:
        src = sp.get(src_name)
        if not src:
            print(f"[WARN] Missing GDI unit SHP: {src_name}")
            continue
        if frames is None:
            shutil.copy2(src, OUT_DIR / f"{stem}.shp")
        else:
            slice_shp_frames(src, OUT_DIR / f"{stem}.shp", frames)

    # 4. Generate 8-bit indexed PCX cameos (60x48) & flag (45x21)
    accent = (218, 172, 42)  # Iconic GDI Gold
    make_cameo_pcx_from_image(None, OUT_DIR / "gdflagi.pcx", "GDI", accent, target_size=(45, 21))

    cameo_specs = [
        ("gdrefni.pcx", "gdiref1icon.shp", "REFINERY"),
        ("gdweapi.pcx", "mwaricon.shp", "WAR FACT"),
        ("gdradri.pcx", "ggdvcompicon.shp", "RADAR"),
        ("gdairi.pcx", "orcaiicon.shp", "HELIPAD"),
        ("gdsonci.pcx", "gasoncicon.shp", "SONIC TWR"),
        ("gdmtari.pcx", "mtargdiicon.shp", "MORTAR"),
        ("gdaai.pcx", "twr4icon.shp", "SAM TWR"),
        ("gde1i.pcx", "eagleguardicon.shp", "RIFLEMAN"),
        ("gdgreni.pcx", "grenadiericon.shp", "GRENADIER"),
        ("gdjumpi.pcx", "jumpjetcommando_icon.shp", "JUMPJET"),
        ("gdengi.pcx", "wrenchicon.shp", "ENGINEER"),
        ("gdmcvi.pcx", "mwargdiicon.shp", "GDI MCV"),
        ("gdharvi.pcx", "gdiref1icon.shp", "HARVESTER"),
        ("gdhumvi.pcx", "gdihumveeicon.shp", "HUMVEE"),
        ("gdapci.pcx", "apcicon2.shp", "HOVER APC"),
        ("gdhvri.pcx", "otrnicon.shp", "HVR MLRS"),
        ("gdpredi.pcx", "predatoricon.shp", "PREDATOR"),
        ("gdsonti.pcx", "g4tnkicon.shp", "SONIC TNK"),
        ("gdtitni.pcx", "mammothicon.shp", "TITAN"),
        ("gdjugi.pcx", "jugicon.shp", "JUGGERNT"),
        ("gdorcai.pcx", "orcacicon.shp", "ORCA"),
        ("gdorcbi.pcx", "orcaiicon.shp", "ORCA BMB"),
        ("gdkodki.pcx", "kodcruisericon.shp", "KODIAK"),
        ("gdpodi.pcx", "apucmdoicon.shp", "DROP POD"),
        ("gdioni.pcx", "gasoncicon.shp", "ION STRIKE"),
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
        "Name=Mod_GDI (6th Faction)\n"
        "Version=1.0\n"
        "Author=ABrandau / Shattered Paradise (ported for CNC_V2.5)\n"
        "About=Standalone 6th faction GDI (Global Defense Initiative: Walkers, Hover MLRS, Orca Air & Ion Cannon). Zero vanilla changes.\n"
        "Terms=Code GPL-3.0, Art CC BY-NC (Non-Commercial Attribution). See CREDITS.txt.\n",
        encoding="utf-8",
    )

    # 6. rules_append.ini (appended as comma-separated values to stock [General] & [AI])
    rules_append = """
[General]
BaseUnit=GD_MCV
PrerequisitePower=GD_POWR
PrerequisiteFactory=GD_WEAP
PrerequisiteBarracks=GD_BARR
PrerequisiteRadar=GD_RADR
PrerequisiteTech=GD_TECH
PrerequisiteProc=GD_REFN

[AI]
BuildConst=GD_YARD
BuildPower=GD_POWR
BuildRefinery=GD_REFN
BuildBarracks=GD_BARR
BuildWeapons=GD_WEAP
BuildTech=GD_TECH
BuildRadar=GD_RADR
BuildDummy=GD_POWR
HarvesterUnit=GD_HARV
"""
    (OUT_DIR / "rules_append.ini").write_text(rules_append.strip() + "\n", encoding="utf-8")

    # 7. rules_ext.ini (balanced against stock Allied / Soviet / Yuri)
    rules_ext = """
; ============================================================================
; Mod_GDI - Standalone 6th Faction (GDI / 全球防卫组织)
; Source assets: ABrandau/Shattered-Paradise-SDK (Code GPL-3.0, Art CC BY-NC)
; ============================================================================

[GD_RULES_HEADER]

[Sides]
GDISide=GDICountry

[Countries]
+=GDICountry

[GDISide]
Crew=GD_E1
Engineer=GD_ENG
Technician=GD_E1
DefaultDisguise=GD_E1
SurvivorDivisor=100
AI.BaseDefenses=GD_MTAR,GD_AA,GD_SONC
AI.BaseDefenseCounts=5,4,2
ParaDrop.Types=GD_E1,GD_GREN
ParaDrop.Num=5,3
ToolTipColor=235,190,65

[GDICountry]
UIName=Name:GDICountry
Name=GDICountry
Suffix=Allied
Prefix=G
Color=Gold
Multiplay=yes
Side=GDISide
SmartAI=yes
File.Flag=gdflagi.pcx
MenuText.Status=STT:GDICountry
ListIndex=13
RandomSelectionWeight=1
AIRandomSelectionWeight=1

[BuildingTypes]
+=GD_YARD
+=GD_POWR
+=GD_REFN
+=GD_BARR
+=GD_WEAP
+=GD_RADR
+=GD_AIR
+=GD_TECH
+=GD_MTAR
+=GD_AA
+=GD_SONC
+=GD_SW1

[InfantryTypes]
+=GD_E1
+=GD_GREN
+=GD_JUMP
+=GD_ENG
+=GD_TITN
+=GD_JUG

[VehicleTypes]
+=GD_MCV
+=GD_HARV
+=GD_HUMV
+=GD_APC
+=GD_HVR
+=GD_PRED
+=GD_SONT
+=GD_KODK

[AircraftTypes]
+=GD_ORCA
+=GD_ORCB

[SuperWeaponTypes]
+=GD_SUP_POD
+=GD_SUP_ION

[Warheads]
+=GD_RifleWH
+=GD_GrenadeWH
+=GD_CannonWH
+=GD_RocketWH
+=GD_SonicWH
+=GD_IonWH

; ========================
; GDI Structures
; ========================

[GD_YARD]:[GACNST]
UIName=Name:GD_YARD
Name=GDI Construction Yard
Image=GDYARD
Owner=GDICountry
Strength=1000
AIBasePlanningSide=-1

[GD_POWR]:[GAPOWR]
UIName=Name:GD_POWR
Name=GDI Power Plant
Image=GDPOWR
Prerequisite=GD_YARD
Owner=GDICountry
TechLevel=1
Cost=800
Power=200
AIBasePlanningSide=-1

[GD_REFN]:[GAREFN]
UIName=Name:GD_REFN
Name=GDI Tiberium Refinery
Image=GDREFN
Prerequisite=GD_POWR,GD_YARD
Owner=GDICountry
TechLevel=1
Cost=2000
Power=-50
FreeUnit=GD_HARV
AIBasePlanningSide=-1

[GD_BARR]:[GAPILE]
UIName=Name:GD_BARR
Name=GDI Barracks
Image=GDBARR
Prerequisite=GD_POWR,GD_YARD
Owner=GDICountry
TechLevel=1
Cost=500
Power=-10
AIBasePlanningSide=-1

[GD_WEAP]:[GAWEAP]
UIName=Name:GD_WEAP
Name=GDI War Factory
Image=GDWEAP
Prerequisite=GD_REFN,GD_BARR,GD_YARD
Owner=GDICountry
TechLevel=2
Cost=2000
Power=-25
AIBasePlanningSide=-1

[GD_RADR]:[GAAIRC]
UIName=Name:GD_RADR
Name=GDI Command Radar
Image=GDRADR
Prerequisite=GD_REFN,GD_YARD
Owner=GDICountry
TechLevel=3
Cost=1000
Power=-50
NumberOfDocks=0
SpySat=yes
AIBasePlanningSide=-1

[GD_AIR]:[GAAIRC]
UIName=Name:GD_AIR
Name=GDI Orca Helipad
Image=GDAIR
Prerequisite=GD_RADR,GD_YARD
Owner=GDICountry
TechLevel=4
Cost=1000
Power=-50
NumberOfDocks=4
AIBasePlanningSide=-1

[GD_TECH]:[GATECH]
UIName=Name:GD_TECH
Name=GDI Tech Center
Image=GDTECH
Prerequisite=GD_WEAP,GD_RADR,GD_YARD
Owner=GDICountry
TechLevel=7
Cost=2000
Power=-100
Strength=600
SuperWeapon=GD_SUP_POD
AIBasePlanningSide=-1

[GD_MTAR]:[GAPILL]
UIName=Name:GD_MTAR
Name=GDI Heavy Bunker
Image=GDMTAR
BuildCat=Combat
Prerequisite=GD_BARR,GD_YARD
Owner=GDICountry
TechLevel=2
Cost=650
Strength=480
Power=-20
Powered=no
Primary=GD_Cannon105
ElitePrimary=GD_Cannon105E
AIBasePlanningSide=-1

[GD_AA]:[NASAM]
UIName=Name:GD_AA
Name=GDI SAM Battery
Image=GDAA
BuildCat=Combat
Prerequisite=GD_RADR,GD_YARD
Owner=GDICountry
TechLevel=4
Cost=1000
Strength=500
Power=-50
Powered=yes
Primary=GD_HoverMissile
AntiAirValue=35
AIBasePlanningSide=-1

[GD_SONC]:[ATESLA]
UIName=Name:GD_SONC
Name=GDI Sonic Emitter
Image=GDSONC
BuildCat=Combat
Prerequisite=GD_TECH,GD_YARD
Owner=GDICountry
TechLevel=8
Cost=1600
Strength=620
Power=-80
Powered=yes
Turret=no
Primary=GD_SonicWave
ElitePrimary=GD_SonicWaveE
Secondary=none
AIBasePlanningSide=-1

[GD_SW1]:[GAWEAT]
UIName=Name:GD_SW1
Name=GDI Ion Cannon Uplink
Image=GDSW1
BuildCat=Combat
Prerequisite=GD_TECH,GD_YARD
Owner=GDICountry
TechLevel=10
Cost=5000
Power=-200
BuildLimit=1
SuperWeapon=GD_SUP_ION
AIBasePlanningSide=-1

; ========================
; GDI Infantry & Walkers
; ========================

[GD_E1]:[E1]
UIName=Name:GD_E1
Name=GDI Light Infantry
Image=GDE1
Prerequisite=GD_BARR
Owner=GDICountry
TechLevel=1
Cost=150
Strength=130
Speed=4
Primary=GD_Rifle
ElitePrimary=GD_RifleE
Secondary=none
Deployer=no
ThreatPosed=12

[GD_GREN]:[E1]
UIName=Name:GD_GREN
Name=GDI Disc Thrower
Image=GDGREN
Prerequisite=GD_BARR
Owner=GDICountry
TechLevel=2
Cost=300
Strength=145
Speed=4
Primary=GD_Grenade
ElitePrimary=GD_GrenadeE
Secondary=none
Deployer=no
ThreatPosed=18

[GD_JUMP]:[JUMPJET]
UIName=Name:GD_JUMP
Name=GDI Jumpjet Trooper
Image=GDJUMP
Prerequisite=GD_BARR,GD_RADR
Owner=GDICountry
TechLevel=4
Cost=600
Strength=140
Speed=7
Primary=GD_JumpRifle
ElitePrimary=GD_JumpRifle
ThreatPosed=22

[GD_ENG]:[ENGINEER]
UIName=Name:GD_ENG
Name=GDI Field Engineer
Image=ENGINEER
Prerequisite=GD_BARR
Owner=GDICountry
TechLevel=2
Cost=500

; GDI Heavy Walkers (Infantry-class SHP walkers with heavy tank armor & crush immunity)
[GD_TITN]:[BRUTE]
UIName=Name:GD_TITN
Name=GDI Titan Mech
Image=GDTITN
Prerequisite=GD_WEAP,GD_RADR
Owner=GDICountry
TechLevel=5
Cost=1100
Strength=460
Armor=heavy
Speed=5
Crushable=no
Crusher=yes
Primary=GD_TitanCannon
ElitePrimary=GD_TitanCannonE
ThreatPosed=38

[GD_JUG]:[BRUTE]
UIName=Name:GD_JUG
Name=GDI Juggernaut Artillery
Image=GDJUG
Prerequisite=GD_WEAP,GD_TECH
Owner=GDICountry
TechLevel=8
Cost=1550
Strength=420
Armor=heavy
Speed=4
Crushable=no
Crusher=yes
Primary=GD_JuggArtillery
ElitePrimary=GD_JuggArtilleryE
ThreatPosed=48

; ========================
; GDI Vehicles & Gunship
; ========================

[GD_MCV]:[AMCV]
UIName=Name:GD_MCV
Name=GDI MCV
Image=GDMCV
DeploysInto=GD_YARD
Prerequisite=GD_WEAP
Owner=GDICountry
TechLevel=6
Cost=3000

[GD_HARV]:[CMIN]
UIName=Name:GD_HARV
Name=GDI Tiberium Harvester
Image=GDHARV
Prerequisite=GD_WEAP,GD_REFN
Owner=GDICountry
TechLevel=2
Cost=1400

[GD_HUMV]:[FV]
UIName=Name:GD_HUMV
Name=GDI Wolverine Humvee
Image=GDHUMV
Prerequisite=GD_WEAP
Owner=GDICountry
TechLevel=2
Cost=550
Strength=210
Speed=9
Passengers=0
Turret=no
Primary=GD_RifleE
ElitePrimary=GD_RifleE
Secondary=none
ThreatPosed=18

[GD_APC]:[HTK]
UIName=Name:GD_APC
Name=GDI Amphibious APC
Image=GDAPC
Prerequisite=GD_WEAP
Owner=GDICountry
TechLevel=2
Cost=650
Strength=260
Speed=7
SpeedType=Hover
Passengers=5
Turret=no
Primary=GD_RifleE
ElitePrimary=GD_RifleE
Secondary=none
ThreatPosed=18

[GD_HVR]:[FV]
UIName=Name:GD_HVR
Name=GDI Hover MLRS
Image=GDHVR
Prerequisite=GD_WEAP,GD_RADR
Owner=GDICountry
TechLevel=4
Cost=850
Strength=230
Speed=8
SpeedType=Hover
Passengers=0
Turret=no
Primary=GD_HoverMissile
ElitePrimary=GD_HoverMissile
Secondary=none
ThreatPosed=26

[GD_PRED]:[MTNK]
UIName=Name:GD_PRED
Name=GDI Predator Tank
Image=GDPRED
Prerequisite=GD_WEAP
Owner=GDICountry
TechLevel=2
Cost=800
Strength=360
Speed=6
Turret=no
Primary=GD_Cannon105
ElitePrimary=GD_Cannon105E
ThreatPosed=28

[GD_SONT]:[SREF]
UIName=Name:GD_SONT
Name=GDI Disruptor Sonic Tank
Image=GDSONT
Prerequisite=GD_WEAP,GD_TECH
Owner=GDICountry
TechLevel=8
Cost=1350
Strength=310
Speed=5
Turret=no
Primary=GD_SonicWave
ElitePrimary=GD_SonicWaveE
ThreatPosed=42

[GD_KODK]:[DISK]
UIName=Name:GD_KODK
Name=GDI Kodiak Cruiser
Image=GDKODK
Prerequisite=GD_WEAP,GD_AIR,GD_TECH
Owner=GDICountry
TechLevel=9
Cost=2400
Strength=780
Armor=heavy
Speed=5
Turret=no
TurretSpins=no
Primary=GD_TitanCannonE
ElitePrimary=GD_TitanCannonE
Secondary=none
EliteSecondary=none
ThreatPosed=55

; ========================
; GDI Aircraft
; ========================

[GD_ORCA]:[ORCA]
UIName=Name:GD_ORCA
Name=GDI Orca Fighter
Image=GDORCA
Prerequisite=GD_AIR
Owner=GDICountry
ForbiddenHouses=none
Dock=GD_AIR
Ammo=4
PreventAttackMove=no
TechLevel=4
Cost=1100
Strength=170
Speed=14
Primary=GD_HoverMissile
ElitePrimary=GD_HoverMissile
ThreatPosed=28

[GD_ORCB]:[ORCA]
UIName=Name:GD_ORCB
Name=GDI Orca Bomber
Image=GDORCB
Prerequisite=GD_AIR,GD_TECH
Owner=GDICountry
ForbiddenHouses=none
Dock=GD_AIR
Ammo=2
PreventAttackMove=no
TechLevel=7
Cost=1400
Strength=220
Speed=12
Primary=GD_JuggArtillery
ElitePrimary=GD_JuggArtilleryE
ThreatPosed=36

; ========================
; GDI Superweapons
; ========================

[GD_SUP_POD]
UIName=Name:GD_SUP_POD
Name=GDI Orbital Drop Pods
Type=UnitDelivery
Action=Custom
IsPowered=no
RechargeTime=6
Deliver.Types=GD_E1,GD_E1,GD_GREN,GD_GREN,GD_HUMV
SW.Deferment=20
Deliver.Owner=invoker
SidebarPCX=gdpodi.pcx
SW.AITargeting=Self

[GD_SUP_ION]
UIName=Name:GD_SUP_ION
Name=GDI Orbital Ion Cannon
Type=GenericWarhead
Action=Custom
IsPowered=yes
RechargeTime=8
SW.Warhead=GD_IonWH
SW.Damage=550
SW.Animation=TWLT070
SidebarPCX=gdioni.pcx
SW.AITargeting=Offensive

; ========================
; GDI Weapons & Warheads
; ========================

[GD_Rifle]
Damage=18
ROF=25
Range=4.5
Projectile=InvisibleLow
Speed=100
Warhead=GD_RifleWH
Report=GIAttack

[GD_RifleE]:[GD_Rifle]
Damage=25
ROF=20
Range=5.25

[GD_JumpRifle]:[GD_Rifle]
Damage=22
ROF=24
Range=5.5
Projectile=InvisibleAll

[GD_Grenade]
Damage=42
ROF=55
Range=5.25
Projectile=Lobbed
Speed=22
Warhead=GD_GrenadeWH
Report=FlakTrackAttackGround

[GD_GrenadeE]:[GD_Grenade]
Damage=58
ROF=45
Range=6

[GD_Cannon105]
Damage=78
ROF=60
Range=5.75
Projectile=Cannon
Speed=40
Warhead=GD_CannonWH
Report=GrizzlyTankAttack

[GD_Cannon105E]:[GD_Cannon105]
Damage=105
ROF=50
Range=6.5

[GD_TitanCannon]
Damage=105
ROF=65
Range=6.25
Projectile=Cannon
Speed=42
Warhead=GD_CannonWH
Report=RhinoTankAttack

[GD_TitanCannonE]:[GD_TitanCannon]
Damage=140
ROF=55
Range=7

[GD_JuggArtillery]
Damage=115
ROF=95
Range=10.5
MinimumRange=3
Burst=2
Projectile=Lobbed
Speed=28
Warhead=GD_GrenadeWH
Report=GrandCannonAttack

[GD_JuggArtilleryE]:[GD_JuggArtillery]
Damage=150
ROF=80
Range=11.5

[GD_HoverMissile]
Damage=30
ROF=45
Range=6.5
Burst=2
Projectile=AAHeatSeeker2
Speed=45
Warhead=GD_RocketWH
Report=IFVAttackGround

[GD_SonicWave]
Damage=115
ROF=72
Range=6.75
Projectile=InvisibleLow
Speed=100
Warhead=GD_SonicWH
Report=PrismTankAttack
IsLaser=true
LaserInnerColor=220,245,255
LaserOuterColor=90,190,255
LaserDuration=16

[GD_SonicWaveE]:[GD_SonicWave]
Damage=150
ROF=60
Range=7.5

[GD_RifleWH]
CellSpread=0.2
PercentAtMax=0.5
Wall=no
Wood=yes
Verses=100%,100%,85%,30%,25%,20%,35%,25%,20%,100%,100%
InfDeath=1

[GD_GrenadeWH]
CellSpread=1.2
PercentAtMax=0.5
Wall=yes
Wood=yes
Verses=90%,85%,80%,75%,65%,55%,85%,75%,60%,100%,100%
InfDeath=2
AnimList=XGRYMED1

[GD_CannonWH]
CellSpread=0.4
PercentAtMax=0.5
Wall=yes
Wood=yes
Verses=35%,35%,35%,90%,100%,100%,80%,75%,60%,100%,100%
InfDeath=3
AnimList=XGRYSML1

[GD_RocketWH]
CellSpread=0.6
PercentAtMax=0.5
Wall=yes
Wood=yes
Verses=50%,45%,40%,85%,95%,90%,75%,65%,50%,100%,100%
InfDeath=3
AnimList=XGRYSML1

[GD_SonicWH]
CellSpread=1.1
PercentAtMax=0.5
Wall=yes
Wood=yes
Verses=90%,85%,80%,90%,95%,85%,95%,85%,70%,100%,100%
InfDeath=4
AnimList=XGRYMED1

[GD_IonWH]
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
; Mod_GDI Art Definitions
; ============================================================================

[GD_ART_HEADER]

[GDYARD]:[GACNST]
Image=GACNST

[GDPOWR]:[GAPOWR]
Image=GAPOWR

[GDREFN]
Image=GDREFN
Remapable=yes
Normalized=yes
NewTheater=no
Height=5
Foundation=3x4
CameoPCX=gdrefni.pcx

[GDBARR]:[GAPILE]
Image=GAPILE

[GDWEAP]:[GAWEAP]
Image=GAWEAP
CameoPCX=gdweapi.pcx

[GDRADR]
Image=GDRADR
Remapable=yes
Normalized=yes
NewTheater=no
Height=6
Foundation=2x2
CameoPCX=gdradri.pcx

[GDAIR]:[GAAIRC]
Image=GAAIRC
CameoPCX=gdairi.pcx

[GDTECH]:[GATECH]
Image=GATECH

[GDMTAR]
Image=GDMTAR
Buildup=GDMTARMK
Remapable=yes
Normalized=yes
NewTheater=no
DemandLoadBuildup=true
FreeBuildup=true
Height=4
Foundation=2x2
CameoPCX=gdmtari.pcx

[GDAA]:[NASAM]
Image=NASAM
CameoPCX=gdaai.pcx

[GDSONC]
Image=GDSONC
Remapable=yes
Normalized=yes
NewTheater=no
Height=6
Foundation=2x2
CameoPCX=gdsonci.pcx

[GDSW1]:[GAWETH]
Image=GAWETH

; --- GDI Infantry & Walker Sequences (from gdiseq.yaml) ---
[GDE1Sequence]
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

[GDGrenSequence]
Ready=0,1,1
Guard=0,1,1
Prone=414,1,2
Walk=8,9,9
Crawl=166,8,9
Idle1=80,18,0,E
Idle2=139,26,0,W
FireUp=8,9,9
FireProne=166,8,9
Die1=0,1,1
Die2=0,1,1

[GDJumpSequence]
Ready=0,1,1
Guard=0,1,1
Prone=0,1,1
Walk=8,6,6
Crawl=86,6,6
Idle1=56,15,0,E
Idle2=71,15,0,W
FireUp=8,6,6
FireProne=86,6,6
Die1=445,6,0
Die2=445,6,0
Hover=8,6,6
Fly=8,6,6
Tumble=8,6,6
FireFly=8,6,6

[GDTitanSequence]
Ready=0,1,16
Guard=0,1,16
Prone=0,1,16
Walk=0,16,16
Crawl=0,16,16
Idle1=0,1,0,E
Idle2=0,1,0,W
FireUp=0,1,16
FireProne=0,1,16
Die1=0,1,0
Die2=0,1,0

[GDJugSequence]
Ready=0,1,1
Guard=0,1,1
Prone=0,1,1
Walk=8,16,16
Crawl=8,16,16
Idle1=0,1,0,E
Idle2=0,1,0,W
FireUp=136,7,8
FireProne=136,7,8
Die1=0,1,0
Die2=0,1,0

[GDE1]:[GI]
Image=GDE1
Sequence=GDE1Sequence
CameoPCX=gde1i.pcx

[GDGREN]:[GI]
Image=GDGREN
Sequence=GDGrenSequence
CameoPCX=gdgreni.pcx

[GDJUMP]:[ROCK]
Image=GDJUMP
Sequence=GDJumpSequence
CameoPCX=gdjumpi.pcx

[GDTITN]:[BRUTE]
Image=GDTITN
Sequence=GDTitanSequence
CameoPCX=gdtitni.pcx

[GDJUG]:[BRUTE]
Image=GDJUG
Sequence=GDJugSequence
CameoPCX=gdjugi.pcx

; --- GDI 32-facing SHP Vehicles & Aircraft ---
[GDMCV]
Voxel=no
Facings=32
Remapable=yes
CameoPCX=gdmcvi.pcx

[GDHARV]
Voxel=no
Facings=32
Remapable=yes
CameoPCX=gdharvi.pcx

[GDHUMV]
Voxel=no
Facings=32
Remapable=yes
CameoPCX=gdhumvi.pcx
PrimaryFireFLH=30,0,25

[GDAPC]
Voxel=no
Facings=32
Remapable=yes
CameoPCX=gdapci.pcx
PrimaryFireFLH=35,0,30

[GDHVR]
Voxel=no
Facings=32
Remapable=yes
CameoPCX=gdhvri.pcx
PrimaryFireFLH=30,0,35

[GDPRED]
Voxel=no
Facings=32
Remapable=yes
CameoPCX=gdpredi.pcx
PrimaryFireFLH=45,0,35

[GDSONT]
Voxel=no
Facings=32
Remapable=yes
CameoPCX=gdsonti.pcx
PrimaryFireFLH=40,0,40

[GDKODK]
Voxel=no
Facings=32
Remapable=yes
CameoPCX=gdkodki.pcx
PrimaryFireFLH=55,0,30

[GDORCA]
Voxel=no
Facings=32
Remapable=yes
CameoPCX=gdorcai.pcx
PrimaryFireFLH=35,0,15

[GDORCB]
Voxel=no
Facings=32
Remapable=yes
CameoPCX=gdorcbi.pcx
PrimaryFireFLH=40,0,15
"""
    (OUT_DIR / "art_ext.ini").write_text(art_ext.strip() + "\n", encoding="utf-8")

    # 9. ai_ext.ini
    ai_ext = """
[TaskForces]
+=GD_TF_GUARD
+=GD_TF_SCOUT
+=GD_TF_INF
+=GD_TF_ARMOR
+=GD_TF_MECH
+=GD_TF_AIR
+=GD_TF_HARASS
+=GD_TF_ENG

[ScriptTypes]
+=GD_SCR_ATTACK
+=GD_SCR_HARASS
+=GD_SCR_DEFEND
+=GD_SCR_OIL

[TeamTypes]
+=GD_TM_GUARD
+=GD_TM_SCOUT
+=GD_TM_INF
+=GD_TM_ARMOR
+=GD_TM_MECH
+=GD_TM_AIR
+=GD_TM_HARASS
+=GD_TM_ENG

[GD_TF_GUARD]
Name=GDI Base Guard Squad
0=3,GD_E1
1=2,GD_GREN
Group=-1

[GD_TF_SCOUT]
Name=GDI Humvee Scout
0=2,GD_HUMV
1=2,GD_E1
Group=-1

[GD_TF_INF]
Name=GDI Infantry Wave
0=4,GD_E1
1=3,GD_GREN
2=2,GD_JUMP
Group=-1

[GD_TF_ARMOR]
Name=GDI Predator Column
0=4,GD_PRED
1=2,GD_HVR
Group=-1

[GD_TF_MECH]
Name=GDI Titan & Sonic Push
0=3,GD_TITN
1=2,GD_SONT
2=1,GD_JUG
Group=-1

[GD_TF_AIR]
Name=GDI Orca & Kodiak Wing
0=3,GD_ORCA
1=1,GD_KODK
Group=-1

[GD_TF_HARASS]
Name=GDI Hover Flankers
0=3,GD_HVR
1=2,GD_HUMV
Group=-1

[GD_TF_ENG]
Name=GDI Oil Capture
0=1,GD_ENG
1=2,GD_E1
Group=-1

[GD_SCR_ATTACK]
Name=GDI Attack
0=0,1
1=11,16
2=0,2

[GD_SCR_HARASS]
Name=GDI Harvester Harass
0=0,3
1=11,16
2=0,1

[GD_SCR_DEFEND]
Name=GDI Base Guard
0=5,60
1=0,1

[GD_SCR_OIL]
Name=GDI Capture Oil
0=46,3
1=0,1

[GD_TM_SCOUT]
Name=GDI Scout Team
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
Script=GD_SCR_ATTACK
TaskForce=GD_TF_SCOUT
House=GDICountry

[GD_TM_GUARD]:[GD_TM_SCOUT]
Name=GDI Base Guard Team
Priority=18
Max=3
IsBaseDefense=yes
Script=GD_SCR_DEFEND
TaskForce=GD_TF_GUARD

[GD_TM_INF]:[GD_TM_SCOUT]
Name=GDI Infantry Team
Priority=15
Max=3
Script=GD_SCR_ATTACK
TaskForce=GD_TF_INF

[GD_TM_ARMOR]:[GD_TM_SCOUT]
Name=GDI Armor Team
Priority=22
Max=3
Script=GD_SCR_ATTACK
TaskForce=GD_TF_ARMOR

[GD_TM_MECH]:[GD_TM_SCOUT]
Name=GDI Mech Team
Priority=28
Max=3
Script=GD_SCR_ATTACK
TaskForce=GD_TF_MECH

[GD_TM_AIR]:[GD_TM_SCOUT]
Name=GDI Air Team
Priority=25
Max=2
Script=GD_SCR_ATTACK
TaskForce=GD_TF_AIR

[GD_TM_HARASS]:[GD_TM_SCOUT]
Name=GDI Harass Team
Priority=18
Max=2
Script=GD_SCR_HARASS
TaskForce=GD_TF_HARASS

[GD_TM_ENG]:[GD_TM_SCOUT]
Name=GDI Oil Team
Priority=14
Max=1
Script=GD_SCR_OIL
TaskForce=GD_TF_ENG

[AITriggerTypes]
GD_TRG_GUARD=GDI Base Guard,GD_TM_GUARD,GDICountry,1,1,GD_BARR,0100000003000000000000000000000000000000000000000000000000000000,75.000000,30.000000,120.000000,1,0,0,0,<none>,1,1,1
GD_TRG_SCOUT=GDI Scout,GD_TM_SCOUT,GDICountry,1,1,GD_WEAP,0100000003000000000000000000000000000000000000000000000000000000,55.000000,20.000000,85.000000,1,0,0,0,<none>,1,1,1
GD_TRG_INF=GDI Infantry,GD_TM_INF,GDICountry,1,1,GD_BARR,0100000003000000000000000000000000000000000000000000000000000000,55.000000,25.000000,80.000000,1,0,0,0,<none>,1,1,1
GD_TRG_ARMOR=GDI Armor,GD_TM_ARMOR,GDICountry,2,1,GD_WEAP,0100000003000000000000000000000000000000000000000000000000000000,70.000000,35.000000,95.000000,1,0,0,0,<none>,1,1,1
GD_TRG_HARASS=GDI Harass,GD_TM_HARASS,GDICountry,3,1,GD_WEAP,0100000003000000000000000000000000000000000000000000000000000000,60.000000,30.000000,85.000000,1,0,0,0,<none>,0,1,1
GD_TRG_MECH=GDI Mechs,GD_TM_MECH,GDICountry,5,1,GD_TECH,0100000003000000000000000000000000000000000000000000000000000000,80.000000,45.000000,100.000000,1,0,0,0,<none>,0,1,1
GD_TRG_AIR=GDI Air,GD_TM_AIR,GDICountry,4,1,GD_AIR,0100000003000000000000000000000000000000000000000000000000000000,65.000000,30.000000,90.000000,1,0,0,0,<none>,0,1,1
GD_TRG_ENG=GDI Oil,GD_TM_ENG,GDICountry,2,1,GD_BARR,0100000003000000000000000000000000000000000000000000000000000000,50.000000,20.000000,75.000000,1,0,0,0,<none>,1,1,1

[AITriggerTypesEnable]
GD_TRG_GUARD=yes
GD_TRG_SCOUT=yes
GD_TRG_INF=yes
GD_TRG_ARMOR=yes
GD_TRG_HARASS=yes
GD_TRG_MECH=yes
GD_TRG_AIR=yes
GD_TRG_ENG=yes
"""
    (OUT_DIR / "ai_ext.ini").write_text(ai_ext.strip() + "\n", encoding="utf-8")

    # 10. strings.csf (Chinese UI labels)
    strings = {
        "Name:GDICountry": "GDI 全球防卫组织",
        "STT:GDICountry": "GDI 全球防卫组织：重装步行机甲、气垫多管火箭炮、奥卡空军与轨道离子炮。",
        "Name:GD_YARD": "GDI 建造场",
        "Name:GD_POWR": "GDI 发电厂",
        "Name:GD_REFN": "GDI 泰伯利亚矿厂",
        "Name:GD_BARR": "GDI 兵营",
        "Name:GD_WEAP": "GDI 战车工厂",
        "Name:GD_RADR": "GDI 指挥雷达",
        "Name:GD_AIR": "GDI 奥卡停机坪",
        "Name:GD_TECH": "GDI 科技中心",
        "Name:GD_MTAR": "GDI 重型碉堡",
        "Name:GD_AA": "GDI 防空导弹阵地",
        "Name:GD_SONC": "GDI 音速发射塔",
        "Name:GD_SW1": "GDI 离子炮控制中心",
        "Name:GD_E1": "GDI 轻步兵",
        "Name:GD_GREN": "GDI 掷弹兵",
        "Name:GD_JUMP": "GDI 喷气步兵",
        "Name:GD_ENG": "GDI 战地工程师",
        "Name:GD_TITN": "GDI 泰坦步行机甲",
        "Name:GD_JUG": "GDI 猛犸重炮机甲",
        "Name:GD_MCV": "GDI 机动基地车",
        "Name:GD_HARV": "GDI 泰伯利亚矿车",
        "Name:GD_HUMV": "GDI 悍马突击车",
        "Name:GD_APC": "GDI 两栖运兵车",
        "Name:GD_HVR": "GDI 气垫多管火箭炮",
        "Name:GD_PRED": "GDI 捕食者坦克",
        "Name:GD_SONT": "GDI 音速干扰坦克",
        "Name:GD_KODK": "GDI 科迪亚克巡洋舰",
        "Name:GD_ORCA": "GDI 奥卡攻击机",
        "Name:GD_ORCB": "GDI 奥卡轰炸机",
        "Name:GD_SUP_POD": "轨道空投仓增援",
        "Name:GD_SUP_ION": "轨道离子炮打击",
    }
    write_csf(OUT_DIR / "strings.csf", strings)

    # 11. ai_archetype.json
    archetype = {
        "country": "GDICountry",
        "side": "GDISide",
        "role_map": {
            "power": ["GD_POWR"],
            "refinery": ["GD_REFN"],
            "barracks": ["GD_BARR"],
            "factory": ["GD_WEAP"],
            "radar": ["GD_RADR"],
            "airfield": ["GD_AIR"],
            "tech": ["GD_TECH"],
            "defense": ["GD_MTAR", "GD_AA", "GD_SONC"],
            "harvester": ["GD_HARV"],
            "scout": ["GD_HUMV", "GD_E1"],
            "infantry": ["GD_E1", "GD_GREN", "GD_JUMP"],
            "armor": ["GD_PRED", "GD_HVR", "GD_TITN", "GD_SONT", "GD_JUG"],
            "air": ["GD_ORCA", "GD_ORCB", "GD_KODK"],
        },
        "default_build_order": ["GD_POWR", "GD_REFN", "GD_BARR", "GD_WEAP", "GD_REFN", "GD_RADR", "GD_AIR", "GD_TECH"],
        "default_unit_mix": {"GD_E1": 4, "GD_GREN": 3, "GD_PRED": 4, "GD_HVR": 3, "GD_TITN": 3, "GD_SONT": 2, "GD_ORCA": 2},
    }
    (OUT_DIR / "ai_archetype.json").write_text(json.dumps(archetype, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    print(f"Built Mod_GDI at {OUT_DIR}: {len(building_slices)} custom buildings + {len(unit_slices)} units + {len(cameo_specs) + 1} PCX + INI/CSF/AI.")


if __name__ == "__main__":
    build()
