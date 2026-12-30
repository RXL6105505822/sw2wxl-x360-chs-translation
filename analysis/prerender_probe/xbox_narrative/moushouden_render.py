"""Render the 36 Moushouden-only narrative pages."""
from __future__ import annotations

import json
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from render_page_general import render_page_general, preview_on_panel  # noqa: E402

TEXTS = json.loads((HERE / "moushouden/stage_texts_36.json").read_text(encoding="utf-8"))
OUT = HERE / "moushouden/render"
OUT.mkdir(exist_ok=True)


def main():
    reports = []
    for p in TEXTS["pages"]:
        eid = p["xb_entry"]
        im, rep = render_page_general(p["blocks"])
        im.save(OUT / f"XB{eid}_rgba.png")
        preview_on_panel(im).crop((0, 0, 620, 1080)).save(OUT / f"XB{eid}_preview.png")
        rep["xb_entry"] = eid
        rep["char"] = p["char"]
        rep["stage"] = p["stage"]
        reports.append(rep)
    (OUT / "render_report.json").write_text(json.dumps(reports, ensure_ascii=False, indent=1), encoding="utf-8")
    print("rendered", len(reports))
    print("n_lines", sum(r["n_lines"] for r in reports), "scaled", sum(r["n_lines_scaled"] for r in reports),
          "min_xscale", min(r["min_xscale"] for r in reports))
    print("max right", max(r["max_ink_right"] for r in reports), "max bottom", max(r["last_ink_bottom"] for r in reports))
    over = [r for r in reports if r["max_ink_right"] > 584 or r["last_ink_bottom"] > 1040]
    print("overflow", len(over))
    for r in sorted(reports, key=lambda r: r["min_xscale"])[:6]:
        print("  compressed", r["xb_entry"], r["char"], r["stage"], "min_x", r["min_xscale"], "scaled", r["n_lines_scaled"], "/", r["n_lines"])


if __name__ == "__main__":
    main()
