#!/usr/bin/env python3
"""Repack the v5 default.xex from the v5 basefile (DSH Python 3.12 + xex2)."""

from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
WB = HERE.parent
sys.path.insert(0, str(WB / "vendor"))
import xex2  # noqa: E402

SRC_XEX = ROOT / "sources/xbox360_jpn_extracted/game/default.xex"
BASEFILE = HERE / "final_font/basefile_cn_full.bin"
OUT_XEX = HERE / "final_font/default_cn.xex"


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
        "version": "v5",
        "source_xex": str(SRC_XEX.relative_to(ROOT)),
        "out_xex": str(OUT_XEX.relative_to(ROOT)),
        "source_size": SRC_XEX.stat().st_size,
        "out_size": len(out),
        "out_sha256": hashlib.sha256(out).hexdigest(),
        "basefile_sha256": hashlib.sha256(modified).hexdigest(),
        "verify_passed": bool(verify.passed),
        "basefile_roundtrip": True,
        "original_base_size": len(original_base),
        "modified_base_size": len(modified),
        "descriptor": modified[0x4F2510:0x4F2530].hex(" "),
    }
    (HERE / "final_font/xex_stats.json").write_text(
        json.dumps(stats, indent=2) + "\n", encoding="utf-8"
    )
    print(json.dumps(stats, indent=2))
    if not verify.passed:
        raise SystemExit("XEX verify failed")


if __name__ == "__main__":
    main()
