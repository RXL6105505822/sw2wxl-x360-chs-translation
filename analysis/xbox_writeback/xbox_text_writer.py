#!/usr/bin/env python3
"""Write the translated text back into the Xbox 360 LINKDATA_BNS archive.

Usage:
    python xbox_text_writer.py            # dry-run audit, no large files written
    python xbox_text_writer.py --write    # build patched IDX/LNK under build/final_stage

Handled layouts
---------------
* movie_caption entries (3123..3215): count + 2*count times + NUL strings;
  rebuilt in order, preserving leading/trailing non-text bytes.
* movie_telop entries: fixed slots, in-place replacement preserving the
  leading control bytes; skipped overflow rows remain original.
* dictionary entries 90/91: LZP2 payload decompressed and edited in place,
  written back raw (CRLF preserved, slot zero-padding retained).
* scenario / sysmes / event-script string tables: every table string is
  re-appended at the end of the entry in index order and all table offsets
  are rewritten; source prefixes/suffixes (including @voice tags) survive.
* event-script v1 inline strings: in-place replacement preserving the leading
  control bytes and strict zero padding; no zero-padding extension is used.
"""

from __future__ import annotations

import argparse
import csv
import json
import re
import shutil
import struct
import sys
from collections import Counter, defaultdict
from dataclasses import dataclass, field
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "analysis/text_inventory"))
sys.path.insert(0, str(ROOT / "analysis/xbox_writeback"))

from smu2lib import BnsArchive, entry_payload, top_sections
from text_codec import BASE_XEX_FILE, MASTER_CSV, build_codec
from bns_patch import patch_archive

SRC_DIR = ROOT / "sources/xbox360_jpn_extracted/game/data/linkdata"
REPORT = ROOT / "analysis/xbox_writeback/text_writeback_report.json"
STAGE_LINKDATA = ROOT / "build/final_stage/game/data/linkdata"


class SlotMatchError(ValueError):
    pass


def split_slot(raw: bytes, text: str) -> tuple[bytes, bytes]:
    """Split a raw string slot into non-display prefix, source text, suffix."""
    enc = text.encode("cp932", errors="ignore")
    if enc:
        pos = raw.find(enc)
        if pos >= 0:
            return raw[:pos], raw[pos + len(enc) :]
    # Rare characters (e.g. 誾) use IBM-extension CP932 codes in the archive
    # that Python decodes but re-encodes differently.  Align through decoded
    # text instead.
    dec = raw.decode("cp932", errors="replace")
    idx = dec.find(text)
    if idx >= 0:
        pre_s = dec[:idx]
        suf_s = dec[idx + len(text) :]
        try:
            pre = pre_s.encode("cp932")
            suf = suf_s.encode("cp932")
        except UnicodeEncodeError:
            pre = pre_s.encode("cp932", errors="replace")
            suf = suf_s.encode("cp932", errors="replace")
        if raw.startswith(pre) and raw.endswith(suf) and len(pre) + len(suf) <= len(raw):
            return pre, suf
    raise SlotMatchError(
        f"cannot locate source text in slot: raw={raw[:80].hex(' ')} text={text[:60]!r}"
    )


@dataclass
class Table:
    start: int
    count: int
    offsets: list[int]
    raws: list[bytes] = field(default_factory=list)

    @property
    def starts(self) -> list[int]:
        return [self.start + o for o in self.offsets]


def parse_table(d: bytes, start: int) -> Table | None:
    if start < 0 or start + 8 > len(d):
        return None
    cnt = struct.unpack_from(">I", d, start)[0]
    if cnt < 1 or cnt > 20000:
        return None
    if start + 4 + 4 * cnt > len(d):
        return None
    offs = list(struct.unpack_from(f">{cnt}I", d, start + 4))
    if offs[0] != 4 + 4 * cnt:
        return None
    for i in range(1, cnt):
        if offs[i] <= offs[i - 1]:
            return None
    if start + offs[-1] >= len(d):
        return None
    raws = []
    for off in offs:
        s = start + off
        e = d.find(b"\0", s)
        if e < 0:
            return None
        raws.append(d[s:e])
    if not any(raws):
        return None
    return Table(start, cnt, offs, raws)


def encode_like(codec, final_text: str, raw: bytes) -> bytes:
    if b"\r\n" in raw or b"\r" in raw:
        return codec.encode(final_text, crlf=True)
    return codec.encode(final_text)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--write", action="store_true")
    ap.add_argument("--out-dir", default=str(STAGE_LINKDATA))
    args = ap.parse_args()

    codec = build_codec(BASE_XEX_FILE, MASTER_CSV)
    with MASTER_CSV.open(encoding="utf-8-sig", newline="") as f:
        rows = list(csv.DictReader(f))
    patch_rows = [r for r in rows if r["writeback"] == "patch"]
    by_entry: dict[int, list[dict]] = defaultdict(list)
    for r in patch_rows:
        by_entry[int(r["entry_id"])].append(r)
    by_category: dict[str, list[dict]] = defaultdict(list)
    for r in patch_rows:
        by_category[r["category"]].append(r)

    archive = BnsArchive(SRC_DIR, "LINKDATA_BNS.IDX", "LINKDATA_BNS.LNK", ">")
    data_cache: dict[int, bytes] = {}

    def data(eid: int) -> bytes:
        if eid not in data_cache:
            data_cache[eid], _, _ = entry_payload(archive, eid)
        return data_cache[eid]

    changes: dict[int, bytes] = {}
    stats = {
        "captions": Counter(),
        "telops": Counter(),
        "dictionary": Counter(),
        "tables": Counter(),
        "inline": Counter(),
        "suffix_preserved": Counter(),
        "prefix_preserved": Counter(),
    }
    errors: list[str] = []

    # ------------------------------------------------------------------ captions
    for eid in range(3123, 3216):
        d = data(eid)
        cnt = struct.unpack_from(">I", d, 0)[0]
        hdr = 4 + 8 * cnt
        pos = hdr
        parsed = []
        for _ in range(cnt):
            e = d.find(b"\0", pos)
            if e < 0:
                errors.append(f"caption entry {eid}: missing NUL")
                break
            parsed.append((pos, d[pos:e]))
            pos = e + 1
        rs = sorted(by_entry.get(eid, []), key=lambda r: int(r["offset"]))
        if eid == 3151 and not rs:
            stats["captions"]["entries_untouched"] += 1
            continue
        if len(rs) != cnt:
            errors.append(f"caption entry {eid}: {len(rs)} rows vs count {cnt}")
            continue
        out = bytearray(d[:hdr])
        for (s0, raw), r in zip(parsed, rs):
            if int(r["offset"]) != s0:
                errors.append(
                    f"caption {r['row_id']}: offset {r['offset']} != parsed {s0}"
                )
            try:
                pre, suf = split_slot(raw, r["text"])
                new = pre + encode_like(codec, r["final_text"], raw) + suf
            except Exception as exc:  # noqa: BLE001
                errors.append(f"caption {r['row_id']}: {exc}")
                new = raw
            out += new + b"\0"
            stats["captions"]["rows"] += 1
            if pre:
                stats["captions"]["prefix_rows"] += 1
            if suf:
                stats["captions"]["suffix_rows"] += 1
        if not any(e.startswith(f"caption entry {eid}:") for e in errors):
            changes[eid] = bytes(out)
            stats["captions"]["entries"] += 1

    # ------------------------------------------------------------------- telops
    telop_buf: dict[int, bytearray] = {}
    for r in by_category["movie_telop"]:
        eid = int(r["entry_id"])
        d = data(eid)
        if eid not in telop_buf:
            telop_buf[eid] = bytearray(d)
        o, ln = int(r["offset"]), int(r["raw_len"])
        raw = d[o : o + ln]
        try:
            pre, suf = split_slot(raw, r["text"])
            new = pre + encode_like(codec, r["final_text"], raw) + suf
        except Exception as exc:  # noqa: BLE001
            errors.append(f"telop {r['row_id']}: {exc}")
            continue
        if len(new) > ln:
            errors.append(
                f"telop {r['row_id']}: new {len(new)} bytes > slot {ln}"
            )
            continue
        telop_buf[eid][o : o + ln] = new + b"\0" * (ln - len(new))
        stats["telops"]["rows"] += 1
        if pre:
            stats["telops"]["prefix_rows"] += 1
        if suf:
            stats["telops"]["suffix_rows"] += 1
    for eid, buf in telop_buf.items():
        changes[eid] = bytes(buf)
        stats["telops"]["entries"] += 1

    # --------------------------------------------------------------- dictionary
    for eid in sorted({int(r["entry_id"]) for r in by_category["dictionary"]}):
        d = data(eid)
        out = bytearray(d)
        for r in by_entry[eid]:
            o, ln = int(r["offset"]), int(r["raw_len"])
            raw = d[o : o + ln]
            try:
                pre, suf = split_slot(raw, r["text"])
                body = pre + codec.encode(r["final_text"], crlf=True) + suf
            except Exception as exc:  # noqa: BLE001
                errors.append(f"dictionary {r['row_id']}: {exc}")
                continue
            nul = d.find(b"\0", o)
            if nul < 0:
                errors.append(f"dictionary {r['row_id']}: no NUL")
                continue
            z = nul
            while z < len(d) and d[z] == 0:
                z += 1
            capacity = z - o - 1
            if len(body) > capacity:
                errors.append(
                    f"dictionary {r['row_id']}: new {len(body)} > capacity {capacity}"
                )
                continue
            out[o : o + capacity + 1] = body + b"\0" + b"\0" * (capacity - len(body))
            stats["dictionary"]["rows"] += 1
            if pre:
                stats["dictionary"]["prefix_rows"] += 1
            if suf:
                stats["dictionary"]["suffix_rows"] += 1
        changes[eid] = bytes(out)
        stats["dictionary"]["entries"] += 1

    # ---------------------------------------------------------- tables + inline
    table_entries = 0
    inline_entries = 0
    unmatched_table_rows = []
    for eid in sorted(by_entry):
        rs = by_entry[eid]
        cats = {r["category"] for r in rs}
        if not cats & {"scenario", "sysmes", "event_script"}:
            continue
        if len(cats) != 1:
            errors.append(f"entry {eid}: mixed categories {cats}")
            continue
        cat = next(iter(cats))
        d = data(eid)
        if cat == "sysmes":
            candidates = range(0, len(d) - 8, 2)
        elif cat == "movie_caption":
            continue
        else:
            candidates = sorted(set([0] + list(top_sections(d, ">") or [])))
        tables: list[Table] = []
        for cand in candidates:
            t = parse_table(d, cand)
            if t is not None:
                tables.append(t)
        # Drop accidental candidates that cannot be tables of this entry.
        if cat == "event_script":
            tables = [t for t in tables if t.start == 0]
        # map starts -> (table, index)
        startmap: dict[int, list[tuple[Table, int]]] = defaultdict(list)
        for t in tables:
            for i, s in enumerate(t.starts):
                startmap[s].append((t, i))

        mapped: dict[int, list[tuple[Table, int, bytes, bytes]]] = defaultdict(list)
        row_table_idx: dict[str, tuple[int, int]] = {}
        for r in rs:
            o = int(r["offset"])
            hit = None
            for delta in (0, 1, 2):
                for t, i in startmap.get(o + delta, []):
                    raw = t.raws[i]
                    try:
                        pre, suf = split_slot(raw, r["text"])
                    except SlotMatchError:
                        continue
                    hit = (t, i, pre, suf, delta)
                    break
                if hit:
                    break
            if not hit:
                unmatched_table_rows.append((r["row_id"], eid, cat, o))
                continue
            t, i, pre, suf, delta = hit
            if (t.start, i) in row_table_idx.values() and any(
                k != r["row_id"] and v == (t.start, i) for k, v in row_table_idx.items()
            ):
                errors.append(f"row {r['row_id']}: duplicate table index {t.start}:{i}")
            row_table_idx[r["row_id"]] = (t.start, i)
            mapped[t.start].append((i, r, pre, suf))

        if not mapped:
            # Pure inline event strings.
            if cat != "event_script":
                errors.append(f"entry {eid} ({cat}): no table rows mapped")
                continue
            out = bytearray(d)
            for r in rs:
                o, ln = int(r["offset"]), int(r["raw_len"])
                raw = d[o : o + ln]
                try:
                    pre, suf = split_slot(raw, r["text"])
                    new = pre + encode_like(codec, r["final_text"], raw) + suf
                except Exception as exc:  # noqa: BLE001
                    errors.append(f"inline {r['row_id']}: {exc}")
                    continue
                if len(new) > ln:
                    errors.append(
                        f"inline {r['row_id']}: new {len(new)} > slot {ln}: {r['final_text']!r}"
                    )
                    continue
                out[o : o + ln] = new + b"\0" * (ln - len(new))
                stats["inline"]["rows"] += 1
                if pre:
                    stats["inline"]["prefix_rows"] += 1
                if suf:
                    stats["inline"]["suffix_rows"] += 1
            changes[eid] = bytes(out)
            inline_entries += 1
            continue

        # Some entries could contain both a mapped table and inline rows; in
        # this data set scenario/sysmes rows are all table-backed, and the
        # event table entries (2522/2523) contain only table rows.
        unmatched = [r for r in rs if r["row_id"] not in row_table_idx]
        if unmatched:
            if cat == "event_script":
                errors.append(
                    f"entry {eid}: mixed mapped/unmapped event rows: "
                    f"{[r['row_id'] for r in unmatched[:5]]}"
                )
            else:
                errors.append(
                    f"entry {eid} ({cat}): {len(unmatched)} rows not mapped: "
                    f"{[(r['row_id'], r['offset']) for r in unmatched[:5]]}"
                )
            continue

        out = bytearray(d)
        cursor = len(out)
        for t in tables:
            if t.start not in mapped:
                continue
            idx_rows = {i: (r, pre, suf) for i, r, pre, suf in mapped[t.start]}
            new_offsets = []
            for i in range(t.count):
                raw = t.raws[i]
                if i in idx_rows:
                    r, pre, suf = idx_rows[i]
                    try:
                        new = pre + encode_like(codec, r["final_text"], raw) + suf
                    except Exception as exc:  # noqa: BLE001
                        errors.append(f"table {r['row_id']}: {exc}")
                        new = raw
                    else:
                        stats["tables"]["rows"] += 1
                        if pre:
                            stats["tables"]["prefix_rows"] += 1
                        if suf:
                            stats["tables"]["suffix_rows"] += 1
                else:
                    new = raw
                new_offsets.append(cursor - t.start)
                out += new + b"\0"
                cursor += len(new) + 1
            struct.pack_into(f">{t.count}I", out, t.start + 4, *new_offsets)
            stats["tables"]["tables_rebuilt"] += 1
            stats["tables"]["strings_appended"] += t.count
            stats["tables"]["appended_bytes"] += cursor - len(d)
        changes[eid] = bytes(out)
        table_entries += 1

    # Keep only successful entries; an error in an entry must not leave a
    # half-patched table set in the output.
    bad_entries = set()
    for e in errors:
        m = re.search(r"(?:entry|inline|table|caption|telop|dictionary)\D*?(\d{3,4})", e)
        if m:
            bad_entries.add(int(m.group(1)))
    # (Entry-level errors are already excluded above; keep all successful changes.)
    stats["tables"]["table_entries"] = table_entries
    stats["inline"]["inline_entries"] = inline_entries
    # Include the rebuilt main font resource (BNS entry 17) in the same
    # append-only archive patch.  Raw G1TG payloads are valid here, as proven
    # by the earlier original-font round-trip test.
    font_path = ROOT / "analysis/xbox_writeback/final_font/entry17_font22_cn.bin"
    if font_path.exists():
        font_payload = font_path.read_bytes()
        if len(font_payload) != 0x800030:
            errors.append(f"font payload unexpected size {len(font_payload):#x}")
        else:
            changes[17] = font_payload
            stats["font"] = {
                "entry_id": 17,
                "size": len(font_payload),
                "source": str(font_path.relative_to(ROOT)),
            }
    stats["unmatched_table_rows"] = unmatched_table_rows[:50]
    stats["errors"] = errors[:200]
    stats["changed_entries"] = len(changes)
    stats["changed_payload_bytes"] = sum(len(v) for v in changes.values())

    report = {
        "codec": {
            "original_codes": len(codec.original_codes),
            "new_chars": len(codec.new_chars),
            "union_codes": len(codec.all_codes),
        },
        "stats": {k: dict(v) if isinstance(v, Counter) else v for k, v in stats.items()},
        "changed_entry_ids": sorted(changes),
        "changed_sizes": {
            str(k): {"old": len(data(k)), "new": len(v)} for k, v in sorted(changes.items())
        },
    }
    REPORT.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(report["codec"], ensure_ascii=False))
    print("changed entries", len(changes), "payload bytes", stats["changed_payload_bytes"])
    for key in ("captions", "telops", "dictionary", "tables", "inline"):
        print(key, dict(stats[key]))
    print("errors", len(errors))
    for e in errors[:30]:
        print("  ERROR", e)
    print("unmatched table rows", len(unmatched_table_rows))
    for x in unmatched_table_rows[:20]:
        print("  UNMATCHED", x)

    if args.write and not errors:
        out_dir = Path(args.out_dir)
        out_dir.mkdir(parents=True, exist_ok=True)
        out_idx = out_dir / "LINKDATA_BNS.IDX"
        out_lnk = out_dir / "LINKDATA_BNS.LNK"
        for p in (out_idx, out_lnk):
            if p.exists():
                p.unlink()
        result = patch_archive(
            SRC_DIR / "LINKDATA_BNS.IDX",
            SRC_DIR / "LINKDATA_BNS.LNK",
            out_idx,
            out_lnk,
            changes,
        )
        report["patch_archive"] = result
        REPORT.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
        print("WROTE", out_idx, out_lnk, "total sectors", result["new_total_sectors"])
    elif args.write:
        raise SystemExit("errors present; refusing to write archive")


if __name__ == "__main__":
    main()
