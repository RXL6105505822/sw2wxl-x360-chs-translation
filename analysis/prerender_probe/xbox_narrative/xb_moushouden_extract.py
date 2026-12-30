"""Extract the 36 Xbox-only (Moushouden) narrative pages: titles, portraits, text pages, layout."""
from __future__ import annotations

import json
import struct
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT / "analysis/text_inventory"))
sys.path.insert(0, str(HERE))

from smu2lib import BnsArchive, entry_payload  # noqa: E402
from bc3 import swab16, decode_dxt5  # noqa: E402
from pairing import xb_g1tg  # noqa: E402

OUT = HERE / "moushouden"
OUT.mkdir(exist_ok=True)
EIDS = list(range(3087, 3123))


def analyze_mask(alpha):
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
    blocks = []
    for ln in lines:
        if blocks and ln["top"] - blocks[-1][-1]["bottom"] < 24:
            blocks[-1].append(ln)
        else:
            blocks.append([ln])
    return {"lines": lines, "block_sizes": [len(b) for b in blocks], "n_lines": len(lines), "n_blocks": len(blocks)}


def main():
    xb = BnsArchive(ROOT / "sources/xbox360_jpn_extracted/game/data/linkdata", "LINKDATA_BNS.IDX", "LINKDATA_BNS.LNK", ">")
    metas = []
    groups = []
    for gi in range(6):
        ge = EIDS[gi * 6:(gi + 1) * 6]
        groups.append(ge)
    for eid in EIDS:
        dec, stored, sz = entry_payload(xb, eid)
        gs = xb_g1tg(dec)
        tall = [g for g in gs if (g["w"], g["h"]) == (1024, 2048)]
        tg, pg = tall[0], tall[1]
        timg = decode_dxt5(swab16(tg["data"]), 1024, 2048).convert("RGBA")
        pimg = decode_dxt5(swab16(pg["data"]), 1024, 2048).convert("RGBA")
        timg.convert("RGB").save(OUT / f"text_{eid}_rgb.png")
        timg.split()[3].save(OUT / f"text_{eid}_alpha.png")
        # title: small gold art
        titles = [g for g in gs if (g["w"], g["h"]) in ((512, 128), (256, 128))]
        title = None
        if titles:
            t0 = titles[0]
            tim = decode_dxt5(swab16(t0["data"]), t0["w"], t0["h"]).convert("RGBA")
            tim.save(OUT / f"title_{eid}.png")
            title = (t0["w"], t0["h"])
        pimg.save(OUT / f"portrait_{eid}.png")
        layout = analyze_mask(np.asarray(timg)[:, :, 3])
        metas.append({"eid": eid, "g1tg": len(gs), "dims": [(g["w"], g["h"]) for g in gs], "title": title,
                      "layout": layout, "stored": stored})
        print(eid, "g1tg", len(gs), "title", title, "lines", layout["n_lines"], "blocks", layout["block_sizes"], flush=True)
    (OUT / "moushouden_layout.json").write_text(json.dumps(metas, ensure_ascii=False, indent=1), encoding="utf-8")

    # title contact sheet: 6 groups x 6 titles
    font = ImageFont.truetype("C:/Windows/Fonts/msyh.ttc", 18)
    cols, rows = 6, 6
    cw, ch = 330, 92
    sheet = Image.new("RGB", (cols * cw, rows * ch + 26), (22, 22, 22))
    dr = ImageDraw.Draw(sheet)
    dr.text((8, 4), "Xbox 猛将传新增 36 关标题（XB 3087-3122，每行一组 6 关）", font=font, fill=(255, 255, 0))
    for gi, ge in enumerate(groups):
        for si, eid in enumerate(ge):
            p = OUT / f"title_{eid}.png"
            if p.exists():
                im = Image.open(p).convert("RGBA")
                bg = Image.new("RGBA", im.size, (30, 30, 30, 255))
                im = Image.alpha_composite(bg, im).convert("RGB")
                im.thumbnail((280, 70))
                sheet.paste(im, (si * cw + 10, gi * ch + 40))
            dr.text((si * cw + 8, gi * ch + 24), f"XB{eid}", font=font, fill=(0, 255, 255))
    sheet.save(OUT / "titles_3087_3122.png")

    # portraits of first entry of each group
    ps = []
    for gi, ge in enumerate(groups):
        pim = Image.open(OUT / f"portrait_{ge[0]}.png").convert("RGBA")
        bg = Image.new("RGBA", pim.size, (40, 40, 40, 255))
        pim = Image.alpha_composite(bg, pim).convert("RGB")
        pim.thumbnail((300, 600))
        ps.append((ge[0], pim))
    sh = Image.new("RGB", (6 * 310, 660), (20, 20, 20))
    dr = ImageDraw.Draw(sh)
    for i, (eid, pim) in enumerate(ps):
        sh.paste(pim, (i * 310 + 5, 30))
        dr.text((i * 310 + 8, 6), f"group {i}: XB{eid}-{eid+5}", font=font, fill=(255, 255, 0))
    sh.save(OUT / "portraits_groups.png")
    print("sheets saved")


if __name__ == "__main__":
    main()
