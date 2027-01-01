#!/usr/bin/env python3
"""End-to-end static verification for the v5 candidate.

Proves:
  * the frozen v4 baseline / v4 delivery / original Xbox source are untouched;
  * the v5 XEX basefile differs from v4 only in the 18 approved string slots;
  * all 18 new strings are present and no other XEX string changed;
  * the v5 font is DengXian Regular 21px, fits every glyph in its 22x22 cell,
    and uses the same 4,089-code table as v4;
  * the v5 BNS archive changes only entry 17 (font); all text/image payloads
    remain byte-identical to v4;
  * the independent 25,628-row BNS verification passes.
"""

from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
WB = HERE.parent
sys.path.insert(0, str(WB / "vendor"))
sys.path.insert(0, str(WB))
sys.path.insert(0, str(ROOT / "analysis/text_inventory"))
sys.path.insert(0, str(ROOT / "analysis/vendor"))

import xex2  # noqa: E402
from fontTools.ttLib import TTFont  # noqa: E402
from smu2lib import BnsArchive, entry_payload  # noqa: E402

from bns_patch import read_index  # noqa: E402
from text_codec import build_codec  # noqa: E402

V4_GAME = ROOT / "baselines/v4_full_game/game"
V4_DIST = ROOT / "dist/xbox360_cn_patch"
SRC_GAME = ROOT / "sources/xbox360_jpn_extracted/game"
V5 = HERE
OUT = HERE / "verification_v5.json"

V4_XEX_SHA = "54013de4b87a7e3ee4f0eda92b7c25835355694ab1846069b8011bcb6d4a2099"
V4_IDX_SHA = "24900b3bdb2d82ee870fde21e2ba30b993e78155e3e6dfb9edffdc65cbe3379e"
V4_LNK_SHA = "cc13a37f6e7cd6203a93cdf12a5e2b5c44d300a88742fc9f7a78c780811ba7be"
V4_SUMS_SHA = "1fd565638f5e24f4fbf8c33e96f355d866e59f72311c4de06f1292d6ed8eafdc"
V4_FONT_SHA = "0c038425061284e59e9a514017e20f0b83fd24fe40f19aaa3ad320d4873ce8cd"
SRC_XEX_SHA = "04b69475a78d4a3233af52a1141a33d691dbe7c1a5e7ff88be2e894971f1a8cb"
SRC_LNK_SHA = "98879c839398ee0ba76a72dea0300f4512319d2bb2273995716cc157cb94c078"


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        while chunk := f.read(8 * 1024 * 1024):
            h.update(chunk)
    return h.hexdigest()


def sha256_prefix(path: Path, size: int) -> str:
    h = hashlib.sha256()
    remaining = size
    with path.open("rb") as f:
        while remaining:
            chunk = f.read(min(8 * 1024 * 1024, remaining))
            if not chunk:
                raise RuntimeError("unexpected EOF")
            h.update(chunk)
            remaining -= len(chunk)
    return h.hexdigest()


def decode_slot(raw: bytes, codec) -> str:
    out = []
    i = 0
    while i < len(raw):
        b = raw[i]
        if b == 0:
            break
        if b < 0x80:
            out.append(chr(b))
            i += 1
        else:
            if i + 1 >= len(raw):
                raise ValueError("truncated double-byte code")
            code = (raw[i] << 8) | raw[i + 1]
            i += 2
            ch = codec.code_to_char.get(code)
            if ch is None:
                ch = bytes([code >> 8, code & 0xFF]).decode("cp932", errors="replace")
            out.append(ch)
    return "".join(out)


def main() -> None:
    checks: dict[str, bool] = {}
    details: dict = {}

    def check(name: str, condition: bool, detail=None) -> None:
        checks[name] = bool(condition)
        if detail is not None:
            details[name] = detail

    # --- untouched inputs --------------------------------------------------
    check("v4 baseline SHA256SUMS unchanged", sha256(ROOT / "baselines/v4_full_game/SHA256SUMS.txt") == V4_SUMS_SHA)
    for label, d in (("v4 baseline", V4_GAME), ("v4 dist", V4_DIST)):
        check(f"{label} default.xex unchanged", sha256(d / "default.xex") == V4_XEX_SHA)
        check(f"{label} BNS.IDX unchanged", sha256(d / "data/linkdata/LINKDATA_BNS.IDX") == V4_IDX_SHA)
        check(f"{label} BNS.LNK unchanged", sha256(d / "data/linkdata/LINKDATA_BNS.LNK") == V4_LNK_SHA)
    check("original Xbox default.xex unchanged", sha256(SRC_GAME / "default.xex") == SRC_XEX_SHA)
    check("original Xbox BNS.LNK unchanged", sha256(SRC_GAME / "data/linkdata/LINKDATA_BNS.LNK") == SRC_LNK_SHA)
    check("v4 font file unchanged", sha256(WB / "final_font/entry17_font22_cn.bin") == V4_FONT_SHA)

    # --- overlay -----------------------------------------------------------
    v4_overlay = json.loads((WB / "xex_overlay_translations.json").read_text(encoding="utf-8"))
    v5_overlay = json.loads((V5 / "xex_overlay_translations_v5.json").read_text(encoding="utf-8"))
    overrides_doc = json.loads((V5 / "term_overrides_v5.json").read_text(encoding="utf-8"))
    overrides = {int(x["offset"]): x for x in overrides_doc["overrides"]}
    v4_by_off = {int(x["offset"]): x for x in v4_overlay}
    v5_by_off = {int(x["offset"]): x for x in v5_overlay}
    changed_offsets = sorted(i for i in v5_by_off if v5_by_off[i] != v4_by_off.get(i))
    check("v5 overlay has 4,308 entries", len(v5_overlay) == 4308 and len(v5_by_off) == 4308)
    check("exactly 18 overlay entries changed", changed_offsets == sorted(overrides) and len(changed_offsets) == 18)
    check("tier counts A16/C2", sum(1 for o in overrides.values() if o["tier"] == "A") == 16 and sum(1 for o in overrides.values() if o["tier"] == "C") == 2)
    check("tier C short forms used", v5_by_off[150984]["final_text"] == "主公" and v5_by_off[181780]["final_text"] == "细作头")
    check("no BNS/other scope touched", all(o["scope"] == "XEX" for o in json.loads((ROOT / "analysis/term_audit/term_audit_report.json").read_text(encoding="utf-8"))["findings"] if o["tier"] in ("A", "C")))
    details["changed_offsets"] = changed_offsets

    # --- XEX ---------------------------------------------------------------
    v4_xex = V4_GAME / "default.xex"
    v5_xex = V5 / "final_font/default_cn.xex"
    x4 = xex2.Xex2.open(str(v4_xex))
    x5 = xex2.Xex2.open(str(v5_xex))
    check("v4 XEX verify", bool(x4.verify().passed))
    check("v5 XEX verify", bool(x5.verify().passed))
    check("v5 XEX size 5,595,136", v5_xex.stat().st_size == 5595136)
    b4 = bytes(x4.extract_basefile())
    b5 = bytes(x5.extract_basefile())
    check("v5 XEX basefile roundtrip", b5 == (V5 / "final_font/basefile_cn_full.bin").read_bytes())
    check("basefile size unchanged", len(b4) == len(b5) == 13697024)

    allowed = set()
    ranges = {}
    for off, o in overrides.items():
        end = b4.find(b"\0", off)
        ranges[off] = (off, end)
        allowed.update(range(off, end))
    diffs = [i for i, (a, b) in enumerate(zip(b4, b5)) if a != b]
    outside = [i for i in diffs if i not in allowed]
    check("no XEX basefile change outside 18 string slots", not outside, {"outside_first": [hex(i) for i in outside[:20]]})
    check("every approved slot changed", all(b4[off:end] != b5[off:end] for off, end in ranges.values()))
    check("only 42 bytes differ in basefile", len(diffs) == 42, {"diff_bytes": len(diffs), "allowed_bytes": len(allowed)})
    check("code table bytes unchanged", b4[0x4D2000:0x4E0000] == b5[0x4D2000:0x4E0000])
    check("font descriptor unchanged", b4[0x4F2510:0x4F2530] == b5[0x4F2510:0x4F2530])

    codec = build_codec(xex_overlay=V5 / "xex_overlay_translations_v5.json")
    codec4 = build_codec(xex_overlay=WB / "xex_overlay_translations.json")
    check("v5 code table identical to v4", codec.all_codes == codec4.all_codes and codec.char_to_code == codec4.char_to_code)
    decoded = {}
    decode_ok = True
    for off, o in overrides.items():
        raw = b5[off : ranges[off][1]]
        text = decode_slot(raw, codec)
        decoded[off] = text
        if text != o["v5_final_text"]:
            decode_ok = False
    check("all 18 new XEX strings decode to the approved text", decode_ok, decoded)
    details["xex"] = {
        "v5_xex_sha256": sha256(v5_xex),
        "v5_basefile_sha256": sha256(V5 / "final_font/basefile_cn_full.bin"),
        "basefile_diff_bytes": len(diffs),
        "basefile_diff_outside_allowed": len(outside),
        "raw_xex_file_diff_bytes_vs_v4": sum(1 for a, b in zip(v4_xex.read_bytes(), v5_xex.read_bytes()) if a != b),
    }

    # --- font --------------------------------------------------------------
    font_path = V5 / "final_font/entry17_font_v5.bin"
    font_bytes = font_path.read_bytes()
    stats = json.loads((V5 / "final_font/font_stats.json").read_text(encoding="utf-8"))
    check("font payload size 0x800030", len(font_bytes) == 0x800030)
    check("font file hash matches stats", sha256(font_path) == stats["font_sha256"])
    check("font is DengXian Regular", stats["font_path"].replace("\\", "/").endswith("Deng.ttf") and "DengXian Regular" in stats["font_family"])
    check("font render size 21px", stats["font_size"] == 21)
    check("cell 22x22, grid 46x46", stats["cell"] == 22 and stats["grid"] == 46)
    check("capacity/union/spare 4232/4089/143", stats["capacity"] == 4232 and stats["union_codes"] == 4089 and stats["spare_cells"] == 143)
    check("4,042 primary + 47 preserved, no fallback", stats["rendered_primary"] == 4042 and stats["preserved_original"] == 47 and stats["fallback_rendered"] == 0)
    check("no active glyph leaves the cell", stats["active_ink_outside_cell"] == 0)
    check(
        "all overflow glyphs are unused legacy chars",
        all(not x["active"] for x in stats["primary_ink_outside_examples"]),
    )
    new_chars = {c for o in overrides.values() for c in o["v5_final_text"] if ord(c) >= 128}
    cmap = set(TTFont("C:/Windows/Fonts/Deng.ttf").getBestCmap().keys())
    check("all new-term characters are in DengXian", all(ord(c) in cmap for c in new_chars), sorted(new_chars))
    details["font"] = {
        "path": stats["font_path"],
        "family": stats["font_family"],
        "size": stats["font_size"],
        "sha256": sha256(font_path),
        "cell": stats["cell"],
        "grid": stats["grid"],
        "union_codes": stats["union_codes"],
        "rendered_primary": stats["rendered_primary"],
        "preserved_original": stats["preserved_original"],
        "active_ink_outside_cell": stats["active_ink_outside_cell"],
        "primary_ink_outside_cell": stats["primary_ink_outside_cell"],
        "primary_ink_outside_chars": [x["char"] for x in stats["primary_ink_outside_examples"]],
    }

    # --- BNS ---------------------------------------------------------------
    v4_bns = V4_GAME / "data/linkdata"
    v5_bns = V5 / "bns"
    _, count, t4, unk4, e4 = read_index(v4_bns / "LINKDATA_BNS.IDX")
    _, count5, t5, unk5, e5 = read_index(v5_bns / "LINKDATA_BNS.IDX")
    check("BNS count 3348", count == count5 == 3348)
    check("only BNS index entry 17 changed", [i for i in range(count) if e4[i] != e5[i]] == [17])
    check("only BNS index unknown field unchanged", unk4 == unk5)
    check("BNS IDX size 53,584", (v5_bns / "LINKDATA_BNS.IDX").stat().st_size == 53584)
    check("BNS LNK size 3,579,232,256", (v5_bns / "LINKDATA_BNS.LNK").stat().st_size == 3579232256)
    check("BNS total sectors consistent", t5 * 2048 == (v5_bns / "LINKDATA_BNS.LNK").stat().st_size)
    v4_lnk_size = (v4_bns / "LINKDATA_BNS.LNK").stat().st_size
    check("v5 LNK prefix identical to v4", sha256_prefix(v5_bns / "LINKDATA_BNS.LNK", v4_lnk_size) == V4_LNK_SHA)
    arch4 = BnsArchive(v4_bns, "LINKDATA_BNS.IDX", "LINKDATA_BNS.LNK", ">")
    f4, _, _ = entry_payload(arch4, 17)
    check("v4 entry17 font hash", hashlib.sha256(f4).hexdigest() == V4_FONT_SHA)
    arch5 = BnsArchive(v5_bns, "LINKDATA_BNS.IDX", "LINKDATA_BNS.LNK", ">")
    f5, kind5, size5 = entry_payload(arch5, 17)
    check("v5 BNS entry17 equals v5 font", f5 == font_bytes and size5 == len(font_bytes))
    rows_report = json.loads((V5 / "final_archive_verify_v5.json").read_text(encoding="utf-8"))
    check("BNS 25,628 rows verified, 0 failures", rows_report["checked_rows"] == 25628 and rows_report["expected_rows"] == 25628 and rows_report["failures"] == 0)
    details["bns"] = {
        "v5_idx_sha256": sha256(v5_bns / "LINKDATA_BNS.IDX"),
        "v5_lnk_sha256": sha256(v5_bns / "LINKDATA_BNS.LNK"),
        "changed_index_entries": [17],
        "v4_lnk_prefix_identical": True,
        "rows_verified": rows_report["checked_rows"],
        "rows_failed": rows_report["failures"],
        "entry17_sha256": hashlib.sha256(f5).hexdigest(),
    }

    # --- v5 baseline files -------------------------------------------------
    # After the 2027-01-02 workspace cleanup, the duplicate build/v5_stage
    # directory was removed and the frozen baseline is the single complete
    # v5 game copy.  Verify that it still equals the v5 build outputs.
    base_game = ROOT / "baselines/v5_full_game/game"
    check("v5 baseline XEX equals v5 build", sha256(base_game / "default.xex") == sha256(v5_xex))
    check("v5 baseline BNS.IDX equals v5 build", sha256(base_game / "data/linkdata/LINKDATA_BNS.IDX") == sha256(v5_bns / "LINKDATA_BNS.IDX"))
    check("v5 baseline BNS.LNK equals v5 build", sha256(base_game / "data/linkdata/LINKDATA_BNS.LNK") == sha256(v5_bns / "LINKDATA_BNS.LNK"))
    details["v5_baseline_game"] = str(base_game.relative_to(ROOT))

    failed = [k for k, v in checks.items() if not v]
    result = {
        "version": "v5",
        "status": "passed" if not failed else "FAILED",
        "checks": checks,
        "failed_checks": failed,
        "details": details,
    }
    OUT.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"status": result["status"], "checks": len(checks), "failed": failed}, ensure_ascii=False, indent=2))
    for k in failed:
        print("FAIL", k, details.get(k, ""))
    if failed:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
