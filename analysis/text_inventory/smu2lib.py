"""Read-only helpers for SAMURAI WARRIORS 2 / XL Koei linkdata text.

The functions in this file never write to a game image.  They parse linkdata
entries in memory and are shared by the inventory and preview scripts.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
import re
import struct
from typing import Iterable, Iterator


LZP2_MAGIC = b"LZP2"
SECTOR_SIZE = 2048


@dataclass
class IndexEntry:
    entry_id: int
    sector: int
    allocated: int
    size: int
    flags: int


@dataclass
class FoundString:
    offset: int
    raw: bytes
    decoded: str
    text: str
    method: str
    table_offset: int | None = None
    string_index: int | None = None


def read_index(path: Path, endian: str = ">") -> list[IndexEntry]:
    data = path.read_bytes()
    if len(data) < 16:
        raise ValueError(f"index too short: {path}")
    count = struct.unpack_from(endian + "I", data, 4)[0]
    if 16 + 16 * count > len(data):
        raise ValueError(f"bad entry count {count}: {path}")
    return [
        IndexEntry(i, *struct.unpack_from(endian + "4I", data, 16 + i * 16))
        for i in range(count)
    ]


class BnsArchive:
    def __init__(self, directory: Path, idx_name: str, lnk_name: str, endian: str):
        self.directory = directory
        self.endian = endian
        self.index = read_index(directory / idx_name, endian)
        self.lnk_name = lnk_name

    def __len__(self) -> int:
        return len(self.index)

    def raw(self, entry_id: int) -> bytes:
        item = self.index[entry_id]
        with (self.directory / self.lnk_name).open("rb") as handle:
            handle.seek(item.sector * SECTOR_SIZE)
            data = handle.read(item.size)
        if len(data) != item.size:
            raise ValueError(f"short read for BNS {entry_id}")
        return data


def lzp2_decompress(data: bytes) -> bytes:
    """Decode the small LZP2 variant found in the Xbox 360 BNS archive."""
    if data[:4] != LZP2_MAGIC:
        raise ValueError("not LZP2")
    expected, packed = struct.unpack_from("<II", data, 8)
    out = bytearray()
    pos = 16
    end = min(len(data), 16 + packed)
    while pos < end and len(out) < expected:
        tag = data[pos]
        pos += 1
        if tag < 0x40:
            out += data[pos : pos + tag]
            pos += tag
        elif tag < 0x80:
            count = ((tag & 0x3F) << 8 | data[pos]) + 4
            value = data[pos + 1]
            pos += 2
            out += bytes([value]) * count
        else:
            count = ((tag >> 3) & 0x0F) + 3
            distance = (((tag & 7) << 8) | data[pos]) + 1
            pos += 1
            if distance > len(out):
                raise ValueError("LZP2 back-reference before start of output")
            for _ in range(count):
                out.append(out[-distance])
    if len(out) != expected:
        raise ValueError(f"LZP2 size mismatch: {len(out)} != {expected}")
    return bytes(out)


def entry_payload(archive: BnsArchive, entry_id: int) -> tuple[bytes, str, int]:
    """Return (uncompressed bytes, storage kind, decompressed size)."""
    raw = archive.raw(entry_id)
    if raw[:4] == LZP2_MAGIC:
        data = lzp2_decompress(raw)
        return data, "lzp2", len(raw)
    return raw, "raw", len(raw)


def is_allowed_char(char: str) -> bool:
    """Conservative in-game Japanese/Traditional Chinese text alphabet."""
    cp = ord(char)
    if char in "\r\n\t":
        return True
    if 0x20 <= cp <= 0x7E:
        return True
    if 0x3000 <= cp <= 0x30FF:  # CJK punctuation, hiragana, katakana
        return True
    if 0x4E00 <= cp <= 0x9FFF:  # CJK unified ideographs
        return True
    if 0xFF01 <= cp <= 0xFF60:  # fullwidth forms
        return True
    # Common punctuation not in the ranges above (quotes, ellipsis, etc.).
    if 0x2010 <= cp <= 0x2027:
        return True
    # Symbols used by the game's message vocabulary (arrows, bullets, shapes,
    # mathematics and musical notes), plus Latin-1 punctuation such as ×/÷.
    if 0x00A0 <= cp <= 0x00FF:
        return True
    if 0x2190 <= cp <= 0x21FF or 0x2200 <= cp <= 0x22FF:
        return True
    if 0x2500 <= cp <= 0x257F or 0x25A0 <= cp <= 0x26FF:
        return True
    if 0xFFE0 <= cp <= 0xFFE6:
        return True
    return cp in (0x3005, 0x3006, 0x301C, 0x301D, 0x301E, 0x301F)


def is_japanese_letter(char: str) -> bool:
    cp = ord(char)
    return 0x3040 <= cp <= 0x30FF or 0x4E00 <= cp <= 0x9FFF


def is_han(char: str) -> bool:
    return 0x4E00 <= ord(char) <= 0x9FFF


def is_kana(char: str) -> bool:
    return 0x3040 <= ord(char) <= 0x30FF


def count_cjk(text: str) -> int:
    return sum(1 for c in text if 0x3400 <= ord(c) <= 0x9FFF)


def count_kana(text: str) -> int:
    return sum(1 for c in text if is_kana(c))


def count_han(text: str) -> int:
    return sum(1 for c in text if is_han(c))


_TAG_PREFIX = re.compile(r"^(?:\d\d(?=[\[　]|[^\x00-\x7F])|%[sd]|\[\d)")
_MAYBE_PREFIX = re.compile(r"^(?:\d\d(?=[\[　]|[^\x00-\x7F])|%[sd]|\[\d)")


def display_text(decoded: str) -> str:
    """Strip binary/control prefix bytes and return the visible text part.

    Original scenarios often store a 1-2 byte control code before a string.
    Exact string-table pointers normally point at the visible part, but direct
    string scans may include the preceding record byte.  This routine is for
    inventory text only; ``decoded`` remains the byte-faithful representation.
    """
    s = decoded
    # Trim bytes that are not part of the text alphabet at both ends.
    left = 0
    right = len(s)
    while left < right and not is_allowed_char(s[left]):
        left += 1
    while right > left and not is_allowed_char(s[right - 1]):
        right -= 1
    s = s[left:right].strip("\r\n")
    if not s:
        return ""
    # If a string already has a usual display prefix, keep it.  When a control
    # byte decoded as an ASCII digit/letter precedes that prefix (for example
    # "900[03%s]..." where the visible string begins at the second character),
    # recover the prefix instead of throwing the markup away.
    if not (_TAG_PREFIX.match(s) or s.startswith("[") or s.startswith("%")):
        for p in range(1, min(8, len(s))):
            if _MAYBE_PREFIX.match(s[p:]):
                s = s[p:]
                break
        else:
            # Otherwise drop leading ASCII garbage before the first Japanese
            # glyph; no display marker was found.
            first_jp = next((i for i, c in enumerate(s) if is_japanese_letter(c)), None)
            if first_jp is not None and first_jp > 0:
                prefix = s[:first_jp]
                if not re.fullmatch(r"[\s　]*", prefix):
                    s = s[first_jp:]
    s = s.strip(" \t\r\n")
    # Numeric "@123" suffixes are internal voice/link tags, not displayed
    # dialogue.  Keep them in decoded/raw; remove them from the reading text.
    s = re.sub(r"@[0-9]+\s*$", "", s).rstrip(" \t\r\n")
    return s


def validate_display_text(text: str, min_letters: int = 1) -> bool:
    if len(text) < 2 or not all(is_allowed_char(c) for c in text):
        return False
    if count_cjk(text) + count_kana(text) < min_letters:
        return False
    if any(ord(c) < 0x20 and c not in "\r\n\t" for c in text):
        return False
    return True


def _decode(raw: bytes, encoding: str) -> str | None:
    try:
        return raw.decode(encoding, errors="strict")
    except UnicodeDecodeError:
        return None


def zero_terminated(data: bytes, pos: int, limit: int = 4096) -> tuple[bytes, int] | None:
    if pos < 0 or pos >= len(data):
        return None
    end = data.find(b"\0", pos, min(len(data), pos + limit))
    if end < 0:
        return None
    return data[pos:end], end


def try_string_table(
    data: bytes,
    offset: int,
    endian: str,
    encoding: str,
    *,
    require_text: bool = True,
) -> list[FoundString] | None:
    """Recognize a Koei count/offset string table at ``offset``.

    Layout: u32 count; u32 first_string_offset; u32 offsets[count-1].
    The first offset is implicit and equals 8 + 4*(count-1).  This exact
    relation makes false positives very unlikely.
    """
    if offset < 0 or offset + 8 > len(data) or offset % 2:
        return None
    count, first_rel = struct.unpack_from(endian + "II", data, offset)
    if count < 1 or count > 100_000:
        return None
    if first_rel != 8 + 4 * (count - 1):
        return None
    if offset + first_rel > len(data):
        return None
    table_bytes = 4 * (count - 1)
    if count > 1:
        rels = list(struct.unpack_from(endian + f"{count - 1}I", data, offset + 8))
        if any(r < first_rel or offset + r >= len(data) for r in rels):
            return None
        if any(rels[i] >= rels[i + 1] for i in range(len(rels) - 1)):
            return None
    else:
        rels = []
    found: list[FoundString] = []
    clean_count = 0
    for i, rel in enumerate([first_rel, *rels]):
        raw_pos = offset + rel
        z = zero_terminated(data, raw_pos)
        if z is None:
            return None
        raw, _ = z
        decoded = _decode(raw, encoding)
        if decoded is None or len(decoded) > 4000:
            return None
        text = display_text(decoded)
        if validate_display_text(text):
            clean_count += 1
            found.append(FoundString(raw_pos, raw, decoded, text, "string_table", offset, i))
    if require_text and clean_count < max(1, min(3, count // 4)):
        return None
    return found if found else None


def top_sections(data: bytes, endian: str, max_sections: int = 200) -> list[int] | None:
    if len(data) < 8:
        return None
    version, header_size = struct.unpack_from(endian + "II", data, 0)
    if version > 100 or header_size < 8 or header_size > len(data):
        return None
    if (header_size - 8) % 4:
        return None
    count = (header_size - 8) // 4
    if count > max_sections:
        return None
    offsets = list(struct.unpack_from(endian + f"{count}I", data, 8))
    if any(offset >= len(data) for offset in offsets):
        return None
    return offsets


def scan_nul_strings(
    data: bytes,
    encoding: str,
    *,
    start: int = 0,
    end: int | None = None,
    min_letters: int = 2,
    method: str = "nul_clean",
) -> list[FoundString]:
    """Scan NUL-delimited candidates and apply strict language validation."""
    end = len(data) if end is None else end
    result: list[FoundString] = []
    pos = start
    while pos < end:
        zero = data.find(b"\0", pos, end)
        if zero < 0:
            break
        raw = data[pos:zero]
        if 2 <= len(raw) <= 4096:
            decoded = _decode(raw, encoding)
            if decoded is not None:
                text = display_text(decoded)
                if validate_display_text(text, min_letters):
                    result.append(FoundString(pos, raw, decoded, text, method))
        pos = zero + 1
    return result


def extract_container_strings(
    data: bytes,
    encoding: str,
    endian: str,
    *,
    include_direct_scan: bool = True,
) -> list[FoundString]:
    """Extract strings from a Koei nested container or direct string table."""
    found: list[FoundString] = []
    seen: set[int] = set()

    def add(items: Iterable[FoundString] | None) -> None:
        for item in items or []:
            if item.offset not in seen:
                seen.add(item.offset)
                found.append(item)

    add(try_string_table(data, 0, endian, encoding))
    sections = top_sections(data, endian)
    if sections is not None:
        for section in sorted(set(sections)):
            table = try_string_table(data, section, endian, encoding)
            if table:
                add(table)
        if include_direct_scan:
            # Some sections are raw NUL-separated string pools instead of
            # count/offset tables.  Only scan those top-level sections.
            tables = {item.table_offset for item in found}
            for section in sorted(set(sections)):
                if section in tables:
                    continue
                add(scan_nul_strings(data, encoding, start=section))
    return found


def extract_caption_strings(data: bytes, encoding: str, endian: str) -> list[FoundString]:
    """Movie-caption data: u32 n; 2*n u32 timing values; n NUL strings."""
    if len(data) < 4:
        return []
    count = struct.unpack_from(endian + "I", data, 0)[0]
    if count > 100_000:
        return []
    pos = 4 + count * 8
    if pos > len(data):
        return []
    result: list[FoundString] = []
    for i in range(count):
        z = zero_terminated(data, pos)
        if z is None:
            break
        raw, end = z
        decoded = _decode(raw, encoding)
        if decoded is None:
            break
        text = display_text(decoded)
        if validate_display_text(text):
            result.append(FoundString(pos, raw, decoded, text, "caption_table", None, i))
        pos = end + 1
    return result


_SJIS_UNIT = rb"(?:[\x20-\x7e\r\n\t]|[\x81-\x9f\xe0-\xef][\x40-\x7e\x80-\xfc])"
_TEXT_RUN = re.compile(_SJIS_UNIT + rb"{4,}")


def extract_dictionary_blocks(data: bytes, encoding: str = "cp932") -> list[FoundString]:
    """Extract book/dictionary prose from a 0x3b59 archive.

    Prose is wrapped with CRLF and padded by binary/zero data rather than
    individually NUL-terminated.  We therefore take long, strictly decodable
    runs containing Japanese kana and only the normal text alphabet.
    """
    result: list[FoundString] = []
    for match in _TEXT_RUN.finditer(data):
        raw = match.group(0)
        # Text archives use a real Shift-JIS/CP932 alphabet.  Requiring a
        # zero byte immediately on each side keeps image/data runs out.
        before = match.start()
        after = match.end()
        if before > 0 and data[before - 1] != 0:
            continue
        if after < len(data) and data[after] != 0:
            continue
        decoded = _decode(raw, encoding)
        if decoded is None:
            continue
        if not all(is_allowed_char(c) for c in decoded):
            continue
        if count_kana(decoded) < 1 or count_han(decoded) < 2:
            continue
        if len(decoded) < 4:
            continue
        text = decoded.strip("\r\n")
        if not text:
            continue
        result.append(FoundString(before, raw, decoded, text, "dictionary_lexer"))
    return result


def extract_telop_strings(data: bytes, encoding: str) -> list[FoundString]:
    """Extract NUL-terminated overlay labels from a MovieTelops record.

    Their short numeric record prefix is not a normal string table.  We only
    accept a suffix that is entirely Japanese text and follows binary bytes.
    """
    found = scan_nul_strings(data, encoding, start=0, min_letters=1, method="telop_scan")
    return [
        item
        for item in found
        if any(is_japanese_letter(c) for c in item.text)
        and not re.fullmatch(r"[　\s]+", item.text)
    ]


def sha256_bytes(data: bytes) -> str:
    import hashlib

    return hashlib.sha256(data).hexdigest()


def iter_index_by_dir(archive: BnsArchive) -> Iterator[tuple[int, IndexEntry]]:
    for item in archive.index:
        yield item.entry_id, item
