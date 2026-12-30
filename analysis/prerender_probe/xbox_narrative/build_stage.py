"""Build a single-stage Xbox 360 narrative-page replacement in an experiment copy.

* Base: v3 final game folder (read-only) -> experiment hardlink clone.
* Target: BNS entry 2941 (真田幸村 第一話 長篠撤退戦), G1TG #2 (1024x2048 page).
* Replacement: Simplified-Chinese page rendered by render_page.py, BC3-encoded
  and byte-swapped into the G1TG 0040 on-disk layout.
* Archive write-back: reuse the proven append-only raw payload patcher
  (analysis/xbox_writeback/bns_patch.py).
"""
from __future__ import annotations

import hashlib
import json
import struct
import sys
from pathlib import Path

import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT / "analysis/text_inventory"))
sys.path.insert(0, str(ROOT / "analysis/xbox_writeback"))
sys.path.insert(0, str(HERE))

from smu2lib import BnsArchive, entry_payload  # noqa: E402
from bns_patch import patch_archive  # noqa: E402
from bc3 import encode_bc3, decode_dxt5, swab16  # noqa: E402
from render_page import render_page, preview_on_panel  # noqa: E402

ENTRY_ID = 2941
TEXT_FILE = HERE / "stage_2941_text.json"
BASE_GAME = ROOT / "build/final_stage/game"
EXP_GAME = ROOT / "experiments/xbox_narrative_probe/game"
OUT_DIR = HERE / "prototype"


def g1tg_positions(payload: bytes) -> list[int]:
    pos = []
    st = 0
    while True:
        j = payload.find(b"G1TG", st)
        if j < 0:
            break
        pos.append(j)
        st = j + 1
    return pos


def parse_g1tg(payload: bytes, off: int):
    magic, ver, fsize, hsize, num, u14, u18 = struct.unpack_from(">4s4s5I", payload, off)
    ih = off + 28
    hb = payload[ih:ih + 8]
    b0, pf, pd = hb[0], hb[1], hb[2]
    if b0 == 1:
        w = 1 << ((pd >> 4) & 0xF)
        h = 1 << (pd & 0xF)
    else:
        w = 1 << (pd & 0xF)
        h = 1 << ((pd >> 4) & 0xF)
    return {
        "off": off,
        "ver": ver,
        "fsize": fsize,
        "hsize": hsize,
        "num": num,
        "b0": b0,
        "pf": pf,
        "pd": pd,
        "w": w,
        "h": h,
        "data_off": ih + 8,
        "data_len": w * h,
    }


def main():
    OUT_DIR.mkdir(exist_ok=True)
    data = json.loads(TEXT_FILE.read_text(encoding="utf-8"))
    blocks = data["blocks"]
    rgba_img, positions = render_page(blocks)
    rgba = np.asarray(rgba_img, dtype=np.uint8)
    print("rendered", rgba.shape, "max right", max(p["ink_right"] for p in positions))

    std_bc3 = encode_bc3(rgba)
    stored = swab16(std_bc3)
    assert len(stored) == 1024 * 2048

    base_idx = BASE_GAME / "data/linkdata/LINKDATA_BNS.IDX"
    base_lnk = BASE_GAME / "data/linkdata/LINKDATA_BNS.LNK"
    base = BnsArchive(BASE_GAME / "data/linkdata", "LINKDATA_BNS.IDX", "LINKDATA_BNS.LNK", ">")
    payload, stored_kind, stored_size = entry_payload(base, ENTRY_ID)
    print("base entry", ENTRY_ID, "stored", stored_kind, "stored_size", stored_size, "decoded", len(payload))
    pos = g1tg_positions(payload)
    print("g1tg blocks", len(pos), "positions", [hex(p) for p in pos])
    meta = [parse_g1tg(payload, p) for p in pos]
    for k, m in enumerate(meta):
        print(f"  k{k}: off={m['off']:#x} ver={m['ver']} fsize={m['fsize']} dims={m['w']}x{m['h']} pd={m['pd']:#x}")

    k = 2
    m = meta[k]
    assert (m["ver"], m["w"], m["h"], m["pd"], m["data_len"]) == (b"0040", 1024, 2048, 0xAB, 2097152)
    new_payload = bytearray(payload)
    new_payload[m["data_off"]:m["data_off"] + m["data_len"]] = stored
    new_payload = bytes(new_payload)
    assert len(new_payload) == len(payload)

    # verify: other G1TG blocks are byte-identical
    for k2 in range(len(meta)):
        if k2 == k:
            continue
        a = meta[k2]
        assert payload[a["off"]:a["off"] + a["fsize"]] == new_payload[a["off"]:a["off"] + a["fsize"]], k2

    # round-trip decode from the modified payload
    chk = parse_g1tg(new_payload, pos[k])
    img_data = new_payload[chk["data_off"]:chk["data_off"] + chk["data_len"]]
    dec = np.asarray(decode_dxt5(swab16(img_data), 1024, 2048))
    psnr = {}
    for ci, nm in enumerate("RGBA"):
        d = rgba[:, :, ci].astype(np.int16) - dec[:, :, ci].astype(np.int16)
        mse = float((d.astype(np.float64) ** 2).mean())
        psnr[nm] = round(10 * np.log10(255 ** 2 / max(mse, 1e-9)), 2)
    print("payload round-trip PSNR", psnr)

    # keep artifacts
    rgba_img.save(OUT_DIR / "page_zh_rgba.png")
    Image.fromarray(dec, "RGBA").save(OUT_DIR / "page_zh_decoded_from_payload.png")
    preview_on_panel(Image.fromarray(dec, "RGBA")).crop((0, 0, 620, 1080)).save(OUT_DIR / "page_zh_onpanel_preview.png")
    (OUT_DIR / "page_zh_standard_bc3.bin").write_bytes(std_bc3)
    (OUT_DIR / "page_zh_stored_swab16.bin").write_bytes(stored)

    # write experiment archive
    out_ld = EXP_GAME / "data/linkdata"
    out_idx = out_ld / "LINKDATA_BNS.IDX"
    out_lnk = out_ld / "LINKDATA_BNS.LNK"
    assert EXP_GAME.resolve() != BASE_GAME.resolve()
    if out_lnk.exists():
        raise SystemExit(f"refusing to overwrite existing {out_lnk}")
    res = patch_archive(base_idx, base_lnk, out_idx, out_lnk, {ENTRY_ID: new_payload})
    print("patched archive:", {k2: v for k2, v in res.items() if k2 != "appended"}, "appended", res["appended"])

    # verify from the written archive
    out = BnsArchive(out_ld, "LINKDATA_BNS.IDX", "LINKDATA_BNS.LNK", ">")
    p2, kind2, size2 = entry_payload(out, ENTRY_ID)
    print("out entry", kind2, size2, "payload equal", p2 == new_payload)
    pos2 = g1tg_positions(p2)
    m2 = parse_g1tg(p2, pos2[2])
    dec2 = np.asarray(decode_dxt5(swab16(p2[m2["data_off"]:m2["data_off"] + m2["data_len"]]), 1024, 2048))
    print("out archive re-decode equal to rendered:", bool(np.array_equal(dec2, dec)))

    report = {
        "entry_id": ENTRY_ID,
        "title_jp": "長篠撤退戦",
        "title_zh": "长筱撤退战",
        "chapter": "无双演武 真田幸村 第一话",
        "g1tg_index": k,
        "g1tg_meta": {kk: (vv.hex() if isinstance(vv, bytes) else vv) for kk, vv in meta[k].items()},
        "payload_size": len(new_payload),
        "bc3_sha256": hashlib.sha256(stored).hexdigest(),
        "psnr": psnr,
        "archive": res,
        "font": "msyhbd.ttc size 33, stroke 2",
        "text_blocks": blocks,
    }
    (OUT_DIR / "prototype_report.json").write_text(json.dumps(report, ensure_ascii=False, indent=1), encoding="utf-8")
    print("report written")


if __name__ == "__main__":
    main()
