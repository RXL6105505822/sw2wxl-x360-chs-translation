"""Probe PS3 narrative text pages: decode alpha masks and OCR them."""
from __future__ import annotations

import io
import struct
import sys
from pathlib import Path

import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
PS3_PAT = Path(r"C:\MYFILES\rpcs3-v0.0.40-19295-b6ed4201_win64_msvc\game\2HD 20261112\2HD 20261112\PS3_GAME\USRDIR\EX_LINKDATA_PS3")
PS3_ORIG = Path(r"C:\MYFILES\RPCS3_261226\dev_hdd0\game\BLJM61092-INSTALL_EX\USRDIR\EX_LINKDATA_PS3")
OUT = HERE / "ps3_probe"
OUT.mkdir(exist_ok=True)


def dds(w, h, pix):
    return (struct.pack("<4s7I44x", b"DDS ", 124, 0x00081007, h, w, w * h, 0, 1)
            + struct.pack("<II4s5I", 32, 0x4, b"DXT5", 0, 0, 0, 0, 0)
            + struct.pack("<5I", 0x1000, 0, 0, 0, 0) + pix)


def swab16(d):
    b = bytearray(d)
    for i in range(0, len(b) - 1, 2):
        b[i], b[i + 1] = b[i + 1], b[i]
    return bytes(b)


def extract_text_page(base: Path, idx: bytes, eid: int):
    b, o, sz, u = struct.unpack_from(">4I", idx, 16 + eid * 16)
    off = b * 2048 + o
    with (base / "LINKDATA_BNS.LNK").open("rb") as f:
        f.seek(off)
        data = f.read(sz)
    st = 0
    while True:
        j = data.find(b"G1TG", st)
        if j < 0:
            break
        st = j + 1
        magic, ver, fsize, hsize, num, u14, u18 = struct.unpack_from(">4s4s5I", data, j)
        ih = j + hsize + 4
        hb = data[ih:ih + 8]
        pd = hb[2]
        w = 1 << ((pd >> 4) & 0xF)
        h = 1 << (pd & 0xF)
        if (w, h) == (1024, 2048):
            pix = data[ih + 8: ih + 8 + w * h]
            return j, w, h, pix
    raise RuntimeError(f"no text page in {eid}")


def main():
    eids = [int(x) for x in sys.argv[1:]] or [3265, 3266, 3360, 3446]
    idx = (PS3_PAT / "LINKDATA_BNS.IDX").read_bytes()
    for label, base in [("pat", PS3_PAT), ("orig", PS3_ORIG)]:
        for eid in eids:
            j, w, h, pix = extract_text_page(base, idx, eid)
            for nm, dd in [("raw", pix), ("swab16", swab16(pix))]:
                im = Image.open(io.BytesIO(dds(w, h, dd))).convert("RGBA")
                a = np.asarray(im)[:, :, 3]
                for thr in (80, 110, 150):
                    g = np.where(a > thr, 0, 255).astype(np.uint8)
                    Image.fromarray(g).save(OUT / f"{label}_e{eid}_{nm}_t{thr}.png")
                Image.fromarray(a).save(OUT / f"{label}_e{eid}_{nm}_alpha.png")
            print(label, eid, "off", hex(j), "dims", w, h)
    print("done")


if __name__ == "__main__":
    main()
