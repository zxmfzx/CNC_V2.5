#!/usr/bin/env python3
"""Batch-optimize CNC_HD PNG textures to 256-color indexed PNG (with full alpha tRNS).

Preserves exact pixel dimensions and full RGBA alpha transparency for vera20k's
`image::load_from_memory_with_format(..., Png).into_rgba8()` loader, typically
reducing Mods/CNC_HD from ~2.4 GB to ~350-500 MB (80%+ smaller) and speeding up
in-game disk reads.
"""

from __future__ import annotations

import argparse
from concurrent.futures import ProcessPoolExecutor
import io
import os
from pathlib import Path
import sys
import time
from PIL import Image


def _opt_chunk(paths: list[str]) -> tuple[int, int, int, int]:
    orig_total = 0
    new_total = 0
    changed = 0
    errors = 0
    for p_str in paths:
        try:
            orig_sz = os.path.getsize(p_str)
            orig_total += orig_sz
            with Image.open(p_str) as im:
                if im.mode == "P":
                    new_total += orig_sz
                    continue
                rgba = im.convert("RGBA") if im.mode != "RGBA" else im
                q = rgba.quantize(
                    colors=256,
                    method=Image.Quantize.FASTOCTREE,
                    dither=Image.Dither.FLOYDSTEINBERG,
                )
            buf = io.BytesIO()
            q.save(buf, format="PNG", optimize=True)
            data = buf.getvalue()
            if len(data) < orig_sz:
                tmp = p_str + ".opt.tmp"
                with open(tmp, "wb") as fh:
                    fh.write(data)
                os.replace(tmp, p_str)
                new_total += len(data)
                changed += 1
            else:
                new_total += orig_sz
        except Exception:
            errors += 1
            try:
                new_total += os.path.getsize(p_str)
            except Exception:
                pass
    return orig_total, new_total, changed, errors


def main() -> int:
    parser = argparse.ArgumentParser(description="Optimize CNC_HD PNGs to indexed PNG+tRNS")
    parser.add_argument(
        "root",
        nargs="?",
        default=str(Path(__file__).resolve().parent.parent / "dist" / "CNC_V2.5" / "Mods" / "CNC_HD"),
        help="Target directory containing PNGs",
    )
    parser.add_argument("--workers", type=int, default=max(2, (os.cpu_count() or 8) - 2))
    args = parser.parse_args()

    root = Path(args.root)
    if not root.is_dir():
        print(f"Directory not found: {root}", file=sys.stderr)
        return 1

    t0 = time.time()
    pngs = [str(p) for p in root.rglob("*.png")]
    total = len(pngs)
    if not total:
        print("No PNG files found.")
        return 0

    chunk_size = max(100, total // (args.workers * 4))
    chunks = [pngs[i : i + chunk_size] for i in range(0, total, chunk_size)]
    print(f"Optimizing {total} PNGs across {args.workers} workers ({len(chunks)} chunks)...", flush=True)

    orig_sum = 0
    new_sum = 0
    changed_sum = 0
    err_sum = 0
    with ProcessPoolExecutor(max_workers=args.workers) as pool:
        for o, n, c, e in pool.map(_opt_chunk, chunks):
            orig_sum += o
            new_sum += n
            changed_sum += c
            err_sum += e

    dt = time.time() - t0
    pct = (100.0 * new_sum / orig_sum) if orig_sum else 100.0
    print(
        f"Done in {dt:.1f}s | {total} files ({changed_sum} optimized, {err_sum} errors) | "
        f"{orig_sum / (1024**2):.1f} MB -> {new_sum / (1024**2):.1f} MB ({pct:.1f}%)",
        flush=True,
    )
    return 0 if err_sum == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
