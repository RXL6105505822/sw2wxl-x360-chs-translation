#!/usr/bin/env python3
"""Independent post-write verification of the v5 LINKDATA_BNS archive.

Derived from analysis/xbox_writeback/verify_final_archive.py.  The expected
changed set additionally includes the 182 narrative-page entries that were
introduced in v4 (2941..3122), because v5 is built on the v4 archive and only
replaces font entry 17.
"""

from __future__ import annotations

import csv
import hashlib
import json
import struct
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "analysis/text_inventory"))
sys.path.insert(0, str(ROOT / "analysis/xbox_writeback"))

from smu2lib import BnsArchive, entry_payload, top_sections
from text_codec import MASTER_CSV, build_codec
from xbox_text_writer import parse_table, split_slot, encode_like
from bns_patch import read_index

SRC = ROOT / "sources/xbox360_jpn_extracted/game/data/linkdata"
STAGE = Path(__file__).resolve().parent / "bns"
OUT = Path(__file__).resolve().parent / "final_archive_verify_v5.json"


def main() -> None:
    codec = build_codec()
    with MASTER_CSV.open(encoding="utf-8-sig", newline="") as f:
        rows = list(csv.DictReader(f))
    patch_rows = [r for r in rows if r["writeback"] == "patch"]
    by_entry = defaultdict(list)
    by_cat = defaultdict(list)
    for r in patch_rows:
        by_entry[int(r["entry_id"])].append(r)
        by_cat[r["category"]].append(r)
    orig = BnsArchive(SRC, "LINKDATA_BNS.IDX", "LINKDATA_BNS.LNK", ">")
    pat = BnsArchive(STAGE, "LINKDATA_BNS.IDX", "LINKDATA_BNS.LNK", ">")
    cache_o = {}
    cache_p = {}

    def d_orig(eid):
        if eid not in cache_o:
            cache_o[eid], _, _ = entry_payload(orig, eid)
        return cache_o[eid]

    def d_pat(eid):
        if eid not in cache_p:
            cache_p[eid], _, _ = entry_payload(pat, eid)
        return cache_p[eid]

    fails = []
    checked = Counter()

    # --- archive-level integrity and unchanged entries ---------------------
    for tag, base in (("orig", SRC), ("stage", STAGE)):
        magic, count, total, unk, entries = read_index(base / "LINKDATA_BNS.IDX")
        lnk = (base / "LINKDATA_BNS.LNK").stat().st_size
        assert magic == b"SM4L", tag
        assert count == 3348, tag
        assert total * 2048 == lnk, (tag, total, lnk)
    _, _, _, _, e_orig = read_index(SRC / "LINKDATA_BNS.IDX")
    _, _, _, _, e_pat = read_index(STAGE / "LINKDATA_BNS.IDX")
    changed_idx = {i for i in range(3348) if e_orig[i] != e_pat[i]}
    expected_changed = set(by_entry) | {17} | set(range(2941, 3123))
    if changed_idx != expected_changed:
        fails.append(
            {"check": "changed index set", "extra": sorted(changed_idx - expected_changed)[:20],
             "missing": sorted(expected_changed - changed_idx)[:20]}
        )
    for i in range(3348):
        if i not in changed_idx:
            checked["unchanged_index_entries"] += 1

    # --- font entry ---------------------------------------------------------
    font = (Path(__file__).resolve().parent / "final_font/entry17_font_v5.bin").read_bytes()
    if d_pat(17) != font or len(font) != 0x800030:
        fails.append({"check": "font entry 17"})
    else:
        checked["font_entry"] = 1

    # --- captions -----------------------------------------------------------
    for eid in range(3123, 3216):
        rs = sorted(by_entry.get(eid, []), key=lambda r: int(r["offset"]))
        if not rs:
            continue
        o = d_orig(eid)
        p = d_pat(eid)
        cnt = struct.unpack_from(">I", o, 0)[0]
        hdr = 4 + 8 * cnt
        if o[:hdr] != p[:hdr]:
            fails.append({"check": "caption header/times", "entry": eid})
        pos = hdr
        for r in rs:
            e = o.find(b"\0", pos)
            raw = o[pos:e]
            pos = e + 1
            pre, suf = split_slot(raw, r["text"])
            exp = pre + encode_like(codec, r["final_text"], raw) + suf
            pe = p.find(b"\0", r and 0)  # placeholder never used
            # read new string sequentially from the patched entry
            if r is rs[0]:
                ppos = hdr
            pend = p.find(b"\0", ppos)
            got = p[ppos:pend]
            ppos = pend + 1
            if got != exp:
                fails.append({"check": "caption string", "row": r["row_id"]})
            checked["captions"] += 1
        if pos != len(o) or ppos != len(p):
            fails.append({"check": "caption length", "entry": eid, "o": pos, "p": ppos, "lo": len(o), "lp": len(p)})

    # --- telops -------------------------------------------------------------
    for r in by_cat["movie_telop"]:
        eid = int(r["entry_id"])
        o, p = d_orig(eid), d_pat(eid)
        off, ln = int(r["offset"]), int(r["raw_len"])
        pre, suf = split_slot(o[off : off + ln], r["text"])
        exp = pre + encode_like(codec, r["final_text"], o[off : off + ln]) + suf
        got = p[off : off + ln]
        if not got.startswith(exp) or any(got[len(exp) :]):
            fails.append({"check": "telop", "row": r["row_id"]})
        checked["telops"] += 1

    # --- dictionary ---------------------------------------------------------
    for eid in (90, 91):
        o, p = d_orig(eid), d_pat(eid)
        if len(o) != len(p):
            fails.append({"check": "dictionary length", "entry": eid})
        for r in by_entry.get(eid, []):
            off, ln = int(r["offset"]), int(r["raw_len"])
            pre, suf = split_slot(o[off : off + ln], r["text"])
            body = pre + codec.encode(r["final_text"], crlf=True) + suf
            if p[off : off + len(body)] != body or p[off + len(body)] != 0:
                fails.append({"check": "dictionary string", "row": r["row_id"]})
            checked["dictionary"] += 1

    # --- tables and inline event strings -----------------------------------
    table_rows = 0
    inline_rows = 0
    for eid in sorted(by_entry):
        rs = by_entry[eid]
        cats = {r["category"] for r in rs}
        if not cats & {"scenario", "sysmes", "event_script"}:
            continue
        cat = next(iter(cats))
        o, p = d_orig(eid), d_pat(eid)
        if cat == "sysmes":
            cands = range(0, len(o) - 8, 2)
        else:
            cands = sorted(set([0] + list(top_sections(o, ">") or [])))
        tabs = []
        for c in cands:
            t = parse_table(o, c)
            if t is not None and (cat != "event_script" or t.start == 0):
                tabs.append(t)
        startmap = {}
        for t in tabs:
            for i, s in enumerate(t.starts):
                startmap[s] = (t, i)
        mapped = {}
        for r in rs:
            off = int(r["offset"])
            for delta in (0, 1, 2):
                hit = startmap.get(off + delta)
                if not hit:
                    continue
                t, i = hit
                try:
                    pre, suf = split_slot(t.raws[i], r["text"])
                except Exception:
                    continue
                mapped[r["row_id"]] = (t, i, pre, suf, delta)
                break
        if mapped:
            # verify every rebuilt table has sorted, in-bounds offsets and all row strings match
            rebuilt = {t.start for t, *_ in mapped.values()}
            for t in tabs:
                if t.start not in rebuilt:
                    continue
                cnt = struct.unpack_from(">I", p, t.start)[0]
                offs = list(struct.unpack_from(f">{cnt}I", p, t.start + 4))
                if cnt != t.count or any(offs[i] >= offs[i + 1] for i in range(cnt - 1)):
                    fails.append({"check": "table offsets order", "entry": eid, "table": t.start})
                for off in offs:
                    if t.start + off >= len(p):
                        fails.append({"check": "table offset bounds", "entry": eid, "table": t.start})
                        break
            for r in rs:
                if r["row_id"] not in mapped:
                    fails.append({"check": "row table unmapped", "row": r["row_id"]})
                    continue
                t, i, pre, suf, delta = mapped[r["row_id"]]
                new_off = struct.unpack_from(">I", p, t.start + 4 + 4 * i)[0]
                start = t.start + new_off
                end = p.find(b"\0", start)
                if end < 0:
                    fails.append({"check": "table string NUL", "row": r["row_id"]})
                    continue
                exp = pre + encode_like(codec, r["final_text"], t.raws[i]) + suf
                if p[start:end] != exp:
                    fails.append({"check": "table string", "row": r["row_id"]})
                table_rows += 1
                checked["tables"] += 1
            continue
        # inline event strings
        for r in rs:
            off, ln = int(r["offset"]), int(r["raw_len"])
            raw = o[off : off + ln]
            pre, suf = split_slot(raw, r["text"])
            exp = pre + encode_like(codec, r["final_text"], raw) + suf
            got = p[off : off + ln]
            if not got.startswith(exp) or any(got[len(exp) :]):
                fails.append({"check": "inline string", "row": r["row_id"]})
            inline_rows += 1
            checked["inline"] += 1

    total = sum(
        checked[k]
        for k in ("captions", "telops", "dictionary", "tables", "inline")
    )
    result = {
        "checked_rows": total,
        "expected_rows": len(patch_rows),
        "counts": dict(checked),
        "failures": len(fails),
        "failure_details": fails[:50],
        "index": {
            "changed_entry_count": len(changed_idx),
            "expected_changed_entry_count": len(expected_changed),
        },
        "hashes": {
            "xex": hashlib.sha256(STAGE.parent.parent.parent.parent.joinpath("xex_placeholder").read_bytes()).hexdigest()
            if False else None,
            "idx": hashlib.sha256((STAGE / "LINKDATA_BNS.IDX").read_bytes()).hexdigest(),
            "lnk": hashlib.sha256((STAGE / "LINKDATA_BNS.LNK").read_bytes()).hexdigest(),
            "font": hashlib.sha256(font).hexdigest(),
        },
    }
    OUT.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({k: v for k, v in result.items() if k != "failure_details"}, ensure_ascii=False, indent=2))
    if fails:
        for f in fails[:20]:
            print("FAIL", f)
        raise SystemExit(f"{len(fails)} verification failures")
    if total != len(patch_rows):
        raise SystemExit(f"row coverage {total} != {len(patch_rows)}")
    print("VERIFIED ALL", total, "PATCHED ROWS")


if __name__ == "__main__":
    main()
