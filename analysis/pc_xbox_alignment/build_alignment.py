#!/usr/bin/env python3
"""Build the PC-official -> Xbox text alignment and translation worklist.

Inputs are the read-only CSV inventories and Xbox BNS text data.  This script
only writes analysis outputs in the workspace.
"""

from __future__ import annotations

import collections
import csv
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "analysis"))
sys.path.insert(0, str(ROOT / "analysis/text_inventory"))

from pc_xbox_align_probe import align_pair, similarity, signature
from smu2lib import BnsArchive, display_text, entry_payload

INV = ROOT / "analysis/text_inventory/output"
OUT = ROOT / "analysis/pc_xbox_alignment"
PC = INV / "pc_tw_text.csv"
XB = INV / "xbox360_jpn_text.csv"


def load_csv(path: Path):
    with path.open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def group_rows(rows):
    out = collections.defaultdict(list)
    for r in rows:
        out[r["entry_id"]].append(r)
    return out


def write_csv(path: Path, rows, fieldnames=None):
    if fieldnames is None:
        fieldnames = list(rows[0].keys()) if rows else []
    with path.open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fieldnames)
        w.writeheader()
        for r in rows:
            w.writerow({k: r.get(k, "") for k in fieldnames})


def parse_caption_file(directory, archive, entry_id):
    data, _, _ = entry_payload(archive, entry_id)
    n = int.from_bytes(data[:4], "big")
    times = [
        (
            int.from_bytes(data[4 + 8 * i : 8 + 8 * i], "big"),
            int.from_bytes(data[8 + 8 * i : 12 + 8 * i], "big"),
        )
        for i in range(n)
    ]
    pos = 4 + n * 8
    items = []
    for i in range(n):
        end = data.find(b"\0", pos)
        raw = data[pos:end]
        try:
            text = display_text(raw.decode("cp932"))
        except UnicodeDecodeError:
            text = ""
        items.append({"caption_index": i, "start": times[i][0], "end": times[i][1], "text": text})
        pos = end + 1
    return items


def align_captions(xc, pc_rows):
    """Monotone alignment of Xbox caption entries to PC timing rows by time."""
    n, m = len(xc), len(pc_rows)
    NEG = -10**18
    dp = [[NEG] * (m + 1) for _ in range(n + 1)]
    back = [[None] * (m + 1) for _ in range(n + 1)]
    for j in range(m + 1):
        dp[0][j] = 0
    for i in range(1, n + 1):
        for j in range(i, m + 1):
            # PC may have extra title/narration captions.
            best = dp[i][j - 1]
            act = (i, j - 1)
            xs, xe = xc[i - 1]["start"], xc[i - 1]["end"]
            ps, pe = int(pc_rows[j - 1]["timing_start_raw"]), int(pc_rows[j - 1]["timing_end_raw"])
            diff = abs(xs - ps) + abs(xe - pe)
            sim = similarity(xc[i - 1]["text"], pc_rows[j - 1]["text"])
            weight = -diff + 2.0 * sim
            if xs == ps and xe == pe:
                weight += 100000
            cand = dp[i - 1][j - 1] + weight
            if cand > best:
                best = cand
                act = (i - 1, j - 1)
            dp[i][j] = best
            back[i][j] = act
    i, j = n, m
    out = []
    while i > 0:
        pi, pj = back[i][j]
        if pj == j - 1 and pi == i - 1:
            out.append((i - 1, j - 1))
        i, j = pi, pj
    return list(reversed(out))


def main():
    OUT.mkdir(exist_ok=True)
    pc_rows = load_csv(PC)
    xb_rows = load_csv(XB)
    pc_by = group_rows(pc_rows)
    xb_by = group_rows(xb_rows)

    # ---- scenarios -------------------------------------------------------
    container_map = json.loads((ROOT / "analysis/scenario_container_map.json").read_text(encoding="utf-8"))
    container_rows = []
    line_map = {}
    scenario_unmatched_pc = []
    for rec in container_map:
        pid = str(rec["pc_entry"])
        xid = str(rec["xbox_entry"])
        pr = pc_by[pid]
        xr = xb_by[xid]
        matches = align_pair(pr, xr)
        matched_pc = {a for a, b in matches}
        for a, b in matches:
            p, x = pr[a], xr[b]
            key = (xid, x["string_index"])
            line_map[key] = {
                "pc_entry": pid,
                "pc_string_index": p["string_index"],
                "pc_text": p["text"],
                "pc_decoded_raw": p["decoded_raw"],
                "match_kind": "scenario",
                "match_similarity": f"{similarity(p['text'], x['text']):.6f}",
                "pc_source_path": p["source_path"],
            }
        for a, p in enumerate(pr):
            if a not in matched_pc:
                scenario_unmatched_pc.append(
                    {
                        "xbox_entry": xid,
                        "pc_entry": pid,
                        "pc_string_index": p["string_index"],
                        "pc_text": p["text"],
                        "pc_source_path": p["source_path"],
                    }
                )
        container_rows.append(
            {
                "pc_entry": pid,
                "xbox_entry": xid,
                "pc_source_path": pr[0]["source_path"] if pr else "",
                "pc_strings": len(pr),
                "xbox_strings": len(xr),
                "xbox_usable_strings": sum(r["is_placeholder"] != "True" for r in xr),
                "aligned_pc_strings": len(matches),
                "unmatched_pc_strings": len(pr) - len(matches),
                "semantic_similarity": f"{rec['score']:.6f}",
            }
        )

    # ---- sysmes ----------------------------------------------------------
    sys_pc = pc_by["71"]
    sys_xb = xb_by["64"]
    sys_matches = align_pair(sys_pc, sys_xb)
    for a, b in sys_matches:
        p, x = sys_pc[a], sys_xb[b]
        line_map[(str(64), x["string_index"])] = {
            "pc_entry": "71",
            "pc_string_index": p["string_index"],
            "pc_text": p["text"],
            "pc_decoded_raw": p["decoded_raw"],
            "match_kind": "sysmes",
            "match_similarity": f"{similarity(p['text'], x['text']):.6f}",
            "pc_source_path": p["source_path"],
        }

    # ---- movie captions --------------------------------------------------
    xb_archive = BnsArchive(
        ROOT / "sources/xbox360_jpn_extracted/game/data/linkdata",
        "LINKDATA_BNS.IDX",
        "LINKDATA_BNS.LNK",
        ">",
    )
    usage = load_csv(INV / "pc_caption_timing_usage.csv")
    usage_by_xb = collections.defaultdict(list)
    for r in usage:
        usage_by_xb[str(r["xbox_caption_sequence_candidate"])].append(r)
    for rows in usage_by_xb.values():
        rows.sort(key=lambda r: int(r["caption_position"]))
    caption_rows = []
    caption_line_count = 0
    max_time_error = 0
    for xid in range(3123, 3194):
        sxid = str(xid)
        xc = parse_caption_file(xb_archive.directory, xb_archive, xid)
        pr = usage_by_xb[sxid]
        if len(pr) < len(xc):
            raise ValueError(f"caption {xid}: PC rows {len(pr)} < Xbox entries {len(xc)}")
        maps = align_captions(xc, pr)
        for i, j in maps:
            c = xc[i]
            p = pr[j]
            err = abs(c["start"] - int(p["timing_start_raw"])) + abs(c["end"] - int(p["timing_end_raw"]))
            max_time_error = max(max_time_error, err)
            key = (sxid, str(c["caption_index"]))
            line_map[key] = {
                "pc_entry": p["bns_entry_id"],
                "pc_string_index": p["caption_id"],
                "pc_text": p["text"],
                "pc_decoded_raw": "",
                "match_kind": "movie_caption",
                "match_similarity": f"{similarity(c['text'], p['text']):.6f}",
                "pc_source_path": p["source_path"],
            }
            caption_rows.append(
                {
                    "xbox_entry": sxid,
                    "xbox_caption_index": c["caption_index"],
                    "xbox_start": c["start"],
                    "xbox_end": c["end"],
                    "xbox_text": c["text"],
                    "pc_entry": p["bns_entry_id"],
                    "pc_caption_id": p["caption_id"],
                    "pc_text": p["text"],
                    "pc_start": p["timing_start_raw"],
                    "pc_end": p["timing_end_raw"],
                    "time_error": err,
                }
            )
            caption_line_count += 1

    # ---- master Xbox plan ------------------------------------------------
    plan = []
    reuse_tm = {}
    for r in xb_rows:
        key = (r["entry_id"], r["string_index"])
        m = line_map.get(key)
        status = "translate"
        p = None
        if r["is_placeholder"] == "True" or not r["text"].strip():
            status = "keep_original"
        elif m is not None:
            status = "reuse_pc"
            p = m
        row = {
            "archive": r["archive"],
            "entry_id": r["entry_id"],
            "category": r["category"],
            "source_path": r["source_path"],
            "encoding": r["encoding"],
            "string_index": r["string_index"],
            "offset": r["offset"],
            "raw_len": r["raw_len"],
            "text": r["text"],
            "decoded_raw": r["decoded_raw"],
            "han": r["han"],
            "kana": r["kana"],
            "is_placeholder": r["is_placeholder"],
            "extraction_method": r["extraction_method"],
            "plan_status": status,
            "pc_source_entry": p["pc_entry"] if p else "",
            "pc_source_string_index": p["pc_string_index"] if p else "",
            "pc_source_text": p["pc_text"] if p else "",
            "match_kind": p["match_kind"] if p else "",
            "match_similarity": p["match_similarity"] if p else "",
            "pc_source_path": p["pc_source_path"] if p else "",
            "notes": "",
        }
        plan.append(row)
        if status == "reuse_pc":
            reuse_tm.setdefault(r["text"], collections.Counter())[p["pc_text"]] += 1

    # Use an already translated identical Japanese source line if present.
    reuse_exact = 0
    for row in plan:
        if row["plan_status"] != "translate":
            continue
        variants = reuse_tm.get(row["text"])
        if not variants:
            continue
        # Prefer the most frequently seen official translation.  Exact source
        # text equality means structure, tags, placeholders and control prefix
        # are identical too.
        pc_text, count = variants.most_common(1)[0]
        row["plan_status"] = "reuse_tm_exact"
        row["pc_source_text"] = pc_text
        row["match_kind"] = "exact_japanese_text"
        row["notes"] = f"copied from {count} already-aligned Xbox line(s)"
        reuse_exact += 1

    # ---- write outputs ---------------------------------------------------
    write_csv(OUT / "scenario_containers.csv", container_rows)
    write_csv(
        OUT / "scenario_line_map.csv",
        [
            {
                "xbox_entry": k[0],
                "xbox_string_index": k[1],
                **v,
            }
            for k, v in sorted(line_map.items(), key=lambda kv: (int(kv[0][0]), int(kv[0][1])))
        ],
    )
    write_csv(OUT / "scenario_unmatched_pc_lines.csv", scenario_unmatched_pc)
    write_csv(OUT / "caption_line_map.csv", caption_rows)
    write_csv(OUT / "xbox_translation_plan.csv", plan)
    write_csv(
        OUT / "xbox_strings_to_translate.csv",
        [r for r in plan if r["plan_status"] == "translate"],
    )
    write_csv(
        OUT / "xbox_strings_to_translate_usable.csv",
        [r for r in plan if r["plan_status"] == "translate" and r["is_placeholder"] != "True"],
    )

    stats = {
        "scenario_containers": len(container_rows),
        "scenario_pc_strings": sum(int(r["pc_strings"]) for r in container_rows),
        "scenario_aligned_pc_strings": sum(int(r["aligned_pc_strings"]) for r in container_rows),
        "scenario_unmatched_pc_strings": len(scenario_unmatched_pc),
        "scenario_line_maps": sum(1 for v in line_map.values() if v["match_kind"] == "scenario"),
        "sysmes_pc_strings": len(sys_pc),
        "sysmes_xbox_strings": len(sys_xb),
        "sysmes_matched": len(sys_matches),
        "base_caption_files": 71,
        "base_caption_xbox_entries": sum(1 for r in caption_rows),
        "base_caption_time_max_error": max_time_error,
        "status_counts": dict(collections.Counter(r["plan_status"] for r in plan)),
        "status_by_category": {
            cat: dict(collections.Counter(r["plan_status"] for r in plan if r["category"] == cat))
            for cat in sorted({r["category"] for r in plan})
        },
        "to_translate_usable": sum(
            1 for r in plan if r["plan_status"] == "translate" and r["is_placeholder"] != "True"
        ),
        "to_translate_all_rows": sum(1 for r in plan if r["plan_status"] == "translate"),
        "to_translate_chars_all_rows": sum(len(r["text"]) for r in plan if r["plan_status"] == "translate"),
        "to_translate_usable_chars": sum(
            len(r["text"]) for r in plan if r["plan_status"] == "translate" and r["is_placeholder"] != "True"
        ),
    }
    (OUT / "alignment_stats.json").write_text(json.dumps(stats, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(stats, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
