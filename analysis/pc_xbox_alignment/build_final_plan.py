#!/usr/bin/env python3
"""Build a corrected full Xbox text plan using the frozen inventories.

The original inventory used a whole-container NUL scan.  That misses the
first string of offset tables when it directly follows table bytes, and it
drops one-character or single-kana display lines.  This script combines the
original rows (which retain the useful raw control prefixes) with the missing
strings found by the structural reader, then realigns scenarios/sysmes and
rebuilds the 71 base movie-caption mappings from their raw timing/string data.

It does not touch the active jobs/ or translated/ outputs.  Corrected tables
and the supplemental translation candidate list go to final_build/.
"""

from __future__ import annotations

import collections
import copy
import csv
import json
import math
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "analysis"))
sys.path.insert(0, str(ROOT / "analysis/text_inventory"))
sys.path.insert(0, str(ROOT / "analysis/vendor"))

from opencc import OpenCC
from pc_xbox_align_probe import align_pair, similarity
from build_alignment import align_captions
from smu2lib import (
    BnsArchive,
    count_han,
    count_kana,
    display_text,
    entry_payload,
    extract_container_strings,
)

ALIGN = ROOT / "analysis/pc_xbox_alignment"
INV = ROOT / "analysis/text_inventory/output"
OUT = ALIGN / "final_build"
PC_DIR = Path(r"C:\MYFILES\SENGOKU MUSOU 2 TW\SENGOKU MUSOU 2 TW\linkdata")
XB_DIR = ROOT / "sources/xbox360_jpn_extracted/game/data/linkdata"
CC = OpenCC("t2s")
PLACEHOLDER_RE = re.compile(r"(?:\d{2})?ダミー[！!]?")


def read_csv(path: Path) -> list[dict]:
    with path.open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def write_csv(path: Path, rows: list[dict], fields=None) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    if fields is None:
        fields = list(rows[0].keys()) if rows else []
    with path.open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields, extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)


def is_placeholder(text: str) -> bool:
    return bool(PLACEHOLDER_RE.fullmatch(text.strip(" 　\r\n\t")))


def normalize_row(r: dict) -> dict:
    out = copy.copy(r)
    for key in ("entry_id", "string_index", "offset", "raw_len", "han", "kana"):
        out[key] = int(r[key])
    out["is_placeholder"] = r["is_placeholder"] == "True"
    return out


def found_to_row(
    archive: str,
    entry_id: int,
    category: str,
    fs,
    *,
    encoding: str,
    source_path: str = "",
    caption_index: int | None = None,
) -> dict:
    text = fs.text.strip() if category == "event_script" else fs.text
    row = {
        "archive": archive,
        "entry_id": entry_id,
        "category": category,
        "source_path": source_path,
        "encoding": encoding,
        "string_index": caption_index if caption_index is not None else fs.string_index,
        "offset": fs.offset,
        "raw_len": len(fs.raw),
        "text": text,
        "decoded_raw": fs.decoded,
        "han": count_han(text),
        "kana": count_kana(text),
        "is_placeholder": is_placeholder(text),
        "extraction_method": fs.method,
    }
    if caption_index is not None:
        row["caption_index"] = caption_index
    return row


def overlaps(span: tuple[int, int], spans: list[tuple[int, int]]) -> bool:
    start, end = span
    return any(not (end <= a or start >= b) for a, b in spans)


def augment_from_structure(
    data: bytes,
    archive: str,
    entry_id: int,
    category: str,
    base_rows: list[dict],
    *,
    encoding: str,
    endian: str,
    source_path: str = "",
    table_only: bool = False,
) -> tuple[list[dict], list[dict]]:
    """Return base rows plus non-overlapping structural-reader extras."""
    rows = [copy.copy(r) for r in base_rows]
    spans = [(r["offset"], r["offset"] + r["raw_len"]) for r in rows]
    candidates = extract_container_strings(data, encoding, endian)
    if table_only:
        candidates = [x for x in candidates if x.method == "string_table"]
    added = []
    for fs in candidates:
        span = (fs.offset, fs.offset + len(fs.raw))
        if overlaps(span, spans):
            continue
        if not fs.text.strip():
            continue
        row = found_to_row(
            archive, entry_id, category, fs, encoding=encoding, source_path=source_path
        )
        rows.append(row)
        spans.append(span)
        added.append(row)
    rows.sort(key=lambda r: r["offset"])
    return rows, added


def parse_full_caption_rows(archive: BnsArchive, archive_name: str, entry_id: int) -> list[dict]:
    """All timed caption strings, without validation-based dropping."""
    data, _, _ = entry_payload(archive, entry_id)
    n = int.from_bytes(data[:4], "big")
    times = [
        (
            int.from_bytes(data[4 + 8 * i : 8 + 8 * i], "big"),
            int.from_bytes(data[8 + 8 * i : 12 + 8 * i], "big"),
        )
        for i in range(n)
    ]
    pos = 4 + 8 * n
    rows = []
    for i in range(n):
        end = data.find(b"\0", pos)
        if end < 0:
            raise ValueError(f"caption {entry_id}: missing terminator at {i}")
        raw = data[pos:end]
        decoded = raw.decode("cp932")
        text = display_text(decoded)
        rows.append(
            {
                "archive": archive_name,
                "entry_id": entry_id,
                "category": "movie_caption",
                "source_path": "",
                "encoding": "cp932",
                "string_index": i,
                "caption_index": i,
                "offset": pos,
                "raw_len": len(raw),
                "text": text,
                "decoded_raw": decoded,
                "han": count_han(text),
                "kana": count_kana(text),
                "is_placeholder": is_placeholder(text),
                "extraction_method": "caption_table",
                "caption_start": times[i][0],
                "caption_end": times[i][1],
                "start": times[i][0],
                "end": times[i][1],
            }
        )
        pos = end + 1
    return rows


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    xb_archive = BnsArchive(XB_DIR, "LINKDATA_BNS.IDX", "LINKDATA_BNS.LNK", ">")
    pc_archive = BnsArchive(
        PC_DIR, "LINKDATA_BNS_TWN.IDX", "LINKDATA_BNS_TWN.LNK", "<"
    )
    xb_base = [normalize_row(r) for r in read_csv(INV / "xbox360_jpn_text.csv")]
    pc_base = [normalize_row(r) for r in read_csv(INV / "pc_tw_text.csv")]
    xb_entries = read_csv(INV / "xbox360_jpn_entries.csv")
    pc_entries = read_csv(INV / "pc_tw_entries.csv")
    plan_old = read_csv(ALIGN / "xbox_translation_plan.csv")
    old_plan_by_key = {
        (int(r["entry_id"]), int(r["string_index"])): r for r in plan_old
    }
    old_plan_by_text = {}
    for r in plan_old:
        if r["plan_status"] == "translate":
            old_plan_by_text.setdefault(r["text"], r)

    xb_by = collections.defaultdict(list)
    pc_by = collections.defaultdict(list)
    for r in xb_base:
        xb_by[r["entry_id"]].append(r)
    for r in pc_base:
        pc_by[r["entry_id"]].append(r)
    # Keep the extra metadata needed by the caption builder and statuses.
    old_plan_by_key = collections.defaultdict(
        dict, {k: v for k, v in old_plan_by_key.items()}
    )

    corrections = {
        "caption_base_files_rebuilt": 0,
        "caption_base_rows_nonblank": 0,
        "caption_base_rows_new": 0,
        "caption_blank_rows_skipped": 0,
        "caption_max_time_error": 0,
        "event_table_extra_rows": 0,
        "scenario_extra_rows": 0,
        "sysmes_extra_rows": 0,
        "pc_scenario_extra_rows": 0,
        "pc_sysmes_extra_rows": 0,
    }
    new_rows_by_entry: dict[tuple[str, int], list[dict]] = {}

    # ---- rebuild all 93 caption entries from raw timing/string pairs ------
    caption_rows: dict[int, list[dict]] = {}
    base_caption_all: dict[int, list[dict]] = {}
    extra_caption_rows: dict[int, list[dict]] = {}
    for eid in range(3123, 3216):
        raw_rows = parse_full_caption_rows(xb_archive, "xbox360", eid)
        if eid <= 3193:
            corrections["caption_base_files_rebuilt"] += 1
            base_caption_all[eid] = raw_rows
            nonblank = [r for r in raw_rows if r["text"].strip()]
            corrections["caption_blank_rows_skipped"] += len(raw_rows) - len(nonblank)
            corrections["caption_base_rows_nonblank"] += len(nonblank)
            caption_rows[eid] = nonblank
        else:
            # Extra XL captions are unchanged and already have their source
            # rows/translation memory.  Keep them as originally planned.
            extra_caption_rows[eid] = raw_rows

    # Re-align only nonblank base Xbox caption rows against the 818-row PC
    # timing table.  Blank timed slots are left untouched in the game data.
    pc_usage = read_csv(INV / "pc_caption_timing_usage.csv")
    usage_by_xb = collections.defaultdict(list)
    for r in pc_usage:
        usage_by_xb[int(r["xbox_caption_sequence_candidate"])].append(r)
    for rows in usage_by_xb.values():
        rows.sort(key=lambda r: int(r["caption_position"]))
    caption_line_map = {}
    caption_maps_ok = True
    for eid in range(3123, 3194):
        xc = caption_rows[eid]
        pr = usage_by_xb[eid]
        maps = align_captions(xc, pr)
        if len(maps) != len(xc):
            caption_maps_ok = False
        for i, j in maps:
            c = xc[i]
            p = pr[j]
            err = abs(c["caption_start"] - int(p["timing_start_raw"])) + abs(
                c["caption_end"] - int(p["timing_end_raw"])
            )
            corrections["caption_max_time_error"] = max(
                corrections["caption_max_time_error"], err
            )
            key = (eid, c["caption_index"])
            caption_line_map[key] = {
                "pc_entry": p["bns_entry_id"],
                "pc_string_index": p["caption_id"],
                "pc_text": p["text"],
                "pc_source_path": p["source_path"],
                "match_kind": "movie_caption",
                "match_similarity": f"{similarity(c['text'], p['text']):.6f}",
                "xbox_caption_index": c["caption_index"],
                "xbox_start": c["caption_start"],
                "xbox_end": c["caption_end"],
                "pc_start": p["timing_start_raw"],
                "pc_end": p["timing_end_raw"],
                "time_error": err,
            }
        if len(maps) != len(xc):
            print(
                f"WARNING caption {eid}: mapped {len(maps)} of {len(xc)} nonblank rows",
                flush=True,
            )

    # ---- recover extra strings in scenarios, sysmes, and event tables -----
    # Xbox scenarios: include rows omitted from both paired and unpaired
    # scenario containers.
    xb_scen_ids = sorted(
        int(r["entry_id"]) for r in xb_entries if r["category"] == "scenario"
    )
    xb_scen_rows: dict[int, list[dict]] = {}
    for eid in xb_scen_ids:
        data, _, _ = entry_payload(xb_archive, eid)
        rows, added = augment_from_structure(
            data, "xbox360", eid, "scenario", xb_by[eid],
            encoding="cp932", endian=">",
        )
        xb_scen_rows[eid] = rows
        corrections["scenario_extra_rows"] += len(added)
        if added:
            new_rows_by_entry[("xbox360", eid)] = added

    # Xbox sysmes: one structural table line was missed by the old scan.
    xdata, _, _ = entry_payload(xb_archive, 64)
    xb_sys_rows, added = augment_from_structure(
        xdata, "xbox360", 64, "sysmes", xb_by[64], encoding="cp932", endian=">"
    )
    corrections["sysmes_extra_rows"] = len(added)
    if added:
        new_rows_by_entry[("xbox360", 64)] = added

    # Only string-table rows are used for event scripts.  The version-1
    # script binaries produce many false positives under a raw whole-entry
    # scan; tables are explicit and reliable.
    event_ids = sorted(
        int(r["entry_id"]) for r in xb_entries if r["category"] == "event_script"
    )
    xb_event_rows: dict[int, list[dict]] = {}
    for eid in event_ids:
        data, _, _ = entry_payload(xb_archive, eid)
        rows, added = augment_from_structure(
            data, "xbox360", eid, "event_script", xb_by[eid],
            encoding="cp932", endian=">", table_only=True,
        )
        xb_event_rows[eid] = rows
        corrections["event_table_extra_rows"] += len(added)
        if added:
            new_rows_by_entry[("xbox360", eid)] = added

    # PC source rows: same structural recovery on the 341 official Chinese
    # scenario entries and the one system-message entry.
    pc_scen_ids = sorted(
        int(r["entry_id"]) for r in pc_entries if r["category"] == "scenario"
    )
    pc_scen_rows: dict[int, list[dict]] = {}
    for eid in pc_scen_ids:
        data, _, _ = entry_payload(pc_archive, eid)
        rows, added = augment_from_structure(
            data, "pc_tw", eid, "scenario", pc_by[eid],
            encoding="cp950", endian="<", source_path=pc_by[eid][0]["source_path"] if pc_by[eid] else "",
        )
        pc_scen_rows[eid] = rows
        corrections["pc_scenario_extra_rows"] += len(added)

    pdata, _, _ = entry_payload(pc_archive, 71)
    pc_sys_rows, added = augment_from_structure(
        pdata, "pc_tw", 71, "sysmes", pc_by[71],
        encoding="cp950", endian="<", source_path=pc_by[71][0]["source_path"] if pc_by[71] else "",
    )
    corrections["pc_sysmes_extra_rows"] = len(added)

    # ---- line-level maps --------------------------------------------------
    line_map: dict[tuple[int, int, str], dict] = {}

    # Base captions map by raw caption index and complete nonblank row set.
    for (eid, cidx), info in caption_line_map.items():
        # The row object is looked up by entry/raw caption index below.
        line_map[("xbox360", eid, f"caption:{cidx}")] = info

    # Paired scenarios.  The old container map was validated by semantic
    # similarity and remains authoritative for which files correspond.
    container_map = json.loads(
        (ROOT / "analysis/scenario_container_map.json").read_text(encoding="utf-8")
    )
    scenario_maps = {}
    unmatched_pc = []
    for rec in container_map:
        pid = int(rec["pc_entry"])
        xid = int(rec["xbox_entry"])
        pr = pc_scen_rows[pid]
        xr = xb_scen_rows[xid]
        matches = align_pair(pr, xr)
        matched_pc = {a for a, _ in matches}
        for a, b in matches:
            p, x = pr[a], xr[b]
            line_map[("xbox360", xid, f"offset:{x['offset']}")] = {
                "pc_entry": str(pid),
                "pc_string_index": str(p["string_index"]),
                "pc_text": p["text"],
                "pc_source_path": p["source_path"],
                "match_kind": "scenario",
                "match_similarity": f"{similarity(p['text'], x['text']):.6f}",
            }
        for a, p in enumerate(pr):
            if a not in matched_pc:
                unmatched_pc.append(
                    {
                        "pc_entry": pid,
                        "pc_string_index": p["string_index"],
                        "text": p["text"],
                    }
                )
        scenario_maps[xid] = {
            "pc_entry": pid,
            "pc_strings": len(pr),
            "xbox_strings": len(xr),
            "aligned_pc_strings": len(matches),
            "unmatched_pc_strings": len(pr) - len(matches),
        }

    # Sysmes.
    sys_matches = align_pair(pc_sys_rows, xb_sys_rows)
    matched_xb = set()
    for a, b in sys_matches:
        p, x = pc_sys_rows[a], xb_sys_rows[b]
        matched_xb.add(b)
        line_map[("xbox360", 64, f"offset:{x['offset']}")] = {
            "pc_entry": "71",
            "pc_string_index": str(p["string_index"]),
            "pc_text": p["text"],
            "pc_source_path": p["source_path"],
            "match_kind": "sysmes",
            "match_similarity": f"{similarity(p['text'], x['text']):.6f}",
        }

    # ---- assemble final Xbox rows ----------------------------------------
    # Start from the old rows, then replace the changed buckets.
    row_groups: dict[str, list[dict]] = {}
    # Scenarios, sysmes, event scripts and captions are rebuilt.
    for eid in xb_scen_ids:
        row_groups[f"scenario:{eid}"] = xb_scen_rows[eid]
    row_groups["sysmes:64"] = xb_sys_rows
    for eid in event_ids:
        row_groups[f"event_script:{eid}"] = xb_event_rows[eid]
    for eid in range(3123, 3194):
        row_groups[f"movie_caption:{eid}"] = caption_rows[eid]
    for eid in range(3194, 3216):
        # Use the old extracted rows for unchanged extra captions; their
        # translation memory is already based on these rows.
        row_groups[f"movie_caption:{eid}"] = [
            r for r in xb_by[eid] if r["text"].strip()
        ]
    # All other categories keep their old rows.
    for eid in sorted(xb_by):
        if (
            eid in xb_scen_ids
            or eid == 64
            or eid in event_ids
            or 3123 <= eid <= 3215
        ):
            continue
        row_groups[f"other:{eid}"] = xb_by[eid]

    # Translation memory from all existing translated units, keyed by exact
    # source text.  Supplemental work is generated for anything not present.
    translated_json = ALIGN / "translated" / "translated_units.json"
    translated = json.loads(translated_json.read_text(encoding="utf-8"))
    trans_by_text = {x["source_text"]: x["translation"] for x in translated}

    plan = []

    def append_row(row: dict, group_key: str) -> None:
        row = normalize_row(row) if not isinstance(row["is_placeholder"], bool) else copy.copy(row)
        # Look up the new alignment record.  Captions use raw caption_index;
        # others use raw offset.  Offset is also unique within each entry.
        if row["category"] == "movie_caption" and "caption_index" in row:
            key = ("xbox360", row["entry_id"], f"caption:{row['caption_index']}")
        else:
            key = ("xbox360", row["entry_id"], f"offset:{row['offset']}")
        mapping = line_map.get(key)
        status = "translate"
        p = mapping

        # Extra captions keep the already-planned reuse-TM statuses (if any).
        if 3194 <= row["entry_id"] <= 3215 and mapping is None:
            old = old_plan_by_key.get((row["entry_id"], row["string_index"]))
            if old and old["plan_status"] == "reuse_tm_exact":
                status = "reuse_tm_exact"
                p = {"pc_text": old["pc_source_text"]}
        if row["is_placeholder"] or not row["text"].strip():
            status = "keep_original"
            p = None
        elif mapping is not None or status == "reuse_tm_exact":
            status = "reuse_tm_exact" if status == "reuse_tm_exact" else "reuse_pc"
        out = {
            "archive": row["archive"],
            "entry_id": row["entry_id"],
            "category": row["category"],
            "source_path": row.get("source_path", ""),
            "encoding": row.get("encoding", "cp932"),
            "string_index": row["string_index"],
            "offset": row["offset"],
            "raw_len": row["raw_len"],
            "text": row["text"],
            "decoded_raw": row.get("decoded_raw", ""),
            "han": row["han"],
            "kana": row["kana"],
            "is_placeholder": "True" if row["is_placeholder"] else "False",
            "extraction_method": row.get("extraction_method", ""),
            "plan_status": status,
            "pc_source_entry": (p or {}).get("pc_entry", ""),
            "pc_source_string_index": (p or {}).get("pc_string_index", ""),
            "pc_source_text": (p or {}).get("pc_text", ""),
            "match_kind": (p or {}).get("match_kind", ""),
            "match_similarity": (p or {}).get("match_similarity", ""),
            "pc_source_path": (p or {}).get("pc_source_path", ""),
            "notes": "",
            "final_text": "",
            "translation_source": "",
        }
        if row["category"] == "movie_caption" and "caption_index" in row:
            out["caption_index"] = row["caption_index"]
        if row["category"] == "scenario" and row["entry_id"] in scenario_maps:
            out["xbox_container_pair"] = scenario_maps[row["entry_id"]]["pc_entry"]
        plan.append(out)

    for group_key, rows in row_groups.items():
        for row in rows:
            append_row(row, group_key)

    # Exact-Japanese TM reuse: compute the full set of official translations
    # first, then make a second pass over unmapped rows.  This avoids making
    # the result depend on the order in which entries were processed.
    reuse_tm_source: dict[str, collections.Counter] = collections.defaultdict(collections.Counter)
    for r in plan:
        if r["plan_status"] == "reuse_pc" and r["pc_source_text"]:
            reuse_tm_source[r["text"]][r["pc_source_text"]] += 1
    for r in plan:
        if r["plan_status"] != "translate":
            continue
        variants = reuse_tm_source.get(r["text"])
        if not variants:
            continue
        pc_text, count = variants.most_common(1)[0]
        r["plan_status"] = "reuse_tm_exact"
        r["pc_source_text"] = pc_text
        r["match_kind"] = "exact_japanese_text"
        r["notes"] = f"copied from {count} already-aligned Xbox line(s)"

    # Resolve final visible strings for reused and already-translated rows.
    for r in plan:
        if r["plan_status"] == "keep_original":
            r["final_text"] = r["text"]
            r["translation_source"] = "original"
        elif r["plan_status"] in ("reuse_pc", "reuse_tm_exact"):
            r["final_text"] = CC.convert(r["pc_source_text"])
            r["translation_source"] = (
                "pc_official" if r["plan_status"] == "reuse_pc" else "pc_official_tm"
            )
        elif r["plan_status"] == "translate":
            r["final_text"] = trans_by_text.get(r["text"], "")
            if r["final_text"]:
                r["translation_source"] = "existing_units"

    # Assign stable row IDs and sort for readability.
    plan.sort(key=lambda r: (r["entry_id"], r["offset"]))
    for i, r in enumerate(plan, 1):
        r["row_id"] = f"X{i:05d}"
    fields = [
        "row_id", "archive", "entry_id", "category", "source_path", "encoding",
        "string_index", "offset", "raw_len", "text", "decoded_raw", "han",
        "kana", "is_placeholder", "extraction_method", "plan_status",
        "pc_source_entry", "pc_source_string_index", "pc_source_text",
        "match_kind", "match_similarity", "pc_source_path", "notes",
        "final_text", "translation_source", "caption_index",
    ]
    write_csv(OUT / "xbox_rows_full.csv", plan, fields)

    # Supplemental units: unique source texts still needing a translation.
    missing = [r for r in plan if r["plan_status"] == "translate" and not r["final_text"]]
    supp_texts = []
    seen = set()
    for r in missing:
        if r["text"] not in seen:
            seen.add(r["text"])
            supp_texts.append(r)
    for i, r in enumerate(supp_texts, 1):
        r["supplemental_unit_id"] = f"S{i:04d}"
    write_csv(OUT / "supplemental_candidates.csv", supp_texts, fields + ["supplemental_unit_id"])

    # Corrected base-caption map is emitted for audit/debugging.
    cm_rows = []
    for (eid, cidx), info in sorted(caption_line_map.items()):
        cm_rows.append(
            {
                "xbox_entry": eid,
                "xbox_caption_index": cidx,
                "xbox_text": next(r["text"] for r in base_caption_all[eid] if r["caption_index"] == cidx),
                **info,
            }
        )
    write_csv(OUT / "caption_line_map_corrected.csv", cm_rows)

    # Old-plan keys for extra captions and non-rebuilt categories are looked
    # up only for the carried-over reuse-TM statuses; record the rules for
    # audit.
    plan_counts = collections.Counter(r["plan_status"] for r in plan)
    supp_by_cat = collections.Counter(r["category"] for r in supp_texts)
    stats = {
        **corrections,
        "caption_maps_all_nonblank": bool(caption_maps_ok and sum(len(caption_rows[e]) for e in range(3123, 3194)) == len(caption_line_map)),
        "caption_pc_extra_rows": len(pc_usage) - len(caption_line_map),
        "caption_max_time_error": corrections["caption_max_time_error"],
        "rows_total": len(plan),
        "rows_without_final_text": sum(not r["final_text"] for r in plan),
        "plan_status_counts": dict(plan_counts),
        "translate_rows_missing_final_text": len(missing),
        "supplemental_unique_units": len(supp_texts),
        "supplemental_unique_chars": sum(len(r["text"]) for r in supp_texts),
        "supplemental_by_category": dict(supp_by_cat),
        "scenario_pairs": len(container_map),
        "pc_unmatched_scenario_rows": len(unmatched_pc),
        "sysmes_aligned": len(sys_matches),
        "sysmes_pc_rows": len(pc_sys_rows),
        "sysmes_xbox_rows": len(xb_sys_rows),
    }
    (OUT / "final_plan_summary.json").write_text(
        json.dumps(stats, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    write_csv(
        OUT / "unmatched_pc_scenario_rows.csv",
        unmatched_pc,
        ["pc_entry", "pc_string_index", "text"],
    )
    print(json.dumps(stats, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
