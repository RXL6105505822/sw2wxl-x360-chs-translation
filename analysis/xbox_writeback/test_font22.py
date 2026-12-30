#!/usr/bin/env python3
"""Experiment: keep two 1024x1024 pages but use 22x22 cells / 46x46 grid.

This checks whether the runtime honours the font descriptor's cell and grid
dims.  If it does, two pages provide 4,232 cells, enough for all original
glyphs plus all Simplified Chinese glyphs without a third page.
"""

from __future__ import annotations

import json
import struct
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "analysis/text_inventory"))
from smu2lib import BnsArchive, entry_payload

OUT = ROOT / "analysis/xbox_writeback/test_font22"
PAGE_SIZE = 1024 * 1024 * 4
CODE_COUNT = 2678
CELL_SIZE = 22
GRID = 46


def main() -> None:
    import numpy as np
    from PIL import Image

    OUT.mkdir(parents=True, exist_ok=True)
    archive = BnsArchive(
        ROOT / "sources/xbox360_jpn_extracted/game/data/linkdata",
        "LINKDATA_BNS.IDX", "LINKDATA_BNS.LNK", ">",
    )
    font, _, _ = entry_payload(archive, 17)
    assert len(font) == 0x800030
    page_header = font[0x20:0x28]
    old_pages = [
        np.frombuffer(font[0x28:0x28 + PAGE_SIZE], dtype=np.uint8).reshape(1024, 1024, 4),
        np.frombuffer(font[0x400030:0x400030 + PAGE_SIZE], dtype=np.uint8).reshape(1024, 1024, 4),
    ]
    new_pages = [
        np.full((1024, 1024, 4), 176, dtype=np.uint8) for _ in range(2)
    ]
    for page in new_pages:
        page[:, :, 0] = 0
    for i in range(CODE_COUNT):
        old_page, old_cell = i % 2, i // 2
        old_row, old_col = divmod(old_cell, 42)
        alpha = old_pages[old_page][
            old_row * 24:(old_row + 1) * 24, old_col * 24:(old_col + 1) * 24
        ][:, :, 0]
        resized = np.asarray(
            Image.fromarray(alpha).resize((CELL_SIZE, CELL_SIZE), Image.Resampling.LANCZOS),
            dtype=np.uint8,
        )
        page, cell = i % 2, i // 2
        row, col = divmod(cell, GRID)
        new_pages[page][
            row * CELL_SIZE:(row + 1) * CELL_SIZE,
            col * CELL_SIZE:(col + 1) * CELL_SIZE,
            0,
        ] = resized
    font22 = bytearray(font[:0x20])
    for page in new_pages:
        font22 += page_header + page.tobytes()
    assert len(font22) == len(font) == 0x800030
    (OUT / "entry17_cell22.bin").write_bytes(font22)

    base = bytearray((ROOT / "analysis/xbox_writeback/default_basefile.bin").read_bytes())
    struct.pack_into(">HH", base, 0x4F2520, CELL_SIZE, CELL_SIZE)
    struct.pack_into(">HH", base, 0x4F2524, GRID, GRID)
    (OUT / "basefile_cell22.bin").write_bytes(base)
    print(json.dumps({"cell": CELL_SIZE, "grid": GRID, "capacity": 2 * GRID * GRID}))


if __name__ == "__main__":
    main()
