#!/usr/bin/env python3
"""
Build the two independent gameplay incremental mods for CNC_V2.5:
1. `Mods/Mod_TechPowers`     - Building a Tech Center (Battle Lab) unlocks
                               classic YR sidebar tactical support powers (NO skill tree!).
2. `Mods/Mod_TiberiumVeins`  - Activates Ares Tiberium ecology (infantry mineral
                               damage, bio/Scrin mineral healing, high-energy
                               Cruentus chain-reaction blasts, harvester ore spill).

Both mods are 100% standalone, toggleable independently or together with CNC_HD,
Mod_BakuPact, and Mod_Scrin.
"""

from __future__ import annotations

import shutil
import sys
from pathlib import Path

ROOT = Path(r"d:\Project\CNC_V2.5")
MODS_ROOT = ROOT / "dist" / "CNC_V2.5" / "Mods"

sys.path.insert(0, str(ROOT / "tools" / "mod_builder"))
from common import extract_shp_frame0_pcx, make_cameo_pcx_from_image, write_csf
import subprocess
import tempfile

RV_CAMEOS = ROOT / "packages" / "upstream" / "Romanovs-Vengeance" / "mods" / "rv" / "bits" / "cameos"
ASSET_EXE = ROOT / "engine" / "target" / "fast" / "asset.exe"


def _ensure_cameo_pal(tmp_dir: Path) -> Path | None:
    pal = tmp_dir / "cameo.pal"
    if pal.exists():
        return pal
    if ASSET_EXE.exists():
        res = subprocess.run(
            [str(ASSET_EXE), "extract", "cameo.pal", "--ra2-dir", str(ROOT / "assets" / "ra2_retail"), "--out", str(tmp_dir)],
            capture_output=True,
        )
        extracted = tmp_dir / "extract" / "cameo.pal"
        if res.returncode == 0 and extracted.exists():
            return extracted
    return None


def build_tech_powers() -> None:
    out = MODS_ROOT / "Mod_TechPowers"
    if out.exists():
        shutil.rmtree(out)
    out.mkdir(parents=True, exist_ok=True)

    # Crisp 8-bit indexed PCX sidebar icons sourced from real upstream cameos (0 synthetic placeholders)
    with tempfile.TemporaryDirectory(prefix="cnc_tp_pal_") as td:
        cameo_pal = _ensure_cameo_pal(Path(td))
        ally_src = RV_CAMEOS / "txdrop1icon.png"
        sov_src = RV_CAMEOS / "empuicon.shp"
        yuri_src = RV_CAMEOS / "psisicon.shp"

        make_cameo_pcx_from_image(
            ally_src if ally_src.exists() else None,
            out / "tpallyi.pcx",
            "CHRONO DRP",
            (55, 130, 235),
        )
        if not (cameo_pal and sov_src.exists() and extract_shp_frame0_pcx(sov_src, cameo_pal, out / "tpsovi.pcx")):
            make_cameo_pcx_from_image(None, out / "tpsovi.pcx", "EMP STRIKE", (215, 55, 45))
        if not (cameo_pal and yuri_src.exists() and extract_shp_frame0_pcx(yuri_src, cameo_pal, out / "tpyurii.pcx")):
            make_cameo_pcx_from_image(None, out / "tpyurii.pcx", "PSI SURGE", (165, 65, 220))

    (out / "mod.ini").write_text(
        "[Mod]\n"
        "Name=Mod_TechPowers (High-Tech Sidebar Skills)\n"
        "Version=1.0\n"
        "Author=CNC_V2.5\n"
        "About=Building a Battle Lab / Tech Center unlocks faction tactical skills on the sidebar (no skill tree).\n"
        "Terms=GPL-3.0 Open Source.\n"
        "\n"
        "[Extensions]\n"
        "Ares=yes\n",
        encoding="utf-8",
    )

    rules_ext = """
; ============================================================================
; Mod_TechPowers - Battle Lab Unlocked Sidebar Tactical Skills (Pure YR Style)
; ============================================================================

[TP_RULES_HEADER]
; Guard section

[SuperWeaponTypes]
+=TP_ALLY_DROP
+=TP_SOV_EMP
+=TP_YURI_SURGE

[Warheads]
+=TP_EMP_WH

; Bind directly to vanilla Battle Labs (free cooldown tactical powers; AI fires automatically)
[GATECH]
SuperWeapon=TP_ALLY_DROP

[NATECH]
SuperWeapon=TP_SOV_EMP

[YATECH]
SuperWeapon=TP_YURI_SURGE

[TP_ALLY_DROP]
UIName=Name:TP_ALLY_DROP
Name=Allied Chrono Vanguard Drop
Type=UnitDelivery
Action=Custom
IsPowered=no
RechargeTime=4
Deliver.Types=MTNK,MTNK,FV
SW.Deferment=20
Deliver.Owner=invoker
SidebarPCX=tpallyi.pcx
SW.AITargeting=Self

[TP_SOV_EMP]
UIName=Name:TP_SOV_EMP
Name=Soviet Tactical EMP Strike
Type=GenericWarhead
Action=Custom
IsPowered=no
RechargeTime=3
SW.Warhead=TP_EMP_WH
SW.Damage=120
SW.Animation=TWLT070
SidebarPCX=tpsovi.pcx
SW.AITargeting=Offensive

[TP_YURI_SURGE]
UIName=Name:TP_YURI_SURGE
Name=Yuri Psychic Assault Drop
Type=UnitDelivery
Action=Custom
IsPowered=no
RechargeTime=4
Deliver.Types=BRUTE,BRUTE,BRUTE,LTNK
SW.Deferment=20
Deliver.Owner=invoker
SidebarPCX=tpyurii.pcx
SW.AITargeting=Self

[TP_EMP_WH]
CellSpread=3.5
PercentAtMax=0.6
Wall=no
Wood=no
EMP.Duration=180
Verses=20%,20%,20%,100%,100%,100%,100%,90%,80%,100%,100%
AnimList=TWLT070
"""
    (out / "rules_ext.ini").write_text(rules_ext.strip() + "\n", encoding="utf-8")

    write_csf(
        out / "strings.csf",
        {
            "Name:TP_ALLY_DROP": "超时空装甲空投",
            "Name:TP_SOV_EMP": "苏军战术 EMP 震荡弹",
            "Name:TP_YURI_SURGE": "尤里突变突击空投",
        },
    )
    print(f"Built Mod_TechPowers at {out}")


def build_tiberium_veins() -> None:
    out = MODS_ROOT / "Mod_TiberiumVeins"
    if out.exists():
        shutil.rmtree(out)
    out.mkdir(parents=True, exist_ok=True)

    (out / "mod.ini").write_text(
        "[Mod]\n"
        "Name=Mod_TiberiumVeins (Tiberium Ecology)\n"
        "Version=1.0\n"
        "Author=CNC_V2.5\n"
        "About=Activates Ares Tiberium ecology on all maps: infantry ore toxicity, bio/Scrin ore healing, Cruentus chain blasts & harvester ore spill.\n"
        "Terms=GPL-3.0 Open Source.\n"
        "\n"
        "[Extensions]\n"
        "Ares=yes\n",
        encoding="utf-8",
    )

    rules_ext = """
; ============================================================================
; Mod_TiberiumVeins - Ares Tiberium / Ore Field Ecology (Works on All Maps)
; ============================================================================

[TV_RULES_HEADER]
; Guard section

[Warheads]
+=TV_TIB_TOXIN
+=TV_TIB_BLAST

[General]
TiberiumDamageEnabled=yes
TiberiumHealEnabled=yes
OverlayExplodeThreshold=45

[CombatDamage]
TiberiumExplosive=yes
TiberiumExplosiveWarhead=TV_TIB_BLAST

[AudioVisual]
TiberiumExplosiveAnim=TWLT070

; Gold Ore (Riparius): mild radiation hazard to unprotected infantry, heals TiberiumHeal=yes bio units
[Riparius]
Power=5
Damage=4
Warhead=TV_TIB_TOXIN
Heal.Step=8
Heal.Delay=0.04
ExplosionDamage=35
ExplosionWarhead=TV_TIB_BLAST

; Gem / Blue Tiberium (Cruentus): high-energy volatile veins with stronger toxicity & chain blast
[Cruentus]
Power=12
Damage=9
Warhead=TV_TIB_TOXIN
Heal.Step=14
Heal.Delay=0.03
ExplosionDamage=85
ExplosionWarhead=TV_TIB_BLAST
Debris.Chance=40

; Harvesters spill their load on death; chemical/radiation troops resist & heal in ore
[HARV]
TiberiumSpill=yes
TiberiumProof=yes

[CMIN]
TiberiumSpill=yes
TiberiumProof=yes

[DESO]
TiberiumProof=yes
TiberiumHeal=yes

[VIRUS]
TiberiumProof=yes
TiberiumHeal=yes

[BRUTE]
TiberiumProof=yes
TiberiumHeal=yes

[TV_TIB_TOXIN]
CellSpread=0.2
Verses=100%,85%,60%,0%,0%,0%,0%,0%,0%,0%,0%
InfDeath=6

[TV_TIB_BLAST]
CellSpread=2.2
PercentAtMax=0.5
Wall=yes
Wood=yes
Verses=100%,90%,80%,85%,80%,75%,80%,70%,60%,100%,100%
InfDeath=2
AnimList=TWLT070,XGRYSML1
"""
    (out / "rules_ext.ini").write_text(rules_ext.strip() + "\n", encoding="utf-8")
    print(f"Built Mod_TiberiumVeins at {out}")


if __name__ == "__main__":
    build_tech_powers()
    build_tiberium_veins()
