#!/usr/bin/env python3
"""Normalize terminology across the v3 job outputs.

Rules agreed for v3:
  * 本据地 -> 本据点
  * 持有金 -> 所持金
  * 方格   -> 格子
  * 0x433d8 special rewrite for "持有金额" -> "游戏资料的所持金"
"""

from __future__ import annotations

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
WB = ROOT / "analysis/xbox_writeback"
BASE = WB / "default_basefile.bin"

FILES = [
    "xex_tr_v3_merc_a.json",
    "xex_tr_v3_merc_b.json",
    "xex_tr_v3_merc_c.json",
    "xex_tr_v3_skill.json",
    "xex_tr_v3_sugo_a.json",
    "xex_tr_v3_sugo_b.json",
    "xex_tr_v3_sugo_c.json",
    "xex_tr_v3_sugo_missed.json",
    "xex_tr_v3_rest.json",
    "xex_tr_v3_misc.json",
]
REPL = [("本据地", "本据点"), ("持有金", "所持金"), ("方格", "格子")]
SPECIAL = {
    0x433D8: "已将%d两加算至游戏资料的所持金中。",
}
READING = "xex_tr_v3_readings.json"


def byte_len(text: str) -> int:
    return sum(1 if ord(c) < 128 else 2 for c in text)


def main() -> None:
    base = BASE.read_bytes()
    total_changed = 0
    for fname in FILES:
        path = WB / fname
        data = json.loads(path.read_text(encoding="utf-8"))
        changed = 0
        for item in data:
            off = int(item["offset"])
            fin = item["final_text"]
            new = SPECIAL.get(off, fin)
            for a, b in REPL:
                new = new.replace(a, b)
            if new != fin:
                end = base.find(b"\0", off)
                nbytes = end - off
                if byte_len(new) > nbytes:
                    raise SystemExit(f"{fname} {off:#x}: {new!r} exceeds {nbytes} bytes")
                print(f"{fname} {off:#x}: {fin!r} -> {new!r}")
                item["final_text"] = new
                changed += 1
        if changed:
            path.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
            print(f"updated {fname}: {changed} entries")
            total_changed += changed
    print("total changed", total_changed)


if __name__ == "__main__":
    main()
