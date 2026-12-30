"""Crop every narrative text line out of the 146 PC pages and binarise it.

The PC official font is a light-core / dark-outline rounded gothic.  Tesseract
and Windows OCR both fail on the outline ring; using only the light stroke core
(alpha>160 & R>128 -> black) gives clean solid glyphs and OCR works well.
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
SCAN = json.loads((HERE / "layout_scan.json").read_text(encoding="utf-8"))
OUT = HERE / "ocr_lines"
META = HERE / "ocr_lines_meta.json"


def main():
    OUT.mkdir(exist_ok=True)
    for f in OUT.glob("*.png"):
        f.unlink()
    meta = []
    for dns, info in sorted(SCAN["pc_pages"].items(), key=lambda kv: int(kv[0])):
        c = info["char"]
        s = info["stage"]
        img = Image.open(HERE / f"pc_pages/IM{c}_{s}_pc.png").convert("RGBA")
        arr = np.asarray(img)
        line_in_block = []
        bi = 0
        for b in info["blocks"]:
            for li, _ in enumerate(b):
                line_in_block.append((bi, li))
            bi += 1
        for idx, ln in enumerate(info["lines"]):
            y0 = max(0, ln["top"] - 3)
            y1 = min(2048, ln["bottom"] + 4)
            x0 = max(0, ln["x0"] - 6)
            x1 = min(1024, ln["x1"] + 7)
            rgba = arr[y0:y1, x0:x1]
            a = rgba[:, :, 3]
            r = rgba[:, :, 0].astype(np.int16)
            g = np.where((a > 160) & (r > 128), 0, 255).astype(np.uint8)
            pad = 24
            out = np.full((g.shape[0] + 2 * pad, g.shape[1] + 2 * pad), 255, dtype=np.uint8)
            out[pad:pad + g.shape[0], pad:pad + g.shape[1]] = g
            im = Image.fromarray(out).resize((out.shape[1] * 2, out.shape[0] * 2), Image.LANCZOS)
            name = f"IM{c:02d}_{s:02d}__L{idx:02d}.png"
            im.save(OUT / name)
            meta.append({
                "file": name, "pc_char": c, "pc_stage": s, "dns": int(dns),
                "line": idx, "block": line_in_block[idx][0], "line_in_block": line_in_block[idx][1],
                "top": ln["top"], "bottom": ln["bottom"], "x0": ln["x0"], "x1": ln["x1"],
                "width": ln["x1"] - ln["x0"] + 1,
            })
    META.write_text(json.dumps(meta, ensure_ascii=False, indent=1), encoding="utf-8")
    print("lines", len(meta), "pages", len(SCAN["pc_pages"]))


if __name__ == "__main__":
    main()
