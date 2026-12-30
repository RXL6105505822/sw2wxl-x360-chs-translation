#!/usr/bin/env python3
"""Generate the v3 residual cleanup job (general system / 大富翁 strings plus
kana/special names skipped by the automatic converter) and its translations.

Outputs:
  xex_jobs_v3_rest.json
  xex_tr_v3_rest.json
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
WB = ROOT / "analysis/xbox_writeback"
BASE = WB / "default_basefile.bin"

# General system / 大富翁 (双六) strings that were not part of the earlier tasks.
GENERAL = {
    0x17E30: "存储设备已移除\n请选择要使用的存储设备",
    0x17E80: "未选择存储设备\n要进行数据的保存、读取\n必须选择存储设备",
    0x17EF0: "没有存储设备\n要进行数据的保存、读取\n必须选择存储设备",
    0x17F58: "已有两个以上的玩家设定档登录\n无法保存、读取数据",
    0x17FB8: "没有已登录的玩家设定档\n无法保存、读取数据",
    0x18010: "%6d连胜中",
    0x1801C: "配置候选%d",
    0x18028: "将返回主菜单\n通行费和契约金将不予退还\n是否确定？",
    0x18078: "将返回主菜单\n是否确定？",
    0x1A55C: "已中止数据继承",
    0x1A580: (
        "继承『战国无双２』的数据\n"
        "创建『战国无双２　猛将传』专用数据\n"
        "要继承哪份数据？\n"
        "　（\ue001中止继承）\n"
        "编号\u3000\u3000\u3000\u3000可使用武将\u3000\u3000总游玩时间"
    ),
    0x1A62C: "无法再获得更多%s",
    0x1A648: "获得了%s",
    0x1A660: "我方武将倒戈之前，迅速击破大量敌兵，并迅速压制大量敌砦。",
}

# Names containing kana (or otherwise skipped by automatic conversion).
# PC official simplified names are used where available (神剑卡姆多 / 压切长谷部 /
# 阿通 / the 才・技 names).
SPECIAL = {
    0x2B434: "神剑卡姆多",   # PC: 神劍卡姆多
    0x2B9B4: "压切长谷部",   # PC: 壓切長谷部
    0x2BC74: "立志之才",     # PC: 立志之才
    0x2BC90: "指南之才",
    0x2BCAC: "开运之才",
    0x2BCC8: "飞天之才",
    0x2BCE8: "俊足之才",
    0x2BD04: "骑战之才",
    0x2BD20: "坚守之才",
    0x2BD3C: "猛攻之才",
    0x2BD58: "练心之才",
    0x2BD74: "锻身之才",
    0x2BD90: "英杰之技",     # PC: 英傑之技
    0x2BDA8: "指南之技",
    0x2BDC4: "开运之技",
    0x2BDDC: "飞天之技",
    0x2BDF8: "俊足之技",
    0x2BE10: "骑战之技",
    0x2BE2C: "坚守之技",
    0x2BE48: "猛攻之技",
    0x2BE64: "练心之技",
    0x2BE80: "锻身之技",
    0x2C07C: "阿通",         # PC: 阿通
    0x2C3E8: "阿松",         # PC has no entry; common Chinese name
}


def byte_len(text: str) -> int:
    return sum(1 if ord(c) < 128 else 2 for c in text)


def main() -> None:
    base = BASE.read_bytes()
    rows = {}
    for line in (WB / "xex_display_strings.tsv").read_text(encoding="utf-8").splitlines():
        o, l, s = line.split("\t", 2)
        rows[int(o)] = int(l)
    trans = {**GENERAL, **SPECIAL}
    missing = [off for off in trans if off not in rows]
    if missing:
        raise SystemExit(f"offsets not in display strings: {[hex(x) for x in missing]}")
    jobs = []
    outs = []
    errors = []
    for off in sorted(trans):
        fin = trans[off]
        raw = base[off : base.find(b"\0", off)]
        orig = raw.decode("cp932")
        nbytes = rows[off]
        if len(raw) != nbytes:
            errors.append(f"{off:#x}: TSV bytes {nbytes} != raw {len(raw)}")
        if byte_len(fin) > nbytes:
            errors.append(f"{off:#x}: {byte_len(fin)} > {nbytes}")
        if not fin.strip():
            errors.append(f"{off:#x}: empty")
        pua_o = [c for c in orig if 0xE000 <= ord(c) <= 0xE01F]
        pua_f = [c for c in fin if 0xE000 <= ord(c) <= 0xE01F]
        if pua_o != pua_f:
            errors.append(f"{off:#x}: PUA {pua_o} -> {pua_f}")
        if orig.count("\n") != fin.count("\n"):
            errors.append(f"{off:#x}: newline {orig.count(chr(10))} -> {fin.count(chr(10))}")
        pct_o = sorted(re.findall(r"%[0-9]*[sdf]", orig))
        pct_f = sorted(re.findall(r"%[0-9]*[sdf]", fin))
        if pct_o != pct_f:
            errors.append(f"{off:#x}: placeholders {pct_o} -> {pct_f}")
        # mimic the collector's display form for job text
        job_text = orig.replace("\n", "\\\n")
        jobs.append({"offset": off, "bytes": nbytes, "text": job_text})
        outs.append({"offset": off, "final_text": fin})
        print(
            f"{off:#010x} {nbytes:3d}->{byte_len(fin):3d}  {orig[:42]!r}  =>  {fin[:42]!r}"
        )
    print(f"entries {len(trans)} errors {len(errors)}")
    for e in errors:
        print("ERROR", e)
    if errors:
        raise SystemExit(1)
    (WB / "xex_jobs_v3_rest.json").write_text(
        json.dumps(jobs, ensure_ascii=False, indent=1), encoding="utf-8"
    )
    (WB / "xex_tr_v3_rest.json").write_text(
        json.dumps(outs, ensure_ascii=False, indent=1), encoding="utf-8"
    )
    print("wrote xex_jobs_v3_rest.json / xex_tr_v3_rest.json")


if __name__ == "__main__":
    main()
