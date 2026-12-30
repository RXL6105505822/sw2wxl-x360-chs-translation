#!/usr/bin/env python3
"""Prepare deduplicated translation units, batches, and a tag-name glossary."""

from __future__ import annotations

import collections
import csv
import json
import math
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "analysis/vendor"))
from opencc import OpenCC

ALIGN = ROOT / "analysis/pc_xbox_alignment"
JOBS = ALIGN / "jobs"
OUT = ALIGN / "translated"
CC = OpenCC("t2s")
TAG_RE = re.compile(r"\[(\d{2})([^\]]*)\]")


def read_csv(path):
    with open(path, encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def write_json(path, obj):
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=1), encoding="utf-8")


def build_glossary():
    rows = read_csv(ALIGN / "scenario_line_map.csv")
    counts = collections.defaultdict(collections.Counter)
    pair_counts = collections.Counter()
    for r in rows:
        jt = r.get("pc_text", "")
        # scenario_line_map stores pc_text and pc_decoded_raw, but the Xbox
        # original is not in this compact map. Read it from the plan instead.
    plan = read_csv(ALIGN / "xbox_translation_plan.csv")
    # Index Japanese text for rows with a PC map.
    jp_by = {(r["entry_id"], r["string_index"]): r["text"] for r in plan}
    for r in rows:
        key = (r["xbox_entry"], r["xbox_string_index"])
        jp = jp_by.get(key)
        if jp is None or not r.get("pc_text"):
            continue
        jt = TAG_RE.findall(jp)
        pt = TAG_RE.findall(r["pc_text"])
        if not jt or not pt:
            continue
        jd = collections.defaultdict(list)
        pd = collections.defaultdict(list)
        for num, name in jt:
            jd[num].append(name)
        for num, name in pt:
            pd[num].append(name)
        for num in sorted(set(jd) & set(pd)):
            j_names, p_names = jd[num], pd[num]
            if len(j_names) != len(p_names):
                continue
            for a, b in zip(j_names, p_names):
                if a and b and a != b:
                    counts[a][CC.convert(b)] += 1
                    pair_counts[a] += 1
    tag_rows = []
    for jp, variants in sorted(counts.items(), key=lambda kv: (-pair_counts[kv[0]], kv[0])):
        zh, n = variants.most_common(1)[0]
        tag_rows.append(
            {
                "jp_name": jp,
                "zh_name": zh,
                "count": pair_counts[jp],
                "variants": " | ".join(f"{v}:{c}" for v, c in variants.most_common(6)),
            }
        )
    with (ALIGN / "tag_glossary.csv").open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["jp_name", "zh_name", "count", "variants"])
        w.writeheader()
        w.writerows(tag_rows)
    return tag_rows


def make_units():
    plan = read_csv(ALIGN / "xbox_strings_to_translate.csv")
    first = {}
    unit_rows = []
    for r in plan:
        key = r["text"]
        if key in first:
            first[key]["rows"] += 1
            continue
        first[key] = {
            "source_text": key,
            "category": r["category"],
            "entry_id": r["entry_id"],
            "string_index": r["string_index"],
            "source_path": r["source_path"],
            "rows": 1,
        }
    category_order = {
        "dictionary": 0,
        "event_script": 1,
        "scenario": 2,
        "movie_caption": 3,
        "movie_telop": 4,
        "sysmes": 5,
    }
    for i, u in enumerate(first.values(), 1):
        u["unit_id"] = f"T{i:05d}"
        unit_rows.append(u)
    unit_rows.sort(
        key=lambda u: (
            category_order.get(u["category"], 99),
            int(u["entry_id"]),
            int(u["string_index"]),
        )
    )
    for i, u in enumerate(unit_rows, 1):
        u["unit_id"] = f"T{i:05d}"
    return unit_rows


def chunk_units(units, max_chars=15000, max_units=400):
    batches = []
    cur = []
    n = 0
    for u in units:
        l = len(u["source_text"])
        if cur and (n + l > max_chars or len(cur) >= max_units):
            batches.append(cur)
            cur = []
            n = 0
        cur.append(u)
        n += l
    if cur:
        batches.append(cur)
    return batches


def main():
    ALIGN.mkdir(exist_ok=True)
    JOBS.mkdir(exist_ok=True)
    OUT.mkdir(exist_ok=True)
    glossary = build_glossary()
    units = make_units()
    with (ALIGN / "translation_units.csv").open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(
            f, fieldnames=["unit_id", "category", "entry_id", "string_index", "source_text", "rows", "source_path"]
        )
        w.writeheader()
        w.writerows(units)
    batches = chunk_units(units)
    manifest = []
    for i, batch in enumerate(batches, 1):
        name = f"batch_{i:02d}.json"
        # Preserve both source and a simple numeric unit id; output is one
        # translation object per input unit.
        data = [
            {
                "unit_id": u["unit_id"],
                "category": u["category"],
                "source_text": u["source_text"],
            }
            for u in batch
        ]
        write_json(JOBS / name, data)
        manifest.append(
            {
                "batch": name,
                "units": len(batch),
                "chars": sum(len(u["source_text"]) for u in batch),
            }
        )
    # A compact style reference extracted from official PC lines.
    style = []
    plan = read_csv(ALIGN / "xbox_translation_plan.csv")
    for r in plan:
        if r["plan_status"] == "reuse_pc" and r["category"] in ("scenario", "sysmes"):
            style.append(
                {
                    "category": r["category"],
                    "japanese": r["text"],
                    "pc_official_zh_tw": r["pc_source_text"],
                    "pc_official_zh_cn": CC.convert(r["pc_source_text"]),
                }
            )
        if len(style) >= 120:
            break
    write_json(ALIGN / "style_reference.json", style)
    write_json(ALIGN / "batch_manifest.json", {"batches": manifest, "units": len(units), "chars": sum(len(u["source_text"]) for u in units)})
    print(json.dumps({"units": len(units), "chars": sum(len(u['source_text']) for u in units), "batches": len(batches), "glossary": len(glossary), "manifest": manifest}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
