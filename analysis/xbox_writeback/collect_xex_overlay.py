#!/usr/bin/env python3
"""Collect and validate all XEX built-in string translations.

Outputs:
  * xex_overlay_translations.json  (used by text_codec/font builder)
  * xex_overlay_report.json        (validation / coverage details)
"""

from __future__ import annotations

import json
import re
import struct
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "analysis/vendor"))
import opencc  # noqa: E402

WB = ROOT / "analysis/xbox_writeback"
BASE = WB / "default_basefile.bin"
OUT = WB / "xex_overlay_translations.json"
REPORT = WB / "xex_overlay_report.json"

CC = opencc.OpenCC("t2s")
JP_MAP = str.maketrans(
    {
        "霊": "灵", "験": "验", "剣": "剑", "鉄": "铁", "広": "广", "沢": "泽",
        "戦": "战", "篠": "筱", "姫": "姬", "稲": "稻", "続": "续", "雑": "杂",
        "楽": "乐", "豊": "丰", "賤": "贱", "黒": "黑", "桜": "樱", "円": "圆",
        "図": "图", "売": "卖", "総": "总", "権": "权", "険": "险", "検": "检",
        "県": "县", "関": "关", "伝": "传", "転": "转", "芸": "艺", "応": "应",
        "挙": "举", "拠": "据", "銭": "钱", "録": "录", "観": "观", "覚": "觉",
        "薬": "药", "駅": "驿", "駆": "驱", "騒": "骚", "歓": "欢", "勧": "劝",
        "漢": "汉", "難": "难", "離": "离", "頼": "赖", "瀬": "濑", "滝": "泷",
        "蛍": "萤", "齢": "龄", "髪": "发", "顔": "颜", "頭": "头", "頬": "颊",
        "頸": "颈", "顕": "显", "類": "类", "顧": "顾", "風": "风", "飛": "飞",
        "飯": "饭", "館": "馆", "馬": "马", "駐": "驻", "闘": "斗", "竜": "龙",
        "浜": "滨", "辺": "边", "弁": "辩", "弐": "贰", "壱": "壹", "蔵": "藏",
        "覇": "霸", "鐡": "铁", "鐵": "铁", "眞": "真", "實": "实", "壽": "寿",
        "徳": "德", "毘": "毗", "菫": "堇", "瑠": "琉", "篭": "笼",
        "亀": "龟", "亜": "亚", "悪": "恶", "圧": "压", "囲": "围", "為": "为",
        "遺": "遗", "隠": "隐", "栄": "荣", "営": "营", "衛": "卫", "謁": "谒",
        "閲": "阅", "縁": "缘", "艶": "艳", "桜": "樱", "奥": "奥", "温": "温",
        "穏": "稳", "仮": "假", "価": "价", "絵": "绘", "拡": "扩", "岳": "岳",
        "渇": "渴", "缶": "罐", "陥": "陷", "舘": "馆", "帰": "归", "気": "气",
        "偽": "伪", "戯": "戏", "犠": "牺", "旧": "旧", "虚": "虚", "峡": "峡",
        "挟": "挟", "狭": "狭", "郷": "乡", "響": "响", "暁": "晓", "勤": "勤",
        "謹": "谨", "区": "区", "勲": "勋", "薫": "薰", "径": "径", "恵": "惠",
        "掲": "揭", "渓": "溪", "経": "经", "継": "继", "茎": "茎", "軽": "轻",
        "鶏": "鸡", "撃": "击", "欠": "缺", "倹": "俭", "圏": "圈", "献": "献",
        "厳": "严", "効": "效", "鉱": "矿", "穀": "谷", "砕": "碎", "済": "济",
        "斎": "斋", "剤": "剂", "桟": "栈", "蚕": "蚕", "賛": "赞", "糸": "丝",
        "歯": "齿", "児": "儿", "湿": "湿", "舎": "舍", "写": "写", "緒": "绪",
        "諸": "诸", "書": "书", "将": "将", "称": "称", "渋": "涩", "獣": "兽",
        "縦": "纵", "粛": "肃", "処": "处", "焼": "烧", "証": "证", "乗": "乘",
        "剰": "剩", "壌": "壤", "嬢": "娘", "浄": "净", "状": "状", "畳": "叠",
        "縄": "绳", "譲": "让", "醸": "酿", "触": "触", "寝": "寝", "慎": "慎",
        "刃": "刃", "尽": "尽", "粋": "粹", "酔": "醉", "穂": "穗", "随": "随",
        "髄": "髓", "数": "数", "枢": "枢", "声": "声", "静": "静", "斉": "齐",
        "摂": "摄", "窃": "窃", "専": "专", "浅": "浅", "船": "船", "禅": "禅",
        "双": "双", "壮": "壮", "争": "争", "荘": "庄", "捜": "搜", "挿": "插",
        "巣": "巢", "像": "像", "増": "增", "憎": "憎", "贈": "赠", "臓": "脏",
        "即": "即", "属": "属", "堕": "堕", "対": "对", "体": "体", "帯": "带",
        "滞": "滞", "台": "台", "択": "择", "単": "单", "断": "断", "弾": "弹",
        "遅": "迟", "痴": "痴", "虫": "虫", "昼": "昼", "鋳": "铸", "著": "著",
        "庁": "厅", "聴": "听", "徴": "征", "懲": "惩", "勅": "敕", "鎮": "镇",
        "塚": "冢", "痛": "痛", "都": "都", "渡": "渡", "塗": "涂", "賭": "赌",
        "働": "动", "道": "道", "読": "读", "突": "突", "届": "届", "内": "内",
        "悩": "恼", "脳": "脑", "廃": "废", "拝": "拜", "梅": "梅", "発": "发",
        "抜": "拔", "煩": "烦", "販": "贩", "晩": "晚", "蛮": "蛮", "秘": "秘",
        "碑": "碑", "賓": "宾", "頻": "频", "敏": "敏", "瓶": "瓶", "侮": "侮",
        "福": "福", "払": "拂", "仏": "佛", "並": "并", "変": "变", "舗": "铺",
        "歩": "步", "宝": "宝", "没": "没", "翻": "翻", "毎": "每", "満": "满",
        "脇": "胁", "滅": "灭", "免": "免", "綿": "绵", "面": "面", "黙": "默",
        "申": "申", "網": "网", "門": "门", "紋": "纹", "問": "问", "夜": "夜",
        "訳": "译", "与": "与", "予": "预", "余": "余", "誉": "誉", "揺": "摇",
        "様": "样", "謡": "谣", "来": "来", "乱": "乱", "覧": "览", "略": "略",
        "留": "留", "両": "两", "猟": "猎", "緑": "绿", "涙": "泪", "塁": "垒",
        "礼": "礼", "暦": "历", "歴": "历", "恋": "恋", "練": "练", "錬": "炼",
        "炉": "炉", "労": "劳", "楼": "楼", "郎": "郎", "湾": "湾", "腕": "腕",
        "砲": "炮", "鎗": "枪", "戸": "户", "駄": "驮", "廻": "回", "倶": "俱",
        "舗": "铺", "剣": "剑", "圏": "圈", "駒": "驹", "斎": "斋", "籾": "籾",
    }
)

# Xbox main officer-name table (offset -> simplified Chinese name).
MAIN_NAMES = {
    0x18918: "柴田胜家",
    0x18924: "佐佐木小次郎",
    0x18934: "今川义元",
    0x18940: "伽罗奢",
    0x1894C: "长宗我部元亲",
    0x1895C: "前田利家",
    0x18968: "宫本武藏",
    0x18974: "浓姬",
    0x1897C: "石田三成",
    0x18988: "风魔小太郎",
    0x18994: "立花訚千代",
    0x189A0: "岛津义弘",
    0x189AC: "本多忠胜",
    0x189B8: "直江兼续",
    0x189C4: "森兰丸",
    0x189CC: "稻姬",
    0x189D4: "阿国",
    0x189DC: "伊达政宗",
    0x189E8: "丰臣秀吉",
    0x189F4: "岛左近",
    0x189FC: "杂贺孙市",
    0x18A08: "宁宁",
    0x18A10: "服部半藏",
    0x18A1C: "浅井长政",
    0x18A28: "阿市",
    0x18A30: "前田庆次",
    0x18A3C: "德川家康",
    0x18A48: "上杉谦信",
    0x18A54: "武田信玄",
    0x18A60: "真田幸村",
    0x18A6C: "织田信长",
    0x18A78: "明智光秀",
}

# Seven battle-type labels between the geography table and the title table.
MANUAL_EXTRA = {
    0x29B84: "奔走",
    0x29B8C: "决战",
    0x29B94: "防卫战",
    0x29B9C: "攻城战",
    0x29BA4: "撤退战",
    0x29BAC: "歼灭战",
    0x29BB4: "救出战",
}

JOB_FILES = {
    "ui_system": "xex_tr_ui_system.json",
    "help": "xex_tr_help.json",
    "conditions": "xex_tr_conditions.json",
    "titles": "xex_tr_titles.json",
    "geog": "xex_tr_geog.json",
    "terms_a": "xex_tr_terms_a.json",
    "terms_b": "xex_tr_terms_b.json",
    "v3_merc_a": "xex_tr_v3_merc_a.json",
    "v3_merc_b": "xex_tr_v3_merc_b.json",
    "v3_merc_c": "xex_tr_v3_merc_c.json",
    "v3_skill": "xex_tr_v3_skill.json",
    "v3_sugo_a": "xex_tr_v3_sugo_a.json",
    "v3_sugo_b": "xex_tr_v3_sugo_b.json",
    "v3_sugo_c": "xex_tr_v3_sugo_c.json",
    "v3_readings": "xex_tr_v3_readings.json",
    "v3_rest": "xex_tr_v3_rest.json",
    "v3_misc": "xex_tr_v3_misc.json",
    "v3_sugo_missed": "xex_tr_v3_sugo_missed.json",
}


def conv_kanji(text: str) -> str:
    out = []
    for ch in text:
        if ch == "々" and out:
            out.append(out[-1])
        elif ch == "ヶ":
            out.append("之")
        else:
            out.append(ch)
    t = CC.convert("".join(out)).translate(JP_MAP)
    return t.replace("长筿", "长筱").replace("𫓴", "矛")


def byte_len(text: str) -> int:
    return sum(1 if ord(c) < 128 else 2 for c in text)


def load_display_strings():
    items = []
    for line in (WB / "xex_display_strings.tsv").read_text(encoding="utf-8").splitlines():
        o, l, s = line.split("\t", 2)
        items.append((int(o), int(l), s.replace("\\n", "\n")))
    return items


def pua_seq(text: str):
    return [c for c in text if 0xE000 <= ord(c) <= 0xE01F]


def placeholders(text: str):
    return re.findall(r"%[0-9]*[sdf]|##[A-Z]+##|\[\d\d[^\]]*\]", text)


def tag_codes(text: str):
    return sorted(re.findall(r"\[(\d\d)", text))


def pct_tokens(text: str):
    return sorted(re.findall(r"%[0-9]*[sdf]", text))


def special_tokens(text: str):
    return sorted(re.findall(r"##[A-Z]+##", text))


def reading_slot_limit(base: bytes, off: int) -> int:
    """Max content bytes (excluding the NUL terminator) for a kana reading.

    Reading entries are laid out as: kana + NUL + zero padding + kanji name.
    Every reading and every following kanji name has its own absolute pointer,
    so the zero padding is safe to consume as long as one NUL terminator is
    kept before the next non-zero byte.  If any absolute pointer targets a
    padding byte, fall back to the original string length (conservative).
    """
    nul = base.find(b"\0", off)
    if nul < 0:
        return -1
    nxt = nul
    while nxt < len(base) and base[nxt] == 0:
        nxt += 1
    for a in range(nul, nxt):
        if base.find(struct.pack(">I", 0x82000000 + a)) >= 0:
            return nul - off
    return nxt - off - 1


def main() -> None:
    base = BASE.read_bytes()
    items = {o: (l, s) for o, l, s in load_display_strings()}
    translations: dict[int, tuple[str, str]] = {}  # offset -> (final, source)
    errors: list[str] = []
    warnings: list[str] = []
    reading_slot_use: list[dict] = []

    # 1. Team job outputs
    for name, fname in JOB_FILES.items():
        path = WB / fname
        if not path.exists():
            errors.append(f"missing translation output: {fname}")
            continue
        data = json.loads(path.read_text(encoding="utf-8"))
        by_off = {int(x["offset"]): x["final_text"] for x in data}
        job_in = json.loads((WB / f"xex_jobs_{name}.json").read_text(encoding="utf-8"))
        if len(by_off) != len(job_in):
            errors.append(f"{fname}: {len(by_off)} entries vs {len(job_in)} expected")
        for item in job_in:
            off = int(item["offset"])
            orig = item["text"]
            if off not in by_off:
                errors.append(f"{fname}: missing offset {off:#x}")
                continue
            fin = by_off[off]
            if fin == "":
                errors.append(f"{fname}: empty translation at {off:#x}")
                continue
            # The job TSV escaping accidentally left a literal backslash before
            # LF in some source text; the real XEX bytes only have LF.  Strip
            # the artifact unless the original raw string really contains "\\\n".
            raw_orig = base[off : base.find(b"\0", off)].decode("cp932", errors="replace")
            if "\\\n" in fin and "\\\n" not in raw_orig:
                fin = fin.replace("\\\n", "\n")
            if "\\\n" in raw_orig and "\\\n" not in fin:
                fin = fin.replace("\n", "\\\n")
            fin = fin.replace("‧", "·").replace("・", "·")
            limit = int(item["bytes"])
            if name == "v3_readings":
                limit = reading_slot_limit(base, off)
                if limit < int(item["bytes"]):
                    errors.append(
                        f"{fname}: {off:#x} slot limit {limit} < original bytes {item['bytes']}"
                    )
                    limit = int(item["bytes"])
                if byte_len(fin) > int(item["bytes"]):
                    reading_slot_use.append(
                        {
                            "offset": off,
                            "original_kana": orig,
                            "final_text": fin,
                            "original_bytes": int(item["bytes"]),
                            "slot_limit": limit,
                            "new_bytes": byte_len(fin),
                        }
                    )
            if byte_len(fin) > limit:
                errors.append(
                    f"{fname}: {off:#x} bytes {byte_len(fin)} > {limit}: {fin[:50]!r}"
                )
            if name == "v3_readings":
                if not fin.strip() or any(ord(c) >= 128 for c in fin):
                    errors.append(f"{fname}: {off:#x} reading is not non-empty ASCII: {fin!r}")
            else:
                # control-code preservation checks (compare against the true
                # original raw string, not the escaped job display)
                if pua_seq(fin) != pua_seq(raw_orig):
                    errors.append(f"{fname}: {off:#x} PUA sequence changed")
                if pct_tokens(fin) != pct_tokens(raw_orig) or special_tokens(fin) != special_tokens(raw_orig):
                    errors.append(f"{fname}: {off:#x} placeholders changed")
                if tag_codes(fin) != tag_codes(raw_orig):
                    errors.append(f"{fname}: {off:#x} tag codes changed")
                # Only ASCII leading digits are engine control codes
                # (e.g. "2[03民兵]..."); full-width digits are visible text.
                lead_o = re.match(r"^[0-9]", raw_orig)
                lead_f = re.match(r"^[0-9]", fin)
                if (lead_o.group(0) if lead_o else None) != (lead_f.group(0) if lead_f else None):
                    errors.append(f"{fname}: {off:#x} leading control digit changed")
                if fin.count("\n") != raw_orig.count("\n"):
                    warnings.append(f"{fname}: {off:#x} newline count {raw_orig.count(chr(10))}->{fin.count(chr(10))}")
            translations[off] = (fin, f"job:{name}")
        for off in by_off:
            if off not in {int(x["offset"]) for x in job_in}:
                errors.append(f"{fname}: unexpected offset {off:#x}")

    # 2. Main officer names
    for off, fin in MAIN_NAMES.items():
        if off not in items:
            errors.append(f"main name offset {off:#x} not found in display strings")
            continue
        orig = items[off][1]
        if byte_len(fin) > items[off][0]:
            errors.append(f"main name {off:#x} too long: {fin}")
            continue
        translations[off] = (fin, "auto:main_names")

    # 3. Generic officer name parts and weapon names: auto-convert kanji-only
    auto_stats = {"army_horse": 0, "weapons": 0, "generic_names": 0, "skipped_kana": 0}
    for off, length, orig in load_display_strings():
        # 0x2A6A1-0x2A9C7: army/army-pair names, horses and horse readings;
        # weapons start at 0x2A9C8 (雷公武神斧).
        in_army_horse = 0x2A6A1 <= off < 0x2A9C8
        if not (0x2A9C8 <= off < 0x2F800) and not in_army_horse:
            continue
        if off in translations:
            continue
        if not re.search(r"[\u4e00-\u9fff]", orig):
            continue
        # "・" (U+30FB) is punctuation, not kana: army/weapon names such as
        # 北条・伊達軍 should still be converted, not skipped.
        if re.search(r"[\u3041-\u3096\u30a1-\u30fa\u30fc]", orig):
            auto_stats["skipped_kana"] += 1
            continue
        fin = conv_kanji(orig).replace("‧", "·").replace("・", "·")
        if byte_len(fin) > length:
            warnings.append(f"auto {off:#x} too long: {orig} -> {fin}")
            continue
        if in_army_horse:
            src = "auto:army_horse"
        else:
            src = "auto:weapons" if off < 0x2C400 else "auto:generic_names"
        translations[off] = (fin, src)
        auto_stats[src.split(":", 1)[1]] += 1

    # 4. Sort and write overlay
    for off, fin in MANUAL_EXTRA.items():
        if off in items and off not in translations:
            translations[off] = (fin, "auto:manual_extra")
    overlay = [
        {"offset": off, "final_text": fin, "source": src}
        for off, (fin, src) in sorted(translations.items())
    ]
    OUT.write_text(json.dumps(overlay, ensure_ascii=False, indent=1), encoding="utf-8")
    kana_left = [
        {"offset": off, "final_text": fin}
        for off, (fin, src) in translations.items()
        if re.search(r"[\u3040-\u30ff]", fin)
    ]
    # Report overlapping original string slots (the shared-suffix pair at
    # 0x1dff8 / 0x1e000).  apply_xex_strings.py enforces that overlapping
    # bytes are identical.
    overlap_pairs = []
    slot_ranges = sorted(
        (int(x["offset"]), base.find(b"\0", int(x["offset"])), x["final_text"])
        for x in overlay
    )
    for i in range(len(slot_ranges)):
        a = slot_ranges[i]
        for j in range(i + 1, len(slot_ranges)):
            b = slot_ranges[j]
            if b[0] >= a[1]:
                break
            overlap_pairs.append(
                {
                    "first": a[0],
                    "second": b[0],
                    "overlap_bytes": min(a[1], b[1]) - b[0],
                }
            )
    report = {
        "total_translations": len(overlay),
        "job_translations": sum(1 for x in overlay if x["source"].startswith("job:")),
        "main_names": len(MAIN_NAMES),
        "auto_stats": auto_stats,
        "kana_remaining_count": len(kana_left),
        "kana_remaining_samples": kana_left[:40],
        "v3_readings_slot_use": {
            "entries_using_padding": len(reading_slot_use),
            "max_padding_bytes_used": max(
                (x["new_bytes"] - x["original_bytes"] for x in reading_slot_use), default=0
            ),
            "entries": reading_slot_use,
        },
        "overlapping_string_slots": overlap_pairs,
        "errors": errors,
        "warnings": warnings[:200],
        "source_counts": {
            src: sum(1 for x in overlay if x["source"] == src)
            for src in sorted({x["source"] for x in overlay})
        },
    }
    REPORT.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({k: report[k] for k in ("total_translations", "job_translations", "main_names", "auto_stats", "kana_remaining_count", "source_counts")}, ensure_ascii=False, indent=2))
    print("errors", len(errors), "warnings", len(warnings))
    for e in errors[:30]:
        print("ERROR", e)
    for w in warnings[:15]:
        print("WARN", w)
    if errors:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
