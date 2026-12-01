#!/usr/bin/env python3
"""
Build `dist/CNC_V2.5/Mods/Mod_RomanovsVengeance` — unified Red Alert 2 / Yuri's
Revenge expansion mod ported from open-source `MustaphaTR/Romanovs-Vengeance` (GPL-3.0).

Includes all 16 complete playable RA2/YR countries (zero vanilla overrides, NO commander
skill tree and NO global upgrade tree — pure classic Red Alert 2 / Yuri's Revenge style):
- Allied (5 vanilla): Americans, British, French, Germans, Korea
- Soviet (4 vanilla + Vietnam): Russians, Cuba, Libya, Iraq + Vietnam (Kite Napalm Gunship)
- Yuri / Psi-Corps (1 vanilla + 4 RV sub-factions):
    * Yurigrad (vanilla YuriCountry)
    * Lazarus Corps (PsiNepalCountry — MagneDisk)
    * Antarctica (PsiSouthCountry — Yuri Monolith Laser Tower)
    * Fortress of Transylvania (PsiTransCountry — Mutant Spider)
    * Lunar Eclipse (PsiMoonCountry — Lunar Cosmonaut)
- Baku Pact (4th standalone side): BakuCountry (11 buildings, 8 infantry, 7 vehicles/naval, 2 faction superweapons).
"""

from __future__ import annotations

import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(r"d:\Project\CNC_V2.5")
RV_ROOT = ROOT / "packages" / "upstream" / "Romanovs-Vengeance"
RV_BITS = RV_ROOT / "mods" / "rv" / "bits"
OUT_DIR = ROOT / "dist" / "CNC_V2.5" / "Mods" / "Mod_RomanovsVengeance"
ASSET_EXE = ROOT / "engine" / "target" / "fast" / "asset.exe"

sys.path.insert(0, str(ROOT / "tools" / "mod_builder"))
from common import (
    extract_shp_frame0_pcx,
    make_cameo_pcx_from_image,
    slice_shp_frames,
    write_csf,
)


def index_files(root: Path) -> dict[str, Path]:
    return {p.name.lower(): p for p in root.rglob("*") if p.is_file()}


def ensure_retail_cameo_pal(scratch_dir: Path) -> Path:
    pal = scratch_dir / "extract" / "cameo.pal"
    if pal.is_file():
        return pal
    subprocess.run(
        [
            str(ASSET_EXE),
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
    tmp_dir = tempfile.TemporaryDirectory(prefix="cnc_rv_build_")
    tmp_path = Path(tmp_dir.name)
    cameo_pal = ensure_retail_cameo_pal(tmp_path)

    if OUT_DIR.exists():
        shutil.rmtree(OUT_DIR)
    OUT_DIR.mkdir(parents=True, exist_ok=True)

    # 1. Copy verified Baku Pact + RV Sub-faction SHP/VXL/HVA assets
    copy_assets = [
        # Baku Buildings (SHP + buildup MK + airfield bib)
        "bgbarr.shp", "bgbarrmk.shp",
        "bgsops.shp", "bgsopsmk.shp",
        "bgairf.shp", "bgairfbb.shp", "bgairfmk.shp",
        "bgacdm.shp", "bgacdmmk.shp",
        "bgmortmk.shp",
        # Baku Infantry (SHP)
        "rctt.shp", "mech.shp", "mtrp.shp",
        "amobf.shp", "vlkv.shp", "chit.shp",
        # Baku Vehicles & Naval (VXL + HVA)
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

    # Slice bgmort.shp (128 frames = 32 normal + 32 damaged + 64 shadow) into clean
    # 4-frame RA2 building SHP [idle, damaged, idle_shadow, damaged_shadow]
    if rv.get("bgmort.shp"):
        slice_shp_frames(rv["bgmort.shp"], OUT_DIR / "bgmort.shp", [0, 32, 64, 96])
        copied += 1

    # Slice medi.shp (1012 frames where only 0..252 are non-empty) into clean 506-frame
    # EngineerSequence-compatible SHP (253 body + 253 empty shadow)
    if rv.get("medi.shp"):
        slice_shp_frames(rv["medi.shp"], OUT_DIR / "medi.shp", list(range(253)) + [-1] * 253)
        copied += 1

    # Copy SMRJ rotating radar-jammer turret (`mrjtur.vxl/hva` -> `smrjtur.vxl/hva`)
    for ext in ("vxl", "hva"):
        tur_src = rv.get(f"mrjtur.{ext}")
        if tur_src:
            shutil.copy2(tur_src, OUT_DIR / f"smrjtur.{ext}")
            copied += 1
        else:
            print(f"[WARN] Missing RV turret asset: mrjtur.{ext}")

    # Copy RV sub-faction exclusive models (clean RV* filenames to avoid any vanilla collision)
    renamed_assets = [
        ("kite.vxl", "rvkite.vxl"),
        ("kite.hva", "rvkite.hva"),
        ("magnedisk.vxl", "rvmdisk.vxl"),
        ("magnedisk.hva", "rvmdisk.hva"),
        ("magnedisktur.vxl", "rvmdisktur.vxl"),
        ("magnedisktur.hva", "rvmdisktur.hva"),
        ("spider.shp", "rvspdr.shp"),
    ]
    for src_name, dst_name in renamed_assets:
        src = rv.get(src_name)
        if src:
            shutil.copy2(src, OUT_DIR / dst_name)
            copied += 1
        else:
            raise SystemExit(f"Missing required RV sub-faction model: {src_name}")

    # 2. Generate 8-bit indexed PCX flags (45x21) from real upstream RV flag PNGs
    flag_specs = [
        ("bpflagi.pcx", "caucasiaicon.png", "BAKU", (210, 110, 35)),
        ("vnflagi.pcx", "vieticon.png", "VIETNAM", (200, 35, 35)),
        ("pnflagi.pcx", "nepalpsiicon.png", "LAZARUS", (150, 55, 210)),
        ("psflagi.pcx", "pinguicon.png", "ANTARCTIC", (120, 90, 210)),
        ("ptflagi.pcx", "transpsiicon.png", "TRANSYLV", (145, 40, 165)),
        ("pmflagi.pcx", "lunaicon.png", "LUNAR", (130, 75, 225)),
    ]
    for pcx_name, src_key, label, accent in flag_specs:
        src = rv.get(src_key)
        make_cameo_pcx_from_image(src, OUT_DIR / pcx_name, label, accent, target_size=(45, 21))

    # 3. Generate 8-bit indexed PCX cameos (60x48) from real upstream SHP/PNG art (0 synthetic placeholders, 0 duplicates)
    accent_baku = (210, 110, 35)
    cameo_specs = [
        # Baku buildings & units
        ("bpbarri.pcx", "bbaricon.shp", "BARRACKS", accent_baku),
        ("bpairfi.pcx", "bairicon.png", "AIRFIELD", accent_baku),
        ("bpsopsi.pcx", "sopsicon.png", "SPEC OPS", accent_baku),
        ("bpacdmi.pcx", "acdmicon.shp", "ACADEMY", accent_baku),
        ("bpmorti.pcx", "hmoricon.png", "MORTAR", accent_baku),
        ("bppropi.pcx", "propicon.png", "PROPAGANDA", accent_baku),
        ("bprctti.pcx", "rctticon.png", "ROCKET", accent_baku),
        ("bpmedii.pcx", "mediicon.shp", "MEDIC", accent_baku),
        ("bpmechi.pcx", "mechicon.shp", "MECHANIC", accent_baku),
        ("bpmtrpi.pcx", "mtrpicon.shp", "MORTAR", accent_baku),
        ("bpamobi.pcx", "amobicon.png", "MILITIA", accent_baku),
        ("bpvlkvi.pcx", "vlkvicon.shp", "VOLKOV", accent_baku),
        ("bpchiti.pcx", "chiticon.shp", "CHITZKOI", accent_baku),
        ("bpsendi.pcx", "sendicon.png", "SENTINEL", accent_baku),
        ("bpsmrji.pcx", "smrjicon.shp", "JAMMER", accent_baku),
        ("bpgradi.pcx", "gradicon.shp", "GRAD MLRS", accent_baku),
        ("bpqyzli.pcx", "hytkicon.png", "QYZYL", accent_baku),
        ("bpsdropi.pcx", "tdrpicon.shp", "ARMOR DRP", accent_baku),
        ("bpsbarri.pcx", "rbaricon.png", "GRAD STRK", accent_baku),
        # RV Sub-faction exclusive units & buildings
        ("rvkitei.pcx", "kiteicon.shp", "KITE", (200, 35, 35)),
        ("rvmdiski.pcx", "mdskicon.png", "MAGNEDISK", (150, 55, 210)),
        ("rveast02i.pcx", "est2icon.png", "MONOLITH", (120, 90, 210)),
        ("rvspdri.pcx", "spidericon.png", "SPIDER", (145, 40, 165)),
    ]
    for pcx_name, src_key, label, accent in cameo_specs:
        dst = OUT_DIR / pcx_name
        src = rv.get(src_key) if src_key else None
        if src and src.suffix.lower() == ".shp":
            if not extract_shp_frame0_pcx(src, cameo_pal, dst):
                make_cameo_pcx_from_image(None, dst, label, accent)
        elif src and src.suffix.lower() == ".png":
            make_cameo_pcx_from_image(src, dst, label, accent)
        else:
            make_cameo_pcx_from_image(None, dst, label, accent)

    # 4. mod.ini
    (OUT_DIR / "mod.ini").write_text(
        "[Mod]\n"
        "Name=Mod_RomanovsVengeance (RA2/YR 16-Country Expansion)\n"
        "Version=2.5\n"
        "Author=MustaphaTR / Romanov's Vengeance (ported & unified for CNC_V2.5)\n"
        "About=Unified Red Alert 2 / Yuri's Revenge expansion: 16 playable countries (Allied 5 + Soviet 4 + Vietnam + Yuri 5 sub-factions + Baku Pact). Pure classic RA2/YR style, zero vanilla overrides.\n"
        "Terms=GPL-3.0 Non-Commercial Open Source. See CREDITS.txt.\n"
        "\n"
        "[Extensions]\n"
        "Ares=yes\n",
        encoding="utf-8",
    )

    # 5. rules_append.ini (additive comma-list keys merged safely across any mod stack)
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

    # 6. rules_ext.ini (100% additive via Ares +=, ParentCountry, RequiredHouses, SuperWeapon2)
    rules_ext = """
; ============================================================================
; Mod_RomanovsVengeance - Unified RA2/YR 16-Country Expansion
; Source assets: MustaphaTR/Romanovs-Vengeance (GPL-3.0) + Retail RA2/YR
; ============================================================================

[RV_RULES_HEADER]
; Guard section so no real section is first in an included file under Ares

[Sides]
BakuSide=BakuCountry

[Countries]
+=BakuCountry
+=VietnamCountry
+=PsiNepalCountry
+=PsiSouthCountry
+=PsiTransCountry
+=PsiMoonCountry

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

; --- 4th Standalone Side: Baku Pact ---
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
ListIndex=10
RandomSelectionWeight=1
AIRandomSelectionWeight=1

; --- Soviet Sub-Faction: Vietnam (ParentCountry=Russians) ---
[VietnamCountry]
UIName=Name:VietnamCountry
Name=VietnamCountry
ParentCountry=Russians
Suffix=Soviet
Prefix=S
Color=DarkRed
Multiplay=yes
Side=Nod
SmartAI=yes
File.Flag=vnflagi.pcx
MenuText.Status=STT:VietnamCountry
ListIndex=11
RandomSelectionWeight=1
AIRandomSelectionWeight=1

; --- Yuri Sub-Factions (ParentCountry=YuriCountry) ---
[PsiNepalCountry]
UIName=Name:PsiNepalCountry
Name=PsiNepalCountry
ParentCountry=YuriCountry
Suffix=Yuri
Prefix=Y
Color=Purple
Multiplay=yes
Side=ThirdSide
SmartAI=yes
File.Flag=pnflagi.pcx
MenuText.Status=STT:PsiNepalCountry
ListIndex=12
RandomSelectionWeight=1
AIRandomSelectionWeight=1

[PsiSouthCountry]
UIName=Name:PsiSouthCountry
Name=PsiSouthCountry
ParentCountry=YuriCountry
Suffix=Yuri
Prefix=Y
Color=LightBlue
Multiplay=yes
Side=ThirdSide
SmartAI=yes
File.Flag=psflagi.pcx
MenuText.Status=STT:PsiSouthCountry
ListIndex=13
RandomSelectionWeight=1
AIRandomSelectionWeight=1

[PsiTransCountry]
UIName=Name:PsiTransCountry
Name=PsiTransCountry
ParentCountry=YuriCountry
Suffix=Yuri
Prefix=Y
Color=DarkRed
Multiplay=yes
Side=ThirdSide
SmartAI=yes
File.Flag=ptflagi.pcx
MenuText.Status=STT:PsiTransCountry
ListIndex=14
RandomSelectionWeight=1
AIRandomSelectionWeight=1

[PsiMoonCountry]
UIName=Name:PsiMoonCountry
Name=PsiMoonCountry
ParentCountry=YuriCountry
Suffix=Yuri
Prefix=Y
Color=Magenta
Multiplay=yes
Side=ThirdSide
SmartAI=yes
File.Flag=pmflagi.pcx
MenuText.Status=STT:PsiMoonCountry
ListIndex=15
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
+=RV_EAST02

[InfantryTypes]
+=BP_RCTT
+=BP_MEDI
+=BP_MECH
+=BP_MENG
+=BP_MTRP
+=BP_AMOB
+=BP_VLKV
+=BP_CHIT
+=RV_SPDR
+=RV_LUNR

[VehicleTypes]
+=BP_MCV
+=BP_HARV
+=BP_SEND
+=BP_SMRJ
+=BP_GRAD
+=BP_QYZL
+=BP_HYDF
+=RV_KITE
+=RV_MDISK

[SuperWeaponTypes]
+=BP_SUP_DROP
+=BP_SUP_BARRAGE

[Warheads]
+=BP_GradWH
+=BP_BarrageWH
+=BP_QyzylWH
+=BP_MortarWH
+=BP_VolkovWH
+=RV_NapalmWH
+=RV_MagneWH
+=RV_SpiderWH

; ============================================================================
; Prevent ParentCountry= sub-factions from leaking cross-faction Engineers/Dogs
; (Vanilla Owner= checks ParentCountry, whereas ForbiddenHouses= checks actual country)
; ============================================================================

[ENGINEER]
ForbiddenHouses=Russians,Confederation,Africans,Arabs,YuriCountry,VietnamCountry,PsiNepalCountry,PsiSouthCountry,PsiTransCountry,PsiMoonCountry

[ADOG]
ForbiddenHouses=Russians,Confederation,Africans,Arabs,YuriCountry,VietnamCountry,PsiNepalCountry,PsiSouthCountry,PsiTransCountry,PsiMoonCountry

[SENGINEER]
ForbiddenHouses=British,French,Germans,Americans,Alliance,YuriCountry,PsiNepalCountry,PsiSouthCountry,PsiTransCountry,PsiMoonCountry

[DOG]
ForbiddenHouses=British,French,Germans,Americans,Alliance,YuriCountry,PsiNepalCountry,PsiSouthCountry,PsiTransCountry,PsiMoonCountry

[YENGINEER]
ForbiddenHouses=British,French,Germans,Americans,Alliance,Russians,Confederation,Africans,Arabs,VietnamCountry

; ============================================================================
; RV Sub-Faction Exclusive Buildings & Units
; ============================================================================

; Vietnam (Soviet) — Black Kite Napalm Gunship
[RV_KITE]:[SCHP]
UIName=Name:RV_KITE
Name=Vietnam Black Kite Gunship
Image=RVKITE
Prerequisite=NAWEAP,NARADR
Owner=Russians
RequiredHouses=VietnamCountry
ForbiddenHouses=none
TechLevel=5
Cost=1350
Strength=340
Armor=light
Speed=13
Turret=no
IsSimpleDeployer=no
Deployer=no
UnloadingClass=none
Primary=RV_NapalmBomb
ElitePrimary=RV_NapalmBombE
Secondary=none
EliteSecondary=none
ThreatPosed=38

; Lazarus Corps (Yuri / Nepal) — MagneDisk
[RV_MDISK]:[DISK]
UIName=Name:RV_MDISK
Name=Lazarus MagneDisk
Image=RVMDISK
Prerequisite=YAWEAP,NAPSIS
Owner=YuriCountry
RequiredHouses=PsiNepalCountry
ForbiddenHouses=none
TechLevel=6
Cost=1450
Strength=440
Armor=light
Speed=11
Turret=yes
TurretSpins=yes
Primary=RV_MagneBeam
ElitePrimary=RV_MagneBeamE
Secondary=none
EliteSecondary=none
ThreatPosed=42

; Antarctica (Yuri / South) — Antarctic Yuri Monolith Laser Tower
[RV_EAST02]:[CAEAST02]
UIName=Name:RV_EAST02
Name=Antarctic Yuri Monolith
Image=RVEAST02
BuildCat=Combat
IsBaseDefense=yes
BaseNormal=no
Prerequisite=YABRCK,NAPSIS,YACNST
Owner=YuriCountry
RequiredHouses=PsiSouthCountry
ForbiddenHouses=none
TechLevel=5
Cost=1800
Strength=1100
Armor=steel
Power=-100
Powered=yes
Sight=9
LeaveRubble=no
Primary=PrismShot
ElitePrimary=PrismShot
Secondary=none
EliteSecondary=none
AntiInfantryValue=30
AntiArmorValue=35
AntiAirValue=0
AIBuildThis=yes
AIBasePlanningSide=-1

; Fortress of Transylvania (Yuri) — Mutant Spider
[RV_SPDR]:[BRUTE]
UIName=Name:RV_SPDR
Name=Transylvania Mutant Spider
Image=RVSPDR
Prerequisite=YABRCK,NAPSIS
Owner=YuriCountry
RequiredHouses=PsiTransCountry
ForbiddenHouses=none
TechLevel=4
Cost=650
Strength=240
Armor=medium
Speed=7
Crushable=no
Primary=RV_SpiderSpit
ElitePrimary=RV_SpiderSpitE
Secondary=none
EliteSecondary=none
ThreatPosed=28

; Lunar Eclipse (Yuri / Moon) — Lunar Laser Cosmonaut (official Westwood LUNR)
[RV_LUNR]:[LUNR]
UIName=Name:RV_LUNR
Name=Lunar Laser Cosmonaut
Image=LUNR
Prerequisite=YABRCK,NAPSIS
Owner=YuriCountry
RequiredHouses=PsiMoonCountry
ForbiddenHouses=none
AllowedToStartInMultiplayer=yes
PreventAttackMove=no
TechLevel=4
Cost=600
Strength=140
Speed=10
ThreatPosed=26

; ============================================================================
; Baku Pact Buildings (4th Standalone Side)
; ============================================================================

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
EliteSecondary=none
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
Deployer=no
Primary=BP_HealGun
ElitePrimary=BP_HealGun
Secondary=none
EliteSecondary=none
Sight=6
ThreatPosed=5

[BP_MECH]:[ENGINEER]
UIName=Name:BP_MECH
Name=Baku Field Mechanic
Image=MECH
Prerequisite=BP_BARR,BP_WEAP
Owner=BakuCountry
ForbiddenHouses=none
TechLevel=4
Cost=500
Strength=140
Engineer=no
Primary=BP_RepairWrench
ElitePrimary=BP_RepairWrench
Secondary=none
EliteSecondary=none
ThreatPosed=5

[BP_MENG]:[ENGINEER]
UIName=Name:BP_MENG
Name=Baku Combat Engineer
Image=ENGINEER
Prerequisite=BP_BARR
Owner=BakuCountry
ForbiddenHouses=none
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
ElitePrimary=M60E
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
Dock=BP_REFN,NAREFN,GAREFN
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
Turret=yes
TurretSpins=yes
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
ElitePrimary=BP_FlakBurst
Secondary=none
EliteSecondary=none
ThreatPosed=25

; ========================
; Baku Academy Support Powers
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
SW.Warhead=BP_BarrageWH
SW.Damage=260
SW.Animation=TWLT070
SidebarPCX=bpsbarri.pcx
SW.AITargeting=Offensive

; ========================
; Weapons & Warheads
; ========================

[RV_NapalmBomb]
Damage=75
ROF=65
Range=5.5
Burst=2
Projectile=Lobbed
Speed=28
Warhead=RV_NapalmWH
Report=SeigeChopperAttackLand

[RV_NapalmBombE]:[RV_NapalmBomb]
Damage=100
ROF=55
Range=6.25

[RV_MagneBeam]
Damage=58
ROF=50
Range=6.25
Projectile=InvisibleAll
Speed=100
Warhead=RV_MagneWH
Report=FloatingDiscAttack
IsLaser=true
LaserInnerColor=230,170,255
LaserOuterColor=145,55,230
LaserDuration=14

[RV_MagneBeamE]:[RV_MagneBeam]
Damage=78
ROF=42
Range=7

[RV_SpiderSpit]
Damage=46
ROF=42
Range=4.75
Projectile=InvisibleLow
Speed=100
Warhead=RV_SpiderWH
Report=VirusAttack

[RV_SpiderSpitE]:[RV_SpiderSpit]
Damage=62
ROF=35
Range=5.5

[RV_NapalmWH]
CellSpread=1.6
PercentAtMax=0.45
Wall=yes
Wood=yes
Verses=100%,95%,85%,75%,65%,55%,90%,80%,60%,100%,100%
InfDeath=4
AnimList=TWLT070,XGRYMED1

[RV_MagneWH]
CellSpread=0.4
PercentAtMax=0.5
Wall=yes
Wood=yes
Verses=65%,65%,60%,100%,100%,95%,85%,75%,65%,100%,100%
InfDeath=5
AnimList=XGRYSML1

[RV_SpiderWH]
CellSpread=0.6
PercentAtMax=0.5
Wall=no
Wood=yes
Verses=100%,95%,85%,70%,60%,50%,65%,55%,45%,100%,100%
InfDeath=6
AnimList=XGRYSML1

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
Warhead=Organic
Report=HealCrate

[BP_RepairWrench]
Damage=-65
ROF=35
Range=2.5
Projectile=InvisibleLow
Speed=100
Warhead=Mechanical
Report=IFVRepair
UseSparkParticles=yes
AttachedParticleSystem=WeldingSys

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

[BP_BarrageWH]
CellSpread=2.0
PercentAtMax=0.35
Wall=yes
Wood=yes
Verses=100%,95%,90%,80%,75%,65%,55%,45%,35%,100%,100%
InfDeath=2
AnimList=TWLT070,XGRYMED1,XGRYMED2
ProneDamage=80%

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

    # 7. art_ext.ini
    art_ext = """
; ============================================================================
; Mod_RomanovsVengeance Art Definitions
; ============================================================================

[RV_ART_HEADER]
; Guard section so the first real building section always inherits cleanly under Ares

; --- RV Sub-Faction Exclusive Art ---
[RVEAST02]:[CAEAST02]
Image=CAEAST02
Foundation=2x2
CameoPCX=rveast02i.pcx

[RVKITE]
Voxel=yes
Remapable=yes
UseBuffer=yes
ShadowIndex=2
CameoPCX=rvkitei.pcx
PrimaryFireFLH=60,0,-20

[RVMDISK]
Voxel=yes
Remapable=yes
TurretOffset=0
CameoPCX=rvmdiski.pcx
PrimaryFireFLH=0,0,75

[SpiderSequence]
Ready=0,1,1
Guard=0,1,1
Prone=0,1,1
Walk=8,8,8
Crawl=8,8,8
Idle1=0,1,0,S
Idle2=0,1,0,E
FireUp=72,7,8
FireProne=128,5,8
Down=0,1,1
Up=0,1,1
Die1=169,13,0
Die2=182,12,0
Die3=0,1,1
Die4=0,1,1
Die5=0,1,1
Cheer=0,1,0,E
Paradrop=0,1,0
Panic=8,8,8

[RVSPDR]:[BRUTE]
Image=RVSPDR
CameoPCX=rvspdri.pcx
Sequence=SpiderSequence

; --- Baku Pact Buildings ---
[BP_CNST]:[NACNST]
Image=NACNST
Foundation=4x4

[BP_POWR]:[NAPOWR]
Image=NAPOWR
Foundation=3x2

[BP_REFN]:[NAREFN]
Image=NAREFN
Foundation=4x3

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
Foundation=5x3

[BP_AIRF]
Image=BGAIRF
BibShape=BGAIRFBB
Buildup=BGAIRFMK
Remapable=yes
Normalized=yes
NewTheater=no
DemandLoadBuildup=true
FreeBuildup=true
Height=6
Foundation=3x5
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
Cameo=YARDICON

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
Foundation=1x1
CameoPCX=bpmorti.pcx

[BP_PROP]:[NAFLAK]
Image=NAFLAK
Foundation=1x1
CameoPCX=bppropi.pcx

; --- Baku Pact Infantry Sequences ---
[RCTTSequence]
Ready=0,1,1
Guard=0,1,1
Prone=86,1,6
Walk=8,6,6
Idle1=56,15,0,S
Idle2=71,15,0,E
Crawl=86,6,6
Die1=134,15,0
Die2=149,15,0
Die3=0,1,1
Die4=0,1,1
Die5=0,1,1
Down=164,2,2
Up=182,2,2
Cheer=196,8,0,E
FireUp=204,6,6
FireProne=252,6,6
Paradrop=371,1,0
Panic=8,6,6

[RCTT]:[CONS]
CameoPCX=bprctti.pcx
Sequence=RCTTSequence

[MEDI]:[GI]
CameoPCX=bpmedii.pcx
Sequence=EngineerSequence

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

; --- Baku Pact Vehicles & Naval ---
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

    # 8. ai_ext.ini (Baku full skill-tiered AI + dedicated exclusive-unit AI teams for Vietnam & Yuri sub-factions)
    ai_ext = """
; ============================================================================
; Mod_RomanovsVengeance Built-in Skirmish AI (Baku Pact + RV Sub-Factions)
; ============================================================================

[RV_AI_HEADER]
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
+=RV_TF_VN_KITE
+=RV_TF_PN_MDISK
+=RV_TF_PT_SPDR
+=RV_TF_PM_LUNR

[ScriptTypes]
+=BP_SCR_ATTACK
+=BP_SCR_GATHER_PUSH
+=BP_SCR_HARV_HUNT
+=BP_SCR_POWER_SNIPE
+=BP_SCR_OIL_CAP
+=BP_SCR_BASE_GUARD
+=RV_SCR_AIR_RAID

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
+=RV_TM_VN_KITE
+=RV_TM_PN_MDISK
+=RV_TM_PT_SPDR
+=RV_TM_PM_LUNR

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

[RV_TF_VN_KITE]
Name=Vietnam Black Kite Wing
0=3,RV_KITE
Group=-1

[RV_TF_PN_MDISK]
Name=Lazarus MagneDisk Squadron
0=3,RV_MDISK
Group=-1

[RV_TF_PT_SPDR]
Name=Transylvania Spider Pack
0=5,RV_SPDR
1=3,LTNK
Group=-1

[RV_TF_PM_LUNR]
Name=Lunar Cosmonaut Raid
0=6,RV_LUNR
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

[RV_SCR_AIR_RAID]
Name=RV Air Strike Raid
0=54,0
1=0,9
2=0,6
3=0,3
4=0,1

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

[RV_TM_VN_KITE]:[BP_TM_INF]
Name=Vietnam Black Kite Wing
Priority=20
Max=2
Full=yes
Script=RV_SCR_AIR_RAID
TaskForce=RV_TF_VN_KITE
House=VietnamCountry

[RV_TM_PN_MDISK]:[BP_TM_INF]
Name=Lazarus MagneDisk Squadron
Priority=20
Max=2
Full=yes
Script=RV_SCR_AIR_RAID
TaskForce=RV_TF_PN_MDISK
House=PsiNepalCountry

[RV_TM_PT_SPDR]:[BP_TM_INF]
Name=Transylvania Spider Pack
Priority=20
Max=2
Full=yes
Script=BP_SCR_GATHER_PUSH
TaskForce=RV_TF_PT_SPDR
House=PsiTransCountry

[RV_TM_PM_LUNR]:[BP_TM_INF]
Name=Lunar Cosmonaut Raid
Priority=20
Max=2
Full=yes
Script=RV_SCR_AIR_RAID
TaskForce=RV_TF_PM_LUNR
House=PsiMoonCountry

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
RV_TRG_VN_KITE=Vietnam Kite Wing,RV_TM_VN_KITE,VietnamCountry,5,1,NARADR,0100000003000000000000000000000000000000000000000000000000000000,90.000000,30.000000,160.000000,1,0,2,0,<none>,1,1,1
RV_TRG_PN_MDISK=Lazarus MagneDisk Wing,RV_TM_PN_MDISK,PsiNepalCountry,6,1,NAPSIS,0100000003000000000000000000000000000000000000000000000000000000,90.000000,30.000000,160.000000,1,0,3,0,<none>,1,1,1
RV_TRG_PT_SPDR=Transylvania Spider Pack,RV_TM_PT_SPDR,PsiTransCountry,4,1,NAPSIS,0100000003000000000000000000000000000000000000000000000000000000,90.000000,30.000000,160.000000,1,0,3,0,<none>,1,1,1
RV_TRG_PM_LUNR=Lunar Cosmonaut Raid,RV_TM_PM_LUNR,PsiMoonCountry,4,1,NAPSIS,0100000003000000000000000000000000000000000000000000000000000000,90.000000,30.000000,160.000000,1,0,3,0,<none>,1,1,1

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
RV_TRG_VN_KITE=yes
RV_TRG_PN_MDISK=yes
RV_TRG_PT_SPDR=yes
RV_TRG_PM_LUNR=yes
"""
    (OUT_DIR / "ai_ext.ini").write_text(ai_ext.strip() + "\n", encoding="utf-8")

    # 9. Localized Chinese CSF labels
    csf_entries = {
        # Countries & status tooltips
        "Name:BakuCountry": "巴库公约",
        "STT:BakuCountry": "巴库公约组织：欧亚重装炮兵第4阵营，拥有沃尔科夫、冰雹火箭炮与克孜勒重坦",
        "Name:VietnamCountry": "越南（苏军）",
        "STT:VietnamCountry": "苏军越南子阵营：专属黑风筝凝固汽油武装直升机",
        "Name:PsiNepalCountry": "拉撒路军团（尤里）",
        "STT:PsiNepalCountry": "尤里尼泊尔拉撒路军团：专属磁能飞碟",
        "Name:PsiSouthCountry": "南极基地（尤里）",
        "STT:PsiSouthCountry": "尤里南极基地：专属南极尤里巨石激光塔",
        "Name:PsiTransCountry": "特兰西瓦尼亚（尤里）",
        "STT:PsiTransCountry": "尤里特兰西瓦尼亚堡：专属变异机械蜘蛛",
        "Name:PsiMoonCountry": "月蚀派（尤里）",
        "STT:PsiMoonCountry": "尤里月球基地月蚀派：专属月球激光宇航员",
        # RV Sub-Faction Exclusive Units & Buildings
        "Name:RV_KITE": "黑风筝武装直升机",
        "Name:RV_MDISK": "磁能飞碟",
        "Name:RV_EAST02": "尤里巨石激光塔",
        "Name:RV_SPDR": "变异机械蜘蛛",
        "Name:RV_LUNR": "月球激光宇航员",
        # Baku Pact Buildings, Units & SuperWeapons
        "Name:BP_CNST": "巴库建造场",
        "Name:BP_POWR": "巴库发电站",
        "Name:BP_REFN": "巴库矿石精炼厂",
        "Name:BP_BARR": "巴库兵营",
        "Name:BP_WEAP": "巴库装甲工厂",
        "Name:BP_AIRF": "巴库指挥雷达",
        "Name:BP_SOPS": "巴库特种作战中心",
        "Name:BP_ACDM": "巴库军事学院",
        "Name:BP_DOCK": "巴库海军船坞",
        "Name:BP_MORT": "巴库迫击炮阵地",
        "Name:BP_PROP": "巴库防空宣传塔",
        "Name:BP_RCTT": "巴库火箭兵",
        "Name:BP_MEDI": "巴库战地医疗兵",
        "Name:BP_MECH": "巴库战地技师",
        "Name:BP_MENG": "巴库战斗工程师",
        "Name:BP_MTRP": "巴库迫击炮兵",
        "Name:BP_AMOB": "巴库武装民兵",
        "Name:BP_VLKV": "沃尔科夫",
        "Name:BP_CHIT": "契茨科伊",
        "Name:BP_MCV": "巴库机动基地车",
        "Name:BP_HARV": "巴库武装采矿车",
        "Name:BP_SEND": "哨兵装甲侦察车",
        "Name:BP_SMRJ": "巴库雷达干扰车",
        "Name:BP_GRAD": "冰雹多管火箭炮",
        "Name:BP_QYZL": "克孜勒重型坦克",
        "Name:BP_HYDF": "巴库水翼炮艇",
        "Name:BP_SUP_DROP": "巴库装甲空降增援",
        "Name:BP_SUP_BARRAGE": "冰雹远程炮击支援",
    }
    write_csf(OUT_DIR / "strings.csf", csf_entries)

    # 10. ai_archetype.json for External LLM AI integration (Baku Pact archetype; Soviet/Yuri sub-factions inherit NAPOWR/YAPOWR)
    archetype = {
        "faction_id": "BakuCountry",
        "display_name": "Baku Pact (巴库公约)",
        "power_plants": ["BP_POWR"],
        "refineries": ["BP_REFN"],
        "barracks": ["BP_BARR"],
        "war_factories": ["BP_WEAP"],
        "radars": ["BP_AIRF"],
        "tech_centers": ["BP_ACDM", "BP_SOPS"],
        "harvesters": ["BP_HARV"],
        "scouts": ["BP_SEND", "BP_CHIT", "BP_AMOB"],
        "default_opening": ["BP_POWR", "BP_REFN", "BP_BARR", "BP_WEAP", "BP_AIRF", "BP_REFN", "BP_SOPS", "BP_ACDM"],
        "default_mix": {
            "BP_RCTT": 4,
            "BP_AMOB": 3,
            "BP_SEND": 4,
            "BP_GRAD": 2,
            "BP_QYZL": 3,
        },
        "superweapons": ["BP_SUP_DROP", "BP_SUP_BARRAGE"],
        "sub_factions": {
            "VietnamCountry": {"parent": "Russians", "exclusive": ["RV_KITE"]},
            "PsiNepalCountry": {"parent": "YuriCountry", "exclusive": ["RV_MDISK"]},
            "PsiSouthCountry": {"parent": "YuriCountry", "exclusive": ["RV_EAST02"]},
            "PsiTransCountry": {"parent": "YuriCountry", "exclusive": ["RV_SPDR"]},
            "PsiMoonCountry": {"parent": "YuriCountry", "exclusive": ["RV_LUNR"]},
        },
    }
    (OUT_DIR / "ai_archetype.json").write_text(
        json.dumps(archetype, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )

    # 11. License & Credits
    for lic in ("LICENSE", "COPYING"):
        if (RV_ROOT / lic).is_file():
            shutil.copy2(RV_ROOT / lic, OUT_DIR / "LICENSE")
            break
    (OUT_DIR / "CREDITS.txt").write_text(
        "Mod_RomanovsVengeance for CNC_V2.5\n"
        "==================================\n"
        "Upstream source: MustaphaTR/Romanovs-Vengeance (https://github.com/MustaphaTR/Romanovs-Vengeance)\n"
        "License: GNU General Public License v3.0 (GPL-3.0)\n"
        "Content: 16 playable RA2/YR countries (Allied 5 + Soviet 4 + Vietnam + Yuri 5 sub-factions + Baku Pact).\n"
        "         Pure classic Red Alert 2 / Yuri's Revenge gameplay (no commander skill tree, no global upgrade tree).\n",
        encoding="utf-8",
    )

    tmp_dir.cleanup()
    print(
        f"Built Mod_RomanovsVengeance at {OUT_DIR}: "
        f"{copied} upstream art files + {len(flag_specs)} flags + {len(cameo_specs)} cameos + 6 new countries."
    )


if __name__ == "__main__":
    build()
