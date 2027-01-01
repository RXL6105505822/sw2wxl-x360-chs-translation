#!/usr/bin/env python3
"""Write the validated v5 XEX overlay into the v5 basefile.

This reuses the proven encoder/slot helpers from the v4 apply script, but all
inputs and outputs are v5 paths.  It never writes into the v4 build outputs.
"""

from __future__ import annotations

import hashlib
import json
import struct
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
WB = HERE.parent
sys.path.insert(0, str(WB))

from apply_xex_strings import encode_xex, reading_slot_limit  # noqa: E402
from text_codec import build_codec  # noqa: E402

ORIG = WB / "default_basefile.bin"
RVA_BASE = 0x82000000
IN_BASE = HERE / "final_font/basefile_cn.bin"
OUT_BASE = HERE / "final_font/basefile_cn_full.bin"
OVERLAY = HERE / "xex_overlay_translations_v5.json"
REPORT = HERE / "xex_string_apply_report_v5.json"


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        while chunk := f.read(8 * 1024 * 1024):
            h.update(chunk)
    return h.hexdigest()


def main() -> None:
    orig = ORIG.read_bytes()
    base = bytearray(IN_BASE.read_bytes())
    overlay = json.loads(OVERLAY.read_text(encoding="utf-8"))
    codec = build_codec(xex_overlay=OVERLAY)
    errors = []
    written = []
    used_ranges = []
    direct_count = 0
    space_count = 0
    reading_extended = 0
    reading_padding_used = 0
    for item in overlay:
        off = int(item["offset"])
        fin = item["final_text"]
        end = orig.find(b"\0", off)
        if end < 0:
            errors.append(f"{off:#x}: no original NUL")
            continue
        orig_bytes = orig[off:end]
        try:
            orig_text = orig_bytes.decode("cp932")
        except UnicodeDecodeError:
            errors.append(f"{off:#x}: original bytes not CP932")
            continue
        try:
            enc = encode_xex(fin, codec)
        except Exception as exc:  # noqa: BLE001
            errors.append(f"{off:#x}: encode failed: {exc}")
            continue
        is_reading = item.get("source") == "job:v3_readings"
        limit = len(orig_bytes)
        write_end = end
        if is_reading:
            limit = reading_slot_limit(orig, off)
            if limit < len(orig_bytes):
                errors.append(f"{off:#x}: reading slot limit {limit} < original {len(orig_bytes)}")
                continue
            if len(enc) > len(orig_bytes):
                write_end = off + len(enc) + 1
                if any(orig[end:write_end]):
                    errors.append(f"{off:#x}: reading padding is not all zero")
                    continue
        if len(enc) > limit:
            errors.append(
                f"{off:#x}: encoded {len(enc)} > {'reading slot' if is_reading else 'original'} {limit}: {fin[:50]!r}"
            )
            continue
        ptr = struct.pack(">I", RVA_BASE + off)
        direct = orig.find(ptr) >= 0
        if is_reading:
            if not direct:
                errors.append(f"{off:#x}: reading has no direct pointer; refusing slot extension")
                continue
            padding = write_end - off - len(enc)
            pad = b"\0" * padding
            direct_count += 1
            if len(enc) > len(orig_bytes):
                reading_extended += 1
                reading_padding_used += len(enc) - len(orig_bytes)
        elif direct:
            pad = b"\0" * (len(orig_bytes) - len(enc))
            direct_count += 1
        else:
            pad = b" " * (len(orig_bytes) - len(enc))
            space_count += 1
        payload = enc + pad
        base[off:write_end] = payload
        used_ranges.append((off, write_end, orig_text, fin, direct, payload))

    used_ranges.sort(key=lambda x: x[0])
    identical_overlaps = []
    for i in range(len(used_ranges)):
        a = used_ranges[i]
        for j in range(i + 1, len(used_ranges)):
            b = used_ranges[j]
            if b[0] >= a[1]:
                break
            ov_start = b[0]
            ov_end = min(a[1], b[1])
            a_seg = a[5][ov_start - a[0] : ov_end - a[0]]
            b_seg = b[5][ov_start - b[0] : ov_end - b[0]]
            if a_seg != b_seg:
                errors.append(
                    f"overlap conflict {a[0]:#x}-{a[1]:#x} and {b[0]:#x}-{b[1]:#x}"
                )
            else:
                identical_overlaps.append(
                    {"first": a[0], "second": b[0], "bytes": ov_end - ov_start}
                )
    if len(used_ranges) != len(overlay):
        errors.append(f"only {len(used_ranges)} of {len(overlay)} strings applied")
    OUT_BASE.write_bytes(base)
    report = {
        "version": "v5",
        "translations": len(overlay),
        "applied": len(used_ranges),
        "direct_pointer_null_padding": direct_count,
        "space_padding": space_count,
        "reading_slot_extensions": reading_extended,
        "reading_padding_bytes_used": reading_padding_used,
        "identical_overlaps": identical_overlaps,
        "errors": errors,
        "basefile_sha256": sha256(OUT_BASE),
        "basefile_size": len(base),
        "sample": [
            {"offset": off, "original": o, "final": f, "direct_ptr": d}
            for off, _, o, f, d, _ in used_ranges[:20]
        ],
    }
    REPORT.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(
        json.dumps(
            {
                k: report[k]
                for k in (
                    "translations",
                    "applied",
                    "direct_pointer_null_padding",
                    "space_padding",
                    "reading_slot_extensions",
                    "reading_padding_bytes_used",
                    "basefile_sha256",
                )
            },
            ensure_ascii=False,
            indent=2,
        )
    )
    print("errors", len(errors))
    for e in errors[:30]:
        print("ERROR", e)
    if errors:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
