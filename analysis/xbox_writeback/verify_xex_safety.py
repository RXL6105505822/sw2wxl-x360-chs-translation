#!/usr/bin/env python3
"""Safety diff: prove v3 XEX differs from the v2 baseline only in expected
string slots, font code-table area and font descriptor fields.

Run with the Python 3.12 runtime that provides xex2:
  <dsh python> analysis/xbox_writeback/verify_xex_safety.py
"""

from __future__ import annotations

import hashlib
import json
import struct
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "analysis/xbox_writeback/vendor"))
import xex2  # noqa: E402

WB = ROOT / "analysis/xbox_writeback"
BASE_V2_XEX = ROOT / "dist/xbox360_cn_patch_v2_baseline/default.xex"
BASE_V3_XEX = ROOT / "dist/xbox360_cn_patch/default.xex"
ORIG_BASE = WB / "default_basefile.bin"
OVERLAY = WB / "xex_overlay_translations.json"
OUT = WB / "xex_safety_verify.json"

CODE_TABLE_RVA = 0x4D2000
DESCRIPTOR_RANGE = (0x4F2510, 0x4F2530)


def reading_slot_limit(orig: bytes, off: int) -> int:
    """Max content bytes for a kana reading; may use its own zero padding."""
    nul = orig.find(b"\0", off)
    if nul < 0:
        return -1
    nxt = nul
    while nxt < len(orig) and orig[nxt] == 0:
        nxt += 1
    for a in range(nul, nxt):
        if orig.find(struct.pack(">I", 0x82000000 + a)) >= 0:
            return nul - off
    return nxt - off - 1


def main() -> None:
    orig = ORIG_BASE.read_bytes()
    overlay = json.loads(OVERLAY.read_text(encoding="utf-8"))
    allowed_offsets = {}
    reading_entries = []
    for item in overlay:
        off = int(item["offset"])
        end = orig.find(b"\0", off)
        if end < 0:
            raise SystemExit(f"no original NUL at {off:#x}")
        if item.get("source") == "job:v3_readings":
            limit = reading_slot_limit(orig, off)
            if limit < end - off:
                raise SystemExit(f"reading slot limit shorter than original at {off:#x}")
            slot_end = off + limit + 1  # content + one NUL before next string
            if any(orig[end:slot_end]):
                raise SystemExit(f"reading padding not zero at {off:#x}")
            reading_entries.append((off, end, slot_end, limit))
        else:
            for p in range(off, end):
                allowed_offsets[p] = "string"
    desc_lo, desc_hi = DESCRIPTOR_RANGE
    # Code table: allow enough room for both versions (max 2*5202 bytes).
    for p in range(CODE_TABLE_RVA, CODE_TABLE_RVA + 2 * 5202):
        allowed_offsets[p] = "code_table"
    for p in range(desc_lo, desc_hi):
        allowed_offsets[p] = "descriptor"

    x2 = xex2.Xex2.open(str(BASE_V2_XEX))
    x3 = xex2.Xex2.open(str(BASE_V3_XEX))
    v2_base = bytes(x2.extract_basefile())
    v3_base = bytes(x3.extract_basefile())
    if len(v2_base) != len(v3_base):
        raise SystemExit("basefile size changed between v2 and v3")
    diffs = [i for i, (a, b) in enumerate(zip(v2_base, v3_base)) if a != b]
    reading_problems = []
    reading_extended = 0
    reading_padding_used = 0
    for off, end, slot_end, limit in reading_entries:
        content = v3_base[off:slot_end]
        nul = content.find(b"\0")
        if nul < 0:
            reading_problems.append(f"{off:#x}: no NUL terminator inside reading slot")
            continue
        if any(content[nul:]):
            reading_problems.append(f"{off:#x}: non-zero byte after reading terminator")
        text = content[:nul]
        if not text or any(b < 0x20 or b > 0x7E for b in text):
            reading_problems.append(f"{off:#x}: reading is not printable ASCII")
        if len(text) > limit:
            reading_problems.append(f"{off:#x}: reading content over slot limit")
        orig_len = end - off
        if len(text) > orig_len:
            if any(orig[end : off + len(text)]):
                reading_problems.append(f"{off:#x}: reading overwrote non-zero bytes")
            reading_extended += 1
            reading_padding_used += len(text) - orig_len
        # Only allow changes in the original string bytes plus exactly the
        # zero-padding bytes actually consumed by the longer Hepburn reading.
        for p in range(off, off + max(orig_len, min(len(text), limit))):
            allowed_offsets[p] = "reading_slot"
    outside = [i for i in diffs if i not in allowed_offsets]
    kinds = {}
    for i in diffs:
        k = allowed_offsets.get(i, "OUTSIDE")
        kinds[k] = kinds.get(k, 0) + 1
    # Compare PE section table bytes explicitly (must be unchanged)
    pe_off = struct.unpack_from("<I", v2_base, 0x3C)[0]
    header_bytes_equal = v2_base[:0x1000] == v3_base[:0x1000]
    result = {
        "v2_xex_sha256": hashlib.sha256(BASE_V2_XEX.read_bytes()).hexdigest(),
        "v3_xex_sha256": hashlib.sha256(BASE_V3_XEX.read_bytes()).hexdigest(),
        "v2_verify_passed": bool(x2.verify().passed),
        "v3_verify_passed": bool(x3.verify().passed),
        "v2_basefile_size": len(v2_base),
        "v3_basefile_size": len(v3_base),
        "diff_byte_count": len(diffs),
        "diff_by_kind": kinds,
        "outside_allowed_count": len(outside),
        "outside_allowed_first": [hex(i) for i in outside[:20]],
        "pe_header_first_4k_equal": header_bytes_equal,
        "descriptor_v2": v2_base[desc_lo:desc_hi].hex(" "),
        "descriptor_v3": v3_base[desc_lo:desc_hi].hex(" "),
        "overlay_string_slots": len(overlay),
        "overlay_string_bytes": sum(
            (orig.find(b"\0", int(x["offset"])) - int(x["offset"])) for x in overlay
        ),
        "reading_slots": len(reading_entries),
        "reading_extensions": reading_extended,
        "reading_padding_bytes_used": reading_padding_used,
        "reading_problems": reading_problems,
    }
    OUT.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({k: result[k] for k in (
        "v2_verify_passed", "v3_verify_passed", "diff_byte_count", "diff_by_kind",
        "outside_allowed_count", "pe_header_first_4k_equal", "overlay_string_slots",
        "overlay_string_bytes", "reading_slots", "reading_extensions",
        "reading_padding_bytes_used", "reading_problems",
    )}, ensure_ascii=False, indent=2))
    if outside or not header_bytes_equal or reading_problems or not result["v3_verify_passed"]:
        raise SystemExit("XEX safety check failed")
    print("XEX SAFETY CHECK PASSED: changes confined to string slots, font table, descriptor")


if __name__ == "__main__":
    main()
