#!/usr/bin/env python3
"""Build a 3-page test font and XEX from the verified original mapping.

This is an experiment: original code entries stay unchanged, while every
glyph is relocated with index -> page=i%3, cell=i//3.  The descriptor's
page-count byte is set to 3 so Xenia can tell us whether the runtime
actually honours a variable page count.
"""

from __future__ import annotations

import json
import struct
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "analysis/text_inventory"))
from smu2lib import BnsArchive, entry_payload

OUT = ROOT / "analysis/xbox_writeback/test_font3"
PAGE_W = PAGE_H = 1024
PAGE_SIZE = PAGE_W * PAGE_H * 4
FONT_DESCRIPTOR = 0x4F2510
PAGE_COUNT_OFFSET = 0x4F2528
CODE_TABLE = 0x4F2660
CODE_COUNT = 2678


def main() -> None:
    import numpy as np

    OUT.mkdir(parents=True, exist_ok=True)
    archive = BnsArchive(
        ROOT / "sources/xbox360_jpn_extracted/game/data/linkdata",
        "LINKDATA_BNS.IDX", "LINKDATA_BNS.LNK", ">",
    )
    font, _, _ = entry_payload(archive, 17)
    assert len(font) == 0x800030
    assert font[0x20:0x28] == font[0x400028:0x400030]
    page_header = font[0x20:0x28]
    old_pages = [
        np.frombuffer(font[0x28:0x28 + PAGE_SIZE], dtype=np.uint8).reshape(PAGE_H, PAGE_W, 4).copy(),
        np.frombuffer(font[0x400030:0x400030 + PAGE_SIZE], dtype=np.uint8).reshape(PAGE_H, PAGE_W, 4).copy(),
    ]
    new_pages = [
        np.empty((PAGE_H, PAGE_W, 4), dtype=np.uint8) for _ in range(3)
    ]
    for i in range(CODE_COUNT):
        old_page, old_cell = i % 2, i // 2
        old_row, old_col = divmod(old_cell, 42)
        glyph = old_pages[old_page][old_row * 24:(old_row + 1) * 24, old_col * 24:(old_col + 1) * 24]
        new_page, new_cell = i % 3, i // 3
        new_row, new_col = divmod(new_cell, 42)
        new_pages[new_page][new_row * 24:(new_row + 1) * 24, new_col * 24:(new_col + 1) * 24] = glyph
    # Fill untouched cells with the exact blank-cell RGBA used by the original.
    used = np.zeros((3, 42, 42), dtype=bool)
    for i in range(CODE_COUNT):
        used[i % 3, (i // 3) // 42, (i // 3) % 42] = True
    for page in range(3):
        for row in range(42):
            for col in range(42):
                if not used[page, row, col]:
                    new_pages[page][row * 24:(row + 1) * 24, col * 24:(col + 1) * 24] = np.array(
                        [0, 176, 176, 176], dtype=np.uint8
                    )
    header = bytearray(font[:0x20])
    struct.pack_into(">I", header, 0x08, 0x20 + 3 * (8 + PAGE_SIZE))
    struct.pack_into(">I", header, 0x10, 3)
    font3 = bytearray(header)
    for page in new_pages:
        font3 += page_header
        font3 += page.tobytes()
    assert len(font3) == 0x20 + 3 * (8 + PAGE_SIZE)
    (OUT / "entry17_3page.bin").write_bytes(font3)

    base = bytearray((ROOT / "analysis/xbox_writeback/default_basefile.bin").read_bytes())
    base[PAGE_COUNT_OFFSET] = 3
    (OUT / "basefile_pagecount3.bin").write_bytes(base)
    print(json.dumps({"font3_size": len(font3), "page_count_offset": hex(PAGE_COUNT_OFFSET), "pages": 3}))


if __name__ == "__main__":
    main()
