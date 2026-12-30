#!/usr/bin/env python3
"""Write validated XEX built-in string translations into the rebuilt basefile."""

from __future__ import annotations

import json
import re
import struct
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "analysis/xbox_writeback"))
from text_codec import build_codec  # noqa: E402

WB = ROOT / "analysis/xbox_writeback"
ORIG = WB / "default_basefile.bin"
RVA_BASE = 0x82000000
IN_BASE = WB / "final_font/basefile_cn.bin"
OUT_BASE = WB / "final_font/basefile_cn_full.bin"
OVERLAY = WB / "xex_overlay_translations.json"
REPORT = WB / "xex_string_apply_report.json"


def reading_slot_limit(orig: bytes, off: int) -> int:
    """Max content bytes for a kana reading; may use its own zero padding."""
    nul = orig.find(b"\0", off)
    if nul < 0:
        return -1
    nxt = nul
    while nxt < len(orig) and orig[nxt] == 0:
        nxt += 1
    for a in range(nul, nxt):
        if orig.find(struct.pack(">I", RVA_BASE + a)) >= 0:
            return nul - off
    return nxt - off - 1


def encode_xex(text: str, codec) -> bytes:
    out = bytearray()
    for ch in text:
        cp = ord(ch)
        if cp < 128:
            if cp < 32 and ch not in "\r\n\t":
                raise ValueError(f"unsupported control U+{cp:04X}")
            out.append(cp)
        elif 0xE000 <= cp <= 0xE01F:
            out += ch.encode("cp932")
        elif ch in codec.char_to_code:
            out += struct.pack(">H", codec.char_to_code[ch])
        else:
            out += ch.encode("cp932")
    return bytes(out)


def main() -> None:
    orig = ORIG.read_bytes()
    base = bytearray(IN_BASE.read_bytes())
    overlay = json.loads(OVERLAY.read_text(encoding="utf-8"))
    codec = build_codec()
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
                # Content needs the original zero padding: write enc + one NUL.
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
    # Overlap check.  The original data contains one intentionally shared
    # suffix: 0x1dff8 (攻撃中に緊急回避ができる) and 0x1e000 (緊急回避ができる).
    # Both are referenced by pointers and share the same final 16 bytes.  An
    # overlap is accepted only when every overlapping byte is identical.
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
    OUT_BASE.write_bytes(base)
    report = {
        "translations": len(overlay),
        "applied": len(used_ranges),
        "direct_pointer_null_padding": direct_count,
        "space_padding": space_count,
        "reading_slot_extensions": reading_extended,
        "reading_padding_bytes_used": reading_padding_used,
        "identical_overlaps": identical_overlaps,
        "errors": errors,
        "sample": [
            {"offset": off, "original": o, "final": f, "direct_ptr": d}
            for off, _, o, f, d, _ in used_ranges[:20]
        ],
    }
    REPORT.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({k: report[k] for k in ("translations", "applied", "direct_pointer_null_padding", "space_padding")}, ensure_ascii=False))
    print("errors", len(errors))
    for e in errors[:30]:
        print("ERROR", e)
    if errors:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
