"""OCR all 36 Xbox-only Japanese narrative pages with RapidOCR (PP-OCRv6)."""
from __future__ import annotations

import json
import multiprocessing as mp
import os
import sys
import time
from pathlib import Path

os.environ.setdefault("PYTHONIOENCODING", "utf-8")
HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT / "tools/rapidocr_env/Lib/site-packages"))

MD = HERE / "moushouden"
META = json.loads((MD / "moushouden_layout.json").read_text(encoding="utf-8"))
OUT = MD / "ocr_jp.json"


def _init():
    global _engine
    import logging
    logging.disable(logging.CRITICAL)
    from rapidocr import RapidOCR
    _engine = RapidOCR()


def _work(m):
    from PIL import Image
    import numpy as np
    eid = m["eid"]
    t0 = time.time()
    im = Image.open(MD / f"text_{eid}_rgb.png").convert("RGBA")
    bg = Image.new("RGBA", im.size, (255, 255, 255, 255))
    comp = Image.alpha_composite(bg, im).convert("RGB").crop((0, 0, 700, 1300))
    img = comp.resize((comp.width * 2, comp.height * 2), Image.LANCZOS)
    res = _engine(np.array(img))
    items = []
    if res.txts:
        for box, txt, sc in zip(res.boxes, res.txts, res.scores):
            ys = [p[1] for p in box]
            items.append({"y": round(float(min(ys)) / 2.0, 1), "text": txt, "score": float(sc)})
    items.sort(key=lambda x: x["y"])
    return {"eid": eid, "lines": items, "elapsed": round(time.time() - t0, 1)}


def main():
    with mp.Pool(4, initializer=_init) as pool:
        results = pool.map(_work, META)
    results.sort(key=lambda r: r["eid"])
    by = {r["eid"]: r for r in results}
    out = []
    for m in META:
        eid = m["eid"]
        r = by[eid]
        out.append({"eid": eid, "layout": m["layout"], "ocr": r["lines"], "n_ocr": len(r["lines"]),
                    "n_layout": m["layout"]["n_lines"]})
    OUT.write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    print("done", len(out), "pages")
    for o in out:
        flag = "" if o["n_ocr"] == o["n_layout"] else "  <-- COUNT MISMATCH"
        print(o["eid"], "ocr", o["n_ocr"], "layout", o["n_layout"], flag)
    # readable dump
    with (MD / "ocr_jp.txt").open("w", encoding="utf-8") as f:
        for o in out:
            f.write(f"=== XB{o['eid']} (layout {o['layout']['n_lines']} lines, blocks {o['layout']['block_sizes']}) ===\n")
            for i, ln in enumerate(o["ocr"]):
                f.write(f" L{i:02d} [{ln['score']:.2f}] {ln['text']}\n")
            f.write("\n")
    print("written", MD / "ocr_jp.txt")


if __name__ == "__main__":
    main()
