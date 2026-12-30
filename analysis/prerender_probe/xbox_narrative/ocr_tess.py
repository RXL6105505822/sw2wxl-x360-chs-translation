"""Batch OCR the PC narrative line crops with Tesseract (chi_tra)."""
from __future__ import annotations

import concurrent.futures as cf
import json
import re
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
TESS = ROOT / "tools/tesseract/portable/tesseract.exe"
LINES = HERE / "ocr_lines"
META = HERE / "ocr_lines_meta.json"
OUT = HERE / "ocr_tess.tsv"


def ocr_one(path: Path):
    r = subprocess.run([str(TESS), str(path), "stdout", "-l", "chi_tra", "--psm", "7"],
                       capture_output=True, text=True, encoding="utf-8", errors="replace")
    txt = re.sub(r"\s+", "", r.stdout.strip())
    return path.name, txt


def main():
    meta = json.loads(META.read_text(encoding="utf-8"))
    files = [LINES / m["file"] for m in meta]
    t0 = time.time()
    results = {}
    with cf.ThreadPoolExecutor(max_workers=6) as ex:
        for i, (name, txt) in enumerate(ex.map(ocr_one, files)):
            results[name] = txt
            if (i + 1) % 100 == 0:
                print("progress", i + 1, "/", len(files), "elapsed", round(time.time() - t0, 1), flush=True)
    with OUT.open("w", encoding="utf-8", newline="\n") as f:
        for m in meta:
            f.write(m["file"] + "\t" + results[m["file"]] + "\n")
    print("done", len(files), "in", round(time.time() - t0, 1), "s ->", OUT)


if __name__ == "__main__":
    main()
