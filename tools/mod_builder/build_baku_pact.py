#!/usr/bin/env python3
"""
Build `dist/CNC_V2.5/Mods/Mod_BakuPact` (4th standalone faction: Baku Pact)
from upstream open-source `MustaphaTR/Romanovs-Vengeance` (GPL-3.0).

Produces an incremental CNC_V2.5 mod:
- Zero overrides of vanilla Allied / Soviet / Yuri units or buildings
- `rules_ext.ini`, `rules_append.ini`, `art_ext.ini`, `ai_ext.ini`, `strings.csf`
- `ai_archetype.json` for CNC_V2.5 External LLM AI integration
- Validated 8-bit indexed PCX cameos (60x48) & flag (45x21)
"""

from __future__ import annotations

import json
import shutil
import sys
import tempfile
from pathlib import Path

ROOT = Path(r"d:\Project\CNC_V2.5")
RV_ROOT = ROOT / "packages" / "upstream" / "Romanovs-Vengeance"
RV_BITS = RV_ROOT / "mods" / "rv" / "bits"
OUT_DIR = ROOT / "dist" / "CNC_V2.5" / "Mods" / "Mod_BakuPact"

sys.path.insert(0, str(ROOT / "tools" / "mod_builder"))
from common import (
    extract_shp_frame0_pcx,
    make_cameo_pcx_from_image,
    write_csf,
)


def index_files(root: Path) -> dict[str, Path]:
    return {p.name.lower(): p for p in root.rglob("*") if p.is_file()}


def ensure_retail_cameo_pal(scratch_dir: Path) -> Path:
    pal = scratch_dir / "extract" / "cameo.pal"
    if pal.is_file():
        return pal
    import subprocess
    subprocess.run(
        [
            str(ROOT / "engine" / "target" / "fast" / "asset.exe"),
            "extract",
            "cameo.pal",
            "--ra2-dir",
            str(ROOT / "assets" / "ra2_retail"),
            "--out",
            str(scratch_dir),
        ],
        check=True,
        capture_output=True,
    )
    return pal


def build() -> None:
    if not RV_BITS.is_dir():
        raise SystemExit(f"Upstream RV bits not found: {RV_BITS}")

    rv = index_files(RV_BITS)
    tmp_pal_dir = tempfile.TemporaryDirectory(prefix="cnc_baku_pal_")
    cameo_pal = ensure_retail_cameo_pal(Path(tmp_pal_dir.name))

    if OUT_DIR.exists():
        shutil.rmtree(OUT_DIR)
    OUT_DIR.mkdir(parents=True, exist_ok=True)

    # 1. Copy verified Baku Pact SHP/VXL/HVA assets
    copy_assets = [
        # Buildings (SHP + buildup MK)
        "bgbarr.shp", "bgbarrmk.shp",
        "bgsops.shp", "bgsopsmk.shp",
        "bgairf.shp", "bgairfmk.shp",
        "bgacdm.shp", "bgacdmmk.shp",
        "bgmort.shp", "bgmortmk.shp",
        # Infantry (SHP)
        "rctt.shp", "medi.shp", "mech.shp", "mtrp.shp",
        "amobf.shp", "vlkv.shp", "chit.shp",
        # Vehicles & Naval (VXL + HVA)
        "send.vxl", "send.hva",
        "smrj.vxl", "smrj.hva",
        "grad.vxl", "grad.hva", "gradtur.vxl", "gradtur.hva",
        "qyzyl.vxl", "qyzyl.hva",
        "hydf.vxl", "hydf.hva",
    ]
    copied = 0
    for name in copy_assets:
        src = rv.get(name)
        if src:
            shutil.copy2(src, OUT_DIR / name)
            copied += 1
        else:
            print(f"[WARN] Missing RV asset: {name}")

    # 2. Generate 8-bit indexed PCX cameos (60x48) & flag (45x21)
    accent = (210, 110, 35)  # Baku Pact warm amber-orange
    make_cameo_pcx_from_image(None, OUT_DIR / "bpflagi.pcx", "BAKU", accent, target_size=(45, 21))

    cameo_specs = [
        ("bpbarri.pcx", "bbaricon.shp", "BARRACKS"),
        ("bpairfi.pcx", "bairicon.png", "AIRFIELD"),
        ("bpsopsi.pcx", "sopsicon.png", "SPEC OPS"),
        ("bpacdmi.pcx", "acdmicon.shp", "ACADEMY"),
        ("bpmorti.pcx", "mtrpicon.shp", "MORTAR"),
        ("bprctti.pcx", "rctticon.png", "ROCKET"),
        ("bpmedii.pcx", "mediicon.shp", "MEDIC"),
        ("bpmechi.pcx", "mechicon.shp", "MECHANIC"),
        ("bpmtrpi.pcx", "mtrpicon.shp", "MORTAR"),
        ("bpamobi.pcx", "amobicon.png", "MILITIA"),
        ("bpvlkvi.pcx", "vlkvicon.shp", "VOLKOV"),
        ("bpchiti.pcx", "chiticon.shp", "CHITZKOI"),
        ("bpsendi.pcx", "sendicon.png", "SENTINEL"),
        ("bpsmrji.pcx", "smrjicon.shp", "JAMMER"),
        ("bpgradi.pcx", "gradicon.shp", "GRAD MLRS"),
        ("bpqyzli.pcx", "hytkicon.png", "QYZYL"),
        ("bpsdropi.pcx", "hytkicon.png", "ARMOR DRP"),
        ("bpsbarri.pcx", "gradicon.shp", "GRAD STRK"),
    ]
    for pcx_name, src_key, label in cameo_specs:
        dst = OUT_DIR / pcx_name
        src = rv.get(src_key) if src_key else None
        if src and src.suffix.lower() == ".shp":
            if not extract_shp_frame0_pcx(src, cameo_pal, dst):
                make_cameo_pcx_from_image(None, dst, label, accent)
        elif src and src.suffix.lower() == ".png":
            make_cameo_pcx_from_image(src, dst, label, accent)
        else:
            make_cameo_pcx_from_image(None, dst, label, accent)

    # 3. mod.ini
    (OUT_DIR / "mod.ini").write_text(
        "[Mod]\n"
        "Name=Mod_BakuPact (4th Faction)\n"
        "Version=1.0\n"
        "Author=MustaphaTR / Romanov's Vengeance (ported for CNC_V2.5)\n"
        "About=Standalone 4th faction Baku Pact (Eurasian Armored & Artillery Pact). Zero vanilla changes.\n"
        "Terms=GPL-3.0 Non-Commercial Open Source. See CREDITS.txt.\n"
        "\n"
        "[Extensions]\n"
        "Ares=yes\n",
        encoding="utf-8",
    )

    # 4. rules_append.ini (additive comma-list keys merged safely across any mod stack)
    (OUT_DIR / "rules_append.ini").write_text(
        "[General]\n"
        "BaseUnit=BP_MCV\n"
        "PrerequisitePower=BP_POWR\n"
        "PrerequisiteFactory=BP_WEAP\n"
        "PrerequisiteBarracks=BP_BARR\n"
        "PrerequisiteRadar=BP_AIRF\n"
        "PrerequisiteTech=BP_ACDM\n"
        "PrerequisiteProc=BP_REFN\n"
        "\n"
        "[AI]\n"
        "BuildConst=BP_CNST\n"
        "BuildPower=BP_POWR\n"
        "BuildRefinery=BP_REFN\n"
        "BuildBarracks=BP_BARR\n"
        "BuildWeapons=BP_WEAP\n"
        "BuildTech=BP_ACDM\n"
        "BuildRadar=BP_AIRF\n"
        "BuildNavalYard=BP_DOCK\n"
        "BuildDummy=BP_POWR\n"
        "HarvesterUnit=BP_HARV\n",
        encoding="utf-8",
    )

    # 5. rules_ext.ini (100% additive via Ares += and BP_* namespace)
    rules_ext = """
; ============================================================================
; Mod_BakuPact - Standalone 4th Faction (Baku Pact / 巴库条约组织)
; Source assets: MustaphaTR/Romanovs-Vengeance (GPL-3.0)
; ============================================================================

[BP_RULES_HEADER]
; Guard section so no real section is first in an included file under Ares

[Sides]
BakuSide=BakuCountry

[Countries]
+=BakuCountry

[BakuSide]
Crew=BP_RCTT
Engineer=BP_MENG
Technician=BP_RCTT
DefaultDisguise=BP_RCTT
SurvivorDivisor=100
AI.BaseDefenses=BP_MORT,BP_PROP
AI.BaseDefenseCounts=6,4,2
ParaDrop.Types=BP_RCTT,BP_MTRP
ParaDrop.Num=5,2
ToolTipColor=255,180,90

[BakuCountry]
UIName=Name:BakuCountry
Name=BakuCountry
Suffix=Soviet
Prefix=B
Color=Orange
Multiplay=yes
Side=BakuSide
SmartAI=yes
File.Flag=bpflagi.pcx
MenuText.Status=STT:BakuCountry
ListIndex=11
RandomSelectionWeight=1
AIRandomSelectionWeight=1

[BuildingTypes]
+=BP_CNST
+=BP_POWR
+=BP_REFN
+=BP_BARR
+=BP_WEAP
+=BP_AIRF
+=BP_SOPS
+=BP_ACDM
+=BP_DOCK
+=BP_MORT
+=BP_PROP

[InfantryTypes]
+=BP_RCTT
+=BP_MEDI
+=BP_MECH
+=BP_MENG
+=BP_MTRP
+=BP_AMOB
+=BP_VLKV
+=BP_CHIT

[VehicleTypes]
+=BP_MCV
+=BP_HARV
+=BP_SEND
+=BP_SMRJ
+=BP_GRAD
+=BP_QYZL
+=BP_HYDF

[SuperWeaponTypes]
+=BP_SUP_DROP
+=BP_SUP_BARRAGE

[Warheads]
+=BP_GradWH
+=BP_QyzylWH
+=BP_MortarWH
+=BP_VolkovWH

; ========================
; Baku Pact Buildings
; ========================

[BP_CNST]:[NACNST]
UIName=Name:BP_CNST
Name=Baku Construction Yard
Image=BP_CNST
TechLevel=-1
AIBasePlanningSide=-1
UndeploysInto=BP_MCV
Owner=BakuCountry
AIBuildThis=yes

[BP_POWR]:[NAPOWR]
UIName=Name:BP_POWR
Name=Baku Power Generator
Image=BP_POWR
Prerequisite=BP_CNST
Owner=BakuCountry
Power=175
Cost=550
AIBasePlanningSide=-1

[BP_REFN]:[NAREFN]
UIName=Name:BP_REFN
Name=Baku Ore Refinery
Image=BP_REFN
Prerequisite=BP_POWR,BP_CNST
FreeUnit=BP_HARV
Owner=BakuCountry
Cost=2000
Adjacent=4
AIBasePlanningSide=-1

[BP_BARR]:[NAHAND]
UIName=Name:BP_BARR
Name=Baku Barracks
Image=BP_BARR
Prerequisite=BP_POWR,BP_CNST
Owner=BakuCountry
Cost=500
AIBasePlanningSide=-1

[BP_WEAP]:[NAWEAP]
UIName=Name:BP_WEAP
Name=Baku Armored Factory
Image=BP_WEAP
Prerequisite=BP_REFN,BP_BARR,BP_CNST
Owner=BakuCountry
Cost=2000
Adjacent=4
AIBasePlanningSide=-1

[BP_AIRF]:[NARADR]
UIName=Name:BP_AIRF
Name=Baku Command Radar
Image=BP_AIRF
Prerequisite=BP_REFN,BP_CNST
Owner=BakuCountry
Cost=1000
Power=-50
SuperWeapon=none
AIBasePlanningSide=-1

[BP_SOPS]:[NATECH]
UIName=Name:BP_SOPS
Name=Baku Special Ops Center
Image=BP_SOPS
Prerequisite=BP_BARR,BP_AIRF,BP_CNST
Owner=BakuCountry
TechLevel=5
Cost=1200
Power=-60
Strength=700
SuperWeapon=none
AIBasePlanningSide=-1

[BP_ACDM]:[NATECH]
UIName=Name:BP_ACDM
Name=Baku Military Academy
Image=BP_ACDM
Prerequisite=BP_WEAP,BP_AIRF,BP_CNST
Owner=BakuCountry
TechLevel=7
Cost=2000
Power=-100
Strength=800
SuperWeapon=BP_SUP_DROP
SuperWeapon2=BP_SUP_BARRAGE
AIBasePlanningSide=-1

[BP_DOCK]:[NAYARD]
UIName=Name:BP_DOCK
Name=Baku Naval Dockyard
Image=BP_DOCK
Prerequisite=BP_REFN,BP_CNST
Owner=BakuCountry
TechLevel=3
Cost=1000
AIBasePlanningSide=-1

[BP_MORT]:[ATESLA]
UIName=Name:BP_MORT
Name=Baku Mortar Emplacement
Image=BP_MORT
BuildCat=Combat
Prerequisite=BP_BARR,BP_CNST
Owner=BakuCountry
TechLevel=3
Cost=900
Strength=450
Power=-25
Powered=no
Turret=no
Primary=BP_MortarGun
ElitePrimary=BP_MortarGun
Secondary=none
Sight=8
AIBasePlanningSide=-1

[BP_PROP]:[NAFLAK]
UIName=Name:BP_PROP
Name=Baku Flak & Propaganda Tower
Image=BP_PROP
BuildCat=Combat
Prerequisite=BP_AIRF,BP_CNST
Owner=BakuCountry
TechLevel=4
Cost=1000
Strength=500
Power=-40
AIBasePlanningSide=-1

; ========================
; Baku Pact Infantry
; ========================

[BP_RCTT]:[E2]
UIName=Name:BP_RCTT
Name=Baku Rocket Trooper
Image=RCTT
Prerequisite=BP_BARR
Owner=BakuCountry
TechLevel=1
Cost=350
Strength=125
Primary=BP_RocketLauncher
ElitePrimary=BP_RocketLauncherE
ThreatPosed=15

[BP_MEDI]:[E1]
UIName=Name:BP_MEDI
Name=Baku Field Medic
Image=MEDI
Prerequisite=BP_BARR
Owner=BakuCountry
TechLevel=2
Cost=250
Strength=125
Primary=BP_HealGun
Sight=6
ThreatPosed=5

[BP_MECH]:[ENGINEER]
UIName=Name:BP_MECH
Name=Baku Field Mechanic
Image=MECH
Prerequisite=BP_BARR,BP_WEAP
Owner=BakuCountry
TechLevel=4
Cost=500
Strength=140
Engineer=no
Primary=BP_RepairWrench
ThreatPosed=5

[BP_MENG]:[ENGINEER]
UIName=Name:BP_MENG
Name=Baku Combat Engineer
Image=ENGINEER
Prerequisite=BP_BARR
Owner=BakuCountry
TechLevel=2
Cost=500
Strength=100

[BP_MTRP]:[FLAKT]
UIName=Name:BP_MTRP
Name=Baku Mortar Trooper
Image=MTRP
Prerequisite=BP_BARR,BP_AIRF
Owner=BakuCountry
TechLevel=4
Cost=500
Strength=125
Primary=BP_InfMortar
ElitePrimary=BP_InfMortarE
Secondary=none
EliteSecondary=none
ThreatPosed=20

[BP_AMOB]:[E2]
UIName=Name:BP_AMOB
Name=Baku Armed Militia
Image=AMOBF
Prerequisite=BP_BARR
Owner=BakuCountry
TechLevel=1
Cost=120
Strength=115
Speed=4
Primary=M60
ThreatPosed=10

[BP_VLKV]:[BORIS]
UIName=Name:BP_VLKV
Name=Volkov
Image=VLKV
Prerequisite=BP_BARR,BP_ACDM
Owner=BakuCountry
TechLevel=8
Cost=1750
Strength=260
Speed=5
BuildLimit=1
Primary=BP_VolkovCannon
ElitePrimary=BP_VolkovCannonE
Secondary=BP_FlakBurst
EliteSecondary=BP_FlakBurst
ThreatPosed=45

[BP_CHIT]:[DOG]
UIName=Name:BP_CHIT
Name=Chitzkoi
Image=CHIT
Prerequisite=BP_BARR,BP_SOPS
Owner=BakuCountry
TechLevel=5
Cost=650
Strength=200
Speed=9
BuildLimit=1
ThreatPosed=30

; ========================
; Baku Pact Vehicles & Naval
; ========================

[BP_MCV]:[SMCV]
UIName=Name:BP_MCV
Name=Baku Mobile Construction Vehicle
Image=SMCV
DeploysInto=BP_CNST
Prerequisite=BP_WEAP
Owner=BakuCountry
TechLevel=6
Cost=3000

[BP_HARV]:[HARV]
UIName=Name:BP_HARV
Name=Baku Armored Miner
Image=HARV
Prerequisite=BP_WEAP,BP_REFN
Owner=BakuCountry
TechLevel=2
Cost=1400

[BP_SEND]:[HTK]
UIName=Name:BP_SEND
Name=Sentinel Armored Scout
Image=SEND
Prerequisite=BP_WEAP
Owner=BakuCountry
TechLevel=2
Cost=650
Strength=220
Speed=8
Passengers=4
Turret=no
Primary=BP_SentinelGun
ElitePrimary=BP_SentinelGunE
Secondary=BP_FlakBurst
EliteSecondary=BP_FlakBurst
ThreatPosed=20

[BP_SMRJ]:[HTK]
UIName=Name:BP_SMRJ
Name=Baku Radar Jammer
Image=SMRJ
Prerequisite=BP_WEAP,BP_AIRF
Owner=BakuCountry
TechLevel=5
Cost=950
Strength=250
Speed=7
Passengers=0
PipScale=none
Category=Support
Turret=no
GapGenerator=yes
GapRadiusInCells=7
Primary=BP_FlakBurst
ElitePrimary=BP_FlakBurst
Secondary=none
EliteSecondary=none
ThreatPosed=15

[BP_GRAD]:[HTNK]
UIName=Name:BP_GRAD
Name=Grad MLRS Artillery
Image=GRAD
Prerequisite=BP_WEAP,BP_AIRF
Owner=BakuCountry
TechLevel=6
Cost=1350
Strength=220
Armor=light
Crusher=no
Speed=5
Turret=yes
Primary=BP_GradBarrage
ElitePrimary=BP_GradBarrageE
ThreatPosed=35

[BP_QYZL]:[HTNK]
UIName=Name:BP_QYZL
Name=Qyzyl Heavy Battle Tank
Image=QYZYL
Prerequisite=BP_WEAP,BP_ACDM
Owner=BakuCountry
TechLevel=7
Cost=1650
Strength=580
Speed=5
Turret=no
Primary=BP_QyzylCannon
ElitePrimary=BP_QyzylCannonE
ThreatPosed=45

[BP_HYDF]:[HYD]
UIName=Name:BP_HYDF
Name=Baku Hydrofoil Gunboat
Image=HYDF
Prerequisite=BP_DOCK
Owner=BakuCountry
TechLevel=4
Cost=950
Strength=320
Speed=8
Turret=no
Primary=BP_FlakBurst
ThreatPosed=25

; ========================
; High-Tech Unlocked Sidebar Skills (No Skill Tree)
; ========================

[BP_SUP_DROP]
UIName=Name:BP_SUP_DROP
Name=Baku Armored Reinforcement
Type=UnitDelivery
Action=Custom
IsPowered=no
RechargeTime=6
Deliver.Types=BP_SEND,BP_RCTT,BP_RCTT,BP_AMOB
SW.Deferment=20
Deliver.Owner=invoker
SidebarPCX=bpsdropi.pcx
SW.AITargeting=Self

[BP_SUP_BARRAGE]
UIName=Name:BP_SUP_BARRAGE
Name=Grad Artillery Strike
Type=GenericWarhead
Action=Custom
IsPowered=no
RechargeTime=6
SW.Warhead=BP_GradWH
SW.Damage=240
SW.Animation=TWLT070
SidebarPCX=bpsbarri.pcx
SW.AITargeting=Offensive

; ========================
; Weapons & Warheads
; ========================

[BP_RocketLauncher]
Damage=22
ROF=60
Range=5.5
Projectile=AAHeatSeeker2
Speed=45
Warhead=AP
Report=GuardianGiDeployedAttack
Burst=2

[BP_RocketLauncherE]:[BP_RocketLauncher]
Damage=30
ROF=50
Range=6

[BP_HealGun]
Damage=-45
ROF=40
Range=4
Projectile=InvisibleLow
Speed=100
Warhead=Mechanical
Report=IFVRepair

[BP_RepairWrench]
Damage=-65
ROF=35
Range=2.5
Projectile=InvisibleLow
Speed=100
Warhead=Mechanical
Report=IFVRepair

[BP_InfMortar]
Damage=38
ROF=80
Range=6.5
Projectile=Lobbed
Speed=22
Warhead=BP_MortarWH
Report=FlakTrackAttackGround

[BP_InfMortarE]:[BP_InfMortar]
Damage=50
Range=7

[BP_MortarGun]
Damage=65
ROF=70
Range=7.5
Projectile=Lobbed
Speed=24
Warhead=BP_MortarWH
Report=GrandCannonAttack

[BP_VolkovCannon]
Damage=85
ROF=60
Range=6
Projectile=Cannon
Speed=50
Warhead=BP_VolkovWH
Report=ApocalypseAttackGround
Anim=GUNFIRE

[BP_VolkovCannonE]:[BP_VolkovCannon]
Damage=115
ROF=50
Range=6.75

[BP_SentinelGun]
Damage=16
ROF=32
Range=5.25
Projectile=InvisibleLow
Speed=100
Warhead=SA
Report=FlakTrackAttackGround
Burst=2

[BP_SentinelGunE]:[BP_SentinelGun]
Damage=22
ROF=26

[BP_FlakBurst]
Damage=25
ROF=40
Range=6
Projectile=AAHeatSeeker2
Speed=60
Warhead=FlakWH
Report=PatriotAttack

[BP_GradBarrage]
Damage=45
ROF=115
Range=9.5
MinimumRange=3
Projectile=Lobbed
Speed=25
Warhead=BP_GradWH
Report=V3Attack
Burst=3

[BP_GradBarrageE]:[BP_GradBarrage]
Damage=60
ROF=95
Range=10.5
Burst=4

[BP_QyzylCannon]
Damage=78
ROF=68
Range=5.75
Projectile=Cannon
Speed=45
Warhead=BP_QyzylWH
Report=RhinoTankAttack
Anim=GUNFIRE
Burst=2

[BP_QyzylCannonE]:[BP_QyzylCannon]
Damage=102
ROF=58
Range=6.5

[BP_GradWH]
CellSpread=1.4
PercentAtMax=0.45
Wall=yes
Wood=yes
Verses=90%,85%,80%,75%,70%,60%,80%,65%,50%,100%,100%
InfDeath=2
AnimList=TWLT070,XGRYSML1,XGRYMED1
ProneDamage=70%

[BP_QyzylWH]
CellSpread=0.4
PercentAtMax=0.5
Wall=yes
Wood=yes
Verses=40%,35%,30%,90%,100%,100%,80%,70%,55%,100%,100%
InfDeath=2
AnimList=XGRYSML1,XGRYMED1

[BP_MortarWH]
CellSpread=1.0
PercentAtMax=0.5
Wall=yes
Wood=yes
Verses=90%,85%,75%,60%,50%,40%,75%,60%,40%,100%,100%
InfDeath=2
AnimList=XGRYSML1,XGRYMED1

[BP_VolkovWH]
CellSpread=0.6
PercentAtMax=0.5
Wall=yes
Wood=yes
Verses=90%,90%,85%,80%,80%,75%,85%,70%,55%,100%,100%
InfDeath=3
AnimList=XGRYSML1
"""
    (OUT_DIR / "rules_ext.ini").write_text(rules_ext.strip() + "\n", encoding="utf-8")

    # 6. art_ext.ini
    art_ext = """
; ============================================================================
; Mod_BakuPact Art Definitions
; ============================================================================

[BP_ART_HEADER]
; Guard section so the first real building section always inherits cleanly under Ares

[BP_CNST]:[NACNST]
Image=NACNST
Foundation=4x4

[BP_POWR]:[NAPOWR]
Image=NAPOWR
Foundation=2x2

[BP_REFN]:[NAREFN]
Image=NAREFN
Foundation=3x4

[BP_BARR]
Image=BGBARR
Buildup=BGBARRMK
Remapable=yes
Normalized=yes
NewTheater=no
DemandLoadBuildup=true
FreeBuildup=true
Height=6
Foundation=3x2
CameoPCX=bpbarri.pcx

[BP_WEAP]:[NAWEAP]
Image=NAWEAP
Foundation=3x5

[BP_AIRF]
Image=BGAIRF
Buildup=BGAIRFMK
Remapable=yes
Normalized=yes
NewTheater=no
DemandLoadBuildup=true
FreeBuildup=true
Height=6
Foundation=3x2
CameoPCX=bpairfi.pcx

[BP_SOPS]
Image=BGSOPS
Buildup=BGSOPSMK
Remapable=yes
Normalized=yes
NewTheater=no
DemandLoadBuildup=true
FreeBuildup=true
Height=6
Foundation=2x2
CameoPCX=bpsopsi.pcx

[BP_ACDM]
Image=BGACDM
Buildup=BGACDMMK
Remapable=yes
Normalized=yes
NewTheater=no
DemandLoadBuildup=true
FreeBuildup=true
Height=8
Foundation=3x2
CameoPCX=bpacdmi.pcx

[BP_DOCK]:[NAYARD]
Image=NAYARD
Foundation=4x4

[BP_MORT]
Image=BGMORT
Buildup=BGMORTMK
Remapable=yes
Normalized=yes
NewTheater=no
DemandLoadBuildup=true
FreeBuildup=true
Height=3
PrimaryFireFLH=100,0,120
Foundation=2x2
CameoPCX=bpmorti.pcx

[BP_PROP]:[NAFLAK]
Image=NAFLAK
Foundation=1x1

[RCTT]:[CONS]
CameoPCX=bprctti.pcx
Sequence=ConSequence

[MEDI]:[GI]
CameoPCX=bpmedii.pcx
Sequence=GISequence

[MECH]:[ENGINEER]
CameoPCX=bpmechi.pcx
Sequence=EngineerSequence

[MTRPSequence]
Ready=0,1,1
Guard=0,1,1
Prone=86,1,6
Walk=8,6,6
FireUp=164,6,6
Down=260,2,2
Crawl=86,6,6
Up=276,2,2
FireProne=212,6,6
Idle1=56,15,0,S
Idle2=71,15,0,E
Die1=134,15,0
Die2=149,15,0
Die3=0,1,1
Die4=0,1,1
Die5=0,1,1
Cheer=56,15,0,E
Paradrop=0,1,0
Panic=8,6,6

[AMOBFSequence]
Ready=0,1,1
Guard=0,1,1
Prone=182,1,6
Walk=8,6,6
FireUp=86,6,6
Down=182,1,6
Crawl=182,6,6
Up=0,1,1
FireProne=86,6,6
Idle1=56,15,0,S
Idle2=56,15,0,E
Die1=71,15,0
Die2=71,15,0
Die3=0,1,1
Die4=0,1,1
Die5=0,1,1
Cheer=230,8,0,E
Paradrop=0,1,0
Panic=134,6,6

[VLKVSequence]
Ready=0,1,1
Guard=0,1,1
Prone=0,1,1
Walk=8,6,6
FireUp=101,6,6
SecondaryFire=101,6,6
Down=0,1,1
Crawl=8,6,6
Up=0,1,1
FireProne=101,6,6
SecondaryProne=101,6,6
Idle1=56,15,0,S
Idle2=71,15,0,E
Die1=86,15,0
Die2=86,15,0
Die3=0,1,1
Die4=0,1,1
Die5=0,1,1
Cheer=150,8,0,E
Paradrop=149,1,0
Panic=8,6,6

[MTRP]:[FLAKT]
CameoPCX=bpmtrpi.pcx
Sequence=MTRPSequence

[AMOBF]:[CONS]
CameoPCX=bpamobi.pcx
Sequence=AMOBFSequence

[VLKV]:[BORIS]
CameoPCX=bpvlkvi.pcx
Sequence=VLKVSequence

[CHIT]:[DOG]
CameoPCX=bpchiti.pcx
Sequence=DogSequence

[SEND]
Voxel=yes
Remapable=yes
CameoPCX=bpsendi.pcx
PrimaryFireFLH=80,0,70

[SMRJ]
Voxel=yes
Remapable=yes
CameoPCX=bpsmrji.pcx
PrimaryFireFLH=60,0,90

[GRAD]
Voxel=yes
Remapable=yes
CameoPCX=bpgradi.pcx
PrimaryFireFLH=60,0,120

[QYZYL]
Voxel=yes
Remapable=yes
CameoPCX=bpqyzli.pcx
PrimaryFireFLH=140,25,95

[HYDF]
Voxel=yes
Remapable=yes
Cameo=HOVRICON
PrimaryFireFLH=80,0,80
"""
    (OUT_DIR / "art_ext.ini").write_text(art_ext.strip() + "\n", encoding="utf-8")

    # 7. ai_ext.ini (full 11-trigger skill-tiered Skirmish AI integrated with Mod_SmartAI personalities)
    ai_ext = """
; ============================================================================
; Mod_BakuPact Built-in Skirmish AI (Skill-Tiered Rookie / Regular / Pro)
; ============================================================================

[BP_AI_HEADER]
; Guard section

[TaskForces]
+=BP_TF_INF
+=BP_TF_RUSH
+=BP_TF_OIL
+=BP_TF_GUARD
+=BP_TF_HARV
+=BP_TF_SNIPE
+=BP_TF_AA
+=BP_TF_ARMOR
+=BP_TF_SIEGE
+=BP_TF_HERO
+=BP_TF_STEAM_A
+=BP_TF_STEAM_B

[ScriptTypes]
+=BP_SCR_ATTACK
+=BP_SCR_GATHER_PUSH
+=BP_SCR_HARV_HUNT
+=BP_SCR_POWER_SNIPE
+=BP_SCR_OIL_CAP
+=BP_SCR_BASE_GUARD

[TeamTypes]
+=BP_TM_INF
+=BP_TM_RUSH
+=BP_TM_OIL
+=BP_TM_GUARD
+=BP_TM_HARV
+=BP_TM_SNIPE
+=BP_TM_AA
+=BP_TM_ARMOR
+=BP_TM_SIEGE
+=BP_TM_HERO
+=BP_TM_STEAM_A
+=BP_TM_STEAM_B

[BP_TF_INF]
Name=Baku Infantry Assault
0=4,BP_RCTT
1=4,BP_AMOB
Group=-1

[BP_TF_RUSH]
Name=Baku Early Blitz
0=5,BP_AMOB
1=4,BP_RCTT
2=2,BP_SEND
Group=-1

[BP_TF_OIL]
Name=Baku Oil Derrick Capture
0=1,BP_MENG
1=2,BP_AMOB
Group=-1

[BP_TF_GUARD]
Name=Baku Mobile Base Guard
0=3,BP_SEND
1=3,BP_RCTT
2=2,BP_QYZL
Group=-1

[BP_TF_HARV]
Name=Baku Harvester Hunters
0=4,BP_SEND
1=3,BP_RCTT
Group=-1

[BP_TF_SNIPE]
Name=Baku Power and Tech Snipers
0=3,BP_GRAD
1=2,BP_SEND
2=1,BP_SMRJ
Group=-1

[BP_TF_AA]
Name=Baku Anti-Air Counter
0=4,BP_SEND
1=4,BP_RCTT
2=1,BP_SMRJ
Group=-1

[BP_TF_ARMOR]
Name=Baku Armored Push
0=4,BP_SEND
1=4,BP_QYZL
Group=-1

[BP_TF_SIEGE]
Name=Baku Artillery Siege
0=4,BP_GRAD
1=3,BP_QYZL
2=1,BP_SMRJ
3=2,BP_MTRP
Group=-1

[BP_TF_HERO]
Name=Baku Volkov Spec-Ops Raid
0=1,BP_VLKV
1=1,BP_CHIT
2=2,BP_MEDI
3=2,BP_SEND
Group=-1

[BP_TF_STEAM_A]
Name=Baku Heavy Spearhead
0=5,BP_QYZL
1=3,BP_GRAD
Group=-1

[BP_TF_STEAM_B]
Name=Baku Heavy Escort
0=4,BP_SEND
1=1,BP_SMRJ
2=4,BP_RCTT
Group=-1

[BP_SCR_ATTACK]
Name=Baku Frontal Attack
0=0,1
1=0,2
2=11,11

[BP_SCR_GATHER_PUSH]
Name=Baku Gather and Push
0=54,0
1=53,0
2=0,5
3=0,2
4=0,1
5=11,11

[BP_SCR_HARV_HUNT]
Name=Baku Harvester Hunt
0=54,0
1=0,3
2=49,0
3=0,9
4=0,1

[BP_SCR_POWER_SNIPE]
Name=Baku Power and Tech Snipe
0=54,0
1=53,0
2=0,9
3=49,0
4=0,6
5=0,1

[BP_SCR_OIL_CAP]
Name=Baku Neutral Oil Capture
0=46,131143
1=0,6
2=0,1

[BP_SCR_BASE_GUARD]
Name=Baku Base Perimeter Guard
0=58,1
1=5,10
2=11,11

[BP_TM_INF]
Name=Baku Infantry Team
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
Script=BP_SCR_ATTACK
TaskForce=BP_TF_INF
House=BakuCountry

[BP_TM_RUSH]:[BP_TM_INF]
Name=Baku Early Blitz Team
Priority=16
Max=2
TaskForce=BP_TF_RUSH

[BP_TM_OIL]:[BP_TM_INF]
Name=Baku Oil Capture Team
Priority=22
Max=1
Aggressive=no
AvoidThreats=yes
Script=BP_SCR_OIL_CAP
TaskForce=BP_TF_OIL

[BP_TM_GUARD]:[BP_TM_INF]
Name=Baku Base Guard Team
Priority=18
Max=3
IsBaseDefense=yes
Script=BP_SCR_BASE_GUARD
TaskForce=BP_TF_GUARD

[BP_TM_HARV]:[BP_TM_INF]
Name=Baku Harvester Hunt Team
Priority=18
Max=2
Full=yes
AvoidThreats=yes
Script=BP_SCR_HARV_HUNT
TaskForce=BP_TF_HARV

[BP_TM_SNIPE]:[BP_TM_INF]
Name=Baku Power Snipe Team
Priority=18
Max=2
Full=yes
AvoidThreats=yes
Script=BP_SCR_POWER_SNIPE
TaskForce=BP_TF_SNIPE

[BP_TM_AA]:[BP_TM_INF]
Name=Baku Anti-Air Team
Priority=22
Max=2
Script=BP_SCR_GATHER_PUSH
TaskForce=BP_TF_AA

[BP_TM_ARMOR]:[BP_TM_INF]
Name=Baku Armored Team
Priority=15
Full=yes
Script=BP_SCR_GATHER_PUSH
TaskForce=BP_TF_ARMOR

[BP_TM_SIEGE]:[BP_TM_INF]
Name=Baku Siege Team
Priority=20
Max=2
Full=yes
Script=BP_SCR_POWER_SNIPE
TaskForce=BP_TF_SIEGE

[BP_TM_HERO]:[BP_TM_INF]
Name=Baku Volkov Raid Team
Priority=20
Max=1
Full=yes
AvoidThreats=yes
Script=BP_SCR_POWER_SNIPE
TaskForce=BP_TF_HERO

[BP_TM_STEAM_A]:[BP_TM_INF]
Name=Baku Steamroller Spear
Priority=24
Max=2
Full=yes
Script=BP_SCR_GATHER_PUSH
TaskForce=BP_TF_STEAM_A

[BP_TM_STEAM_B]:[BP_TM_INF]
Name=Baku Steamroller Escort
Priority=24
Max=2
Script=BP_SCR_GATHER_PUSH
TaskForce=BP_TF_STEAM_B

[AITriggerTypes]
BP_TRG_INF=Baku Inf Patrol,BP_TM_INF,BakuCountry,1,1,BP_BARR,0100000003000000000000000000000000000000000000000000000000000000,55.000000,20.000000,80.000000,1,0,0,0,<none>,1,1,0
BP_TRG_RUSH=Baku Early Blitz,BP_TM_RUSH,BakuCountry,1,1,BP_BARR,0100000003000000000000000000000000000000000000000000000000000000,65.000000,20.000000,110.000000,1,0,0,0,<none>,0,1,1
BP_TRG_OIL=Baku Capture Oil,BP_TM_OIL,BakuCountry,1,7,CAOILD,0100000003000000000000000000000000000000000000000000000000000000,120.000000,40.000000,180.000000,1,0,0,0,<none>,0,1,1
BP_TRG_GUARD=Baku Base Guard,BP_TM_GUARD,BakuCountry,2,1,BP_WEAP,0100000003000000000000000000000000000000000000000000000000000000,75.000000,30.000000,120.000000,1,0,0,0,<none>,0,1,1
BP_TRG_HARV=Baku Harvester Hunt,BP_TM_HARV,BakuCountry,2,1,BP_WEAP,0100000003000000000000000000000000000000000000000000000000000000,70.000000,20.000000,130.000000,1,0,0,0,<none>,0,0,1
BP_TRG_SNIPE=Baku Power Snipe,BP_TM_SNIPE,BakuCountry,5,1,BP_AIRF,0100000003000000000000000000000000000000000000000000000000000000,70.000000,20.000000,130.000000,1,0,0,0,<none>,0,0,1
BP_TRG_AA=Baku Anti-Air Counter,BP_TM_AA,BakuCountry,2,0,GAAIRC,0100000003000000000000000000000000000000000000000000000000000000,95.000000,30.000000,160.000000,1,0,0,0,<none>,0,1,1
BP_TRG_AA_AM=Baku Anti-USAir Counter,BP_TM_AA,BakuCountry,2,0,AMRADR,0100000003000000000000000000000000000000000000000000000000000000,95.000000,30.000000,160.000000,1,0,0,0,<none>,0,1,1
BP_TRG_AA_ZEP=Baku Anti-Kirov Counter,BP_TM_AA,BakuCountry,2,0,ZEP,0100000003000000000000000000000000000000000000000000000000000000,115.000000,40.000000,180.000000,1,0,0,0,<none>,0,1,1
BP_TRG_AA_DISK=Baku Anti-Disc Counter,BP_TM_AA,BakuCountry,2,0,DISK,0100000003000000000000000000000000000000000000000000000000000000,115.000000,40.000000,180.000000,1,0,0,0,<none>,0,1,1
BP_TRG_AA_JJ=Baku Anti-Rocketeer Counter,BP_TM_AA,BakuCountry,2,0,JUMPJET,0300000003000000000000000000000000000000000000000000000000000000,100.000000,35.000000,170.000000,1,0,0,0,<none>,0,1,1
BP_TRG_ARMOR=Baku Armor Push,BP_TM_ARMOR,BakuCountry,3,1,BP_WEAP,0100000003000000000000000000000000000000000000000000000000000000,75.000000,25.000000,130.000000,1,0,0,0,<none>,1,1,1
BP_TRG_SIEGE=Baku Artillery Siege,BP_TM_SIEGE,BakuCountry,6,1,BP_ACDM,0100000003000000000000000000000000000000000000000000000000000000,80.000000,30.000000,140.000000,1,0,0,0,<none>,0,1,1
BP_TRG_HERO=Baku Volkov Raid,BP_TM_HERO,BakuCountry,7,1,BP_ACDM,0100000003000000000000000000000000000000000000000000000000000000,65.000000,20.000000,120.000000,1,0,0,0,<none>,0,0,1
BP_TRG_STEAM=Baku Dual Steamroller,BP_TM_STEAM_A,BakuCountry,7,1,BP_ACDM,0100000003000000000000000000000000000000000000000000000000000000,85.000000,30.000000,160.000000,1,0,0,0,BP_TM_STEAM_B,0,0,1

[AITriggerTypesEnable]
BP_TRG_INF=yes
BP_TRG_RUSH=yes
BP_TRG_OIL=yes
BP_TRG_GUARD=yes
BP_TRG_HARV=yes
BP_TRG_SNIPE=yes
BP_TRG_AA=yes
BP_TRG_AA_AM=yes
BP_TRG_AA_ZEP=yes
BP_TRG_AA_DISK=yes
BP_TRG_AA_JJ=yes
BP_TRG_ARMOR=yes
BP_TRG_SIEGE=yes
BP_TRG_HERO=yes
BP_TRG_STEAM=yes
"""
    (OUT_DIR / "ai_ext.ini").write_text(ai_ext.strip() + "\n", encoding="utf-8")

    # 8. strings.csf (auto-numbered to stringtableNN.csf by mod_stack)
    csf_entries = {
        "Name:BakuCountry": "巴库条约 (Baku Pact)",
        "STT:BakuCountry": "巴库条约组织：重装火炮与火箭炮协同阵营（第4独立阵营）",
        "Name:BP_CNST": "巴库建造场",
        "Name:BP_POWR": "巴库发电厂",
        "Name:BP_REFN": "巴库矿石精炼厂",
        "Name:BP_BARR": "巴库兵营",
        "Name:BP_WEAP": "巴库重装战车工厂",
        "Name:BP_AIRF": "巴库指挥雷达",
        "Name:BP_SOPS": "巴库特种作战中心",
        "Name:BP_ACDM": "巴库军事学院 (高科)",
        "Name:BP_DOCK": "巴库海军船坞",
        "Name:BP_MORT": "巴库迫击炮阵地",
        "Name:BP_PROP": "巴库防空宣传塔",
        "Name:BP_MCV": "巴库基地车",
        "Name:BP_HARV": "巴库武装采矿车",
        "Name:BP_RCTT": "巴库火箭兵",
        "Name:BP_MEDI": "巴库战地军医",
        "Name:BP_MECH": "巴库野战机械师",
        "Name:BP_MENG": "巴库战斗工兵",
        "Name:BP_MTRP": "巴库迫击炮兵",
        "Name:BP_AMOB": "巴库武装民兵",
        "Name:BP_VLKV": "沃尔科夫 (Volkov)",
        "Name:BP_CHIT": "契特卡伊 (Chitzkoi)",
        "Name:BP_SEND": "哨兵装甲侦察车",
        "Name:BP_SMRJ": "巴库雷达干扰车",
        "Name:BP_GRAD": "冰雹多管火箭炮",
        "Name:BP_QYZL": "克孜勒重型主战坦克",
        "Name:BP_HYDF": "巴库水翼炮艇",
        "Name:BP_SUP_DROP": "重装空投增援",
        "Name:BP_SUP_BARRAGE": "冰雹炮火覆盖",
    }
    write_csf(OUT_DIR / "strings.csf", csf_entries)

    # 9. External LLM AI archetype metadata
    archetype = {
        "faction": "BakuCountry",
        "power_plants": ["BP_POWR"],
        "refineries": ["BP_REFN"],
        "barracks": ["BP_BARR"],
        "war_factories": ["BP_WEAP"],
        "radars": ["BP_AIRF"],
        "tech_centers": ["BP_ACDM", "BP_SOPS"],
        "harvesters": ["BP_HARV"],
        "scouts": ["BP_SEND", "BP_AMOB"],
        "default_opening": ["BP_POWR", "BP_REFN", "BP_BARR", "BP_WEAP", "BP_REFN", "BP_AIRF"],
        "default_mix": {"BP_RCTT": 6, "BP_SEND": 4, "BP_QYZL": 4, "BP_GRAD": 2},
    }
    (OUT_DIR / "ai_archetype.json").write_text(json.dumps(archetype, indent=2, ensure_ascii=False), encoding="utf-8")

    # 10. License & Attribution
    lic_src = RV_ROOT / "LICENSE"
    if lic_src.is_file():
        shutil.copy2(lic_src, OUT_DIR / "LICENSE")
    (OUT_DIR / "CREDITS.txt").write_text(
        "Mod_BakuPact - Standalone 4th Faction for CNC_V2.5\n"
        "==================================================\n"
        "Upstream Project: Romanov's Vengeance (MustaphaTR/Romanovs-Vengeance)\n"
        "URL: https://github.com/MustaphaTR/Romanovs-Vengeance\n"
        "License: GNU General Public License v3.0 (GPL-3.0)\n"
        "Usage: Non-commercial open-source incremental faction expansion.\n",
        encoding="utf-8",
    )

    print(f"Built Mod_BakuPact at {OUT_DIR}: {copied} upstream art files + {len(cameo_specs) + 1} PCX + INI/CSF/AI.")


if __name__ == "__main__":
    build()
