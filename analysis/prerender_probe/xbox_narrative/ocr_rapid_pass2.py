"""Batch OCR all 146 PC narrative pages with RapidOCR 3 (PP-OCRv6) full-page."""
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
SITE = ROOT / "tools/rapidocr_env/Lib/site-packages"
sys.path.insert(0, str(SITE))

FULL = HERE / "ocr_pages_full2"
OUT = HERE / "ocr_rapid_pages2.json"
SCAN = json.loads((HERE / "layout_scan.json").read_text(encoding="utf-8"))


def build_pages():
    from PIL import Image
    import numpy as np

    FULL.mkdir(exist_ok=True)
    jobs = []
    for dns, info in sorted(SCAN["pc_pages"].items(), key=lambda kv: int(kv[0])):
        c = info["char"]
        s = info["stage"]
        src = HERE / f"pc_pages/IM{c}_{s}_pc.png"
        dst = FULL / f"IM{c:02d}_{s:02d}.png"
        if not dst.exists():
            rgba = np.asarray(Image.open(src).convert("RGBA"))
            a = rgba[:, :, 3]
            r = rgba[:, :, 0].astype(np.int16)
            g = np.where((a > 96) & (r > 96), 0, 255).astype(np.uint8)
            pad = 40
            out = np.full((g.shape[0] + 2 * pad, g.shape[1] + 2 * pad), 255, dtype=np.uint8)
            out[pad:pad + g.shape[0], pad:pad + g.shape[1]] = g
            im = Image.fromarray(out).resize((out.shape[1] * 2, out.shape[0] * 2), Image.LANCZOS)
            im.save(dst)
        jobs.append({"char": c, "stage": s, "dns": int(dns), "file": str(dst)})
    return jobs


_engine = None


def _init():
    global _engine
    import logging
    logging.disable(logging.CRITICAL)
    from rapidocr import RapidOCR
    _engine = RapidOCR()


def _run(job):
    t0 = time.time()
    try:
        res = _engine(job["file"])
        boxes = res.boxes.tolist() if res.boxes is not None else []
        txts = list(res.txts) if res.txts is not None else []
        scores = [float(x) for x in res.scores] if res.scores is not None else []
        # sort detections top-to-bottom (OCR usually already in order)
        items = list(zip(boxes, txts, scores))
        items.sort(key=lambda it: min(p[1] for p in it[0]))
        return {"char": job["char"], "stage": job["stage"], "dns": job["dns"],
                "n": len(items),
                "boxes": [it[0] for it in items], "txts": [it[1] for it in items], "scores": [it[2] for it in items],
                "elapsed": round(time.time() - t0, 2)}
    except Exception as e:
        return {"char": job["char"], "stage": job["stage"], "dns": job["dns"], "error": repr(e),
                "elapsed": round(time.time() - t0, 2)}


def main():
    jobs = build_pages()
    print("pages", len(jobs), flush=True)
    t0 = time.time()
    workers = int(os.environ.get("OCR_WORKERS", "4"))
    results = []
    with mp.Pool(workers, initializer=_init) as pool:
        for i, r in enumerate(pool.imap_unordered(_run, jobs)):
            results.append(r)
            if (i + 1) % 10 == 0 or "error" in r:
                print("progress", i + 1, "/", len(jobs), "elapsed", round(time.time() - t0, 1), r.get("error", ""), flush=True)
    results.sort(key=lambda r: (r["char"], r["stage"]))
    OUT.write_text(json.dumps(results, ensure_ascii=False, indent=1), encoding="utf-8")
    print("done", len(results), "in", round(time.time() - t0, 1), "s ->", OUT, flush=True)


if __name__ == "__main__":
    main()
