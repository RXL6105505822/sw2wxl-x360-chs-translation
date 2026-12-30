#!/usr/bin/env python3
"""Translations for the v3 misc missed strings (11 entries)."""

from __future__ import annotations

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
WB = ROOT / "analysis/xbox_writeback"
BASE = WB / "default_basefile.bin"

TRANS = {
    0x1DFF8: "攻击中，可进行紧急回避。",  # 8-byte prefix + shared suffix at 0x1e000
    0x231D8: "##DEVICE##的\n『战国无双２　猛将传』的数据已损坏\n无法载入",
    0x23224: "##DEVICE##\n已载入数据",
    0x2324C: "##DEVICE##\n已保存数据",
    0x23270: "##DEVICE##\n格式化失败",
    0x23298: "##DEVICE##\n已拔出",
    0x232B4: "##DEVICE##\n正在检查",
    0x24FF0: "环绕声设置",
    0x2AEB4: "心无②碍剑",
    0x2B528: "蛭①",
    0x2B774: "琉璃弁天·长",
}


def byte_len(text: str) -> int:
    return sum(1 if ord(c) < 128 else 2 for c in text)


def main() -> None:
    base = BASE.read_bytes()
    out = []
    errors = []
    for off in sorted(TRANS):
        fin = TRANS[off]
        end = base.find(b"\0", off)
        raw = base[off:end].decode("cp932")
        nbytes = end - off
        if byte_len(fin) > nbytes:
            errors.append(f"{off:#x}: {byte_len(fin)} > {nbytes}")
        if raw.count("\n") != fin.count("\n"):
            errors.append(f"{off:#x}: newline {raw.count(chr(10))}->{fin.count(chr(10))}")
        if sorted(re.findall(r"##[A-Z]+##", raw)) != sorted(re.findall(r"##[A-Z]+##", fin)):
            errors.append(f"{off:#x}: device token changed")
        if sorted(re.findall(r"%[0-9]*[sdf]", raw)) != sorted(re.findall(r"%[0-9]*[sdf]", fin)):
            errors.append(f"{off:#x}: placeholder changed")
        out.append({"offset": off, "final_text": fin})
        print(f"{off:#x} {nbytes}->{byte_len(fin)} {raw!r} => {fin!r}")
    print("errors", len(errors))
    for e in errors:
        print("ERROR", e)
    if errors:
        raise SystemExit(1)
    (WB / "xex_tr_v3_misc.json").write_text(
        json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8"
    )
    print("wrote xex_tr_v3_misc.json", len(out))


if __name__ == "__main__":
    main()
