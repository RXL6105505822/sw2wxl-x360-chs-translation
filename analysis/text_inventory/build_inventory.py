#!/usr/bin/env python3
"""Build the read-only pure-text inventory for SW2 (PC TW) and SW2+XL (Xbox).

Inputs are read only.  Outputs go beside this script under ``output``.

Inventory boundaries
--------------------
* Human-readable text in the Xbox/PC text forms that were verified:
  - scenario/system-message containers (NUL strings)
  - Xbox movie caption tables (u32 n, n timing pairs, n Shift-JIS strings)
  - PC MovieCaptions timing/ID tables, whose 0..817 IDs resolve to an
    818-entry pointer table in PC SW2.exe (Big5 strings)
  - MovieTelops overlay labels
  - 0x3b59 dictionary archives (prose blocks; headings/render images are not
    separate strings in this archive)
  - event/battle/quote scripts containing embedded NUL strings
* Apart from the verified PC caption table, EXE/XEX/ELF-only UI constants,
  image-baked text, fonts, icons, models and videos are outside this inventory.
* PC and Xbox scenario entries are not byte-identical: the Xbox version has
  extra messages and extra entries.  Counts are therefore container/text
  counts; a line-by-line PC-to-Xbox merge map belongs to the translation stage.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
from collections import Counter, defaultdict
from dataclasses import asdict, dataclass
from pathlib import Path
import re
import struct
import sys
import time
from typing import Iterable

from smu2lib import (
    BnsArchive,
    FoundString,
    count_cjk,
    count_han,
    count_kana,
    entry_payload,
    extract_caption_strings,
    extract_dictionary_blocks,
    extract_telop_strings,
    scan_nul_strings,
)


ROOT = Path(__file__).resolve().parents[2]
OUT = Path(__file__).resolve().parent / "output"

XBOX_DIR = ROOT / "sources/xbox360_jpn_extracted/game/data/linkdata"
PC_DIR = Path(r"C:\MYFILES\SENGOKU MUSOU 2 TW\SENGOKU MUSOU 2 TW\linkdata")
PS3_ORIG_DIR = (
    ROOT / "analysis/ps3_jpn_orig/BLJM61092/PS3_GAME/USRDIR/EX_LINKDATA_PS3"
)
PS3_ZH_DIR = Path(
    r"C:\MYFILES\rpcs3-v0.0.40-19295-b6ed4201_win64_msvc"
    r"\game\2HD 20261112\2HD 20261112\PS3_GAME\USRDIR\EX_LINKDATA_PS3"
)
PS3_ZH_OLD_SNAPSHOT_DIR = (
    ROOT / "analysis/ps3_zh_snapshot_2026-10-21/PS3_GAME/USRDIR/EX_LINKDATA_PS3"
)
NAMES_PATH = ROOT / "analysis/reference_data/SW2_BNS.ref"
PC_SW2_EXE = PC_DIR.parent / "SW2.exe"
PC_SW2_EXE_SHA256 = "c01f0d29667a756ac097f1d1831d0c17f3442b8c630cc9aef8d5026ca95a431a"
PC_CAPTION_TABLE_FILE_OFFSET = 0x29CD68
PC_CAPTION_COUNT = 818


@dataclass
class TextRow:
    archive: str
    entry_id: int
    category: str
    source_path: str
    encoding: str
    string_index: int
    offset: int
    raw_len: int
    text: str
    decoded_raw: str
    han: int
    kana: int
    is_placeholder: bool
    extraction_method: str


@dataclass
class EntryRow:
    archive: str
    entry_id: int
    category: str
    source_path: str
    storage: str
    stored_size: int
    payload_size: int
    header_hex: str
    text_count: int
    usable_text_count: int
    char_count: int
    usable_char_count: int
    han_count: int
    kana_count: int
    ps3_entry_id: int | None
    ps3_translation_status: str
    pc_official_chinese: str
    notes: str


def load_names() -> list[str]:
    if not NAMES_PATH.exists():
        return []
    return NAMES_PATH.read_text(encoding="utf-8-sig", errors="replace").splitlines()


def source_name(names: list[str], entry_id: int) -> str:
    return names[entry_id] if 0 <= entry_id < len(names) else ""


def is_placeholder(text: str) -> bool:
    # Scenario/script slots commonly carry a two-digit message-style prefix
    # in front of the literal placeholder.
    return bool(re.fullmatch(r"(?:\d\d)?ダミー[！!]?", text.strip(" 　\r\n\t")))


def usable(st: FoundString) -> bool:
    return bool(st.text) and not is_placeholder(st.text)


def strict_script_strings(data: bytes) -> list[FoundString]:
    """Embedded spoken lines / stage labels in Xbox/PS3 script binaries.

    These files interleave bytecode with NUL-terminated Japanese.  Requiring a
    purely-Japanese result (no ASCII letters/digits) rejects nearly all random
    bytecode coincidences while retaining the actual dialogue.
    """
    result: list[FoundString] = []
    for item in scan_nul_strings(data, "cp932", min_letters=1):
        t = item.text.strip()
        if not t or len(t) < 3 or len(t) > 250:
            continue
        # Bracketed numbers/%s/%d are legitimate gameplay markup; remove them
        # before checking for stray ASCII record bytes (e.g. "6Rゐ").
        residue = re.sub(r"\[[^\]\r\n]{0,40}\]", "", t)
        residue = re.sub(r"%[sd]", "", residue)
        residue = residue.lstrip("0123456789")
        if any(
            ord(c) < 128 and not c.isdigit() and c not in "\r\n\t "
            for c in residue
        ):
            continue
        if count_kana(t) < 1:
            continue
        item.text = t
        result.append(item)
    return result


def dictionary_prose(data: bytes) -> list[FoundString]:
    """Body prose from 0x3b59 dictionary archives.

    A deliberately conservative filter: complete Japanese prose passages use
    kana, contain no ASCII roman letters, and are at least 12 characters.
    Short headings and incidental binary fragments are outside this count.
    """
    result: list[FoundString] = []
    for item in extract_dictionary_blocks(data, "cp932"):
        t = item.text
        if re.search(r"[A-Za-z]", t):
            continue
        if count_kana(t) < 2 or count_han(t) < 2 or len(t) < 12:
            continue
        result.append(item)
    return result


def pc_sw2_caption_table():
    """Resolve the 818 Big5 caption strings referenced by PC MovieCaptions.

    PC BNS entries 2458..2528 contain timing pairs plus 32-bit caption IDs.
    Those IDs index an 818-pointer table at file offset 0x29cd68 of this PC
    SW2.exe; each pointer is an absolute virtual address (image base 0x400000).
    This was verified against all three frame subtitles supplied by the user
    and against the Xbox/PC caption timing relationship for the first movie.
    """
    data = PC_SW2_EXE.read_bytes()
    digest = hashlib.sha256(data).hexdigest()
    if digest != PC_SW2_EXE_SHA256:
        raise ValueError(
            "PC SW2.exe hash changed; caption table layout must be revalidated: "
            + digest
        )
    pe = struct.unpack_from("<I", data, 0x3C)[0]
    if data[pe : pe + 4] != b"PE\0\0":
        raise ValueError("not a PE executable")
    optional_magic = struct.unpack_from("<H", data, pe + 24)[0]
    if optional_magic != 0x10B:
        raise ValueError("expected PE32 optional header")
    image_base = struct.unpack_from("<I", data, pe + 24 + 28)[0]
    found: list[FoundString] = []
    for caption_id in range(PC_CAPTION_COUNT):
        va = struct.unpack_from(
            "<I", data, PC_CAPTION_TABLE_FILE_OFFSET + 4 * caption_id
        )[0]
        file_offset = va - image_base
        zero = data.find(b"\0", file_offset, min(len(data), file_offset + 500))
        if file_offset < 0 or zero < 0:
            raise ValueError(f"caption {caption_id} pointer out of range")
        raw = data[file_offset:zero]
        decoded = raw.decode("cp950", errors="strict")
        if not decoded:
            raise ValueError(f"empty caption at id {caption_id}")
        found.append(
            FoundString(
                file_offset,
                raw,
                decoded,
                decoded.strip(" \t\r\n"),
                "sw2_exe_caption_pointer_table",
                PC_CAPTION_TABLE_FILE_OFFSET,
                caption_id,
            )
        )
    # These are the three bottom subtitles visible in the user's screenshots.
    expected = {
        2: "染滿污泥的鬥志",
        3: "得在…下次開火前…逃離才行…",
        4: "被奪走的榮耀",
    }
    for cid, text in expected.items():
        if found[cid].text != text:
            raise ValueError(f"caption table validation failed at id {cid}")
    return data, found


def parse_pc_caption_timing(data: bytes) -> list[tuple[int, int, int]]:
    """Return (start_raw, end_raw, caption_id) for a PC CAPTION_MEV_*.bin."""
    count = struct.unpack_from("<I", data, 0)[0]
    if len(data) != 4 + 12 * count:
        raise ValueError("unexpected PC MovieCaptions layout")
    result = []
    for pos in range(count):
        start, end = struct.unpack_from("<II", data, 4 + 8 * pos)
        caption_id = struct.unpack_from("<I", data, 4 + 8 * count + 4 * pos)[0]
        result.append((start, end, caption_id))
    return result


def make_text_rows(
    archive: str,
    entry_id: int,
    category: str,
    source_path: str,
    encoding: str,
    found: Iterable[FoundString],
    *,
    placeholder_pred=is_placeholder,
) -> list[TextRow]:
    rows: list[TextRow] = []
    for index, item in enumerate(found):
        if not item.text:
            continue
        rows.append(
            TextRow(
                archive=archive,
                entry_id=entry_id,
                category=category,
                source_path=source_path,
                encoding=encoding,
                string_index=index,
                offset=item.offset,
                raw_len=len(item.raw),
                text=item.text,
                decoded_raw=item.decoded,
                han=count_han(item.text),
                kana=count_kana(item.text),
                is_placeholder=placeholder_pred(item.text),
                extraction_method=item.method,
            )
        )
    return rows


def summarize_text(rows: Iterable[TextRow]) -> dict:
    rows = list(rows)
    usable_rows = [r for r in rows if not r.is_placeholder]
    chars = "".join(r.text for r in usable_rows)
    return {
        "strings_all": len(rows),
        "strings_usable": len(usable_rows),
        "strings_placeholder": len(rows) - len(usable_rows),
        "chars_usable": len(chars),
        "han_usable": sum(r.han for r in usable_rows),
        "kana_usable": sum(r.kana for r in usable_rows),
        "unique_chars_usable": len(set(chars)),
        "unique_han_usable": len({c for c in chars if 0x4E00 <= ord(c) <= 0x9FFF}),
    }


def write_csv(path: Path, rows: list[dict], fields: list[str]) -> None:
    with path.open("w", newline="", encoding="utf-8-sig") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--output-dir", type=Path, default=OUT)
    args = ap.parse_args()
    out = args.output_dir
    out.mkdir(parents=True, exist_ok=True)
    t0 = time.time()

    names = load_names()
    pc = BnsArchive(
        PC_DIR, "LINKDATA_BNS_TWN.IDX", "LINKDATA_BNS_TWN.LNK", "<"
    )
    xbox = BnsArchive(XBOX_DIR, "LINKDATA_BNS.IDX", "LINKDATA_BNS.LNK", ">")
    ps3_orig = BnsArchive(PS3_ORIG_DIR, "LINKDATA_BNS.IDX", "LINKDATA_BNS.LNK", ">")
    ps3_zh = BnsArchive(PS3_ZH_DIR, "LINKDATA_BNS.IDX", "LINKDATA_BNS.LNK", ">")

    print("reading PS3 original/translated entries for change map ...", flush=True)
    ps3_changed: set[int] = set()
    for i in range(len(ps3_orig)):
        if ps3_orig.raw(i) != ps3_zh.raw(i):
            ps3_changed.add(i)

    # Classify PS3 changes.  Scenario containers start with a big-endian 4
    # (version) and 20 (header size); captions/telops have fixed layouts.
    #
    # The 2026-11-11 second edition changes many additional assets (large TL
    # bundles, G1T images, executable-related data).  Only the verified text
    # containers and the discrete event-script range are classified as text;
    # the much larger image bundles must not be sent through the loose
    # kana-based script scanner (doing so produces false text candidates).
    ps3_script_ids: list[int] = []
    ps3_scripts: list[FoundString] = []
    ps3_scenario_changed: list[int] = []
    ps3_caption_changed: list[int] = []
    ps3_telop_changed: list[int] = []
    ps3_other_nontext: list[int] = []
    for i in sorted(ps3_changed):
        a = ps3_orig.raw(i)
        if a[:4] == b"G1TG":
            continue
        if i in (103, 104):
            continue
        if i == 77:
            continue
        if i == 34:
            # 0x3b59 resource bundle with 90 embedded G1TG textures; only one
            # 64 KiB texture payload changed, no human prose.  Exclude.
            continue
        if 3447 <= i <= 3539:
            ps3_caption_changed.append(i)
            continue
        if 3540 <= i <= 3610:
            ps3_telop_changed.append(i)
            continue
        # Real scenario containers have a version/header-size pair (4, 20).
        # Several event scripts start with 4 but have header size 32; those
        # must remain in the embedded-script class.
        if len(a) >= 8 and struct.unpack_from(">II", a, 0) == (4, 20):
            ps3_scenario_changed.append(i)
            continue
        # Event/battle scripts are a contiguous, platform-paired set:
        # PS3 2942..2943 -> Xbox 2522..2523 and PS3 3048..3261 -> Xbox
        # 2628..2841.  The new edition changes all 216 entries.  Entries
        # 3265..3446 and the large bundles above are image/resource data.
        if (2942 <= i <= 2943) or (3048 <= i <= 3261):
            text = strict_script_strings(a)
            if text:
                ps3_script_ids.append(i)
                ps3_scripts.extend(text)
            else:
                ps3_other_nontext.append(i)
            continue
        # Everything remaining in the new edition is non-text resource data
        # (texture, picture, UI layout or other packed binary).
        ps3_other_nontext.append(i)
        continue

    xbox_script_map = {i - 420: i for i in ps3_script_ids}

    print(
        "PS3 changed: scenarios %d scripts %d captions %d telops %d other-nontext %d"
        % (
            len(ps3_scenario_changed),
            len(ps3_script_ids),
            len(ps3_caption_changed),
            len(ps3_telop_changed),
            len(ps3_other_nontext),
        ),
        flush=True,
    )

    pc_text: list[TextRow] = []
    xb_text: list[TextRow] = []
    pc_entries: list[EntryRow] = []
    xb_entries: list[EntryRow] = []

    def add_pc_entry(
        entry_id: int,
        category: str,
        found: list[FoundString],
        encoding: str,
        *,
        xb_id: int | None = None,
        ps3_id: int | None = None,
        official: str = "no",
        notes: str = "",
    ) -> None:
        d = pc.raw(entry_id)
        tr = make_text_rows(
            "pc_tw", entry_id, category, source_name(names, entry_id), encoding, found
        )
        pc_text.extend(tr)
        pc_entries.append(
            EntryRow(
                archive="pc_tw",
                entry_id=entry_id,
                category=category,
                source_path=source_name(names, entry_id),
                storage="raw",
                stored_size=pc.index[entry_id].size,
                payload_size=len(d),
                header_hex=d[:4].hex(),
                text_count=len(tr),
                usable_text_count=sum(not r.is_placeholder for r in tr),
                char_count=sum(len(r.text) for r in tr),
                usable_char_count=sum(len(r.text) for r in tr if not r.is_placeholder),
                han_count=sum(r.han for r in tr),
                kana_count=sum(r.kana for r in tr),
                ps3_entry_id=ps3_id,
                ps3_translation_status="n/a",
                pc_official_chinese=official,
                notes=notes,
            )
        )

    def add_xb_entry(
        entry_id: int,
        category: str,
        found: list[FoundString],
        encoding: str = "cp932",
        *,
        ps3_id: int | None = None,
        ps3_status: str = "",
        pc_official: str = "no",
        notes: str = "",
    ) -> None:
        data, storage, old_size = entry_payload(xbox, entry_id)
        tr = make_text_rows("xbox360", entry_id, category, "", encoding, found)
        xb_text.extend(tr)
        xb_entries.append(
            EntryRow(
                archive="xbox360",
                entry_id=entry_id,
                category=category,
                source_path="",
                storage=storage,
                stored_size=old_size,
                payload_size=len(data),
                header_hex=data[:4].hex(),
                text_count=len(tr),
                usable_text_count=sum(not r.is_placeholder for r in tr),
                char_count=sum(len(r.text) for r in tr),
                usable_char_count=sum(len(r.text) for r in tr if not r.is_placeholder),
                han_count=sum(r.han for r in tr),
                kana_count=sum(r.kana for r in tr),
                ps3_entry_id=ps3_id,
                ps3_translation_status=ps3_status,
                pc_official_chinese=pc_official,
                notes=notes,
            )
        )

    # ---------------- PC official Chinese ----------------
    for i in list(range(2047, 2387)) + [2457]:
        found = scan_nul_strings(pc.raw(i), "cp950", min_letters=2)
        add_pc_entry(i, "scenario", found, "cp950", official="yes")
    add_pc_entry(
        71, "sysmes", scan_nul_strings(pc.raw(71), "cp950", min_letters=2),
        "cp950", xb_id=64, ps3_id=77, official="yes"
    )

    # ---------------- PC Japanese, still in PC data ----------------
    for i in range(2451, 2457):
        found = scan_nul_strings(pc.raw(i), "cp932", min_letters=2)
        add_pc_entry(
            i, "scenario_online_japanese", found, "cp932",
            xb_id=i + 64, official="no", notes="PC file is Japanese; Xbox counterpart 2515-2520"
        )
    pc_dict = dictionary_prose(pc.raw(97))
    add_pc_entry(
        97, "dictionary_japanese", pc_dict, "cp932",
        xb_id=90, ps3_id=103, official="no",
        notes="Body prose blocks only; PC tradition remains Japanese"
    )
    for i in range(2529, 2600):
        found = extract_telop_strings(pc.raw(i), "cp932")
        if found:
            add_pc_entry(
                i, "movie_telop_japanese", found, "cp932",
                xb_id=i + 687, ps3_id=i + 1011, official="no",
                notes="PC official left MovieTelops in Japanese"
            )
    for i in range(2458, 2529):
        d = pc.raw(i)
        pc_entries.append(
            EntryRow(
                archive="pc_tw", entry_id=i, category="movie_caption_index",
                source_path=source_name(names, i), storage="raw",
                stored_size=len(d), payload_size=len(d), header_hex=d[:4].hex(),
                text_count=0, usable_text_count=0, char_count=0, usable_char_count=0,
                han_count=0, kana_count=0, ps3_entry_id=None,
                ps3_translation_status="n/a", pc_official_chinese="via_sw2exe",
                notes="Timing pairs + 32-bit caption IDs; actual Chinese strings are in SW2.exe"
            )
        )

    # The PC TW version stores its actual movie-caption text in an executable
    # table in SW2.exe, indexed by the IDs above.  The BNS caption files alone
    # therefore looked "text-free" in the first pass; they are not.
    pc_bns_text = list(pc_text)
    pc_bns_entries = list(pc_entries)
    sw2_data, caption_items = pc_sw2_caption_table()
    caption_by_id = {item.string_index: item for item in caption_items}
    for item in caption_items:
        pc_text.extend(
            make_text_rows(
                "pc_tw_exe",
                int(item.string_index),
                "movie_caption_text",
                "SW2.exe",
                "cp950",
                [item],
            )
        )
    caption_characters = sum(len(item.text) for item in caption_items)
    caption_han = sum(count_han(item.text) for item in caption_items)
    caption_kana = sum(count_kana(item.text) for item in caption_items)
    pc_entries.append(
        EntryRow(
            archive="pc_tw_exe",
            entry_id=-1,
            category="movie_caption_text",
            source_path=(
                f"SW2.exe caption pointer table @0x{PC_CAPTION_TABLE_FILE_OFFSET:x}"
            ),
            storage="pe32",
            stored_size=len(sw2_data),
            payload_size=len(sw2_data),
            header_hex="4d5a",
            text_count=len(caption_items),
            usable_text_count=len(caption_items),
            char_count=caption_characters,
            usable_char_count=caption_characters,
            han_count=caption_han,
            kana_count=caption_kana,
            ps3_entry_id=None,
            ps3_translation_status="n/a",
            pc_official_chinese="yes",
            notes=(
                "818 caption IDs 0..817; referenced by PC MovieCaptions BNS "
                "entries 2458..2528; Big5 strings with pointers based at image base 0x400000"
            ),
        )
    )
    caption_usage: list[dict] = []
    used_caption_ids: set[int] = set()
    for i in range(2458, 2529):
        for position, (start, end, caption_id) in enumerate(
            parse_pc_caption_timing(pc.raw(i)), 1
        ):
            if caption_id not in caption_by_id:
                raise ValueError(f"caption id out of range: {caption_id}")
            used_caption_ids.add(caption_id)
            caption_usage.append(
                {
                    "bns_entry_id": i,
                    "source_path": source_name(names, i),
                    "caption_position": position,
                    "timing_start_raw": start,
                    "timing_end_raw": end,
                    "caption_id": caption_id,
                    "text": caption_by_id[caption_id].text,
                    "sw2_exe_string_offset": caption_by_id[caption_id].offset,
                    "xbox_caption_sequence_candidate": 3123 + (i - 2458),
                }
            )
    if used_caption_ids != set(range(PC_CAPTION_COUNT)):
        raise ValueError("not every 0..817 caption ID is used exactly once")
    if len(caption_usage) != PC_CAPTION_COUNT:
        raise ValueError("caption timing usage count is not 818")

    # ---------------- Xbox scenarios and system messages ----------------
    for i in list(range(2092, 2451)) + list(range(2515, 2522)):
        found = scan_nul_strings(xbox.raw(i), "cp932", min_letters=2)
        if 2092 <= i <= 2450:
            ps3_id = i + 426
            status = "translated_entry" if ps3_id in ps3_changed else "not_changed"
        elif i == 2521:
            ps3_id, status = 2941, "translated_entry"
        else:
            ps3_id, status = None, "no_matching_ps3_entry_found"
        pc_official = (
            "unknown_in_shared_scenario_group"
            if 2092 <= i <= 2450
            else ("yes" if i == 2521 else "no_pc_official_chinese")
        )
        add_xb_entry(
            i, "scenario", found, ps3_id=ps3_id, ps3_status=status,
            pc_official=pc_official
        )
    add_xb_entry(
        64, "sysmes", scan_nul_strings(xbox.raw(64), "cp932", min_letters=2),
        ps3_id=77, ps3_status="translated_entry", pc_official="yes"
    )

    # ---------------- Xbox movie captions ----------------
    for i in range(3123, 3216):
        found = extract_caption_strings(xbox.raw(i), "cp932", ">")
        ps3_id = i + 324
        # PC has 71 MovieCaptions timing files (2458..2528, caption IDs
        # 0..817) whose container/text order matches Xbox 3123..3193.
        # Xbox 3194..3215 are 22 extra XL-era caption entries with no PC text.
        pc_official = "yes" if i <= 3193 else "no_pc_official_chinese"
        add_xb_entry(
            i, "movie_caption", found, ps3_id=ps3_id,
            ps3_status="translated_entry" if ps3_id in ps3_changed else "not_changed",
            pc_official=pc_official,
            notes=(
                "PC official caption text resolved through SW2.exe IDs"
                if i <= 3193 else "Xbox/XL-only caption file; no PC counterpart"
            ),
        )

    # ---------------- Xbox MovieTelops ----------------
    for i in range(3216, 3287):
        found = extract_telop_strings(xbox.raw(i), "cp932")
        ps3_id = i + 324
        if found:
            add_xb_entry(
                i, "movie_telop", found, ps3_id=ps3_id,
                ps3_status="translated_entry" if ps3_id in ps3_changed else "not_changed"
            )

    # ---------------- PS3 dictionary coverage detail ----------------
    # The second edition now rewrites both PS3 dictionaries.  Count the
    # original prose blocks whose corresponding byte ranges actually changed.
    dictionary_coverage_entries: dict[int, dict] = {}
    for ps3_dict_id in (103, 104):
        source_dict = ps3_orig.raw(ps3_dict_id)
        target_dict = ps3_zh.raw(ps3_dict_id)
        source_blocks = dictionary_prose(source_dict)
        changed_blocks = 0
        unchanged_blocks_chars = 0
        for block in source_blocks:
            original_range = source_dict[
                block.offset : block.offset + len(block.raw)
            ]
            target_range = target_dict[
                block.offset : block.offset + len(block.raw)
            ]
            if original_range != target_range:
                changed_blocks += 1
            else:
                unchanged_blocks_chars += len(block.text)
        dictionary_coverage_entries[ps3_dict_id] = {
            "ps3_entry": ps3_dict_id,
            "xbox_equivalent": ps3_dict_id - 13,
            "prose_blocks_original": len(source_blocks),
            "prose_blocks_changed": changed_blocks,
            "prose_blocks_unchanged": len(source_blocks) - changed_blocks,
            "prose_chars_original": sum(len(b.text) for b in source_blocks),
            "prose_chars_unchanged": unchanged_blocks_chars,
            "changed_percent": round(
                100 * changed_blocks / len(source_blocks), 2
            ),
        }

    # ---------------- Xbox dictionaries ----------------
    for i in (90, 91):
        d, _, _ = entry_payload(xbox, i)
        found = dictionary_prose(d)
        dict_detail = dictionary_coverage_entries[i + 13]
        if dict_detail["prose_blocks_unchanged"] == 0:
            dict_status = "translated_entry"
        elif dict_detail["prose_blocks_changed"] == 0:
            dict_status = "unchanged_entry"
        else:
            dict_status = "partially_translated"
        add_xb_entry(
            i, "dictionary", found, ps3_id=i + 13,
            ps3_status=dict_status,
            notes=(
                f"PS3 entry {i + 13} changes "
                f"{dict_detail['prose_blocks_changed']}/"
                f"{dict_detail['prose_blocks_original']} prose blocks; "
                f"remaining {dict_detail['prose_blocks_unchanged']}"
            )
        )

    # ---------------- Xbox event/battle/quote scripts ----------------
    for xb_id, ps3_id in sorted(xbox_script_map.items()):
        d, _, _ = entry_payload(xbox, xb_id)
        found = strict_script_strings(d)
        add_xb_entry(
            xb_id, "event_script", found, ps3_id=ps3_id,
            ps3_status="translated_entry",
            notes="Xbox counterpart of changed PS3 script entry"
        )

    dict_coverage = {
        "entries": dictionary_coverage_entries,
        "note": "Both PS3 dictionary entries 103/104 are rewritten in the second edition.",
    }

    # ---------------- Entry inventory for PS3 changes ----------------
    ps3_entry_rows = []
    inverse_script_map = {v: k for k, v in xbox_script_map.items()}
    for i in sorted(ps3_changed):
        a = ps3_orig.raw(i)
        if a[:4] == b"G1TG":
            cat = "font_texture"
        elif i == 30:
            cat = "font_texture"
        elif i == 34:
            cat = "image_or_resource_bundle"
        elif i == 77:
            cat = "sysmes"
        elif i in (103, 104):
            cat = "dictionary"
        elif i in set(ps3_scenario_changed):
            cat = "scenario"
        elif i in set(ps3_script_ids):
            cat = "event_script"
        elif i in set(ps3_caption_changed):
            cat = "movie_caption"
        elif i in set(ps3_telop_changed):
            cat = "movie_telop"
        else:
            cat = "other_nontext"
        if cat == "event_script":
            xb_counterpart = inverse_script_map.get(i, "")
        elif cat == "sysmes":
            xb_counterpart = 64
        elif cat == "dictionary":
            xb_counterpart = 90
        elif cat in {"movie_caption", "movie_telop"}:
            xb_counterpart = i - 324
        else:
            xb_counterpart = ""
        ps3_entry_rows.append({
            "ps3_entry_id": i, "category": cat, "size": len(a),
            "header_hex": a[:4].hex(),
            "xbox_entry_id": xb_counterpart,
            "changed_bytes": sum(x != y for x, y in zip(a, ps3_zh.raw(i))),
        })

    # ---------------- Outputs ----------------
    text_rows = [asdict(r) for r in pc_text + xb_text]
    write_csv(
        out / "all_text_strings.csv",
        text_rows,
        list(TextRow.__dataclass_fields__),
    )
    write_csv(
        out / "pc_tw_text.csv",
        [asdict(r) for r in pc_text],
        list(TextRow.__dataclass_fields__),
    )
    write_csv(
        out / "pc_caption_table.csv",
        [asdict(r) for r in pc_text if r.archive == "pc_tw_exe"],
        list(TextRow.__dataclass_fields__),
    )
    write_csv(
        out / "pc_caption_timing_usage.csv",
        caption_usage,
        list(caption_usage[0].keys()),
    )
    write_csv(
        out / "xbox360_jpn_text.csv",
        [asdict(r) for r in xb_text],
        list(TextRow.__dataclass_fields__),
    )
    write_csv(
        out / "pc_tw_entries.csv",
        [asdict(r) for r in pc_entries],
        list(EntryRow.__dataclass_fields__),
    )
    write_csv(
        out / "xbox360_jpn_entries.csv",
        [asdict(r) for r in xb_entries],
        list(EntryRow.__dataclass_fields__),
    )
    write_csv(
        out / "ps3_changed_entries.csv",
        ps3_entry_rows,
        ["ps3_entry_id", "category", "size", "header_hex", "xbox_entry_id", "changed_bytes"],
    )

    # Aggregate statistics.
    def group_stats(rows: list[TextRow], entries: list[EntryRow]) -> dict:
        cats = sorted({r.category for r in rows} | {e.category for e in entries})
        by_cat = {}
        for cat in cats:
            trows = [r for r in rows if r.category == cat]
            erows = [e for e in entries if e.category == cat]
            by_cat[cat] = {
                "entries": len(erows),
                "entries_with_text": sum(e.text_count > 0 for e in erows),
                "stored_size": sum(e.stored_size for e in erows),
                "decompressed_size": sum(e.payload_size for e in erows),
                **summarize_text(trows),
            }
        return by_cat

    pc_stats = summarize_text(pc_text)
    pc_bns_stats = summarize_text(pc_bns_text)
    xb_stats = summarize_text(xb_text)
    xb_by_cat = group_stats(xb_text, xb_entries)
    pc_by_cat = group_stats(pc_text, pc_entries)

    ps3_text_entry_count = (
        len(ps3_scenario_changed)
        + len(ps3_script_ids)
        + len(ps3_caption_changed)
        + len([i for i in ps3_telop_changed if extract_telop_strings(ps3_orig.raw(i), "cp932")])
        + 1  # sysmes 77
        + 2  # dictionaries 103 and 104
    )

    # Xbox entries with no PS3 translation present in the snapshot.
    no_ps3 = [
        e.entry_id
        for e in xb_entries
        if e.ps3_translation_status
        in {"no_matching_ps3_entry_found", "not_changed", "unchanged_entry"}
    ]
    partial_ps3 = [e.entry_id for e in xb_entries if e.ps3_translation_status.startswith("partial")]
    pc_official_entries = sum(e.pc_official_chinese == "yes" for e in pc_entries)
    pc_official_bns_entries = sum(
        e.pc_official_chinese == "yes" for e in pc_bns_entries
    )
    pc_official_caption_resources = sum(
        e.pc_official_chinese == "yes" and e.archive == "pc_tw_exe"
        for e in pc_entries
    )
    pc_caption_index_entries = sum(
        e.category == "movie_caption_index" for e in pc_entries
    )
    xbox_caption_entries = [e for e in xb_entries if e.category == "movie_caption"]
    xbox_caption_base_entries = [e for e in xbox_caption_entries if e.entry_id <= 3193]
    xbox_caption_extra_entries = [e for e in xbox_caption_entries if e.entry_id >= 3194]
    xbox_caption_covered_strings = sum(e.usable_text_count for e in xbox_caption_base_entries)
    xbox_caption_uncovered_strings = sum(e.usable_text_count for e in xbox_caption_extra_entries)
    pc_exe_caption_strings = len(caption_items)
    pc_exe_caption_chars = sum(len(item.text) for item in caption_items)
    pc_official_bns_strings = sum(
        e.usable_text_count
        for e in pc_bns_entries
        if e.archive == "pc_tw"
        and e.category in {"scenario", "sysmes"}
        and e.pc_official_chinese == "yes"
    )
    pc_official_bns_chars = sum(
        e.usable_char_count
        for e in pc_bns_entries
        if e.archive == "pc_tw"
        and e.category in {"scenario", "sysmes"}
        and e.pc_official_chinese == "yes"
    )
    # The PC official caption table is the remaining official Chinese source.
    # Its entry-level correspondence is 71 base caption containers; the 22
    # Xbox-only caption containers are not represented there.
    official_cover_upper = pc_official_bns_entries + len(xbox_caption_base_entries)

    summary = {
        "generated_by": "analysis/text_inventory/build_inventory.py",
        "sources": {
            "pc_tw": str(PC_DIR),
            "pc_sw2_exe": {
                "path": str(PC_SW2_EXE),
                "sha256": PC_SW2_EXE_SHA256,
                "caption_pointer_table_file_offset": hex(PC_CAPTION_TABLE_FILE_OFFSET),
                "caption_ids": PC_CAPTION_COUNT,
            },
            "xbox360": str(XBOX_DIR),
            "ps3_original": str(PS3_ORIG_DIR),
            "ps3_snapshot": str(PS3_ZH_DIR),
            "ps3_snapshot_version": "public 2026-11-11 second edition; extracted directory 2HD 20261112",
            "ps3_previous_snapshot": str(PS3_ZH_OLD_SNAPSHOT_DIR),
        },
        "method": {
            "scenario_sysmes": "Strict CP932/CP950 NUL-string scan, minimum 2 Japanese/Chinese letters, conservative character alphabet.",
            "movie_caption": "Xbox: u32 n; n timing pairs; n NUL Shift-JIS strings. PC: u32 n; n timing pairs; n 32-bit caption IDs resolving to the 818-pointer Big5 table in SW2.exe at file offset 0x29cd68.",
            "movie_telop": "Only short overlay labels; blank ideographic-space records omitted.",
            "dictionary": "Continuous CP932 prose blocks; requires kana and contains no ASCII roman letters; headings and image text not counted.",
            "event_script": "Xbox counterparts of PS3 changed scripts in the verified paired ranges (2942..2943 and 3048..3261); strictly Japanese-only NUL strings (kana required, no ASCII record bytes). Large TL/G1T/G1S image bundles and the 3265..3446 resource range are excluded.",
            "pc_xbox_alignment": "Not assumed for scenario entries: PC files are translated and Xbox files contain extra messages/entries. Only known exact mappings are recorded in entry tables.",
        },
        "counts": {
            "pc_tw": {
                "bns_entries": len(pc), **pc_stats,
                "bns_text_only": pc_bns_stats,
                "official_chinese_text_entries": pc_official_entries,
                "official_chinese_bns_text_entries": pc_official_bns_entries,
                "official_chinese_exe_caption_resources": pc_official_caption_resources,
                "official_chinese_caption_ids": pc_exe_caption_strings,
                "official_chinese_caption_chars": pc_exe_caption_chars,
                "untranslated_japanese_text_entries": sum(1 for e in pc_entries if e.category.endswith("_japanese")),
                "movie_caption_index_entries": pc_caption_index_entries,
                "movie_caption_timing_rows": len(caption_usage),
            },
            "xbox360": {
                "bns_entries": len(xbox), **xb_stats,
                "text_bearing_entries": len(xb_entries),
                "movie_caption_entries": len(xbox_caption_entries),
                "movie_caption_entries_3123_3193": len(xbox_caption_base_entries),
                "movie_caption_entries_3194_3215_extra": len(xbox_caption_extra_entries),
                "movie_caption_strings_total": sum(e.usable_text_count for e in xbox_caption_entries),
                "movie_caption_strings_in_base_entries": xbox_caption_covered_strings,
                "movie_caption_strings_in_extra_entries": xbox_caption_uncovered_strings,
                "entries_without_ps3_translation": len(no_ps3),
                "entries_without_ps3_translation_ids": no_ps3,
                "entries_with_partial_ps3_translation": partial_ps3,
                "entries_with_ps3_changed_counterpart_including_partial": len(xb_entries) - len(no_ps3),
                "online_scenarios_without_ps3_counterpart": list(range(2515, 2521)),
            },
            "pc_official_chinese": {
                "bns_text_entries": pc_official_bns_entries,
                "categories": {"scenario": 341, "sysmes": 1},
                "sw2exe_caption_tables": pc_official_caption_resources,
                "caption_strings": pc_exe_caption_strings,
                "caption_chars": pc_exe_caption_chars,
                "caption_timing_files": pc_caption_index_entries,
                "caption_timing_rows": len(caption_usage),
                "official_text_strings_total": pc_official_bns_strings
                + pc_exe_caption_strings,
                "official_chars_total": pc_official_bns_chars
                + pc_exe_caption_chars,
                "xbox_caption_entries_covered": len(xbox_caption_base_entries),
                "xbox_caption_entries_not_covered": len(xbox_caption_extra_entries),
                "xbox_caption_strings_covered": xbox_caption_covered_strings,
                "xbox_caption_strings_not_covered": xbox_caption_uncovered_strings,
                "xbox_text_entries_official_cover_upper_bound": official_cover_upper,
                "xbox_text_entries_without_official_chinese_lower_bound": len(xb_entries) - official_cover_upper,
                "caveat": "PC BNS Chinese covers 341 scenarios + 1 sysmes; its SW2.exe caption table covers caption IDs 0..817 used by 71 timing files and is positionally paired with Xbox caption files 3123..3193 (Xbox 3194..3215 are 22 extra caption files). This is an optimistic entry-level mapping; shared scenario files contain extra messages and exact line-level alignment remains a translation-stage task.",
            },
            "ps3_changed": {
                "changed_entries_total": len(ps3_changed),
                "text_bearing_changed_entries": ps3_text_entry_count,
                "scenario_changed": len(ps3_scenario_changed),
                "script_changed": len(ps3_script_ids),
                "caption_changed": len(ps3_caption_changed),
                "telop_text_changed": len([i for i in ps3_telop_changed if extract_telop_strings(ps3_orig.raw(i), "cp932")]),
                "sysmes_changed": 1,
                "dictionary_entry_changed": 2,
                "other_nontext_changed": len(ps3_other_nontext),
                "note": "Second edition: 947 changed entries vs 617 in the 2026-10-21 snapshot. Entries 34, the many additional TL/G1T/G1S bundles, the 3265..3446 resource range and other image/font/data are excluded from text.",
            },
            "ps3_dictionary_coverage": dict_coverage,
            "xbox_ps3_translation": {
                "text_bearing_entries": len(xb_entries),
                "entries_with_ps3_changed_counterpart": len(xb_entries) - len(no_ps3),
                "not_translated_entry_ids": no_ps3,
                "partially_translated_entry_ids": partial_ps3,
            },
        },
        "by_category": {"pc_tw": pc_by_cat, "xbox360": xb_by_cat},
        "warnings": [
            "PS3 snapshot is the public 2026-11-11 second edition (extracted directory 2HD 20261112; some files carry a 2026-11-12 timestamp). The previous 2026-10-21 snapshot remains at analysis/ps3_zh_snapshot_2026-10-21 for comparison.",
            "The second edition changes 947 BNS entries, including many large TL/G1T/G1S image/resource bundles. Only the verified text containers and the discrete script ranges count as text here; image/UI-art changes are deferred to the image stage.",
            "PS3 bytes are glyph-index-remapped, not plain Chinese encodings; font/slot mapping is required.",
            "PC official text is not only in BNS: MovieCaptions BNS entries 2458..2528 contain timing pairs and IDs 0..817, whose 818 Big5 strings live in a pointer table in SW2.exe at file offset 0x29cd68. The first pass that called these caption files text-free was wrong.",
            "PC official BNS cover: 341 Chinese scenarios + 1 Chinese sysmes. SW2.exe caption text covers 71 base Xbox caption containers (3123..3193); Xbox 3194..3215 are 22 extra caption containers. PC still has Japanese telops, dictionaries and 6 online scenarios, no event-script translation, scenarios are not byte-identical, and shared scenarios contain extra messages.",
            "The PC caption table has 818 IDs; Xbox base caption files 3123..3193 contain 772 usable caption strings, and Xbox has 333 more usable caption strings in 3194..3215. PC adds 46 caption strings not present in the Xbox base set (mostly title/narration overlays).",
            "Dictionary counts are prose blocks, not dictionary article counts; short headings/image labels are not separately represented in this archive scan.",
            "Apart from the verified PC SW2.exe caption table, executable-level UI constants, text baked into textures, fonts, icons and video are outside this pure-text inventory.",
        ],
    }
    (out / "inventory_summary.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print(json.dumps(summary["counts"], ensure_ascii=False, indent=2))
    print(f"wrote outputs to {out} in {time.time() - t0:.1f}s")


if __name__ == "__main__":
    main()
