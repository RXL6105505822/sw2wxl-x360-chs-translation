"""Compare Tesseract chi_tra and Windows OCR results line by line."""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT / "analysis/vendor"))
from opencc import OpenCC  # noqa: E402

cc = OpenCC("t2s")


def load_tsv(path: Path):
    d = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        name, _, txt = line.partition("\t")
        d[name] = txt.strip()
    return d


ASCII2FW = {",": "，", ".": "。", "!": "！", "?": "？", ":": "：", ";": "；",
            "(": "（", ")": "）", "~": "～"}
FW2ASCII = {v: k for k, v in ASCII2FW.items()}


def norm_punct(s: str) -> str:
    s = re.sub(r"\s+", "", s)
    out = []
    for ch in s:
        out.append(ASCII2FW.get(ch, ch) if ch in ASCII2FW else ch)
    return "".join(out)


def main():
    meta = json.loads((HERE / "ocr_lines_meta.json").read_text(encoding="utf-8"))
    tess = load_tsv(HERE / "ocr_tess.tsv")
    win = load_tsv(HERE / "ocr_win.tsv")
    rows = []
    for m in meta:
        t = tess.get(m["file"], "")
        w = win.get(m["file"], "")
        tn = norm_punct(t)
        wn = norm_punct(w)
        tsim = cc.convert(tn)
        wsim = cc.convert(wn)
        if tn == wn:
            status = "exact"
        elif tsim == wsim:
            status = "same_simplified"
        else:
            status = "diff"
        rows.append({**m, "tess": t, "win": w, "tess_n": tn, "win_n": wn,
                     "tess_sim": tsim, "win_sim": wsim, "status": status,
                     "tess_len": len(tn), "win_len": len(wn),
                     "expect_chars": round(m["width"] / 30.0, 1)})
    from collections import Counter
    print("status", Counter(r["status"] for r in rows))
    bad = [r for r in rows if r["status"] != "exact"]
    print("non-exact", len(bad))
    # pages with any diff
    pages = {}
    for r in rows:
        pages.setdefault((r["pc_char"], r["pc_stage"]), []).append(r)
    diff_pages = {k: [r for r in v if r["status"] != "exact"] for k, v in pages.items()}
    diff_pages = {k: v for k, v in diff_pages.items() if v}
    print("pages with diffs", len(diff_pages), "of", len(pages))
    (HERE / "ocr_compare.json").write_text(json.dumps(rows, ensure_ascii=False, indent=1), encoding="utf-8")
    # write readable mismatch report
    with (HERE / "ocr_mismatches.txt").open("w", encoding="utf-8") as f:
        for (c, s), v in sorted(diff_pages.items()):
            f.write(f"=== IM{c:02d}_{s:02d} (diff {len(v)}/{len(pages[(c, s)])}) ===\n")
            for r in pages[(c, s)]:
                flag = "OK " if r["status"] == "exact" else ("SIM" if r["status"] == "same_simplified" else "DIF")
                f.write(f" L{r['line']:02d} [{flag}] w={r['width']:3d} win={r['win_len']:2d} tes={r['tess_len']:2d} exp~{r['expect_chars']}\n")
                f.write(f"     TESS: {r['tess_n']}\n")
                f.write(f"     WIN : {r['win_n']}\n")
                if r["status"] != "exact":
                    f.write(f"     Tsim: {r['tess_sim']}\n     Wsim: {r['win_sim']}\n")
    print("mismatch report -> ocr_mismatches.txt")
    # lines where both empty or very short
    sus = [r for r in rows if len(r["tess_n"]) < 3 or len(r["win_n"]) < 3]
    print("suspicious short lines", len(sus))
    for r in sus[:20]:
        print("  ", r["file"], repr(r["tess_n"]), repr(r["win_n"]))


if __name__ == "__main__":
    main()
