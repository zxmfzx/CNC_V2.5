#!/usr/bin/env python3
"""
Shared offline mod-building utilities for CNC_V2.5 incremental mods.

Provides:
- Binary Westwood CSF stringtable compiler (`write_csf`)
- 8-bit indexed PCX encoder (`write_pcx_8bit`) compliant with VERA20K's Ares
  non-Phobos PCX decoder (60x48 sidebars, 45x21 flags, RGB565 magenta transparent)
- SHP (TS/RA2) header, frame cameo converter & frame slicer (`read_shp_info`,
  `extract_shp_frame0_pcx`, `slice_shp_frames`)
- Palette (.pal 6-bit VGA) reader (`read_pal_rgb`)
"""

from __future__ import annotations

import struct
from pathlib import Path


def write_csf(path: Path, entries: dict[str, str], language: int = 0) -> None:
    """Write a Westwood RA2/YR binary .csf string table.

    VERA20K loads `stringtable00.csf`..`stringtable99.csf` (auto-assigned from
    each incremental mod's `strings.csf`) and merges all UTF-16LE labels.
    """
    items = list(entries.items())
    buf = bytearray()
    # Header: magic ' FSC' (0x43534620 LE -> b' FSC'), version=3, num_labels, num_strings, reserved=0, language
    buf += b" FSC"
    buf += struct.pack("<IIIII", 3, len(items), len(items), 0, language)

    for label, text in items:
        label_bytes = label.encode("ascii")
        buf += b" LBL"
        buf += struct.pack("<II", 1, len(label_bytes))
        buf += label_bytes

        # Value: ' RTS' (0x53545220 LE -> b' RTS'), char_count, bitwise-inverted UTF-16LE bytes
        utf16 = text.encode("utf-16-le")
        inv = bytes((~b) & 0xFF for b in utf16)
        buf += b" RTS"
        buf += struct.pack("<I", len(utf16) // 2)
        buf += inv

    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(bytes(buf))


def write_pcx_8bit(path: Path, width: int, height: int, indices: bytes, palette_rgb: bytes) -> None:
    """Write a standard 8-bit indexed 256-color PCX file (version 5, 1 plane).

    `indices` must have length `width * height`.
    `palette_rgb` must have length `768` (256 * 3, 8-bit 0..255 RGB).
    """
    assert len(indices) == width * height, f"expected {width * height} pixels, got {len(indices)}"
    assert len(palette_rgb) == 768, f"expected 768-byte palette, got {len(palette_rgb)}"

    # PCX requires even bytes_per_line
    bytes_per_line = width + (width & 1)
    header = struct.pack(
        "<BBBBHHHHHH48sBBHHHH54s",
        0x0A,               # manufacturer
        5,                  # version (256-color VGA palette at EOF)
        1,                  # RLE encoding
        8,                  # bits per pixel
        0, 0,               # xmin, ymin
        width - 1, height - 1,  # xmax, ymax
        72, 72,             # hdpi, vdpi
        bytes(48),          # EGA palette (unused)
        0,                  # reserved
        1,                  # nplanes = 1 (8-bit indexed)
        bytes_per_line,     # bytes per scanline
        1,                  # palette info (color)
        0, 0,               # screen size
        bytes(54),          # filler
    )
    assert len(header) == 128

    out = bytearray(header)
    for y in range(height):
        row = indices[y * width : (y + 1) * width]
        if bytes_per_line > width:
            row = row + b"\x00"
        i = 0
        n = len(row)
        while i < n:
            val = row[i]
            run = 1
            while i + run < n and row[i + run] == val and run < 63:
                run += 1
            if run > 1 or val >= 0xC0:
                out.append(0xC0 | run)
                out.append(val)
            else:
                out.append(val)
            i += run

    out.append(0x0C)  # VGA 256-color palette marker
    out += palette_rgb
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(bytes(out))


def make_cameo_pcx_from_image(
    src_path: Path | None,
    dst_path: Path,
    label_text: str,
    accent_rgb: tuple[int, int, int],
    target_size: tuple[int, int] = (60, 48),
    elite_star: bool = False,
) -> None:
    """Create a crisp 60x48 (or 45x21 flag) 8-bit indexed PCX icon.

    If `src_path` is a readable PNG/PCX/BMP (via PIL), crops/fits it cleanly to
    `target_size` and quantizes to 256 colors (avoiding magenta 255,0,255
    collision so nothing accidentally goes transparent).
    If `src_path` is None or unreadable, synthesizes a clean military badge cameo
    with border, gradient fill, and centered title text.
    """
    from PIL import Image, ImageDraw

    tw, th = target_size
    if src_path is not None and src_path.is_file():
        img = Image.open(src_path).convert("RGB")
        if img.size != (tw, th):
            # Center-crop aspect-matched (e.g. 64x48 TS cameo -> 60x48 RA2 cameo)
            sw, sh = img.size
            if sw >= tw and sh >= th and abs((sw / sh) - (tw / th)) < 0.25:
                # Slight crop for 64x48 -> 60x48 preserves crisp pixels
                if (sw, sh) == (64, 48) and (tw, th) == (60, 48):
                    img = img.crop((2, 0, 62, 48))
                else:
                    img = img.resize((tw, th), Image.Resampling.LANCZOS)
            else:
                img = img.resize((tw, th), Image.Resampling.LANCZOS)
    else:
        img = Image.new("RGB", (tw, th), (18, 22, 28))
        draw = ImageDraw.Draw(img)
        r, g, b = accent_rgb
        # Subtle metallic vertical gradient
        for y in range(th):
            t = y / max(th - 1, 1)
            cr = int(r * (0.28 + 0.35 * (1.0 - t)))
            cg = int(g * (0.28 + 0.35 * (1.0 - t)))
            cb = int(b * (0.28 + 0.35 * (1.0 - t)))
            draw.line([(0, y), (tw - 1, y)], fill=(cr, cg, cb))
        # Beveled military frame
        draw.rectangle([0, 0, tw - 1, th - 1], outline=(min(255, r + 40), min(255, g + 40), min(255, b + 40)))
        draw.rectangle([2, 2, tw - 3, th - 3], outline=(10, 12, 16))
        # Dark bottom banner for text
        if th >= 36:
            draw.rectangle([2, th - 14, tw - 3, th - 3], fill=(12, 14, 18))
            short = label_text[:9]
            draw.text((5, th - 13), short, fill=(240, 240, 220))
        else:
            # Flag emblem
            draw.polygon([(tw // 2, 3), (tw - 8, th // 2), (tw // 2, th - 4), (8, th // 2)], fill=(min(255, r + 70), min(255, g + 70), min(255, b + 70)))

    if elite_star and tw >= 40 and th >= 32:
        draw = ImageDraw.Draw(img)
        draw.rectangle([tw - 11, 2, tw - 3, 10], fill=(20, 20, 20), outline=(255, 220, 40))
        draw.polygon([(tw - 7, 3), (tw - 4, 9), (tw - 10, 9)], fill=(255, 230, 50))

    # Quantize to 255 colors + reserve index 255 as safe non-magenta color (never 255,0,255)
    quant = img.quantize(colors=255, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.FLOYDSTEINBERG)
    pal = list(quant.getpalette() or [0] * 768)
    if len(pal) < 768:
        pal.extend([0] * (768 - len(pal)))
    # Nudge any accidental RGB565-magenta entry (r>=248, g<=7, b>=248) so opaque pixels never go transparent
    for idx in range(256):
        pr, pg, pb = pal[idx * 3], pal[idx * 3 + 1], pal[idx * 3 + 2]
        if pr >= 248 and pg <= 7 and pb >= 248:
            pal[idx * 3 + 1] = 12
    write_pcx_8bit(dst_path, tw, th, quant.tobytes(), bytes(pal[:768]))


def read_pal_rgb(path: Path) -> bytes:
    """Read a 768-byte 6-bit VGA .pal file into 8-bit 0..255 RGB bytes."""
    raw = path.read_bytes()
    assert len(raw) >= 768, f"palette too small: {path}"
    out = bytearray(768)
    for i in range(768):
        out[i] = min(255, (raw[i] * 255) // 63)
    return bytes(out)


def read_shp_info(path: Path) -> dict:
    """Read basic TS/RA2 SHP header (width, height, frame_count)."""
    raw = path.read_bytes()
    if len(raw) < 8:
        return {"valid": False, "width": 0, "height": 0, "frames": 0}
    zero, width, height, frames = struct.unpack_from("<HHHH", raw, 0)
    return {
        "valid": zero == 0 and width > 0 and height > 0 and frames > 0,
        "width": width,
        "height": height,
        "frames": frames,
    }


def extract_shp_frame0_pcx(shp_path: Path, pal_path: Path, dst_pcx: Path, target_size: tuple[int, int] = (60, 48)) -> bool:
    """Decode frame 0 of an uncompressed or RLE-zero TS/RA2 SHP cameo and write 60x48 8-bit PCX."""
    raw = shp_path.read_bytes()
    if len(raw) < 8 + 24:
        return False
    zero, canvas_w, canvas_h, frames = struct.unpack_from("<HHHH", raw, 0)
    if zero != 0 or frames == 0 or canvas_w == 0 or canvas_h == 0:
        return False
    fx, fy, fw, fh, flags = struct.unpack_from("<HHHHI", raw, 8)
    offset = struct.unpack_from("<I", raw, 8 + 20)[0]
    if fw == 0 or fh == 0 or offset == 0 or offset >= len(raw):
        return False

    # Decode frame 0 into canvas
    canvas = bytearray(canvas_w * canvas_h)
    compressed = (flags & 0x02) != 0
    pos = offset
    if compressed:
        for row in range(fh):
            if pos + 2 > len(raw):
                return False
            row_len = struct.unpack_from("<H", raw, pos)[0]
            end = pos + row_len
            pos += 2
            x = 0
            while pos < end and pos < len(raw) and x < fw:
                b = raw[pos]
                pos += 1
                if b == 0:
                    if pos >= len(raw):
                        break
                    run = raw[pos]
                    pos += 1
                    x += run
                else:
                    if 0 <= fy + row < canvas_h and 0 <= fx + x < canvas_w:
                        canvas[(fy + row) * canvas_w + (fx + x)] = b
                    x += 1
            pos = end
    else:
        for row in range(fh):
            row_bytes = raw[pos : pos + fw]
            pos += fw
            if 0 <= fy + row < canvas_h:
                for col, b in enumerate(row_bytes):
                    if 0 <= fx + col < canvas_w:
                        canvas[(fy + row) * canvas_w + (fx + col)] = b

    pal_rgb = read_pal_rgb(pal_path)
    from PIL import Image
    rgb = bytearray(canvas_w * canvas_h * 3)
    for i, idx in enumerate(canvas):
        rgb[i * 3 : i * 3 + 3] = pal_rgb[idx * 3 : idx * 3 + 3]
    img = Image.frombytes("RGB", (canvas_w, canvas_h), bytes(rgb))
    tw, th = target_size
    if (canvas_w, canvas_h) == (64, 48) and (tw, th) == (60, 48):
        img = img.crop((2, 0, 62, 48))
    elif (canvas_w, canvas_h) != (tw, th):
        img = img.resize((tw, th), Image.Resampling.LANCZOS)

    quant = img.quantize(colors=255, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.FLOYDSTEINBERG)
    qpal = list(quant.getpalette() or [0] * 768)
    if len(qpal) < 768:
        qpal.extend([0] * (768 - len(qpal)))
    for idx in range(256):
        pr, pg, pb = qpal[idx * 3], qpal[idx * 3 + 1], qpal[idx * 3 + 2]
        if pr >= 248 and pg <= 7 and pb >= 248:
            qpal[idx * 3 + 1] = 12
    write_pcx_8bit(dst_pcx, tw, th, quant.tobytes(), bytes(qpal[:768]))
    return True


def slice_shp_frames(src_shp: Path, dst_shp: Path, frame_indices: list[int]) -> bool:
    """Slice selected frame indices from a TS/RA2 SHP into a new valid SHP.

    Preserves exact canvas size, frame sub-rects, compression flags, and pixel
    payloads byte-for-byte. Used to convert Shattered Paradise's combined
    building/vehicle SHPs into standard RA2/YR `[idle, damaged, shadow...]` and
    `*mk.shp` buildup SHPs.
    """
    raw = src_shp.read_bytes()
    if len(raw) < 8:
        return False
    zero, canvas_w, canvas_h, total_frames = struct.unpack_from("<HHHH", raw, 0)
    if zero != 0 or total_frames == 0:
        return False

    headers = []
    for i in range(total_frames):
        off = 8 + i * 24
        if off + 24 > len(raw):
            return False
        hdr = raw[off : off + 24]
        fx, fy, fw, fh, flags = struct.unpack_from("<HHHHI", hdr, 0)
        data_off = struct.unpack_from("<I", hdr, 20)[0]
        headers.append((hdr, fx, fy, fw, fh, flags, data_off))

    # Determine each frame's payload length by sorting non-zero offsets
    nonzero_offsets = sorted({h[6] for h in headers if h[6] > 0})
    next_off_map = {}
    for idx, off in enumerate(nonzero_offsets):
        next_off_map[off] = nonzero_offsets[idx + 1] if idx + 1 < len(nonzero_offsets) else len(raw)

    new_count = len(frame_indices)
    out_header = bytearray(struct.pack("<HHHH", 0, canvas_w, canvas_h, new_count))
    table_end = 8 + new_count * 24
    new_table = bytearray()
    new_payload = bytearray()

    for fi in frame_indices:
        if fi < 0 or fi >= total_frames:
            # Emit empty/blank frame header (offset=0)
            new_table += bytes(24)
            continue
        hdr, fx, fy, fw, fh, flags, data_off = headers[fi]
        if data_off == 0 or fw == 0 or fh == 0:
            new_table += hdr[:20] + struct.pack("<I", 0)
        else:
            end_off = next_off_map.get(data_off, len(raw))
            payload = raw[data_off:end_off]
            new_off = table_end + len(new_payload)
            new_table += hdr[:20] + struct.pack("<I", new_off)
            new_payload += payload

    dst_shp.parent.mkdir(parents=True, exist_ok=True)
    dst_shp.write_bytes(bytes(out_header) + bytes(new_table) + bytes(new_payload))
    return True
