"""Deterministic character-to-code mapping shared by the font builder and the
text writer.

The original Xbox font has 2,678 two-byte CP932 codes in its main code table,
stored in ascending order.  The engine binary-searches this table, so the
merged table (original codes plus newly assigned unused CP932 codes) must stay
sorted ascending; the font builder places each glyph at its index in that
sorted table.  ASCII bytes stay single-byte; every non-ASCII character is a
two-byte code looked up in the rebuilt code table.
"""

from __future__ import annotations

import csv
import json
import struct
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BASE_XEX_FILE = ROOT / "analysis/xbox_writeback/default_basefile.bin"
MASTER_CSV = ROOT / "analysis/pc_xbox_alignment/final_build/xbox_rows_master.csv"
XEX_OVERLAY = ROOT / "analysis/xbox_writeback/xex_overlay_translations.json"

CODE_TABLE_OFFSET = 0x4F2660
CODE_COUNT = 2678


def _valid_cp932_pairs() -> list[int]:
    pairs = []
    for lead in list(range(0x81, 0xA0)) + list(range(0xE0, 0xFD)):
        for trail in list(range(0x40, 0x7F)) + list(range(0x80, 0xFD)):
            code = (lead << 8) | trail
            try:
                bytes([lead, trail]).decode("cp932")
            except UnicodeDecodeError:
                continue
            pairs.append(code)
    return pairs


@dataclass
class Codec:
    original_codes: list[int]
    original_chars: list[str]
    new_chars: list[str]
    new_codes: list[int]
    char_to_code: dict[str, int]
    code_to_char: dict[int, str]
    all_codes: list[int]
    active_chars: set[str]
    active_kana: list[str]

    def encode(self, text: str, *, crlf: bool = False) -> bytes:
        if crlf:
            text = text.replace("\r\n", "\n").replace("\n", "\r\n")
        out = bytearray()
        for ch in text:
            cp = ord(ch)
            if cp < 128:
                if cp < 32 and ch not in "\r\n\t":
                    raise ValueError(f"unsupported ASCII control U+{cp:04X}")
                out.append(cp)
            else:
                code = self.char_to_code.get(ch)
                if code is None:
                    raise ValueError(f"character U+{cp:04X} {ch!r} is not mapped")
                out.extend(struct.pack(">H", code))
        return bytes(out)

    def byte_length(self, text: str, *, crlf: bool = False) -> int:
        if crlf:
            text = text.replace("\r\n", "\n").replace("\n", "\r\n")
        return sum(1 if ord(c) < 128 else 2 for c in text)


def load_active_chars(
    master_csv: Path = MASTER_CSV, xex_overlay: Path = XEX_OVERLAY
) -> set[str]:
    chars: set[str] = set()
    with master_csv.open(encoding="utf-8-sig", newline="") as f:
        for row in csv.DictReader(f):
            if row["writeback"] != "patch":
                continue
            chars.update(c for c in row["final_text"] if ord(c) >= 128)
    # XEX built-in strings (names, titles, UI, locations ...) are rendered with
    # the same font/code table, so their translated characters must be part of
    # the merged code table as well.
    if xex_overlay.exists():
        overlay = json.loads(xex_overlay.read_text(encoding="utf-8"))
        for item in overlay:
            chars.update(c for c in item["final_text"] if ord(c) >= 128)
    return chars


def build_codec(
    basefile: Path = BASE_XEX_FILE,
    master_csv: Path = MASTER_CSV,
    xex_overlay: Path = XEX_OVERLAY,
) -> Codec:
    data = basefile.read_bytes()
    original_codes = list(struct.unpack_from(f">{CODE_COUNT}H", data, CODE_TABLE_OFFSET))
    if len(set(original_codes)) != len(original_codes):
        raise ValueError("duplicate original font codes")
    original_chars = [
        bytes([code >> 8, code & 0xFF]).decode("cp932") for code in original_codes
    ]
    if len(set(original_chars)) != len(original_chars):
        raise ValueError("duplicate original font characters")
    active = load_active_chars(master_csv, xex_overlay)
    kana = sorted(c for c in active if 0x3040 <= ord(c) <= 0x30FF)
    original_set = set(original_chars)
    new_chars = sorted(active - original_set)
    unused = [c for c in _valid_cp932_pairs() if c not in set(original_codes)]
    if len(unused) < len(new_chars):
        raise ValueError("not enough unused CP932 codes")
    new_codes = unused[: len(new_chars)]
    char_to_code = dict(zip(original_chars, original_codes))
    char_to_code.update(zip(new_chars, new_codes))
    all_codes = sorted(original_codes + new_codes)
    if len(all_codes) != len(set(all_codes)):
        raise ValueError("duplicate codes in merged table")
    if any(all_codes[i] >= all_codes[i + 1] for i in range(len(all_codes) - 1)):
        raise ValueError("merged code table is not sorted ascending")
    code_to_char = dict(zip(original_codes, original_chars))
    code_to_char.update(zip(new_codes, new_chars))
    if len(all_codes) > 2 * 51 * 51:
        raise ValueError(f"code table {len(all_codes)} exceeds two-page capacity")
    return Codec(
        original_codes=original_codes,
        original_chars=original_chars,
        new_chars=new_chars,
        new_codes=new_codes,
        char_to_code=char_to_code,
        code_to_char=code_to_char,
        all_codes=all_codes,
        active_chars=active,
        active_kana=kana,
    )


if __name__ == "__main__":
    codec = build_codec()
    print(
        {
            "original": len(codec.original_codes),
            "active_nonascii": len(codec.active_chars),
            "new_chars": len(codec.new_chars),
            "union": len(codec.all_codes),
            "spare_cells": 2 * 46 * 46 - len(codec.all_codes),
        }
    )
