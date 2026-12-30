#!/usr/bin/env python3
"""Merge all 22 translation batches into the corrected Xbox master plan."""

from __future__ import annotations

import collections
import csv
import json
import re
from pathlib import Path

ALIGN = Path(__file__).resolve().parent
BUILD = ALIGN / "final_build"

# Reviewed in event_script_exception_review.csv:
#   * 5 binary false positives in numeric/packed script data;
#   * 9 developer separator strings (not player dialogue);
# Two "00dummy（台詞なし）" placeholders also lose their raw prefix under the
# old inventory and must not be patched with that prefix reattached.
# Three telop labels are redundant with the original Chinese-readable place
# names and overflow their tiny fixed slots.
SKIP_ROWS = {
    "X27141", "X27142", "X27852", "X27853", "X27854",
    "X25552", "X25672", "X25722", "X25723", "X25756", "X25757", "X25763",
    "X25776", "X25777", "X06168", "X06173", "X29142", "X29146", "X29148",
}

# Consistent Simplified-Chinese wording across PC-official reuse and new
# translations.  These are display-text replacements only.  The first block
# came from earlier QA; the second block implements the reviewed P0/P1
# recommendations in analysis/xbox_writeback/terminology_review.md.
TERM_REPLACEMENTS = {
    "阿巿": "阿市",
    "岛左进": "岛左近",
    "游侠": "倾奇者",
    "密信": "密书",
    "加拉夏": "伽罗奢",
    "长条城": "长筱城",
    "‧": "·",
    "・": "·",
    # P0: PC traditional-to-simplified residue and vendor variants
    "长筿": "长筱",
    "巿": "市",
    "砲": "炮",
    # P1: terms mixing PC-official reuse with newly translated lines
    "依失败": "委托失败",
    "包网": "包围网",
    "总大将": "总帅",
    "兵粮": "军粮",
    "讨死": "战死",
    "海贼": "海盗",
    "退却": "撤退",
    "开扉": "开门",
    "讨取": "击破",
    "讨破": "击破",
    "击败": "击破",
    "败走": "败退",
}

# Tag-only normalization (never rewrite ordinary prose outside brackets).
TAG_REPLACEMENTS = [
    (re.compile(r"\[(\d{2})敌人\]"), r"[\1敌军]"),
    (re.compile(r"\[(\d{2})敌方\]"), r"[\1敌军]"),
    (re.compile(r"\[(\d{2})敌\]"), r"[\1敌军]"),
    (re.compile(r"\[(\d{2})我军\]"), r"[\1我方]"),
    (re.compile(r"\[01运输\]"), "[01输送]"),
    (re.compile(r"\[02宝物房\]"), "[02宝物房间]"),
    (re.compile(r"\[01野\]"), "[01野盗]"),
    (re.compile(r"\[01盗贼\]"), "[01野盗]"),
    (re.compile(r"\[01密\]"), "[01细作]"),
    (re.compile(r"\[03武田胜\]"), "[03武田胜赖]"),
]

# The two multi-line dictionary words that break across a newline, plus one
# scenematic separator that becomes a proper Chinese enumeration comma.
# These are applied after global replacements and before team overrides.
MANUAL_OVERRIDES = {
    "X00858": ("总\n大将", "总\n帅"),
    "X00863": ("被德川军击\n败战死。", "被德川军击\n破而战死。"),
    "X02527": (
        "32[01富泽伊予守]·[01久屋三河守]开始向[02沼田城]进军！",
        "32[01富泽伊予守]、[01久屋三河守]开始向[02沼田城]进军！",
    ),
}

# Six old-inventory extraction artifacts: four rows had their preceding binary
# control bytes decoded as printable "[" or "%" and baked into the source text;
# two rows lost the real 00/11 control prefix.  Fix the source field so table
# mapping is exact, and the final text so the emitted control prefix is right.
SOURCE_TEXT_FIXES = {
    "X16149": "00[03徳川家康]を護衛せよ！",
    "X20533": "00おお！\u3000援軍に来てくれたのですね！",
    "X21039": "00お主が蘭丸の言っておった助っ人か？",
    "X24084": "00ここは武田の所領どすなあ…",
    "X19956": "00%s撃破：残り[02%d分]！",
    "X25503": "11%d人を撃破した功により、[02玉%d個]、獲得！",
}

FINAL_TEXT_FIXES = {
    "X16149": "00护卫[03德川家康]！",
    "X20533": "00哦哦！你们是来增援我们的吧！",
    "X21039": "00你就是兰丸说的那个帮手吗？",
    "X24084": "00这里是武田的领地呀……",
    "X19956": "00%s击破：剩余[02%d分钟]！",
    "X25503": "11因击破%d名敌人的功劳，获得[02玉%d个]！",
    # PC-official reuse mistook 兼続 (Kanetsugu) for 謙信 (Kenshin) here.
    "X00117": "00能继承吾之斗争衣钵者，即是兼续也。",
    "X00118": "00兼续的奋斗，上天也会加以赞许吧。",
}

# Team-authored corrections, merged after the mechanical replacements.
CORRECTION_FILES = [
    "final_corrections_event_a.csv",
    "final_corrections_event_b.csv",
    "final_corrections_rows_a.csv",
    "final_corrections_rows_b.csv",
    "final_corrections_sysmes.csv",
    "final_corrections_sysmes_a.csv",
    "final_corrections_sysmes_b.csv",
    "final_corrections_dict.csv",
]


def apply_text_rules(row: dict) -> None:
    """Apply prefix normalization, terminology replacements and tag fixes."""
    text = row["final_text"]
    if row["category"] == "event_script" and not re.match(r"^\d\d", row["text"]):
        # Old TM rows prefixed 00, but these v1 embedded slots have no such
        # control prefix; their original control byte is preserved verbatim
        # by the writer.  "00" would be visible junk and waste two bytes.
        if text.startswith("00"):
            text = text[2:]
    for old, new in TERM_REPLACEMENTS.items():
        text = text.replace(old, new)
    for pattern, repl in TAG_REPLACEMENTS:
        text = pattern.sub(repl, text)
    if row["row_id"] in MANUAL_OVERRIDES:
        old, new = MANUAL_OVERRIDES[row["row_id"]]
        if old in text:
            text = text.replace(old, new)
        elif new not in text:
            raise SystemExit(
                f"manual override not applicable to {row['row_id']}: {old!r}"
            )
    row["final_text"] = text


def apply_corrections(rows: list[dict]) -> list[dict]:
    """Merge team correction CSVs and validate their basic invariants."""
    by_id = {r["row_id"]: r for r in rows}
    applied = []
    for name in CORRECTION_FILES:
        path = BUILD.parent.parent / "xbox_writeback" / name
        if not path.exists():
            continue
        for item in read_csv(path):
            rid = item["row_id"].strip()
            if rid not in by_id:
                raise SystemExit(f"{name}: unknown row_id {rid}")
            row = by_id[rid]
            new = item["final_text"]
            old = row["final_text"]
            if not new.strip():
                raise SystemExit(f"{name}: empty final_text for {rid}")
            if row["category"] == "event_script" and not re.match(r"^\d\d", row["text"]):
                if new.startswith("00"):
                    raise SystemExit(f"{name}: {rid} must not start with 00")
            row["final_text"] = new
            row["translation_source"] = "post_qa_correction"
            applied.append(
                {
                    "row_id": rid,
                    "entry_id": row["entry_id"],
                    "category": row["category"],
                    "file": name,
                    "old_text": old,
                    "new_text": new,
                }
            )
    return applied


def read_csv(path: Path):
    with path.open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def main() -> None:
    rows = read_csv(BUILD / "xbox_rows_full.csv")
    translated_by_id = {}
    translated_by_text = {}
    for n in range(1, 23):
        path = ALIGN / "translated" / f"batch_{n:02d}.json"
        data = json.loads(path.read_text(encoding="utf-8"))
        if isinstance(data, dict):
            data = data["translations"]
        for item in data:
            translated_by_id[item["unit_id"]] = item["translation"]
    for p in sorted((ALIGN / "jobs").glob("batch_*.json")):
        for unit in json.loads(p.read_text(encoding="utf-8")):
            if unit["unit_id"] in translated_by_id:
                translated_by_text[unit["source_text"]] = translated_by_id[unit["unit_id"]]

    missing = []
    for row in rows:
        if row["plan_status"] == "translate" and not row["final_text"]:
            row["final_text"] = translated_by_text.get(row["text"], "")
            if row["final_text"]:
                row["translation_source"] = "existing_units"
        if row["plan_status"] == "translate" and not row["final_text"]:
            missing.append((row["row_id"], row["entry_id"], row["category"], row["text"][:120]))
        apply_text_rules(row)

    if missing:
        raise SystemExit(f"missing translations: {missing[:10]} (total {len(missing)})")

    by_id = {r["row_id"]: r for r in rows}
    for rid, source in SOURCE_TEXT_FIXES.items():
        by_id[rid]["text"] = source

    applied = apply_corrections(rows)
    for rid, final in FINAL_TEXT_FIXES.items():
        by_id[rid]["final_text"] = final
        by_id[rid]["translation_source"] = "post_qa_correction"
    with (BUILD / "post_qa_corrections_applied.csv").open(
        "w", encoding="utf-8-sig", newline=""
    ) as f:
        fields = ["row_id", "entry_id", "category", "file", "old_text", "new_text"]
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        w.writerows(applied)

    for row in rows:
        skip = (
            row["row_id"] in SKIP_ROWS
            or row["plan_status"] == "keep_original"
            or not row["final_text"].strip()
        )
        row["writeback"] = "skip" if skip else "patch"

    fields = list(rows[0].keys())
    with (BUILD / "xbox_rows_master.csv").open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        w.writerows(rows)
    # Keep the historical final-text snapshot in sync for downstream audits.
    with (BUILD / "xbox_rows_final_text.csv").open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        w.writerows(rows)

    active = [r for r in rows if r["writeback"] == "patch"]
    chars = collections.Counter(c for r in active for c in r["final_text"])
    status_counts = collections.Counter(r["plan_status"] for r in rows)
    writeback_counts = collections.Counter(r["writeback"] for r in rows)
    summary = {
        "rows": len(rows),
        "active_patch_rows": len(active),
        "skip_rows": len(rows) - len(active),
        "status_counts": dict(status_counts),
        "writeback_counts": dict(writeback_counts),
        "translation_units": len(translated_by_id),
        "post_qa_corrections_applied": len(applied),
        "active_unique_nonascii": sum(ord(c) >= 128 for c in chars),
        "active_kana": [c for c in chars if 0x3040 <= ord(c) <= 0x30ff],
        "active_ascii": [c for c in chars if ord(c) < 128],
    }
    (BUILD / "master_summary.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    (BUILD / "skipped_rows.csv").write_text(
        "\ufeff" + "\n".join(f"{r['row_id']},{r['entry_id']},{r['category']}" for r in rows if r["writeback"] == "skip"),
        encoding="utf-8",
    )
    print(json.dumps(summary, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
