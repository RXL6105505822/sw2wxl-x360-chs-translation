#!/usr/bin/env python3
"""Build the v5 XEX string overlay from the frozen v4 overlay.

Only the 18 term overrides in term_overrides_v5.json are applied.  The script
verifies that every other entry is byte-for-byte unchanged and that the new
texts still satisfy the original XEX slot/control-code constraints.

Outputs (all under analysis/xbox_writeback/v5):
  * xex_overlay_translations_v5.json
  * xex_overlay_report_v5.json
  * xex_term_changes_v5.csv
"""

from __future__ import annotations

import copy
import csv
import hashlib
import json
import re
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
WB = HERE.parent
sys.path.insert(0, str(WB))

from text_codec import build_codec  # noqa: E402

V4_OVERLAY = WB / "xex_overlay_translations.json"
V4_REPORT = WB / "xex_overlay_report.json"
DISPLAY = WB / "xex_display_strings.tsv"
BASE = WB / "default_basefile.bin"
OVERRIDES = HERE / "term_overrides_v5.json"
OUT_OVERLAY = HERE / "xex_overlay_translations_v5.json"
OUT_REPORT = HERE / "xex_overlay_report_v5.json"
OUT_CSV = HERE / "xex_term_changes_v5.csv"


def byte_len(text: str) -> int:
    return sum(1 if ord(ch) < 128 else 2 for ch in text)


def pua_seq(text: str) -> list[str]:
    return [c for c in text if 0xE000 <= ord(c) <= 0xE01F]


def pct_tokens(text: str) -> list[str]:
    return sorted(re.findall(r"%[0-9]*[sdf]", text))


def special_tokens(text: str) -> list[str]:
    return sorted(re.findall(r"##[A-Z]+##", text))


def tag_codes(text: str) -> list[str]:
    return sorted(re.findall(r"\[(\d\d)", text))


def control_tokens(text: str) -> dict:
    return {
        "pua": pua_seq(text),
        "pct": pct_tokens(text),
        "special": special_tokens(text),
        "tags": tag_codes(text),
        "leading_digit": re.match(r"^[0-9]", text).group(0) if re.match(r"^[0-9]", text) else None,
        "newlines": text.count("\n"),
    }


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        while chunk := f.read(8 * 1024 * 1024):
            h.update(chunk)
    return h.hexdigest()


def main() -> None:
    errors: list[str] = []
    v4_raw = json.loads(V4_OVERLAY.read_text(encoding="utf-8"))
    v4_report = json.loads(V4_REPORT.read_text(encoding="utf-8"))
    overrides_doc = json.loads(OVERRIDES.read_text(encoding="utf-8"))
    overrides = overrides_doc["overrides"]
    codec = build_codec(xex_overlay=V4_OVERLAY)

    display = {}
    for line in DISPLAY.read_text(encoding="utf-8").splitlines():
        off, limit, text = line.split("\t", 2)
        display[int(off)] = (int(limit), text.replace("\\n", "\n"))

    base = BASE.read_bytes()
    v4_by_offset = {int(e["offset"]): e for e in v4_raw}
    if len(v4_by_offset) != len(v4_raw):
        errors.append("duplicate offsets in v4 overlay")
    by_offset = {int(o["offset"]): o for o in overrides}
    if len(by_offset) != len(overrides):
        errors.append("duplicate offsets in term_overrides_v5.json")

    tier_counts = Counter(o["tier"] for o in overrides)
    if dict(tier_counts) != {"A": 16, "C": 2}:
        errors.append(f"unexpected tier counts: {dict(tier_counts)}")
    if len(overrides) != 18:
        errors.append(f"expected 18 overrides, got {len(overrides)}")

    changed = []
    for o in overrides:
        off = int(o["offset"])
        if off not in v4_by_offset:
            errors.append(f"{off}: not present in v4 overlay")
            continue
        if off not in display:
            errors.append(f"{off}: not present in display strings")
            continue
        old = v4_by_offset[off]
        if old["final_text"] != o["v4_final_text"]:
            errors.append(
                f"{off}: v4 text mismatch: overlay={old['final_text']!r} override={o['v4_final_text']!r}"
            )
        if old["source"] != o["source"]:
            errors.append(
                f"{off}: source mismatch: overlay={old['source']!r} override={o['source']!r}"
            )
        slot, orig_display = display[off]
        new = o["v5_final_text"]
        if not new:
            errors.append(f"{off}: empty new text")
            continue
        if byte_len(new) > slot:
            errors.append(f"{off}: {new!r} needs {byte_len(new)}B > slot {slot}B")
        missing = sorted({c for c in new if ord(c) >= 128 and c not in codec.char_to_code})
        if missing:
            errors.append(f"{off}: chars missing from v4 code table: {missing}")
        # Compare control tokens with both the v4 final text and the original
        # source string, so the new wording cannot introduce a control change.
        nend = base.find(b"\0", off)
        raw_orig = base[off:nend].decode("cp932", errors="replace")
        if control_tokens(new) != control_tokens(old["final_text"]):
            errors.append(f"{off}: control tokens differ from v4 final text")
        if control_tokens(new) != control_tokens(raw_orig):
            errors.append(f"{off}: control tokens differ from original source text")
        if pua_seq(new) != pua_seq(raw_orig):
            errors.append(f"{off}: PUA sequence differs from original")
        changed.append(
            {
                "offset": off,
                "tier": o["tier"],
                "concept_id": o["concept_id"],
                "jp": o["jp"],
                "source": o["source"],
                "v4_final_text": old["final_text"],
                "v5_final_text": new,
                "slot_limit": slot,
                "bytes": byte_len(new),
                "short_form": bool(o.get("short_form", False)),
                "full_project_form": o.get("full_project_form", ""),
                "evidence": o.get("evidence", ""),
                "reason": o.get("reason", ""),
            }
        )

    if errors:
        for e in errors:
            print("ERROR", e)
        raise SystemExit(1)

    # Apply overrides and prove nothing else changed.
    v5_raw = copy.deepcopy(v4_raw)
    v5_by_offset = {int(e["offset"]): e for e in v5_raw}
    changed_expected = {int(o["offset"]) for o in overrides}
    actually_changed = set()
    for off, o in by_offset.items():
        if off not in v5_by_offset:
            continue
        if v5_by_offset[off]["final_text"] != o["v5_final_text"]:
            v5_by_offset[off]["final_text"] = o["v5_final_text"]
            actually_changed.add(off)
    for off in set(v4_by_offset) | set(v5_by_offset):
        if off not in v4_by_offset or off not in v5_by_offset:
            errors.append(f"entry set changed at {off}")
        elif v4_by_offset[off] != v5_by_offset[off] and off not in changed_expected:
            errors.append(f"unexpected change at {off}")
    if actually_changed != changed_expected:
        errors.append(
            f"changed set mismatch: missing={sorted(changed_expected - actually_changed)} "
            f"extra={sorted(actually_changed - changed_expected)}"
        )
    if len(v5_raw) != len(v4_raw):
        errors.append("overlay entry count changed")
    if errors:
        for e in errors:
            print("ERROR", e)
        raise SystemExit(1)

    OUT_OVERLAY.write_text(
        json.dumps(v5_raw, ensure_ascii=False, indent=1) + "\n", encoding="utf-8"
    )
    changed.sort(key=lambda x: x["offset"])
    with OUT_CSV.open("w", encoding="utf-8-sig", newline="") as f:
        fields = [
            "offset", "tier", "concept_id", "jp", "source", "v4_final_text",
            "v5_final_text", "slot_limit", "bytes", "short_form",
            "full_project_form", "evidence", "reason",
        ]
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        w.writerows(changed)

    source_counts = v4_report["source_counts"]
    report = {
        "version": "v5",
        "base_version": "v4",
        "base_overlay": V4_OVERLAY.name,
        "base_overlay_sha256": sha256(V4_OVERLAY),
        "overlay_sha256": sha256(OUT_OVERLAY),
        "total_translations": len(v5_raw),
        "job_translations": v4_report["job_translations"],
        "main_names": v4_report["main_names"],
        "auto_stats": v4_report["auto_stats"],
        "kana_remaining_count": v4_report["kana_remaining_count"],
        "source_counts": source_counts,
        "term_overrides": {
            "count": len(changed),
            "tier_counts": dict(tier_counts),
            "short_form_count": sum(1 for x in changed if x["short_form"]),
            "changed_offsets": sorted(changed_expected),
        },
        "term_changes": changed,
        "unchanged_from_v4": len(v4_raw) - len(changed_expected),
        "control_token_validation": "passed against v4 final text and original source",
        "slot_validation": "passed",
        "errors": [],
        "warnings": v4_report.get("warnings", []),
        "overlapping_string_slots": v4_report.get("overlapping_string_slots", []),
    }
    OUT_REPORT.write_text(
        json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    print(
        json.dumps(
            {
                "total_translations": len(v5_raw),
                "applied_overrides": len(changed),
                "tier_counts": dict(tier_counts),
                "short_forms": [x["v5_final_text"] for x in changed if x["short_form"]],
                "changed_offsets": sorted(changed_expected),
                "output": str(OUT_OVERLAY.relative_to(ROOT)),
            },
            ensure_ascii=False,
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
