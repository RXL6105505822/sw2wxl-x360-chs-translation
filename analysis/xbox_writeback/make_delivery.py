#!/usr/bin/env python3
"""Assemble the final patch overlay directory and checksums."""

from __future__ import annotations

import csv
import hashlib
import json
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
STAGE = ROOT / "build/final_stage/game"
DIST = ROOT / "dist/xbox360_cn_patch"
WB = ROOT / "analysis/xbox_writeback"
FB = ROOT / "analysis/pc_xbox_alignment/final_build"


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        while chunk := f.read(8 * 1024 * 1024):
            h.update(chunk)
    return h.hexdigest()


def main() -> None:
    (DIST / "data/linkdata").mkdir(parents=True, exist_ok=True)
    mapping = [
        (STAGE / "default.xex", DIST / "default.xex"),
        (STAGE / "data/linkdata/LINKDATA_BNS.IDX", DIST / "data/linkdata/LINKDATA_BNS.IDX"),
        (STAGE / "data/linkdata/LINKDATA_BNS.LNK", DIST / "data/linkdata/LINKDATA_BNS.LNK"),
    ]
    for src, dst in mapping:
        print("copy", src, "->", dst, flush=True)
        shutil.copyfile(src, dst)
    lines = []
    files = {}
    for _, dst in mapping:
        digest = sha256(dst)
        rel = dst.relative_to(DIST).as_posix()
        lines.append(f"{digest}  {rel}")
        files[rel] = {"size": dst.stat().st_size, "sha256": digest}
    (DIST / "SHA256SUMS.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")

    master = json.loads((FB / "master_summary.json").read_text(encoding="utf-8"))
    writer = json.loads((WB / "text_writeback_report.json").read_text(encoding="utf-8"))
    font = json.loads((WB / "final_font/font_stats.json").read_text(encoding="utf-8"))
    xex = json.loads((WB / "final_font/xex_stats.json").read_text(encoding="utf-8"))
    verify = json.loads((WB / "final_archive_verify.json").read_text(encoding="utf-8"))
    xex_overlay = json.loads((WB / "xex_overlay_report.json").read_text(encoding="utf-8"))
    xex_apply = json.loads((WB / "xex_string_apply_report.json").read_text(encoding="utf-8"))
    safety = json.loads((WB / "xex_safety_verify.json").read_text(encoding="utf-8"))
    baseline_dir = ROOT / "dist/xbox360_cn_patch_v2_baseline"
    baseline_files = {}
    for rel in (
        "default.xex",
        "data/linkdata/LINKDATA_BNS.IDX",
        "data/linkdata/LINKDATA_BNS.LNK",
    ):
        p = baseline_dir / rel
        baseline_files[rel] = (
            {"size": p.stat().st_size, "sha256": sha256(p)} if p.exists() else None
        )
    corrections = list(
        csv.DictReader(
            (FB / "post_qa_corrections_applied.csv").open(encoding="utf-8-sig", newline="")
        )
    )
    manifest = {
        "title": "Sengoku Musou 2 with Moushouden (Xbox 360 JP) Simplified Chinese Patch",
        "version": "v3",
        "files": files,
        "master": master,
        "writeback": writer["stats"],
        "font": font,
        "xex": xex,
        "v2_baseline": {
            "path": "dist/xbox360_cn_patch_v2_baseline",
            "restore_doc": "RESTORE_V2.md",
            "files": baseline_files,
        },
        "xex_overlay": {
            "total_translations": xex_overlay["total_translations"],
            "job_translations": xex_overlay["job_translations"],
            "main_names": xex_overlay["main_names"],
            "auto_stats": xex_overlay["auto_stats"],
            "source_counts": xex_overlay["source_counts"],
            "kana_remaining_count": xex_overlay["kana_remaining_count"],
            "errors": xex_overlay["errors"],
            "applied": xex_apply["applied"],
            "apply_errors": xex_apply["errors"],
            "reading_slot_extensions": xex_apply.get("reading_slot_extensions"),
            "reading_padding_bytes_used": xex_apply.get("reading_padding_bytes_used"),
            "identical_overlaps": xex_apply.get("identical_overlaps", []),
            "overlapping_string_slots": xex_overlay.get("overlapping_string_slots", []),
            "v3_readings_using_padding": xex_overlay.get("v3_readings_slot_use", {}).get(
                "entries_using_padding"
            ),
        },
        "xex_safety": {
            k: safety.get(k)
            for k in (
                "v2_xex_sha256",
                "v3_xex_sha256",
                "v2_verify_passed",
                "v3_verify_passed",
                "diff_byte_count",
                "diff_by_kind",
                "outside_allowed_count",
                "pe_header_first_4k_equal",
                "overlay_string_slots",
                "overlay_string_bytes",
                "reading_slots",
                "reading_extensions",
                "reading_padding_bytes_used",
                "reading_problems",
            )
        },
        "verification": {
            "checked_rows": verify["checked_rows"],
            "expected_rows": verify["expected_rows"],
            "failures": verify["failures"],
            "counts": verify["counts"],
            "index": verify["index"],
            "hashes": verify["hashes"],
        },
        "post_qa_correction_rows": len(corrections),
        "post_qa_correction_files": sorted({c["file"] for c in corrections}),
    }
    (DIST / "delivery_manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print(json.dumps({"files": files, "corrections": len(corrections)}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
