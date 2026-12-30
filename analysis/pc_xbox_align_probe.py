#!/usr/bin/env python3
"""Experimental structural/character-overlap alignment for PC->Xbox scenario lines."""

from __future__ import annotations

import csv
import re
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "analysis/vendor"))
from opencc import OpenCC

INV = ROOT / "analysis/text_inventory/output"
PC = ROOT / "analysis/text_inventory/output/pc_tw_text.csv"
XB = ROOT / "analysis/text_inventory/output/xbox360_jpn_text.csv"
REPORT = ROOT / "analysis/text_inventory/output"


def load_lines(path, entry_id):
    with path.open(encoding="utf-8-sig", newline="") as f:
        return [r for r in csv.DictReader(f) if r["entry_id"] == str(entry_id)]


def build_jp_norm():
    cc = OpenCC("t2s")
    base = ROOT / "analysis/vendor/opencc/dictionary"
    inv = {}
    for line in (base / "JPVariants.txt").read_text(encoding="utf-8").splitlines():
        parts = line.split("\t")
        if len(parts) == 2:
            for jp in parts[1].split():
                inv[jp] = parts[0]
    cache = {}

    def norm_char(ch):
        if ch in cache:
            return cache[ch]
        if "\u3040" <= ch <= "\u30ff" or ch.isascii():
            out = ""
        else:
            out = cc.convert(inv.get(ch, ch))
        cache[ch] = out
        return out

    return norm_char


JP_NORM = build_jp_norm()
CC_T2S = OpenCC("t2s")


def pc_norm(s):
    return "".join(ch for ch in CC_T2S.convert(s) if "\u4e00" <= ch <= "\u9fff")


def xb_norm(s):
    return "".join(JP_NORM(ch) for ch in s if "\u4e00" <= ch <= "\u9fff" or "\u3400" <= ch <= "\u4dbf")


def han_counts(s):
    return Counter(s)


def similarity(pc, xb):
    a = han_counts(pc_norm(pc))
    b = han_counts(xb_norm(xb))
    if not a and not b:
        return 0.5
    if not a or not b:
        return 0.0
    inter = sum((a & b).values())
    return inter / max(sum(a.values()), sum(b.values()))


PREFIX_RE = re.compile(r"^(\d+)")
TAG_RE = re.compile(r"\[(\d+)")
FMT_RE = re.compile(r"%(?:\d+\$)?[sd]")
AT_RE = re.compile(r"@(\d+)")


def signature(s):
    m = PREFIX_RE.match(s)
    prefix = m.group(1) if m else ""
    tags = tuple(sorted(TAG_RE.findall(s)))
    fmts = tuple(sorted(FMT_RE.findall(s)))
    at = tuple(AT_RE.findall(s))
    breaks = s.count("\n")
    return prefix, tags, fmts, at, breaks


def align_pair(pc_rows, xb_rows, verbose=False):
    n, m = len(pc_rows), len(xb_rows)
    ps = [signature(r["text"]) for r in pc_rows]
    xs = [signature(r["text"]) for r in xb_rows]
    NEG = -10**9
    # score matrix via DP, all PC rows should be matched exactly once.
    dp = [[NEG] * (m + 1) for _ in range(n + 1)]
    back = [[None] * (m + 1) for _ in range(n + 1)]
    dp[0][0] = 0
    for i in range(n + 1):
        for j in range(m + 1):
            if i == 0 and j == 0:
                continue
            cur = dp[i][j]
            # skip xbox line
            if j > 0 and dp[i][j - 1] + 0 > cur:
                cur = dp[i][j - 1]
                back[i][j] = (i, j - 1, "xskip")
            # skip PC line only with a huge penalty (not allowed if we can avoid)
            if i > 0 and dp[i - 1][j] - 100000 > cur:
                cur = dp[i - 1][j] - 100000
                back[i][j] = (i - 1, j, "pskip")
            if i > 0 and j > 0 and ps[i - 1] == xs[j - 1]:
                sim = similarity(pc_rows[i - 1]["text"], xb_rows[j - 1]["text"])
                cand = dp[i - 1][j - 1] + 1000 + int(200 * sim)
                if cand > cur:
                    cur = cand
                    back[i][j] = (i - 1, j - 1, "match")
            dp[i][j] = cur
    # backtrack
    i, j = n, m
    matches = []
    while i or j:
        prev = back[i][j]
        if prev is None:
            break
        pi, pj, action = prev
        if action == "match":
            matches.append((i - 1, j - 1))
        i, j = pi, pj
    matches.reverse()
    matched_pc = {a for a, _ in matches}
    if verbose:
        print(f"PC={n} Xbox={m} matched={len(matches)} unmatchedPC={n-len(matches)} score={dp[n][m]}")
        for i, r in enumerate(pc_rows):
            if i not in matched_pc:
                print("UNMATCHED PC", i, r["text"][:140])
        for a, b in matches[:80]:
            print(f"{a:3d}->{b:3d} | {pc_rows[a]['text'][:70]} || {xb_rows[b]['text'][:70]}")
    return matches


def main():
    p = load_lines(PC, 2047)
    x = load_lines(XB, 2092)
    align_pair(p, x, verbose=True)
    # count unmatched coverage for all file-name matched pairs
    # scenario map
    ref = (ROOT / "analysis/reference_data/SW2_BNS.ref").read_text(encoding="utf-8", errors="replace").splitlines()
    xb_entries = list(csv.DictReader((INV / "xbox360_jpn_entries.csv").open(encoding="utf-8-sig")))
    pc_entries = list(csv.DictReader((INV / "pc_tw_entries.csv").open(encoding="utf-8-sig")))
    bypath = {r["source_path"].lower(): r for r in pc_entries if r["category"] == "scenario"}
    pairs = []
    for x in xb_entries:
        if x["category"] != "scenario":
            continue
        xid = int(x["entry_id"])
        if 2092 <= xid <= 2450:
            ri = xid - 45
        elif 2515 <= xid <= 2520:
            ri = 2451 + (xid - 2515)
        elif xid == 2521:
            ri = 2457
        else:
            continue
        name = ref[ri].lower()
        if name in bypath:
            pairs.append((xid, int(bypath[name]["entry_id"]), name))
    print("pairs", len(pairs))
    total_pc = 0
    total_match = 0
    total_xb = 0
    bad = []
    for xid, pid, name in pairs:
        pr = load_lines(PC, pid)
        xr = load_lines(XB, xid)
        matches = align_pair(pr, xr)
        total_pc += len(pr)
        total_match += len(matches)
        total_xb += len(xr)
        if len(matches) != len(pr):
            bad.append((xid, pid, name, len(pr), len(xr), len(matches)))
    print("total", total_pc, total_match, total_xb, "bad", len(bad))
    for b in bad[:30]:
        print("BAD", b)


if __name__ == "__main__":
    main()
