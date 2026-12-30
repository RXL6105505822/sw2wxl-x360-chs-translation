"""Apply QA corrections to RapidOCR text and build the final stage text corpus."""
from __future__ import annotations

import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT / "analysis/vendor"))
sys.path.insert(0, str(ROOT / "tools/rapidocr_env/Lib/site-packages"))

SCAN = json.loads((HERE / "layout_scan.json").read_text(encoding="utf-8"))
PAIR = json.loads((HERE / "pairing.json").read_text(encoding="utf-8"))
FINAL = json.loads((HERE / "ocr_finalized.json").read_text(encoding="utf-8"))

# page/line targeted corrections (verified against the PC page image)
TARGETED = {
    (0, 4, 5): [("大势己即将", "大势已即将")],
    (9, 3, 1): [("早己", "早已")],
    (10, 3, 9): [("己悄悄", "已悄悄")],
    (11, 5, 10): [("这己给", "这已给")],
    (15, 3, 6): [("己即将", "已即将")],
    (15, 3, 8): [("几乎己快", "几乎已快")],
    (19, 2, 7): [("悟出己无法", "悟出已无法")],
    (19, 4, 4): [("时机己经", "时机已经")],
    (20, 4, 8): [("似乎己被", "似乎已被")],
    (23, 3, 7): [("胜败己分", "胜败已分")],
    (24, 3, 6): [("早己在", "早已在")],
    (25, 0, 1): [("虽己交手", "虽已交手")],
    (2, 1, 8): [("争门", "争斗")],
    (3, 1, 7): [("城砦一天险", "城砦—天险")],
    (3, 2, 5): [("集团一杂贺众", "集团—杂贺众")],
    (5, 1, 5): [("污虮了", "污蔑了")],
    (21, 4, 3): [("遗撼", "遗憾")],
    (5, 4, 5): [("龙虎门", "龙虎斗")],
}
# global substitutions
GLOBAL = [
    ("挟击", "夹击"),
    ("豊臣", "丰臣"),
    ("暗千代", "訚千代"),
    ("。。", "。"),
    ("著", "着"),
]


def main():
    pages = FINAL["pages"]
    log = []

    # map (char, stage) -> xb entry / layout
    pair_by_pc = {(p["pc_char"], p["pc_stage"]): p for p in PAIR["entry_pairs"]}
    scan_by_pc = {(int(v["char"]), int(v["stage"])): v for v in SCAN["pc_pages"].values()}

    out = {"pages": [], "meta": {"corrections": [], "global": GLOBAL}}
    total_lines = 0
    for key, pg in sorted(pages.items(), key=lambda kv: (kv[1]["char"], kv[1]["stage"])):
        c, s = pg["char"], pg["stage"]
        lines = {}
        for ln in pg["lines"]:
            t = ln["final"]
            orig = t
            for a, b in GLOBAL:
                if a in t:
                    t = t.replace(a, b)
            for a, b in TARGETED.get((c, s, ln["line"]), []):
                if a not in t:
                    log.append({"char": c, "stage": s, "line": ln["line"], "warn": f"pattern not found: {a}", "text": t})
                t = t.replace(a, b)
            if t != orig:
                log.append({"char": c, "stage": s, "line": ln["line"], "from": orig, "to": t})
            if not t.strip():
                log.append({"char": c, "stage": s, "line": ln["line"], "warn": "empty text"})
            lines[(ln["block"], ln["line_in_block"])] = t
            total_lines += 1
        sizes = scan_by_pc[(c, s)]["block_sizes"]
        nblocks = len(sizes)
        blocks = []
        for b in range(nblocks):
            size = sizes[b]
            blk = [lines.get((b, i), "") for i in range(size)]
            blocks.append(blk)
        pair = pair_by_pc[(c, s)]
        out["pages"].append({
            "pc_char": c, "pc_stage": s, "pc_dns": pair["pc_dns"], "pc_name": pair["pc_name"],
            "xb_entry": pair["xb_entry"], "block_sizes": sizes,
            "blocks": blocks,
        })
    out["meta"]["corrections"] = log
    (HERE / "stage_texts_final.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    print("pages", len(out["pages"]), "lines", total_lines, "corrections applied/warned", len(log))
    for l in log:
        if "warn" in l:
            print("WARN", l)
    print("sample corrections:")
    for l in log[:8]:
        print(" ", l)

    # glyph coverage check against msyhbd.ttc
    from fontTools.ttLib import TTFont

    font = TTFont("C:/Windows/Fonts/msyhbd.ttc", fontNumber=0)
    cmap = set()
    for tbl in font["cmap"].tables:
        cmap.update(tbl.cmap.keys())
    missing = {}
    for p in out["pages"]:
        for b in p["blocks"]:
            for t in b:
                for ch in t:
                    if ord(ch) not in cmap:
                        missing.setdefault(ch, []).append(f"IM{p['pc_char']:02d}_{p['pc_stage']:02d}")
    print("missing glyphs in msyhbd:", {k: len(v) for k, v in missing.items()})
    # stats
    from collections import Counter
    cs = Counter(round(len(t.strip()), 0) for p in out["pages"] for b in p["blocks"] for t in b)
    print("max line chars", max(cs), "n chars", sum(cs.values()))


if __name__ == "__main__":
    main()
