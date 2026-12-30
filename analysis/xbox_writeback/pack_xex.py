#!/usr/bin/env python3
"""Repack the Xbox 360 default.xex with the modified base image.

Run this with the Python 3.12 runtime that has the bundled xex2 module:
  <dsh python> analysis/xbox_writeback/pack_xex.py
"""

from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "analysis/xbox_writeback/vendor"))
import xex2  # noqa: E402

SRC_XEX = ROOT / "sources/xbox360_jpn_extracted/game/default.xex"
BASEFILE = ROOT / "analysis/xbox_writeback/final_font/basefile_cn_full.bin"
if not BASEFILE.exists():
    BASEFILE = ROOT / "analysis/xbox_writeback/final_font/basefile_cn.bin"
OUT_XEX = ROOT / "analysis/xbox_writeback/final_font/default_cn.xex"


def main() -> None:
    modified = BASEFILE.read_bytes()
    x = xex2.Xex2.open(str(SRC_XEX))
    original_base = bytes(x.extract_basefile())
    rb = x.rebuild()
    rb.replace_pe(modified)
    out = bytes(rb.build())
    OUT_XEX.write_bytes(out)
    parsed = xex2.Xex2.parse(out)
    verify = parsed.verify()
    extracted = bytes(parsed.extract_basefile())
    if extracted != modified:
        raise SystemExit("rebuilt basefile does not round-trip")
    stats = {
        "source_xex": str(SRC_XEX.relative_to(ROOT)),
        "out_xex": str(OUT_XEX.relative_to(ROOT)),
        "source_size": SRC_XEX.stat().st_size,
        "out_size": len(out),
        "out_sha256": hashlib.sha256(out).hexdigest(),
        "verify_passed": bool(verify.passed),
        "basefile_roundtrip": True,
        "original_base_size": len(original_base),
        "modified_base_size": len(modified),
        "descriptor": modified[0x4F2510:0x4F2530].hex(" "),
    }
    (ROOT / "analysis/xbox_writeback/final_font/xex_stats.json").write_text(
        json.dumps(stats, indent=2), encoding="utf-8"
    )
    print(json.dumps(stats, indent=2))


if __name__ == "__main__":
    main()
