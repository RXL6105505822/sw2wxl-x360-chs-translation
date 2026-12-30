"""Build the 146-page Simplified-Chinese narrative batch into a new experiment copy.

Base: build/final_stage/game (v3, read-only).  Output: experiments/xbox_narrative_batch/game.
Only the first 1024x2048 G1TG (narrative text page) of each mapped entry is replaced;
every other byte of the decoded payload is preserved.  Changed entries are appended
raw to LNK via the proven bns_patch append-only writer.
"""
from __future__ import annotations

import hashlib
import json
import struct
import sys
import time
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
from pairing import xb_g1tg  # noqa: E402

TEXTS = json.loads((HERE / "stage_texts_final.json").read_text(encoding="utf-8"))
RENDER = HERE / "render_batch"
BASE_GAME = ROOT / "build/final_stage/game"
EXP_GAME = ROOT / "experiments/xbox_narrative_batch/game"
OUT_DIR = HERE / "batch"
OUT_DIR.mkdir(exist_ok=True)


def main():
    t0 = time.time()
    base = BnsArchive(BASE_GAME / "data/linkdata", "LINKDATA_BNS.IDX", "LINKDATA_BNS.LNK", ">")
    changes = {}
    report = []
    for p in TEXTS["pages"]:
        c, s, eid = p["pc_char"], p["pc_stage"], p["xb_entry"]
        png = RENDER / f"IM{c:02d}_{s:02d}_rgba.png"
        rgba = np.asarray(Image.open(png).convert("RGBA"), dtype=np.uint8)
        assert rgba.shape == (2048, 1024, 4)
        std = encode_bc3(rgba)
        stored = swab16(std)
        assert len(stored) == 1024 * 2048
        payload, kind, sz = entry_payload(base, eid)
        gs = xb_g1tg(payload)
        tall = [g for g in gs if (g["w"], g["h"]) == (1024, 2048)]
        assert len(tall) >= 2
        tg = tall[0]
        assert len(tg["data"]) == 1024 * 2048
        new_payload = bytearray(payload)
        new_payload[tg["hdr_off"] + 8: tg["hdr_off"] + 8 + 1024 * 2048] = stored
        new_payload = bytes(new_payload)
        assert len(new_payload) == len(payload)
        changes[eid] = new_payload
        # verify only the text page data changed
        gs2 = xb_g1tg(new_payload)
        text_index = next(i for i, g in enumerate(gs) if g["hdr_off"] == tg["hdr_off"])
        for i, (g1, g2) in enumerate(zip(gs, gs2)):
            hdr1 = payload[g1["hdr_off"]:g1["hdr_off"] + 8 + len(g1["data"])]
            hdr2 = new_payload[g2["hdr_off"]:g2["hdr_off"] + 8 + len(g2["data"])]
            if i == text_index:
                assert hdr1[:8] == hdr2[:8] and hdr1[8:] != hdr2[8:]
            else:
                assert hdr1 == hdr2
        # round-trip check
        dec = np.asarray(decode_dxt5(swab16(stored), 1024, 2048))
        psnr = {}
        for ci, nm in enumerate("RGBA"):
            d = rgba[:, :, ci].astype(np.int16) - dec[:, :, ci].astype(np.int16)
            mse = float((d.astype(np.float64) ** 2).mean())
            psnr[nm] = round(10 * np.log10(255 ** 2 / max(mse, 1e-9)), 2)
        report.append({
            "pc_char": c, "pc_stage": s, "xb_entry": eid, "xb_payload_stored": kind,
            "xb_payload_size": len(payload), "text_data_off": tg["hdr_off"] + 8,
            "stored_sha256": hashlib.sha256(stored).hexdigest(), "psnr": psnr,
            "block_sizes": p["block_sizes"],
        })
        if (len(report)) % 20 == 0:
            print("encoded", len(report), "/", len(TEXTS["pages"]), "elapsed", round(time.time() - t0, 1), flush=True)
    print("all pages encoded in", round(time.time() - t0, 1), "s; changes", len(changes), flush=True)

    out_ld = EXP_GAME / "data/linkdata"
    out_idx = out_ld / "LINKDATA_BNS.IDX"
    out_lnk = out_ld / "LINKDATA_BNS.LNK"
    assert EXP_GAME.resolve() != BASE_GAME.resolve()
    if out_lnk.exists():
        raise SystemExit(f"refusing to overwrite {out_lnk}")
    res = patch_archive(BASE_GAME / "data/linkdata/LINKDATA_BNS.IDX",
                        BASE_GAME / "data/linkdata/LINKDATA_BNS.LNK",
                        out_idx, out_lnk, changes)
    print("patched archive:", {k: v for k, v in res.items() if k != "appended"},
          "appended", len(res["appended"]), flush=True)

    # verify from written archive
    out = BnsArchive(out_ld, "LINKDATA_BNS.IDX", "LINKDATA_BNS.LNK", ">")
    bad = []
    for p in TEXTS["pages"]:
        c, s, eid = p["pc_char"], p["pc_stage"], p["xb_entry"]
        p2, kind2, sz2 = entry_payload(out, eid)
        if kind2 != "raw" or sz2 != len(changes[eid]) or p2 != changes[eid]:
            bad.append(eid)
    print("written-archive verification: bad entries", len(bad), flush=True)
    # untouched check for remaining 36 entries
    untouched_bad = []
    for eid in list(range(3087, 3123)):
        a, _, _ = entry_payload(base, eid)
        b, _, _ = entry_payload(out, eid)
        if a != b:
            untouched_bad.append(eid)
    print("untouched 36 Moushouden entries identical:", not untouched_bad, flush=True)

    (OUT_DIR / "batch_report.json").write_text(json.dumps({
        "base": str(BASE_GAME), "experiment": str(EXP_GAME),
        "archive": res, "entries": report, "bad_entries": bad,
        "moushouden_untouched_ok": not untouched_bad,
    }, ensure_ascii=False, indent=1), encoding="utf-8")
    print("report written; total elapsed", round(time.time() - t0, 1), "s")


if __name__ == "__main__":
    main()
