"""Pair PC intermission packages (IMxx_yy.bin) with Xbox BNS entries.

Both versions ship per-stage narrative packages with a fixed image layout:
  * first 1024x2048 image  = narrative text page
  * second 1024x2048 image = character portrait
  * (plus 512x128 title art, 1024x1024 backgrounds, etc.)

Xbox G1TG 0040 data is BC3 with 16-bit words byte-swapped; PC GT1G 0500 data is
plain little-endian BC3.  Portraits are identical artwork across versions, so
they are used to match character groups; within a group, stage order matches.
"""
from __future__ import annotations

import hashlib
import json
import re
import struct
import sys
import time
from pathlib import Path

import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT / "analysis/text_inventory"))
sys.path.insert(0, str(HERE))

from smu2lib import BnsArchive, entry_payload  # noqa: E402
from bc3 import swab16, decode_dxt5  # noqa: E402

OUT = HERE / "pairing.json"
PC_ROOT = Path(r"C:\MYFILES\SENGOKU MUSOU 2 TW\SENGOKU MUSOU 2 TW\linkdata")
PC_DNS_NAMES = ROOT / "analysis/reference_data/SW2_DNS.ref"
XB_RANGE = range(2941, 3123)


def xb_g1tg(dec: bytes):
    out = []
    st = 0
    while True:
        j = dec.find(b"G1TG", st)
        if j < 0:
            break
        st = j + 1
        magic, ver, fsize, hsize, num, u14, u18 = struct.unpack_from(">4s4s5I", dec, j)
        if ver != b"0040":
            continue
        ih = j + 28
        hb = dec[ih:ih + 8]
        if hb[0] != 1 or hb[1] != 8:
            continue
        pd = hb[2]
        w = 1 << ((pd >> 4) & 0xF)
        h = 1 << (pd & 0xF)
        data = dec[ih + 8: ih + 8 + w * h]
        out.append({"off": j, "w": w, "h": h, "pd": pd, "fsize": fsize, "data": data, "hdr_off": ih})
    return out


def pc_g1tg(raw: bytes):
    out = []
    st = 0
    while True:
        j = raw.find(b"GT1G", st)
        if j < 0:
            break
        st = j + 1
        magic, ver, fsize, hsize, num, u14, u18 = struct.unpack_from("<4s4s5I", raw, j)
        if ver != b"0500":
            continue
        arr = struct.unpack_from("<" + "I" * (num * 2), raw, j + 28)
        offs = arr[num:]
        for ioff in offs:
            ih = j + hsize + ioff
            if ih + 8 > len(raw):
                continue
            hb = raw[ih:ih + 8]
            if hb[0] != 0x10 or hb[1] != 8:
                continue
            pd = hb[2]
            w = 1 << (pd & 0xF)
            h = 1 << ((pd >> 4) & 0xF)
            data = raw[ih + 8: ih + 8 + w * h]
            out.append({"off": j, "ih": ih, "w": w, "h": h, "pd": pd, "fsize": fsize, "data": data})
    return out


def portrait_thumb(data: bytes, w: int, h: int, swapped: bool):
    if swapped:
        data = swab16(data)
    im = decode_dxt5(data, w, h).convert("RGB").resize((128, 256), Image.BILINEAR)
    return im


def main():
    # ---- Xbox ----
    xb = BnsArchive(ROOT / "sources/xbox360_jpn_extracted/game/data/linkdata", "LINKDATA_BNS.IDX", "LINKDATA_BNS.LNK", ">")
    xb_entries = []
    t0 = time.time()
    for eid in XB_RANGE:
        dec, stored, sz = entry_payload(xb, eid)
        gs = xb_g1tg(dec)
        tall = [g for g in gs if (g["w"], g["h"]) == (1024, 2048)]
        assert len(tall) >= 2, (eid, [(g["w"], g["h"]) for g in gs])
        text_g, port_g = tall[0], tall[1]
        thumb = portrait_thumb(port_g["data"], 1024, 2048, True)
        ph = hashlib.md5(thumb.tobytes()).hexdigest()
        xb_entries.append({
            "entry": eid, "dec_len": len(dec), "stored": stored,
            "g1tg_count": len(gs),
            "text_off": text_g["off"], "text_pd": text_g["pd"],
            "portrait_off": port_g["off"], "portrait_pd": port_g["pd"],
            "portrait_md5": ph, "thumb": thumb,
        })
    print("Xbox decoded", len(xb_entries), "in", round(time.time() - t0, 1), "s")

    # group consecutive by portrait md5
    xb_groups = []
    for e in xb_entries:
        if xb_groups and xb_groups[-1]["portrait_md5"] == e["portrait_md5"]:
            xb_groups[-1]["entries"].append(e["entry"])
        else:
            xb_groups.append({"portrait_md5": e["portrait_md5"], "entries": [e["entry"]], "thumb": e["thumb"]})
    print("Xbox groups", len(xb_groups), [len(g["entries"]) for g in xb_groups])

    # ---- PC ----
    names = PC_DNS_NAMES.read_text(encoding="utf-8").splitlines()
    ims = []
    for i, n in enumerate(names):
        m = re.search(r"IM(\d+)_(\d+)\.bin$", n)
        if m and "/intermission/" in n:
            ims.append((i, n, int(m.group(1)), int(m.group(2))))
    idx = (PC_ROOT / "LINKDATA_DNS_TWN.IDX").read_bytes()
    pc_entries = []
    t0 = time.time()
    with (PC_ROOT / "LINKDATA_DNS_TWN.LNK").open("rb") as f:
        for dns_id, name, cid, stage in ims:
            sec, alloc, size, flags = struct.unpack_from("<4I", idx, 16 + dns_id * 16)
            f.seek(sec * 2048)
            raw = f.read(size)
            gs = pc_g1tg(raw)
            tall = [g for g in gs if (g["w"], g["h"]) == (1024, 2048)]
            assert len(tall) >= 2, (dns_id, name, [(g["w"], g["h"]) for g in gs])
            text_g, port_g = tall[0], tall[1]
            thumb = portrait_thumb(port_g["data"], 1024, 2048, False)
            ph = hashlib.md5(thumb.tobytes()).hexdigest()
            pc_entries.append({
                "dns_id": dns_id, "name": name, "char": cid, "stage": stage,
                "raw_len": len(raw), "g1tg_count": len(gs),
                "text_off": text_g["off"], "portrait_off": port_g["off"],
                "portrait_md5": ph, "thumb": thumb,
            })
    print("PC decoded", len(pc_entries), "in", round(time.time() - t0, 1), "s")

    pc_groups = []
    for e in pc_entries:
        if pc_groups and pc_groups[-1]["portrait_md5"] == e["portrait_md5"]:
            pc_groups[-1]["entries"].append(e)
        else:
            pc_groups.append({"portrait_md5": e["portrait_md5"], "entries": [e]})
    print("PC groups", len(pc_groups), [len(g["entries"]) for g in pc_groups])

    def mse(a: Image.Image, b: Image.Image):
        aa = np.asarray(a.convert("L"), dtype=np.float32)
        bb = np.asarray(b.convert("L"), dtype=np.float32)
        return float(((aa - bb) ** 2).mean())

    # match groups by portrait thumbnail MSE
    matches = []
    used = set()
    for pi, pg in enumerate(pc_groups):
        pth = pg["entries"][0]["thumb"]
        scores = sorted((mse(pth, xg["thumb"]), xi) for xi, xg in enumerate(xb_groups) if xi not in used)
        best_score, best_xi = scores[0]
        second = scores[1][0] if len(scores) > 1 else None
        used.add(best_xi)
        matches.append({"pc_group": pi, "pc_char": pg["entries"][0]["char"], "xb_group": best_xi,
                        "xb_entries": xb_groups[best_xi]["entries"], "pc_entries": [e["dns_id"] for e in pg["entries"]],
                        "mse": best_score, "second_mse": second, "matched": best_score < 20.0})
    for m in matches:
        print("PC IM%02d -> XB group %2d entries %s  scale=%d  mse=%.3f (2nd %.3f)" % (
            m["pc_char"], m["xb_group"], m["xb_entries"], len(m["pc_entries"]), m["mse"], m["second_mse"]))

    # full entry mapping
    entry_pairs = []
    for m in matches:
        if not m["matched"]:
            continue
        pg = pc_groups[m["pc_group"]]["entries"]
        xg = xb_groups[m["xb_group"]]["entries"]
        for pe, xe in zip(pg, xg):
            entry_pairs.append({
                "pc_char": pe["char"], "pc_stage": pe["stage"], "pc_dns": pe["dns_id"], "pc_name": pe["name"],
                "pc_text_off": pe["text_off"], "pc_portrait_off": pe["portrait_off"],
                "xb_entry": xe, "xb_text_off": next(e["text_off"] for e in xb_entries if e["entry"] == xe),
                "xb_portrait_off": next(e["portrait_off"] for e in xb_entries if e["entry"] == xe),
            })
    mapped_xb = {p["xb_entry"] for p in entry_pairs}
    unmatched_xb = [(g["entries"], len(g["entries"])) for g in xb_groups if g["entries"][0] not in mapped_xb]
    print("entry pairs", len(entry_pairs), "unmatched XB groups", unmatched_xb)

    OUT.write_text(json.dumps({
        "xb_entries": [{k: v for k, v in e.items() if k != "thumb"} for e in xb_entries],
        "pc_entries": [{k: v for k, v in e.items() if k != "thumb"} for e in pc_entries],
        "xb_groups": [{"portrait_md5": g["portrait_md5"], "entries": g["entries"]} for g in xb_groups],
        "pc_groups": [{"portrait_md5": g["portrait_md5"], "entries": [{k: v for k, v in e.items() if k != "thumb"} for e in g["entries"]]} for g in pc_groups],
        "group_matches": matches,
        "entry_pairs": entry_pairs,
        "unmatched_xb_groups": unmatched_xb,
    }, ensure_ascii=False, indent=1), encoding="utf-8")
    print("written", OUT)


if __name__ == "__main__":
    main()
