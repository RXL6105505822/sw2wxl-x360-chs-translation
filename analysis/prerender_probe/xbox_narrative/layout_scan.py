"""Measure line/paragraph geometry of PC and Xbox narrative pages."""
from __future__ import annotations

import json
import re
import struct
import sys
from collections import Counter
from pathlib import Path

import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT / "analysis/text_inventory"))
sys.path.insert(0, str(HERE))

from smu2lib import BnsArchive, entry_payload  # noqa: E402
from bc3 import swab16, decode_dxt5  # noqa: E402
from pairing import xb_g1tg, pc_g1tg  # noqa: E402

PC_ROOT = Path(r"C:\MYFILES\SENGOKU MUSOU 2 TW\SENGOKU MUSOU 2 TW\linkdata")
PAIR = HERE / "pairing.json"


def analyze_mask(alpha: np.ndarray):
    """Return lines and paragraph blocks from an alpha glyph mask."""
    mask = alpha > 128
    rows = mask.sum(axis=1)
    bands = []
    inb = False
    for y, v in enumerate(rows):
        if v > 2 and not inb:
            s = y
            inb = True
        elif v <= 2 and inb:
            bands.append((s, y - 1))
            inb = False
    if inb:
        bands.append((s, len(rows) - 1))
    lines = []
    for s, e in bands:
        seg = mask[s:e + 1]
        xs = np.where(seg.any(axis=0))[0]
        lines.append({"top": int(s), "bottom": int(e), "h": int(e - s + 1), "x0": int(xs.min()), "x1": int(xs.max())})
    # group into blocks: gap between consecutive lines >= 24 px starts a new block
    blocks = []
    for ln in lines:
        if blocks:
            prev = blocks[-1][-1]
            if ln["top"] - prev["bottom"] >= 24:
                blocks.append([ln])
            else:
                blocks[-1].append(ln)
        else:
            blocks.append([ln])
    return {"lines": lines, "blocks": [[l for l in b] for b in blocks],
            "n_lines": len(lines), "n_blocks": len(blocks),
            "block_sizes": [len(b) for b in blocks]}


def main():
    data = json.loads(PAIR.read_text(encoding="utf-8"))
    pairs = data["entry_pairs"]
    # ---- PC pages ----
    idx = (PC_ROOT / "LINKDATA_DNS_TWN.IDX").read_bytes()
    pc_pages = {}
    with (PC_ROOT / "LINKDATA_DNS_TWN.LNK").open("rb") as f:
        names = {}
        for p in pairs:
            names.setdefault(p["pc_dns"], p)
        for dns_id, p in sorted(names.items()):
            sec, alloc, size, flags = struct.unpack_from("<4I", idx, 16 + dns_id * 16)
            f.seek(sec * 2048)
            raw = f.read(size)
            gs = pc_g1tg(raw)
            tall = [g for g in gs if (g["w"], g["h"]) == (1024, 2048)]
            tg = tall[0]
            im = decode_dxt5(tg["data"], 1024, 2048).convert("RGBA")
            a = np.asarray(im)[:, :, 3]
            info = analyze_mask(a)
            info["dns"] = dns_id
            info["char"] = p["pc_char"]
            info["stage"] = p["pc_stage"]
            pc_pages[dns_id] = info
            # save mask for OCR later
            outdir = HERE / "pc_pages"
            outdir.mkdir(exist_ok=True)
            im.save(outdir / f"IM{p['pc_char']}_{p['pc_stage']}_pc.png")
    print("PC pages analyzed", len(pc_pages))
    print("PC n_lines dist", Counter(v["n_lines"] for v in pc_pages.values()))
    print("PC block_sizes dist", Counter(tuple(v["block_sizes"]) for v in pc_pages.values()).most_common(20))
    # ---- Xbox pages ----
    xb = BnsArchive(ROOT / "sources/xbox360_jpn_extracted/game/data/linkdata", "LINKDATA_BNS.IDX", "LINKDATA_BNS.LNK", ">")
    xb_pages = {}
    for p in pairs:
        eid = p["xb_entry"]
        dec, _, _ = entry_payload(xb, eid)
        gs = xb_g1tg(dec)
        tall = [g for g in gs if (g["w"], g["h"]) == (1024, 2048)]
        tg = tall[0]
        im = decode_dxt5(swab16(tg["data"]), 1024, 2048).convert("RGBA")
        a = np.asarray(im)[:, :, 3]
        info = analyze_mask(a)
        info["xb_entry"] = eid
        xb_pages[eid] = info
    print("XB pages analyzed", len(xb_pages))
    print("XB n_lines dist", Counter(v["n_lines"] for v in xb_pages.values()))
    print("XB block_sizes dist", Counter(tuple(v["block_sizes"]) for v in xb_pages.values()).most_common(20))

    # compare PC vs XB structure for each pair
    diff = []
    for p in pairs:
        a = pc_pages[p["pc_dns"]]
        b = xb_pages[p["xb_entry"]]
        diff.append((p["pc_char"], p["pc_stage"], p["xb_entry"], tuple(a["block_sizes"]), tuple(b["block_sizes"]), a["n_lines"], b["n_lines"]))
    mism = [d for d in diff if d[3] != d[4] or d[5] != d[6]]
    print("structure mismatches PC vs XB:", len(mism))
    for d in mism[:30]:
        print("  ", d)
    # metrics summary
    pc_pitch = []
    pc_bgap = []
    pc_top = []
    pc_h = []
    pc_maxright = []
    for v in pc_pages.values():
        ls = v["lines"]
        for i in range(1, len(ls)):
            d = ls[i]["top"] - ls[i - 1]["top"]
            (pc_pitch if d < 60 else pc_bgap).append(d)
        if ls:
            pc_top.append(ls[0]["top"])
            pc_h += [l["h"] for l in ls]
            pc_maxright.append(max(l["x1"] for l in ls))
    print("PC line pitch", Counter(pc_pitch).most_common(8), "block gap top-diff", Counter(pc_bgap).most_common(8))
    print("PC first top", Counter(pc_top).most_common(8), "line h", Counter(pc_h).most_common(8), "max right", max(pc_maxright))
    xb_pitch = []
    xb_bgap = []
    xb_top = []
    xb_h = []
    xb_maxright = []
    for v in xb_pages.values():
        ls = v["lines"]
        for i in range(1, len(ls)):
            d = ls[i]["top"] - ls[i - 1]["top"]
            (xb_pitch if d < 60 else xb_bgap).append(d)
        if ls:
            xb_top.append(ls[0]["top"])
            xb_h += [l["h"] for l in ls]
            xb_maxright.append(max(l["x1"] for l in ls))
    print("XB line pitch", Counter(xb_pitch).most_common(8), "block gap top-diff", Counter(xb_bgap).most_common(8))
    print("XB first top", Counter(xb_top).most_common(8), "line h", Counter(xb_h).most_common(8), "max right", max(xb_maxright))

    out = {
        "pc_pages": pc_pages,
        "xb_pages": xb_pages,
        "structure_mismatches": mism,
    }
    (HERE / "layout_scan.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    print("written layout_scan.json")


if __name__ == "__main__":
    main()
