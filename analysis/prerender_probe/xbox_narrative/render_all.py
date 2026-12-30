"""Render all 146 Simplified-Chinese narrative pages (parallel, uniform 33px)."""
from __future__ import annotations

import json
import multiprocessing as mp
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from render_page_general import render_page_general, preview_on_panel  # noqa: E402

TEXTS = json.loads((HERE / "stage_texts_final.json").read_text(encoding="utf-8"))
OUT = HERE / "render_batch"
OUT.mkdir(exist_ok=True)


def _work(p):
    import time
    t0 = time.time()
    c, s = p["pc_char"], p["pc_stage"]
    im, rep = render_page_general(p["blocks"])
    im.save(OUT / f"IM{c:02d}_{s:02d}_rgba.png")
    prev = preview_on_panel(im).crop((0, 0, 620, 1080))
    prev.save(OUT / f"IM{c:02d}_{s:02d}_preview.png")
    rep["pc_char"] = c
    rep["pc_stage"] = s
    rep["xb_entry"] = p["xb_entry"]
    rep["elapsed"] = round(time.time() - t0, 2)
    return rep


def main():
    pages = TEXTS["pages"]
    for f in OUT.glob("IM*_rgba.png"):
        f.unlink()
    with mp.Pool(4) as pool:
        reports = pool.map(_work, pages)
    reports.sort(key=lambda r: (r["pc_char"], r["pc_stage"]))
    (OUT / "render_batch_report.json").write_text(json.dumps(reports, ensure_ascii=False, indent=1), encoding="utf-8")
    print("rendered", len(reports))
    print("font sizes", Counter(r["font_size"] for r in reports))
    print("lines scaled total", sum(r["n_lines_scaled"] for r in reports), "of", sum(r["n_lines"] for r in reports))
    print("min xscale", min(r["min_xscale"] for r in reports))
    print("pages with scaled lines", sum(1 for r in reports if r["n_lines_scaled"]))
    print("max ink right", max(r["max_ink_right"] for r in reports), "max last bottom", max(r["last_ink_bottom"] for r in reports))
    over = [r for r in reports if r["max_ink_right"] > 584 or r["last_ink_bottom"] > 1040]
    print("overflow pages", len(over))
    print("most compressed pages:")
    for r in sorted(reports, key=lambda r: r["min_xscale"])[:8]:
        print("  ", r["pc_char"], r["pc_stage"], "min_xscale", r["min_xscale"], "scaled", r["n_lines_scaled"], "/", r["n_lines"], "right", r["max_ink_right"])


if __name__ == "__main__":
    main()
