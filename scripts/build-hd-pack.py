#!/usr/bin/env python3
r"""
Batch-build CNC_V2.5 2x HD Art Pack (and 4x HD Sidebar) from VERA20K HD dump folders
using Real-ESRGAN NCNN Vulkan (AMD / NVIDIA / Intel GPU).

Usage:
  1. Run:  .\scripts\run-hd-dump.ps1
     (play or load maps of each theater; missing frames are dumped into assets/hd_dump/)
  2. Run:  python .\scripts\build-hd-pack.py
     (upscales only new/missing hashes into dist/CNC_V2.5/Mods/CNC_HD/hd_art/pack/)
"""

import argparse
from concurrent.futures import ThreadPoolExecutor
import os
import shutil
import struct
import subprocess
import sys
import tempfile
import time
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_DUMP = ROOT / "assets" / "hd_dump"
DEFAULT_PACK = ROOT / "dist" / "CNC_V2.5" / "Mods" / "CNC_HD" / "hd_art" / "pack"
DEFAULT_REALESRGAN = ROOT / "tools" / "realesrgan" / "realesrgan-ncnn-vulkan.exe"

PAD = 8  # Padding pixels around sprites/tiles before AI upscaling to avoid edge artifacts


def load_reference_palette(pal_path: Path) -> np.ndarray:
    raw = pal_path.read_bytes()
    if len(raw) < 768:
        raise ValueError(f"reference.pal too small ({len(raw)} bytes): {pal_path}")
    pal = np.zeros((256, 4), dtype=np.uint8)
    for i in range(256):
        r, g, b = raw[i * 3 : i * 3 + 3]
        pal[i, 0] = min(255, (r * 255) // 63)
        pal[i, 1] = min(255, (g * 255) // 63)
        pal[i, 2] = min(255, (b * 255) // 63)
        pal[i, 3] = 0 if i == 0 else 255
    return pal


def dilate_rgb_into_transparent(rgba: np.ndarray, iterations: int = 8) -> np.ndarray:
    """Fill transparent pixels with nearest opaque neighbor RGB to prevent dark halos during upscaling."""
    rgb = rgba[:, :, :3].copy()
    mask = rgba[:, :, 3] > 0
    if mask.all() or not mask.any():
        return rgb
    for _ in range(iterations):
        if mask.all():
            break
        acc = np.zeros((rgb.shape[0], rgb.shape[1], 3), dtype=np.int32)
        cnt = np.zeros((rgb.shape[0], rgb.shape[1]), dtype=np.int32)
        for dy, dx in ((-1, 0), (1, 0), (0, -1), (0, 1)):
            sy0 = max(0, -dy)
            sy1 = rgb.shape[0] - max(0, dy)
            sx0 = max(0, -dx)
            sx1 = rgb.shape[1] - max(0, dx)
            ty0 = max(0, dy)
            ty1 = rgb.shape[0] - max(0, -dy)
            tx0 = max(0, dx)
            tx1 = rgb.shape[1] - max(0, -dx)
            src_m = mask[sy0:sy1, sx0:sx1]
            acc[ty0:ty1, tx0:tx1][src_m] += rgb[sy0:sy1, sx0:sx1][src_m]
            cnt[ty0:ty1, tx0:tx1][src_m] += 1
        fill = (~mask) & (cnt > 0)
        if not fill.any():
            break
        rgb[fill] = (acc[fill] // cnt[fill, None]).astype(np.uint8)
        mask[fill] = True
    return rgb


def pad_isometric_tile(rgba: np.ndarray, pad: int) -> np.ndarray:
    """Pad a 60x30 (or similar) isometric diamond tile with shifted tiled copies to avoid seams."""
    h, w = rgba.shape[:2]
    canvas = np.zeros((h + 2 * pad, w + 2 * pad, 4), dtype=np.uint8)
    # Place shifted copies on the isometric diamond lattice (dx = ±w/2, dy = ±h/2)
    hx = max(1, w // 2)
    hy = max(1, h // 2)
    offsets = [
        (-w, 0), (w, 0), (0, -h), (0, h),
        (-hx, -hy), (hx, -hy), (-hx, hy), (hx, hy),
        (0, 0),
    ]
    for ox, oy in offsets:
        y0 = pad + oy
        x0 = pad + ox
        cy0 = max(0, y0)
        cx0 = max(0, x0)
        cy1 = min(canvas.shape[0], y0 + h)
        cx1 = min(canvas.shape[1], x0 + w)
        if cy1 <= cy0 or cx1 <= cx0:
            continue
        sy0 = cy0 - y0
        sx0 = cx0 - x0
        patch = rgba[sy0 : sy0 + (cy1 - cy0), sx0 : sx0 + (cx1 - cx0)]
        opaque = patch[:, :, 3] > 0
        canvas[cy0:cy1, cx0:cx1][opaque] = patch[opaque]
    return dilate_rgb_into_transparent(canvas, iterations=pad + 2)


def pad_edge_rgb(rgba: np.ndarray, pad: int) -> np.ndarray:
    filled = dilate_rgb_into_transparent(rgba, iterations=pad + 2)
    return np.pad(filled, ((pad, pad), (pad, pad), (0, 0)), mode="edge")


def read_idx(path: Path, palette: np.ndarray) -> np.ndarray:
    raw = path.read_bytes()
    w, h = struct.unpack_from("<HH", raw, 0)
    indices = np.frombuffer(raw, dtype=np.uint8, offset=4, count=w * h).reshape((h, w))
    return palette[indices]


def read_rgba(path: Path) -> np.ndarray:
    raw = path.read_bytes()
    w, h = struct.unpack_from("<HH", raw, 0)
    return np.frombuffer(raw, dtype=np.uint8, offset=4, count=w * h * 4).reshape((h, w, 4))


def run_realesrgan(exe: Path, in_dir: Path, out_dir: Path, scale: int, model: str, gpu_id: str | None):
    cmd = [
        str(exe),
        "-i", str(in_dir),
        "-o", str(out_dir),
        "-n", model,
        "-s", str(scale),
        "-f", "png",
        "-j", "4:4:4",
    ]
    if gpu_id is not None:
        cmd.extend(["-g", gpu_id])
    res = subprocess.run(cmd, cwd=exe.parent, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, text=True)
    if res.returncode != 0:
        raise RuntimeError(f"realesrgan-ncnn-vulkan failed with code {res.returncode}: {res.stderr.strip()}")


def _prepare_one(args_tuple):
    idx, src, dst, kind, palette, in_dir = args_tuple
    name = f"{idx:06d}.png"
    if kind == "idx":
        rgba = read_idx(src, palette)
        padded_rgb = pad_edge_rgb(rgba, PAD)
    elif kind == "tile":
        rgba = read_rgba(src)
        padded_rgb = pad_isometric_tile(rgba, PAD)
    elif kind in ("srgba", "sidebar"):
        rgba = read_rgba(src)
        padded_rgb = pad_edge_rgb(rgba, PAD)
    else:
        return None
    h, w = rgba.shape[:2]
    Image.fromarray(padded_rgb, mode="RGB").save(in_dir / name, compress_level=1)
    return (name, dst, rgba[:, :, 3].copy(), w, h)


def _save_one(args_tuple):
    name, dst, alpha_1x, w, h, out_dir, scale = args_tuple
    up_path = out_dir / name
    if not up_path.exists():
        return 0
    up_img = Image.open(up_path).convert("RGB")
    crop_box = (PAD * scale, PAD * scale, (PAD + w) * scale, (PAD + h) * scale)
    cropped = up_img.crop(crop_box)
    alpha_up = Image.fromarray(alpha_1x, mode="L").resize(
        (w * scale, h * scale), Image.Resampling.NEAREST
    )
    out_rgba = cropped.convert("RGBA")
    out_rgba.putalpha(alpha_up)
    out_rgba.save(dst, compress_level=1)
    return 1


def upscale_batch(
    items: list[tuple[Path, Path, str]],
    palette: np.ndarray,
    exe: Path,
    scale: int,
    model: str,
    gpu_id: str | None,
    label: str,
    batch_size: int = 1000,
):
    pending = [(src, dst, kind) for (src, dst, kind) in items if not dst.exists()]
    if not pending:
        print(f"[{label}] 0 new files to upscale (all {len(items)} already in pack).", flush=True)
        return 0

    for _, dst, _ in pending[:1]:
        dst.parent.mkdir(parents=True, exist_ok=True)

    total_pending = len(pending)
    print(f"[{label}] Upscaling {total_pending} files at {scale}x using {model} (chunks of {batch_size})...", flush=True)
    written_total = 0
    t_start = time.monotonic()
    workers = min(8, os.cpu_count() or 4)

    for offset in range(0, total_pending, batch_size):
        chunk = pending[offset : offset + batch_size]
        with tempfile.TemporaryDirectory(prefix=f"cnc_hd_{label}_") as tmp:
            in_dir = Path(tmp) / "in"
            out_dir = Path(tmp) / "out"
            in_dir.mkdir()
            out_dir.mkdir()

            prep_args = [
                (i, src, dst, kind, palette, in_dir)
                for i, (src, dst, kind) in enumerate(chunk)
            ]
            with ThreadPoolExecutor(max_workers=workers) as pool:
                meta = [m for m in pool.map(_prepare_one, prep_args) if m is not None]

            run_realesrgan(exe, in_dir, out_dir, scale, model, gpu_id)

            save_args = [
                (name, dst, alpha_1x, w, h, out_dir, scale)
                for (name, dst, alpha_1x, w, h) in meta
            ]
            with ThreadPoolExecutor(max_workers=workers) as pool:
                chunk_written = sum(pool.map(_save_one, save_args))

            written_total += chunk_written
            elapsed = time.monotonic() - t_start
            rate = written_total / max(0.1, elapsed)
            remaining = (total_pending - written_total) / max(0.1, rate)
            print(
                f"  [{label}] {written_total}/{total_pending} ({written_total * 100 // total_pending}%) "
                f"- {rate:.1f} img/s, elapsed {elapsed:.0f}s, ETA {remaining:.0f}s",
                flush=True,
            )

    print(f"[{label}] Done: wrote {written_total} upscaled PNGs in {time.monotonic() - t_start:.1f}s.", flush=True)
    return written_total


def main():
    parser = argparse.ArgumentParser(description="Build VERA20K HD Art Pack from dumped frames.")
    parser.add_argument("--dump-dir", type=Path, default=DEFAULT_DUMP)
    parser.add_argument("--pack-dir", type=Path, default=DEFAULT_PACK)
    parser.add_argument("--realesrgan", type=Path, default=DEFAULT_REALESRGAN)
    parser.add_argument("--model-2x", default="realesr-animevideov3")
    parser.add_argument("--model-4x", default="realesrgan-x4plus-anime")
    parser.add_argument("--gpu-id", default="0", help="Vulkan GPU index (default: 0 = RX 7700 XT)")
    parser.add_argument("--batch-size", type=int, default=1000, help="Images per GPU chunk")
    parser.add_argument("--only", choices=["all", "terrain", "shp", "sidebar"], default="all")
    args = parser.parse_args()

    if not args.realesrgan.exists():
        print(f"ERROR: realesrgan-ncnn-vulkan.exe not found at {args.realesrgan}", file=sys.stderr)
        sys.exit(1)

    pal_path = args.pack_dir / "reference.pal"
    if not pal_path.exists():
        print(f"ERROR: reference.pal not found at {pal_path}", file=sys.stderr)
        sys.exit(1)
    palette = load_reference_palette(pal_path)

    total = 0

    # 1. Terrain tiles & overlays/trees (2x)
    terrain_dir = args.dump_dir / "terrain"
    if args.only in ("all", "terrain") and terrain_dir.is_dir():
        t_items = [
            (p, args.pack_dir / "terrain" / f"{p.stem}.png", "tile")
            for p in sorted(terrain_dir.glob("*.rgba"))
        ] + [
            (p, args.pack_dir / "terrain" / f"{p.stem}.png", "srgba")
            for p in sorted(terrain_dir.glob("*.srgba"))
        ]
        total += upscale_batch(t_items, palette, args.realesrgan, 2, args.model_2x, args.gpu_id, "terrain-2x", args.batch_size)

    # 2. SHP frames (2x)
    shp_dir = args.dump_dir / "shp"
    if args.only in ("all", "shp") and shp_dir.is_dir():
        shp_items = [
            (p, args.pack_dir / f"{p.stem}.png", "idx")
            for p in sorted(shp_dir.glob("*.idx"))
        ]
        total += upscale_batch(shp_items, palette, args.realesrgan, 2, args.model_2x, args.gpu_id, "shp-2x", args.batch_size)

    # 3. Sidebar pieces & cameos (4x)
    sidebar_dir = args.dump_dir / "sidebar"
    if args.only in ("all", "sidebar") and sidebar_dir.is_dir():
        s_items = [
            (p, args.pack_dir / "sidebar" / f"{p.stem}.png", "sidebar")
            for p in sorted(sidebar_dir.glob("*.rgba"))
        ]
        total += upscale_batch(s_items, palette, args.realesrgan, 4, args.model_4x, args.gpu_id, "sidebar-4x", args.batch_size)

    print(f"Done! Total new HD frames added: {total}", flush=True)
    print(f"HD pack directory: {args.pack_dir}", flush=True)


if __name__ == "__main__":
    main()
