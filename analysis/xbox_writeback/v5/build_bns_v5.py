#!/usr/bin/env python3
"""Build the v5 LINKDATA_BNS archive from the frozen v4 archive.

Only BNS entry 17 (the main font resource) changes.  The new font payload is
appended to a copy of the v4 LNK, so every v4 payload - including all 182
narrative pages - remains byte-identical in the LNK prefix, and every index
entry except 17 is unchanged.

Outputs: analysis/xbox_writeback/v5/bns/LINKDATA_BNS.{IDX,LNK}
         analysis/xbox_writeback/v5/bns_font_patch_report_v5.json
"""

from __future__ import annotations

import hashlib
import json
import struct
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT / "analysis/text_inventory"))
sys.path.insert(0, str(ROOT / "analysis/xbox_writeback"))

from bns_patch import patch_archive, read_index  # noqa: E402

V4_DIR = ROOT / "baselines/v4_full_game/game/data/linkdata"
OUT_DIR = HERE / "bns"
FONT = HERE / "final_font/entry17_font_v5.bin"
REPORT = HERE / "bns_font_patch_report_v5.json"
ENTRY = 17
V4_IDX_SHA = "24900b3bdb2d82ee870fde21e2ba30b993e78155e3e6dfb9edffdc65cbe3379e"
V4_LNK_SHA = "cc13a37f6e7cd6203a93cdf12a5e2b5c44d300a88742fc9f7a78c780811ba7be"


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        while chunk := f.read(8 * 1024 * 1024):
            h.update(chunk)
    return h.hexdigest()


def sha256_prefix(path: Path, size: int) -> str:
    h = hashlib.sha256()
    remaining = size
    with path.open("rb") as f:
        while remaining:
            chunk = f.read(min(8 * 1024 * 1024, remaining))
            if not chunk:
                raise SystemExit("unexpected EOF while hashing prefix")
            h.update(chunk)
            remaining -= len(chunk)
    return h.hexdigest()


def main() -> None:
    base_idx = V4_DIR / "LINKDATA_BNS.IDX"
    base_lnk = V4_DIR / "LINKDATA_BNS.LNK"
    if sha256(base_idx) != V4_IDX_SHA or sha256(base_lnk) != V4_LNK_SHA:
        raise SystemExit("v4 baseline BNS hashes do not match the frozen v4 values")
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    out_idx = OUT_DIR / "LINKDATA_BNS.IDX"
    out_lnk = OUT_DIR / "LINKDATA_BNS.LNK"
    # These are our own generated v5 outputs, safe to overwrite on rebuild.
    for p in (out_idx, out_lnk):
        if p.exists():
            if p.resolve().parent != OUT_DIR.resolve():
                raise SystemExit(f"refusing to remove unexpected path {p}")
            p.unlink()

    font = FONT.read_bytes()
    if len(font) != 0x800030:
        raise SystemExit(f"unexpected font size {len(font):#x}")
    res = patch_archive(base_idx, base_lnk, out_idx, out_lnk, {ENTRY: font})
    if res["appended"] != [
        {
            "entry_id": ENTRY,
            "sector": base_lnk.stat().st_size // 2048,
            "allocated": (len(font) + 2047) // 2048,
            "size": len(font),
        }
    ]:
        raise SystemExit(f"unexpected append list: {res['appended']}")

    magic, count, total, unknown, e_v4 = read_index(base_idx)
    magic5, count5, total5, unknown5, e_v5 = read_index(out_idx)
    if (magic, count) != (b"SM4L", 3348) or (magic5, count5) != (magic, count):
        raise SystemExit("unexpected BNS index header/count")
    if unknown5 != unknown:
        raise SystemExit("BNS index unknown field changed")
    if total5 * 2048 != out_lnk.stat().st_size:
        raise SystemExit("new total sectors do not match LNK size")
    changed_entries = [i for i in range(count) if e_v4[i] != e_v5[i]]
    if changed_entries != [ENTRY]:
        raise SystemExit(f"unexpected changed index entries: {changed_entries}")

    # Read back entry 17 using the archive reader and verify the LNK prefix.
    from smu2lib import BnsArchive, entry_payload

    arch = BnsArchive(OUT_DIR, "LINKDATA_BNS.IDX", "LINKDATA_BNS.LNK", ">")
    got, kind, size = entry_payload(arch, ENTRY)
    if got != font or size != len(font):
        raise SystemExit("entry 17 readback mismatch")
    prefix_ok = sha256_prefix(out_lnk, base_lnk.stat().st_size) == V4_LNK_SHA
    if not prefix_ok:
        raise SystemExit("v5 LNK prefix differs from v4")

    report = {
        "version": "v5",
        "base_version": "v4",
        "base_idx": str(base_idx.relative_to(ROOT)),
        "base_lnk": str(base_lnk.relative_to(ROOT)),
        "out_idx": str(out_idx.relative_to(ROOT)),
        "out_lnk": str(out_lnk.relative_to(ROOT)),
        "changed_entry_ids": changed_entries,
        "entry17_readback_matches_v5_font": True,
        "entry17_size": len(font),
        "entry17_sha256": hashlib.sha256(font).hexdigest(),
        "index_count": count,
        "old_total_sectors": total,
        "new_total_sectors": total5,
        "idx_size": out_idx.stat().st_size,
        "lnk_size": out_lnk.stat().st_size,
        "idx_sha256": sha256(out_idx),
        "lnk_sha256": sha256(out_lnk),
        "v4_lnk_prefix_identical": prefix_ok,
        "v4_lnk_prefix_bytes": base_lnk.stat().st_size,
        "appended_payloads": res["appended"],
        "all_other_entries_index_identical_to_v4": True,
        "note": "Only entry 17 (main font) is appended; all BNS text entries and all 182 narrative image entries remain byte-identical to v4.",
    }
    REPORT.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
