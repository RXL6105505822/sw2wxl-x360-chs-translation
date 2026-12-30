#!/usr/bin/env python3
"""Generate job files for display strings missed by the earlier extraction
boundaries (found by a full pointer-table audit).

Outputs:
  xex_jobs_v3_sugo_missed.json  (22 entries: 双六 tutorial + prompts + 1 sugo line)
  xex_jobs_v3_misc.json         (11 entries: skill, storage messages, settings
                                 label, two weapons with circled digits, one override)
"""

from __future__ import annotations

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
WB = ROOT / "analysis/xbox_writeback"
BASE = WB / "default_basefile.bin"

SUGO_MISSED = [
    0x3F628,
    0x437F8, 0x43888, 0x438F0, 0x439C0, 0x43A70, 0x43B00, 0x43BE8,
    0x43CA0, 0x43D50, 0x43DF0, 0x43E80, 0x43F50, 0x43FE0, 0x44098,
    0x44150, 0x44174, 0x441A8, 0x441CC, 0x441EC, 0x4421C, 0x44254,
]

MISC = [
    0x1DFF8,
    0x231D8, 0x23224, 0x2324C, 0x23270, 0x23298, 0x232B4,
    0x24FF0,
    0x2AEB4, 0x2B528,
    0x2B774,  # QA override: keep proper noun 弁天
]


def make_job(offsets, name):
    base = BASE.read_bytes()
    jobs = []
    for off in sorted(offsets):
        end = base.find(b"\0", off)
        if end < 0:
            raise SystemExit(f"no NUL at {off:#x}")
        raw = base[off:end].decode("cp932")
        if len(raw) < 2:
            raise SystemExit(f"suspicious short string at {off:#x}: {raw!r}")
        jobs.append(
            {
                "offset": off,
                "bytes": end - off,
                "text": raw.replace("\n", "\\\n"),
            }
        )
        pua = [hex(ord(c)) for c in raw if 0xE000 <= ord(c) <= 0xE01F]
        pct = re.findall(r"%[0-9]*[sdf]|##[A-Z]+##", raw)
        print(
            f"{off:#010x} bytes={end-off:3d} nl={raw.count(chr(10))} "
            f"pua={pua} pct={pct} {raw[:60]!r}"
        )
    out = WB / f"xex_jobs_{name}.json"
    out.write_text(json.dumps(jobs, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"wrote {out.name}: {len(jobs)} entries")


if __name__ == "__main__":
    print("=== SUGO_MISSED")
    make_job(SUGO_MISSED, "v3_sugo_missed")
    print("=== MISC")
    make_job(MISC, "v3_misc")
