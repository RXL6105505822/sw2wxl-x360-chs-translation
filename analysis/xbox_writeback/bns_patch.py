"""Append-only BNS archive patcher for the Xbox 360 linkdata archive.

Only new payloads are appended to LNK; untouched entries keep their original
sector ranges.  The IDX table and its total-sector field are rewritten.
Payloads are stored raw, which is valid for this archive (raw and LZP2
entries coexist in the original index and are distinguished by the LZP2
magic, not by index flags).
"""

from __future__ import annotations

import math
import shutil
import struct
from pathlib import Path

SECTOR_SIZE = 2048
INDEX_HEADER_SIZE = 16
INDEX_ENTRY_SIZE = 16


def read_index(path: Path) -> tuple[bytes, int, int, int, list[list[int]]]:
    data = bytearray(path.read_bytes())
    magic = bytes(data[:4])
    count, total_sectors, unknown = struct.unpack_from(">3I", data, 4)
    entries = [
        list(struct.unpack_from(">4I", data, INDEX_HEADER_SIZE + i * INDEX_ENTRY_SIZE))
        for i in range(count)
    ]
    return magic, count, total_sectors, unknown, entries


def patch_archive(
    base_idx: Path,
    base_lnk: Path,
    out_idx: Path,
    out_lnk: Path,
    changes: dict[int, bytes],
    *,
    fix_legacy: bool = False,
) -> dict:
    """Write out_idx/out_lnk from base and append changed entry payloads."""
    if not changes:
        raise ValueError("no changes")
    out_idx.parent.mkdir(parents=True, exist_ok=True)
    if base_lnk.resolve() != out_lnk.resolve():
        shutil.copyfile(base_lnk, out_lnk)
    _, count, total_sectors, unknown, entries = read_index(base_idx)
    idx = bytearray(base_idx.read_bytes())
    lnk_size = out_lnk.stat().st_size
    if lnk_size % SECTOR_SIZE:
        raise ValueError(f"LNK size not sector-aligned: {lnk_size}")
    current_sector = lnk_size // SECTOR_SIZE
    appended = []
    with out_lnk.open("ab") as f:
        for eid in sorted(changes):
            if not 0 <= eid < count:
                raise ValueError(f"entry out of range: {eid}")
            payload = changes[eid]
            if not payload:
                raise ValueError(f"empty payload: {eid}")
            sector = current_sector
            size = len(payload)
            allocated = math.ceil(size / SECTOR_SIZE)
            f.write(payload)
            pad = allocated * SECTOR_SIZE - size
            if pad:
                f.write(b"\0" * pad)
            current_sector += allocated
            # keep original index flags; only location and size change
            struct.pack_into(
                ">4I", idx, INDEX_HEADER_SIZE + eid * INDEX_ENTRY_SIZE,
                sector, allocated, size, entries[eid][3],
            )
            appended.append(
                {"entry_id": eid, "sector": sector, "allocated": allocated, "size": size}
            )
    if fix_legacy:
        # Some older tools compress LZP2 entries using a different constant in
        # header bytes 4..7.  Raw payloads avoid that ambiguity entirely.
        pass
    struct.pack_into(">I", idx, 8, current_sector)
    out_idx.write_bytes(idx)
    return {
        "count": count,
        "old_total_sectors": total_sectors,
        "new_total_sectors": current_sector,
        "appended": appended,
    }
