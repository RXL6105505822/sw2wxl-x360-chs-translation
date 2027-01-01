#!/usr/bin/env python3
"""Build the v5 Simplified-Chinese font (DengXian Regular) and base XEX image.

This is a v5-specific derivative of analysis/xbox_writeback/build_final_font.py.
It does not modify any v4 artifact.

Font changes vs v4:
  * primary font: C:/Windows/Fonts/Deng.ttf (DengXian Regular / 等线)
  * render size: 21 px (v4: Microsoft YaHei Bold 22 px)
  * same 22x22 cells, 46x46 grid, two 1024x1024 pages, same 4,089-code table

Why 21 px: at 22 px DengXian has 85 glyphs whose ink extends above the 22px
cell (and 2,531 YaHei Bold glyphs overflowed down/up in v4).  At 21 px all
primary glyphs fit inside the cell with no clipping, and the lighter weight
matches the user's request for a smaller, less bold font.

Outputs are written under analysis/xbox_writeback/v5/final_font/.
"""

from __future__ import annotations

import hashlib
import json
import struct
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
WB = HERE.parent
sys.path.insert(0, str(ROOT / "analysis/text_inventory"))
sys.path.insert(0, str(WB))
sys.path.insert(0, str(ROOT / "analysis/vendor"))

import numpy as np  # noqa: E402
from PIL import Image, ImageDraw, ImageFont  # noqa: E402
from fontTools.ttLib import TTFont  # noqa: E402

from smu2lib import BnsArchive, entry_payload  # noqa: E402
from text_codec import BASE_XEX_FILE, build_codec  # noqa: E402

OUT = HERE / "final_font"
FONT_PATH = "C:/Windows/Fonts/Deng.ttf"
FONT_FAMILY = "DengXian Regular (等线)"
FONT_SIZE = 21
FALLBACK_FONT_PATH = "C:/Windows/Fonts/simsun.ttc"
V5_OVERLAY = HERE / "xex_overlay_translations_v5.json"
PAGE_W = PAGE_H = 1024
PAGE_BYTES = PAGE_W * PAGE_H * 4
CELL = 0
GRID = 0
FINAL_FONT_SIZE = 0x800030
BG = 176
NEW_CODE_TABLE_RVA = 0x4D2000
DESCRIPTOR = 0x4F2510


def load_original_font() -> tuple[bytes, np.ndarray, np.ndarray]:
    archive = BnsArchive(
        ROOT / "sources/xbox360_jpn_extracted/game/data/linkdata",
        "LINKDATA_BNS.IDX",
        "LINKDATA_BNS.LNK",
        ">",
    )
    font, _, _ = entry_payload(archive, 17)
    if len(font) != FINAL_FONT_SIZE:
        raise ValueError(f"unexpected original font size {len(font):#x}")
    pages = [
        np.frombuffer(font[0x28 : 0x28 + PAGE_BYTES], dtype=np.uint8)
        .reshape(PAGE_H, PAGE_W, 4)
        .copy(),
        np.frombuffer(font[0x400030 : 0x400030 + PAGE_BYTES], dtype=np.uint8)
        .reshape(PAGE_H, PAGE_W, 4)
        .copy(),
    ]
    return font, pages[0], pages[1]


def render_cjk(
    ch: str,
    cache: dict[str, tuple[np.ndarray, int]],
    font_path: str = FONT_PATH,
    size: int = FONT_SIZE,
) -> tuple[np.ndarray, int]:
    if ch in cache:
        return cache[ch]
    font = ImageFont.truetype(font_path, size)
    im = Image.new("L", (CELL, CELL), 0)
    ImageDraw.Draw(im).text((CELL / 2, CELL / 2), ch, font=font, fill=255, anchor="mm")
    mask = np.asarray(im, dtype=np.uint8)
    cache[ch] = (mask, size)
    return cache[ch]


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    codec = build_codec(xex_overlay=V5_OVERLAY)
    v4_codec = build_codec()
    if codec.all_codes != v4_codec.all_codes or codec.char_to_code != v4_codec.char_to_code:
        raise SystemExit(
            "v5 code table differs from v4; BNS text would need re-encoding. Refusing to continue."
        )
    global CELL, GRID
    n_codes = len(codec.all_codes)
    if n_codes <= 2 * 46 * 46:
        CELL, GRID = 22, 46
    elif n_codes <= 2 * 48 * 48:
        CELL, GRID = 21, 48
    elif n_codes <= 2 * 51 * 51:
        CELL, GRID = 20, 51
    else:
        raise ValueError(f"{n_codes} codes exceed two-page capacity")

    primary_tt = TTFont(FONT_PATH)
    primary_cmap = set(primary_tt.getBestCmap().keys())
    fallback_cmap = set(TTFont(FALLBACK_FONT_PATH, fontNumber=0).getBestCmap().keys())
    font_orig, old_p0, old_p1 = load_original_font()
    old_pages = [old_p0, old_p1]
    page_header = font_orig[0x20:0x28]
    new_pages = []
    for _ in range(2):
        arr = np.full((PAGE_H, PAGE_W, 4), BG, dtype=np.uint8)
        arr[:, :, 0] = 0
        new_pages.append(arr)

    render_cache: dict[str, tuple[np.ndarray, int]] = {}
    fallback_cache: dict[str, tuple[np.ndarray, int]] = {}
    sizes = Counter()
    preserved = 0
    rendered_primary = 0
    fallback_rendered = 0
    missing_glyphs: list[str] = []
    outside_cell: list[dict] = []
    all_primary_outside: list[dict] = []
    original_set = set(codec.original_codes)
    original_index = {code: i for i, code in enumerate(codec.original_codes)}

    # Large-canvas pass: verify that no ACTIVE text glyph ink leaves the
    # 22x22 cell that the engine actually samples.  This directly catches the
    # bottom clipping present in v4.  Separately record overflow among all
    # 4,042 primary glyphs (including legacy/currently unused characters) for
    # an honest report.
    fit_font = ImageFont.truetype(FONT_PATH, FONT_SIZE)
    for ch in sorted(codec.active_chars):
        if ord(ch) not in primary_cmap:
            continue
        im = Image.new("L", (44, 44), 0)
        ImageDraw.Draw(im).text((22, 22), ch, font=fit_font, fill=255, anchor="mm")
        a = np.asarray(im)
        ys, xs = np.where(a > 0)
        if not len(ys):
            continue
        top = int(ys.min()) - 11
        bottom = int(ys.max()) - 11
        left = int(xs.min()) - 11
        right = int(xs.max()) - 11
        if top < 0 or bottom > CELL - 1 or left < 0 or right > CELL - 1:
            outside_cell.append(
                {"char": ch, "top": top, "bottom": bottom, "left": left, "right": right}
            )
    for code in codec.all_codes:
        ch = codec.code_to_char[code]
        if ord(ch) not in primary_cmap:
            continue
        im = Image.new("L", (44, 44), 0)
        ImageDraw.Draw(im).text((22, 22), ch, font=fit_font, fill=255, anchor="mm")
        a = np.asarray(im)
        ys, xs = np.where(a > 0)
        if not len(ys):
            continue
        top = int(ys.min()) - 11
        bottom = int(ys.max()) - 11
        left = int(xs.min()) - 11
        right = int(xs.max()) - 11
        if top < 0 or bottom > CELL - 1 or left < 0 or right > CELL - 1:
            all_primary_outside.append(
                {
                    "char": ch,
                    "active": ch in codec.active_chars,
                    "top": top,
                    "bottom": bottom,
                    "left": left,
                    "right": right,
                }
            )

    for i, code in enumerate(codec.all_codes):
        ch = codec.code_to_char[code]
        if ord(ch) in primary_cmap:
            mask, size = render_cjk(ch, render_cache)
            sizes[size] += 1
            rendered_primary += 1
        elif code in original_set:
            oi = original_index[code]
            old_page = oi % 2
            old_cell = oi // 2
            old_row, old_col = divmod(old_cell, 42)
            alpha = old_pages[old_page][
                old_row * 24 : (old_row + 1) * 24, old_col * 24 : (old_col + 1) * 24, 0
            ]
            mask = np.asarray(
                Image.fromarray(alpha).resize((CELL, CELL), Image.Resampling.LANCZOS),
                dtype=np.uint8,
            )
            preserved += 1
        elif ord(ch) in fallback_cmap:
            mask, size = render_cjk(ch, fallback_cache, FALLBACK_FONT_PATH, FONT_SIZE)
            sizes[size] += 1
            fallback_rendered += 1
        else:
            missing_glyphs.append(ch)
            mask = np.zeros((CELL, CELL), dtype=np.uint8)
        page, cell = i % 2, i // 2
        row, col = divmod(cell, GRID)
        if row >= GRID or col >= GRID:
            raise ValueError(f"cell overflow for index {i}")
        new_pages[page][
            row * CELL : (row + 1) * CELL, col * CELL : (col + 1) * CELL, 0
        ] = mask

    if missing_glyphs:
        raise ValueError(f"glyphs missing from primary/fallback fonts: {missing_glyphs[:40]}")
    if outside_cell:
        # Fail closed: the requested font must not reproduce v4's clipping.
        raise ValueError(
            f"{len(outside_cell)} primary glyphs leave the {CELL}x{CELL} cell: {outside_cell[:10]}"
        )

    font_out = bytearray(font_orig[:0x20])
    for page in new_pages:
        font_out += page_header + page.tobytes()
    if len(font_out) != FINAL_FONT_SIZE:
        raise ValueError(f"unexpected new font size {len(font_out):#x}")
    font_out_path = OUT / "entry17_font_v5.bin"
    font_out_path.write_bytes(font_out)

    base = bytearray(BASE_XEX_FILE.read_bytes())
    table_size = 2 * len(codec.all_codes)
    if any(base[NEW_CODE_TABLE_RVA : NEW_CODE_TABLE_RVA + table_size]):
        raise ValueError("new code table area is not zero-filled")
    if NEW_CODE_TABLE_RVA + table_size > 0x4E0000:
        raise ValueError("new code table does not fit in the gap before .data")
    struct.pack_into(f">{len(codec.all_codes)}H", base, NEW_CODE_TABLE_RVA, *codec.all_codes)
    struct.pack_into(">I", base, DESCRIPTOR + 0x00, 0x82000000 + NEW_CODE_TABLE_RVA)
    struct.pack_into(">I", base, DESCRIPTOR + 0x04, len(codec.all_codes))
    struct.pack_into(">HH", base, DESCRIPTOR + 0x10, CELL, CELL)  # 0x4F2520
    struct.pack_into(">HH", base, DESCRIPTOR + 0x14, GRID, GRID)  # 0x4F2524
    if base[DESCRIPTOR + 0x18] != 2:
        raise ValueError("unexpected page count")
    (OUT / "basefile_cn.bin").write_bytes(base)

    (OUT / "char_code_map.json").write_text(
        json.dumps(
            {
                "original_codes": codec.original_codes,
                "new_chars": codec.new_chars,
                "new_codes": codec.new_codes,
                "new_code_table_rva": NEW_CODE_TABLE_RVA,
                "cell": CELL,
                "grid": GRID,
                "capacity": 2 * GRID * GRID,
            },
            ensure_ascii=False,
            indent=1,
        ),
        encoding="utf-8",
    )

    # Preview the generated atlas with real translated lines.
    samples = [
        "战国无双猛将传",
        "真田幸村、战场参上！",
        "天下闻名的倾奇者，前田庆次！",
        "京郊外　清晨",
        "败走！击破敌将！委托失败…",
        "阿市大人，您已做好觉悟了吧…",
    ]
    scale = 2
    cw = CELL * scale
    im = Image.new("RGB", (max(len(s) for s in samples) * cw + 24, len(samples) * (cw + 10) + 16), (0, 0, 0))
    dr = ImageDraw.Draw(im)
    for li, line in enumerate(samples):
        y = 10 + li * (cw + 10)
        for ci, ch in enumerate(line):
            if ord(ch) < 128:
                continue
            code = codec.char_to_code[ch]
            idx = codec.all_codes.index(code)
            page, cell = idx % 2, idx // 2
            row, col = divmod(cell, GRID)
            mask = new_pages[page][
                row * CELL : (row + 1) * CELL, col * CELL : (col + 1) * CELL, 0
            ]
            glyph = Image.fromarray(mask).resize((cw, cw), Image.Resampling.NEAREST).convert("RGB")
            im.paste(glyph, (12 + ci * cw, y))
    im.save(OUT / "font_sample_preview.png")

    atlas = Image.new("RGB", (1024 + 1024, 1024), (0, 0, 0))
    for pi, page in enumerate(new_pages):
        rgb = np.zeros((PAGE_H, PAGE_W, 3), dtype=np.uint8)
        rgb[:, :, 0] = rgb[:, :, 1] = rgb[:, :, 2] = page[:, :, 0]
        atlas.paste(Image.fromarray(rgb).resize((1024, 1024), Image.Resampling.LANCZOS), (pi * 1024, 0))
    atlas.resize((1024, 512), Image.Resampling.LANCZOS).save(OUT / "font_atlas_preview.png")

    stats = {
        "version": "v5",
        "font_path": FONT_PATH,
        "font_family": FONT_FAMILY,
        "font_size": FONT_SIZE,
        "original_codes": len(codec.original_codes),
        "active_nonascii": len(codec.active_chars),
        "active_kana": codec.active_kana,
        "new_chars": len(codec.new_chars),
        "union_codes": len(codec.all_codes),
        "capacity": 2 * GRID * GRID,
        "spare_cells": 2 * GRID * GRID - len(codec.all_codes),
        "font_size_bytes": len(font_out),
        "font_sha256": hashlib.sha256(font_out).hexdigest(),
        "cell": CELL,
        "grid": GRID,
        "new_code_table_rva": hex(NEW_CODE_TABLE_RVA),
        "new_code_table_bytes": table_size,
        "rendered_primary": rendered_primary,
        "fallback_rendered": fallback_rendered,
        "preserved_original": preserved,
        "preserved_original_chars": sorted(
            codec.code_to_char[c]
            for c in codec.all_codes
            if c in original_set and ord(codec.code_to_char[c]) not in primary_cmap
        ),
        "render_size_distribution": dict(sizes),
        "active_ink_outside_cell": len(outside_cell),
        "active_ink_outside_examples": outside_cell[:10],
        "primary_ink_outside_cell": len(all_primary_outside),
        "primary_ink_outside_examples": all_primary_outside[:20],
        "code_table_identical_to_v4": True,
        "descriptor_after": base[DESCRIPTOR : DESCRIPTOR + 0x20].hex(" "),
        "v5_overlay_sha256": hashlib.sha256(V5_OVERLAY.read_bytes()).hexdigest(),
    }
    (OUT / "font_stats.json").write_text(
        json.dumps(stats, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    print(json.dumps(stats, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
