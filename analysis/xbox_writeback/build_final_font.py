#!/usr/bin/env python3
"""Build the final Simplified-Chinese font payload and patched XEX base image.

Layout: two 1024x1024 RGBA pages, 22x22 cells, 46x46 grid (capacity 4,232).
The code table is the ascending merge of the original 2,678 CP932 codes and
newly assigned unused CP932 codes for every translated character that was not
in the original table (the engine binary-searches it).  Glyph cells follow
that sorted code order.  For characters that occur in the translated text we
render KaiTi glyphs; original glyphs for characters not used by the
translation are preserved (resized 24 -> 22) so the built-in Japanese UI
remains readable.
"""

from __future__ import annotations

import json
import struct
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "analysis/text_inventory"))
sys.path.insert(0, str(ROOT / "analysis/xbox_writeback"))
sys.path.insert(0, str(ROOT / "analysis/vendor"))

import numpy as np
from PIL import Image, ImageDraw, ImageFont
from fontTools.ttLib import TTFont

from smu2lib import BnsArchive, entry_payload
from text_codec import BASE_XEX_FILE, build_codec

OUT = ROOT / "analysis/xbox_writeback/final_font"
FONT_PATH = "C:/Windows/Fonts/msyhbd.ttc"
FALLBACK_FONT_PATH = "C:/Windows/Fonts/simsun.ttc"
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


def render_cjk(ch: str, cache: dict[str, tuple[np.ndarray, int]], font_path: str = FONT_PATH) -> tuple[np.ndarray, int]:
    if ch in cache:
        return cache[ch]
    size = CELL
    font = ImageFont.truetype(font_path, size)
    im = Image.new("L", (CELL, CELL), 0)
    ImageDraw.Draw(im).text((CELL / 2, CELL / 2), ch, font=font, fill=255, anchor="mm")
    mask = np.asarray(im, dtype=np.uint8)
    cache[ch] = (mask, size)
    return cache[ch]


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    codec = build_codec()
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
    yahei_cmap = set(TTFont(FONT_PATH, fontNumber=0).getBestCmap().keys())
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
    rendered_yahei = 0
    fallback_rendered = 0
    missing_glyphs: list[str] = []
    original_set = set(codec.original_codes)
    original_index = {code: i for i, code in enumerate(codec.original_codes)}
    for i, code in enumerate(codec.all_codes):
        ch = codec.code_to_char[code]
        if ord(ch) in yahei_cmap:
            mask, size = render_cjk(ch, render_cache)
            sizes[size] += 1
            rendered_yahei += 1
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
            mask, size = render_cjk(ch, fallback_cache, FALLBACK_FONT_PATH)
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
        raise ValueError(f"glyphs missing from unified/fallback fonts: {missing_glyphs[:40]}")

    font_out = bytearray(font_orig[:0x20])
    for page in new_pages:
        font_out += page_header + page.tobytes()
    if len(font_out) != FINAL_FONT_SIZE:
        raise ValueError(f"unexpected new font size {len(font_out):#x}")
    (OUT / "entry17_font22_cn.bin").write_bytes(font_out)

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

    # Preview the generated atlas with real translated lines.  Cells are
    # extracted from the assembled pages; R is the glyph mask.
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
    # Atlas overview (page 0 and page 1 side by side, quarter scale).
    atlas = Image.new("RGB", (1024 + 1024, 1024), (0, 0, 0))
    for pi, page in enumerate(new_pages):
        rgb = np.zeros((PAGE_H, PAGE_W, 3), dtype=np.uint8)
        rgb[:, :, 0] = rgb[:, :, 1] = rgb[:, :, 2] = page[:, :, 0]
        atlas.paste(Image.fromarray(rgb).resize((1024, 1024), Image.Resampling.LANCZOS), (pi * 1024, 0))
    atlas.resize((1024, 512), Image.Resampling.LANCZOS).save(OUT / "font_atlas_preview.png")

    stats = {
        "original_codes": len(codec.original_codes),
        "active_nonascii": len(codec.active_chars),
        "active_kana": codec.active_kana,
        "new_chars": len(codec.new_chars),
        "union_codes": len(codec.all_codes),
        "capacity": 2 * GRID * GRID,
        "spare_cells": 2 * GRID * GRID - len(codec.all_codes),
        "font_size": len(font_out),
        "font_path": FONT_PATH,
        "cell": CELL,
        "grid": GRID,
        "font_sha256": __import__("hashlib").sha256(font_out).hexdigest(),
        "new_code_table_rva": hex(NEW_CODE_TABLE_RVA),
        "new_code_table_bytes": table_size,
        "rendered_yahei_bold": rendered_yahei,
        "fallback_rendered": fallback_rendered,
        "preserved_original": preserved,
        "preserved_original_chars": sorted(
            codec.code_to_char[c]
            for c in codec.all_codes
            if c in original_set and ord(codec.code_to_char[c]) not in yahei_cmap
        ),
        "render_size_distribution": dict(sizes),
        "descriptor_after": base[DESCRIPTOR : DESCRIPTOR + 0x20].hex(" "),
    }
    (OUT / "font_stats.json").write_text(
        json.dumps(stats, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print(json.dumps(stats, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
