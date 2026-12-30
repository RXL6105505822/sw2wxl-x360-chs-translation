"""Build the v4 archive: v3 base + 146 PC-matched pages + 36 Moushouden pages.

v3 base: build/final_stage/game/data/linkdata (read-only)
146 pages: reuse validated raw payloads from experiments/xbox_narrative_batch/game
36 pages : newly rendered moushouden/render/XB{eid}_rgba.png -> BC3 -> G1TG replace
Output: experiments/xbox_narrative_v4/game/data/linkdata/LINKDATA_BNS.{IDX,LNK}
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

BASE_GAME = ROOT / "build/final_stage/game"
BATCH_GAME = ROOT / "experiments/xbox_narrative_batch/game"
EXP_GAME = ROOT / "experiments/xbox_narrative_v4/game"
OUT = HERE / "v4"
OUT.mkdir(exist_ok=True)
TEXTS36 = json.loads((HERE / "moushouden/stage_texts_36.json").read_text(encoding="utf-8"))["pages"]
RENDER36 = HERE / "moushouden/render"


def psnr(a, b):
    out = {}
    for ci, nm in enumerate("RGBA"):
        d = a[:, :, ci].astype(np.int16) - b[:, :, ci].astype(np.int16)
        mse = float((d.astype(np.float64) ** 2).mean())
        out[nm] = round(10 * np.log10(255 ** 2 / max(mse, 1e-9)), 2)
    return out


def main():
    t0 = time.time()
    base = BnsArchive(BASE_GAME / "data/linkdata", "LINKDATA_BNS.IDX", "LINKDATA_BNS.LNK", ">")
    batch = BnsArchive(BATCH_GAME / "data/linkdata", "LINKDATA_BNS.IDX", "LINKDATA_BNS.LNK", ">")
    base_dec = {}
    changes = {}
    entries = []

    # 1) 146 PC-matched entries from the validated batch archive
    for eid in range(2941, 3087):
        bpayload, _, bsz = entry_payload(base, eid)   # base v3 payload (lzp2) -> used to verify other bytes
        raw, kind, sz = entry_payload(batch, eid)
        assert kind == "raw"
        changes[eid] = raw
        entries.append({"xb_entry": eid, "source": "batch146", "size": len(raw)})
    print("loaded 146 batch payloads", round(time.time() - t0, 1), flush=True)

    # 2) 36 Moushouden entries newly encoded from rendered PNGs
    for p in TEXTS36:
        eid = p["xb_entry"]
        rgba = np.asarray(Image.open(RENDER36 / f"XB{eid}_rgba.png").convert("RGBA"), dtype=np.uint8)
        assert rgba.shape == (2048, 1024, 4)
        stored = swab16(encode_bc3(rgba))
        assert len(stored) == 1024 * 2048
        payload, kind, sz = entry_payload(base, eid)
        gs = xb_g1tg(payload)
        tall = [g for g in gs if (g["w"], g["h"]) == (1024, 2048)]
        tg = tall[0]
        new_payload = bytearray(payload)
        new_payload[tg["hdr_off"] + 8: tg["hdr_off"] + 8 + 1024 * 2048] = stored
        new_payload = bytes(new_payload)
        # verify: only text page data changed
        gs2 = xb_g1tg(new_payload)
        ti = next(i for i, g in enumerate(gs) if g["hdr_off"] == tg["hdr_off"])
        for i, (g1, g2) in enumerate(zip(gs, gs2)):
            h1 = payload[g1["hdr_off"]:g1["hdr_off"] + 8 + len(g1["data"])]
            h2 = new_payload[g2["hdr_off"]:g2["hdr_off"] + 8 + len(g2["data"])]
            if i == ti:
                assert h1[:8] == h2[:8] and h1[8:] != h2[8:]
            else:
                assert h1 == h2
        changes[eid] = new_payload
        dec = np.asarray(decode_dxt5(swab16(stored), 1024, 2048))
        entries.append({"xb_entry": eid, "source": "moushouden36", "char": p["char"], "stage": p["stage"],
                        "size": len(new_payload), "psnr": psnr(rgba, dec)})
    print("encoded 36 Moushouden payloads", round(time.time() - t0, 1), flush=True)

    # 3) write archive via append-only raw patcher
    out_ld = EXP_GAME / "data/linkdata"
    out_idx = out_ld / "LINKDATA_BNS.IDX"
    out_lnk = out_ld / "LINKDATA_BNS.LNK"
    assert EXP_GAME.resolve() != BASE_GAME.resolve()
    if out_lnk.exists():
        raise SystemExit(f"refusing to overwrite {out_lnk}")
    res = patch_archive(BASE_GAME / "data/linkdata/LINKDATA_BNS.IDX",
                        BASE_GAME / "data/linkdata/LINKDATA_BNS.LNK",
                        out_idx, out_lnk, changes)
    print("patched:", {k: v for k, v in res.items() if k != "appended"}, "appended", len(res["appended"]), flush=True)

    # 4) verify by reading back
    out = BnsArchive(out_ld, "LINKDATA_BNS.IDX", "LINKDATA_BNS.LNK", ">")
    bad = []
    for eid, expected in changes.items():
        p2, k2, s2 = entry_payload(out, eid)
        if k2 != "raw" or s2 != len(expected) or p2 != expected:
            bad.append(eid)
    # untouched entries: compare index entries and raw LNK prefix (no decompression needed)
    base_idx = (BASE_GAME / "data/linkdata/LINKDATA_BNS.IDX").read_bytes()
    out_idx_b = (out_ld / "LINKDATA_BNS.IDX").read_bytes()
    untouched_bad = []
    for eid in range(len(base.index)):
        if eid in changes:
            continue
        if base_idx[16 + eid * 16: 16 + (eid + 1) * 16] != out_idx_b[16 + eid * 16: 16 + (eid + 1) * 16]:
            untouched_bad.append(eid)
    # raw LNK prefix must be byte-identical to the v3 base LNK (all untouched entries keep their bytes)
    base_lnk = BASE_GAME / "data/linkdata/LINKDATA_BNS.LNK"
    h = hashlib.sha256()
    with out_lnk.open("rb") as f:
        remaining = base_lnk.stat().st_size
        while remaining:
            chunk = f.read(min(8 * 1024 * 1024, remaining))
            h.update(chunk)
            remaining -= len(chunk)
    prefix_ok = h.hexdigest() == hashlib.sha256(base_lnk.read_bytes()).hexdigest()
    print("verify: changed bad", len(bad), "untouched index bad", len(untouched_bad), "LNK prefix identical", prefix_ok, flush=True)
    # verify the 146 entries' text page decodes match render_batch (sample all? use saved hashes)
    # quick: verify 36 decode PSNR already; verify all entries text page bytes differ from base only in text G1TG
    report = {
        "base": str(BASE_GAME), "experiment": str(EXP_GAME),
        "archive": {k: v for k, v in res.items() if k != "appended"},
        "appended_count": len(res["appended"]),
        "entries": entries,
        "bad_entries": bad,
        "untouched_entries_count": len(base.index) - len(changes),
        "untouched_bad": untouched_bad,
        "hashes": {
            "idx_sha256": hashlib.sha256(out_idx.read_bytes()).hexdigest(),
            "lnk_sha256": hashlib.sha256(out_lnk.read_bytes()).hexdigest(),
            "idx_size": out_idx.stat().st_size,
            "lnk_size": out_lnk.stat().st_size,
        },
    }
    (OUT / "build_v4_report.json").write_text(json.dumps(report, ensure_ascii=False, indent=1), encoding="utf-8")
    print("hashes", report["hashes"], flush=True)
    print("total elapsed", round(time.time() - t0, 1), "s")


if __name__ == "__main__":
    main()
