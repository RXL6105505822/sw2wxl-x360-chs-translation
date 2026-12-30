"""Merge RapidOCR / Tesseract / Windows OCR results, flag disagreements."""
from __future__ import annotations

import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT / "analysis/vendor"))
from opencc import OpenCC  # noqa: E402

cc = OpenCC("t2s")
SCAN = json.loads((HERE / "layout_scan.json").read_text(encoding="utf-8"))
PAIR = json.loads((HERE / "pairing.json").read_text(encoding="utf-8"))
META = json.loads((HERE / "ocr_lines_meta.json").read_text(encoding="utf-8"))
RAPID = json.loads((HERE / "ocr_rapid_pages.json").read_text(encoding="utf-8"))

ASCII_FW = {",": "，", ".": "。", ";": "；", ":": "：", "!": "！", "?": "？"}
DOTS = {"·", "•", "・", "･", "‧"}


def load_tsv(path: Path):
    d = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        name, _, txt = line.partition("\t")
        d[name] = txt.strip()
    return d


def base_norm(s: str) -> str:
    s = re.sub(r"\s+", "", s)
    s = s.replace("（", "(").replace("）", ")")
    out = []
    for ch in s:
        if ch in ASCII_FW:
            out.append(ASCII_FW[ch])
        elif ch in DOTS:
            out.append("‧")
        else:
            out.append(ch)
    return "".join(out)


def to_simp(s: str) -> str:
    s = base_norm(s)
    s = cc.convert(s)
    s = s.replace("长筿", "长筱").replace("铁砲", "铁炮")
    return s


def final_text(s: str) -> str:
    """Display text for rendering: simplified + project terms + typography."""
    s = to_simp(s)
    # space before half-width parenthesis after a CJK character (PC style: 年 (1575))
    s = re.sub(r"([\u4e00-\u9fff])\((?=\d)", r"\1 (", s)
    # normalise ascii commas that slipped through after t2s
    s = s.replace(",", "，")
    return s


def lev(a: str, b: str) -> int:
    if a == b:
        return 0
    if abs(len(a) - len(b)) > 30:
        return 99
    prev = list(range(len(b) + 1))
    for i, ca in enumerate(a, 1):
        cur = [i] + [0] * len(b)
        for j, cb in enumerate(b, 1):
            cur[j] = min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + (ca != cb))
        prev = cur
    return prev[len(b)]


def main():
    tess = load_tsv(HERE / "ocr_tess.tsv")
    win = load_tsv(HERE / "ocr_win.tsv")
    meta_by_page = defaultdict(list)
    for m in META:
        meta_by_page[(m["pc_char"], m["pc_stage"])].append(m)
    rapid_by_page = {(r["char"], r["stage"]): r for r in RAPID}

    pages = {}
    flags = []
    for key, info in sorted(SCAN["pc_pages"].items(), key=lambda kv: int(kv[0])):
        c, s = int(info["char"]), int(info["stage"])
        lines = info["lines"]
        blocks = info["blocks"]
        rp = rapid_by_page.get((c, s))
        if rp is None or "error" in rp:
            flags.append({"char": c, "stage": s, "line": None, "kind": "page_error", "detail": rp.get("error") if rp else "missing"})
            continue
        # align detections to measured bands by y coordinate (full page image = (coord+40)*2)
        det_by_line = {}
        unmatched = []
        for box, txt, sc in zip(rp["boxes"], rp["txts"], rp["scores"]):
            ys = [p[1] for p in box]
            xs = [p[0] for p in box]
            yc = (min(ys) + max(ys)) / 2.0 / 2.0 - 40
            xc0, xc1 = min(xs) / 2.0 - 40, max(xs) / 2.0 - 40
            cand = []
            for i, ln in enumerate(lines):
                if (ln["top"] - 10) <= yc <= (ln["bottom"] + 10):
                    cand.append(i)
            if len(cand) == 1:
                i = cand[0]
                if i in det_by_line:
                    unmatched.append({"txt": txt, "yc": round(yc, 1), "why": "duplicate"})
                else:
                    det_by_line[i] = {"txt": txt, "score": float(sc), "yc": yc, "x0": xc0, "x1": xc1, "box": box}
            else:
                unmatched.append({"txt": txt, "yc": round(yc, 1), "why": f"cands={cand}"})
        if unmatched:
            flags.append({"char": c, "stage": s, "line": None, "kind": "unmatched_detections",
                          "detail": [(u["txt"], u["yc"], u["why"]) for u in unmatched]})
        page_lines = []
        mlist = sorted(meta_by_page[(c, s)], key=lambda m: m["line"])
        for i, ln in enumerate(lines):
            m = mlist[i]
            rt = det_by_line.get(i, {}).get("txt", "")
            rscore = det_by_line.get(i, {}).get("score", 0.0)
            tt = tess.get(m["file"], "")
            ww = win.get(m["file"], "")
            rs, ts, ws = to_simp(rt), to_simp(tt), to_simp(ww)
            d_rt, d_rw, d_tw = lev(rs, ts), lev(rs, ws), lev(ts, ws)
            is_ok = rs == ts or rs == ws or (d_rt <= 1 and d_rw <= 1)
            # extra heuristics: length vs line width
            expect = m["width"] / 31.5
            len_bad = abs(len(rs) - expect) > 3.0
            flag = (not is_ok) or len_bad or len(rs) < 1
            page_lines.append({
                "line": i, "block": m["block"], "line_in_block": m["line_in_block"],
                "top": ln["top"], "x0": ln["x0"], "x1": ln["x1"], "width": m["width"],
                "rapid": rt, "rapid_score": round(rscore, 3),
                "rapid_sim": rs, "final": final_text(rt),
                "tess": tt, "tess_sim": ts, "win": ww, "win_sim": ws,
                "d_rt": d_rt, "d_rw": d_rw, "d_tw": d_tw,
                "ok": bool(is_ok and not len_bad), "flag_len": bool(len_bad),
            })
            if not is_ok:
                kind = "three_way" if (ts != ws) else "rapid_vs_tw"
                flags.append({"char": c, "stage": s, "line": i, "kind": kind,
                              "rapid": rs, "tess": ts, "win": ws, "d_rt": d_rt, "d_rw": d_rw, "d_tw": d_tw,
                              "width": m["width"], "rapid_score": round(rscore, 3)})
            elif len_bad:
                flags.append({"char": c, "stage": s, "line": i, "kind": "length_suspect",
                              "rapid": rs, "width": m["width"], "expect": round(expect, 1)})
        pages[f"{c}_{s}"] = {"char": c, "stage": s, "blocks": [[ln["top"] for ln in b] for b in blocks],
                             "block_sizes": info["block_sizes"], "lines": page_lines}

    (HERE / "ocr_finalized.json").write_text(json.dumps({"pages": pages, "flags": flags}, ensure_ascii=False, indent=1), encoding="utf-8")
    kinds = Counter((f["kind"]) for f in flags)
    print("pages", len(pages), "flags", len(flags), dict(kinds))
    clean_pages = sum(1 for k, p in pages.items() if all(l["ok"] for l in p["lines"]))
    print("clean pages", clean_pages, "/", len(pages))
    with (HERE / "qa_flags.txt").open("w", encoding="utf-8") as f:
        for fl in flags:
            if fl["line"] is None:
                f.write(f"[{fl['kind']}] IM{fl['char']:02d}_{fl['stage']:02d}: {fl['detail']}\n")
            elif fl["kind"] == "three_way":
                f.write(f"IM{fl['char']:02d}_{fl['stage']:02d} L{fl['line']:02d} w={fl['width']} [{fl['kind']}] score={fl['rapid_score']}\n   R: {fl['rapid']}\n   T: {fl['tess']}\n   W: {fl['win']}\n")
            else:
                f.write(f"IM{fl['char']:02d}_{fl['stage']:02d} L{fl['line']:02d} w={fl['width']} [{fl['kind']}] {json.dumps({k: v for k, v in fl.items() if k not in ('char','stage','line','kind','width')}, ensure_ascii=False)}\n")
    print("report -> qa_flags.txt")


if __name__ == "__main__":
    main()
