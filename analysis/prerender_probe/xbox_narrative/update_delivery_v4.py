"""Update dist/xbox360_cn_patch and v4 baseline docs for the v4 release."""
from __future__ import annotations

import hashlib
import json
import shutil
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[3]
DIST = ROOT / "dist/xbox360_cn_patch"
V4B = ROOT / "baselines/v4_full_game"
V3B = ROOT / "baselines/v3_full_game"
NARR = ROOT / "analysis/prerender_probe/xbox_narrative"
EV = NARR / "test_screens/v4_evidence"
BEV = NARR / "test_screens/batch_evidence"


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        while c := f.read(8 * 1024 * 1024):
            h.update(c)
    return h.hexdigest()


def main():
    # ---- screenshots ----
    sc = DIST / "screenshots"
    sc.mkdir(exist_ok=True)
    copies = [
        (EV / "XB2941_yukimura_01.webp", "30_v4_narrative_shinano_ch1_cn.png"),
        (EV / "XB3117_chaibata_01.webp", "31_v4_narrative_katsuie_ch1_cn.png"),
        (EV / "XB3117_chaibata_03.webp", "32_v4_narrative_katsuie_ch1_mid_cn.png"),
        (BEV / "batch_IM05_00_scroll_00.png", "33_v4_narrative_uesugi_ch1_cn.png"),
    ]
    for src, name in copies:
        im = Image.open(src).convert("RGB")
        im.save(sc / name)
        print("shot", name, im.size)
    # evidence sheet 30-32 + 33
    labels = [
        ("30", "真田幸村 第一话 長篠撤退戦（XB2941，PC 官方文案转写）", sc / "30_v4_narrative_shinano_ch1_cn.png"),
        ("31", "柴田胜家 第一话 桶狭間の戦い（XB3117，猛将传新译）", sc / "31_v4_narrative_katsuie_ch1_cn.png"),
        ("32", "柴田胜家 第一话 中段（XB3117，猛将传新译）", sc / "32_v4_narrative_katsuie_ch1_mid_cn.png"),
        ("33", "上杉谦信 第一话 川中島の戦い（XB2965，PC 官方文案转写）", sc / "33_v4_narrative_uesugi_ch1_cn.png"),
    ]
    font = ImageFont.truetype("C:/Windows/Fonts/msyhbd.ttc", 22)
    w, h = 1400, 830
    sheet = Image.new("RGB", (w * 2, h * 2 + 70), (18, 18, 18))
    dr = ImageDraw.Draw(sheet)
    for i, (num, label, p) in enumerate(labels):
        im = Image.open(p).convert("RGB")
        im.thumbnail((w - 10, h - 10))
        x = (i % 2) * w
        y = (i // 2) * h + 35
        sheet.paste(im, (x + 5, y + 5))
        dr.text((x + 10, y - 28), label, font=font, fill=(255, 255, 0))
    sheet.save(sc / "34_v4_narrative_evidence_sheet.png")
    print("sheet", (sc / "34_v4_narrative_evidence_sheet.png").stat().st_size)

    # ---- checksums ----
    rels = ["default.xex", "data/linkdata/LINKDATA_BNS.IDX", "data/linkdata/LINKDATA_BNS.LNK"]
    lines = []
    files = {}
    for rel in rels:
        p = DIST / rel
        d = sha256(p)
        lines.append(f"{d}  {rel}")
        files[rel] = {"size": p.stat().st_size, "sha256": d}
    (DIST / "SHA256SUMS.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")
    assert files["data/linkdata/LINKDATA_BNS.IDX"]["sha256"] == "24900b3bdb2d82ee870fde21e2ba30b993e78155e3e6dfb9edffdc65cbe3379e"
    assert files["data/linkdata/LINKDATA_BNS.LNK"]["sha256"] == "cc13a37f6e7cd6203a93cdf12a5e2b5c44d300a88742fc9f7a78c780811ba7be"

    # ---- manifest ----
    old_manifest = json.loads((DIST / "delivery_manifest.json").read_text(encoding="utf-8"))
    manifest = dict(old_manifest)
    manifest["version"] = "v4"
    manifest["files"] = files
    manifest["v4_narrative"] = {
        "scope": "Xbox 182 narrative text pages (BNS entries 2941-3122)",
        "pages_total": 182,
        "pages_pc_matched": 146,
        "pages_moushouden": 36,
        "pc_matched_entries": [2941, 3086],
        "moushouden_entries": [3087, 3122],
        "moushouden_characters": [
            {"char": "前田利家", "entries": [3087, 3088, 3089, 3090, 3091, 3092]},
            {"char": "长宗我部元亲", "entries": [3093, 3094, 3095, 3096, 3097, 3098]},
            {"char": "伽罗奢", "entries": [3099, 3100, 3101, 3102, 3103, 3104]},
            {"char": "今川义元", "entries": [3105, 3106, 3107, 3108, 3109, 3110]},
            {"char": "佐佐木小次郎", "entries": [3111, 3112, 3113, 3114, 3115, 3116]},
            {"char": "柴田胜家", "entries": [3117, 3118, 3119, 3120, 3121, 3122]},
        ],
        "lines_pc": 1411,
        "lines_moushouden": 406,
        "lines_total": 1817,
        "pc_text_ocr": "RapidOCR 3.10.1 PP-OCRv6 full-page; cross-checked with Tesseract chi_tra, Windows OCR zh-Hans and a second RapidOCR pass; 96 line corrections",
        "pc_text_corrections": 96,
        "moushouden_text_source": "Xbox Japanese original pages OCR (RapidOCR) + re-translated to Simplified Chinese (PS3 patched pages were 4x4 halftone and unusable for OCR)",
        "title_art": "unchanged original Japanese calligraphy (512x128 / 256x128)",
        "archive": {
            "old_total_sectors": 1046947,
            "new_total_sectors": 1743575,
            "appended_raw_entries": 182,
            "idx_size": 53584,
            "lnk_size": 3570841600,
            "idx_sha256": files["data/linkdata/LINKDATA_BNS.IDX"]["sha256"],
            "lnk_sha256": files["data/linkdata/LINKDATA_BNS.LNK"]["sha256"],
            "untouched_entries": 3166,
            "untouched_checked": "index entries and original LNK prefix byte-identical",
        },
        "xenia_verification": [
            "XB2941 真田幸村 第一话 長篠撤退戦 (v4 final archive)",
            "XB3117 柴田胜家 第一话 桶狭間の戦い (v4 final archive)",
            "XB2965 上杉谦信 第一话 川中島の戦い (146-page batch; identical payload included in v4)",
        ],
        "screenshots": [
            "screenshots/30_v4_narrative_shinano_ch1_cn.png",
            "screenshots/31_v4_narrative_katsuie_ch1_cn.png",
            "screenshots/32_v4_narrative_katsuie_ch1_mid_cn.png",
            "screenshots/33_v4_narrative_uesugi_ch1_cn.png",
            "screenshots/34_v4_narrative_evidence_sheet.png",
        ],
        "report": "analysis/prerender_probe/xbox_narrative/README.md",
        "mapping": "analysis/prerender_probe/xbox_narrative/pairing.json",
        "stage_texts_36": "analysis/prerender_probe/xbox_narrative/moushouden/stage_texts_36.json",
    }
    manifest["v3_baseline"] = {
        "path": "baselines/v3_full_game",
        "files": 112,
        "bytes": 6492607800,
        "default_xex_sha256": "54013de4b87a7e3ee4f0eda92b7c25835355694ab1846069b8011bcb6d4a2099",
        "idx_sha256": "a368c0ae1069b8621edf66e3e1de3a87f17ddcca479d182fcf1e27f5552c145e",
        "lnk_sha256": "6a338199932a496719b22354e3cf595248f2dee3436ba4600bf62cdc4407cf42",
    }
    manifest["v4_baseline"] = {
        "path": "baselines/v4_full_game",
        "files": 112,
        "bytes": 7919301944,
        "sha256sums": "baselines/v4_full_game/SHA256SUMS.txt",
        "idx_sha256": files["data/linkdata/LINKDATA_BNS.IDX"]["sha256"],
        "lnk_sha256": files["data/linkdata/LINKDATA_BNS.LNK"]["sha256"],
    }
    (DIST / "delivery_manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    print("manifest written")

    # ---- README v4 from v3 README ----
    readme = (DIST / "README.md").read_text(encoding="utf-8")
    assert readme.startswith("# Xbox 360 日版《战国无双2 with 猛将传》简体中文汉化补丁（v3）")
    readme = readme.replace("# Xbox 360 日版《战国无双2 with 猛将传》简体中文汉化补丁（v3）",
                            "# Xbox 360 日版《战国无双2 with 猛将传》简体中文汉化补丁（v4）", 1)
    old_intro_end = "v3 在 v2（统一微软雅黑粗体 + BNS 全量 + 2,109 条 XEX 文本）之上，按约定范围完成增量汉化："
    assert old_intro_end in readme
    v4_intro = (
        "**v4 在 v3 基础上补全了全部 182 个关卡典故（章节开场滚动文字）的简体中文预渲染文字页**："
        "146 关复用/转写 PC 官方繁体中文文案，36 关猛将传新增角色由日文原页 OCR 后重译；"
        "其余文本、字库、XEX 与 v3 相同。\n\n"
        + old_intro_end
    )
    readme = readme.replace(old_intro_end, v4_intro, 1)
    readme = readme.replace(
        "- **不处理**：通信对战相关文本、成就/奖杯、预渲染图像/影片中的日文。",
        "- **不处理**：通信对战相关文本、成就/奖杯。（v4 已补全 182 个关卡典故正文文字页；各关标题美术字与其他预渲染图像/影片中的日文仍未处理。）",
        1,
    )
    v4_section = """## 〇、v4 更新内容：关卡典故预渲染文字（182 关全部简体化）

- **载体定位**：章节典故画面（标题美术字 + 立绘 + 地图/战场背景 + 半透明面板内向上滚动的正文）的正文是每关间章包里的 **1024×2048 预渲染贴图**（Xbox G1TG 0040，BC3/DXT5，16 位字大端），不是文本表。每包第一个 1024×2048 图 = 文字页，第二个 = 角色立绘，另有 512×128/256×128 金色标题美术字、1024×1024 背景等。
- **范围**：Xbox 共 182 个关卡包（BNS 2941–3122）；本轮替换全部 182 个文字页，**其余贴图（标题美术字、立绘、背景、图标等）与 `default.xex` 均未改动**。
- **文本来源**：
  - **146 关（BNS 2941–3086，24 名本传角色）**：对 PC 官方繁体中文版 `ScriptData/intermission/IMxx_yy.bin` 的文字页做 OCR（RapidOCR 3.10.1 / PP-OCRv6 整页为主，Tesseract chi_tra、Windows OCR、第二遍 RapidOCR 交叉校验；1,411 行全部 1:1 检出）。人工核图 + 规则修订 **96 处**（著→着 60、己→已 12、挟击→夹击 10、暗千代→訚千代 6、豊臣→丰臣 1、重复句号 1、其他 6），转简体并按 v3 术语统一（长筱、铁炮、夹击、立花訚千代、大坂、姊川、贱岳 等）；保留 PC 官方用词（如「坏灭」）。
  - **36 关（BNS 3087–3122，猛将传新增 6 名武将 ×6 话）**：PC 无对应文案；PS3 汉化版同位置文字页为 4×4 粗网点渲染，实测 OCR 与人眼均无法可靠还原，故按第二方案对 **Xbox 日文原页 OCR（406 行）后重译为简体**，并严格保持原页块/行结构。6 名武将为：**前田利家、长宗我部元亲、伽罗奢、今川义元、佐佐木小次郎、柴田胜家**。
- **版式与渲染**：按原页版式（588×1050 卡片、行距 42px、段间空行、首行 y=5、左 x=6），统一微软雅黑粗体 33px；超宽行逐行横向压缩；RGB 反色层（芯 41 / 描边 206 / 卡底 255）+ alpha 掩码按 Xbox 原页约定生成；自写 numpy BC3 编码器（146+36 页，RGB 中位 PSNR ≈39.9 dB、alpha ≈50.1 dB）。
- **写回**：仅替换每关第一个 1024×2048 G1TG 的像素数据；通过 append-only raw 方式把 182 条写入 BNS（IDX 仍 53,584 字节；LNK 2,144,147,456 → **3,570,841,600 字节**；追加 182 条 raw payload；总扇区 1,046,947 → 1,743,575）。未改动条目 3,166 条的索引与原 LNK 前缀逐字节一致（复核通过）。
- **实机验证（Xenia canary）**：本传 真田幸村 第一话「長篠撤退戦」、上杉谦信 第一话「川中島の戦い」；猛将传 柴田胜家 第一话「桶狭間の戦い」均正常显示简体正文与滚动。截图见 `screenshots/30`–`34`。
- **详细报告与 QA**：`../analysis/prerender_probe/xbox_narrative/README.md`（含 `CORRECTIONS.md`、`pairing.json`、`ocr_finalized.json`、`moushouden/stage_texts_36.json`、`v4/build_v4_report.json` 等）。

---

"""
    anchor = "## 一、v3 更新内容"
    assert anchor in readme
    readme = readme.replace(anchor, v4_section + anchor, 1)

    # section 四: add v3/v4 baselines
    anchor4 = "---\n\n## 五、v3 校验和"
    assert anchor4 in readme
    add4 = """---

## 四bis、v3 / v4 整游戏回退基线

- **v3 基线**：`baselines/v3_full_game/`（完整游戏文件夹 112 文件、6,492,607,800 字节 + 全量 SHA256SUMS + `PATCH_README_v3.md` / `PATCH_MANIFEST_v3.json` / `PATCH_SHA256SUMS_v3.txt`）。
- **v4 基线**：`baselines/v4_full_game/`（完整游戏文件夹 112 文件、7,919,301,944 字节 + 全量 SHA256SUMS + `PATCH_README_v4.md` / `PATCH_MANIFEST_v4.json` / `PATCH_SHA256SUMS_v4.txt`）。
- 回退 v3：直接用 `baselines/v3_full_game/game/` 整套；回退 v4：用 `baselines/v4_full_game/game/` 整套。旧基线只读保留，不可覆盖。

"""
    readme = readme.replace(anchor4, add4 + "---\n\n## 五、v4 校验和（v3 历史见基线文档）", 1)

    old_hash_block = """- `default.xex`：`54013de4b87a7e3ee4f0eda92b7c25835355694ab1846069b8011bcb6d4a2099`（5,595,136 字节）
- `data/linkdata/LINKDATA_BNS.IDX`：`a368c0ae1069b8621edf66e3e1de3a87f17ddcca479d182fcf1e27f5552c145e`（53,584 字节）
- `data/linkdata/LINKDATA_BNS.LNK`：`6a338199932a496719b22354e3cf595248f2dee3436ba4600bf62cdc4407cf42`（2,144,147,456 字节）"""
    new_hash_block = """- `default.xex`：`54013de4b87a7e3ee4f0eda92b7c25835355694ab1846069b8011bcb6d4a2099`（5,595,136 字节，与 v3 相同）
- `data/linkdata/LINKDATA_BNS.IDX`：`24900b3bdb2d82ee870fde21e2ba30b993e78155e3e6dfb9edffdc65cbe3379e`（53,584 字节）
- `data/linkdata/LINKDATA_BNS.LNK`：`cc13a37f6e7cd6203a93cdf12a5e2b5c44d300a88742fc9f7a78c780811ba7be`（3,570,841,600 字节）
- v3 历史校验和：IDX `a368c0ae1069b8621edf66e3e1de3a87f17ddcca479d182fcf1e27f5552c145e`，LNK `6a338199932a496719b22354e3cf595248f2dee3436ba4600bf62cdc4407cf42`（见 `baselines/v3_full_game/`）。"""
    assert old_hash_block in readme
    readme = readme.replace(old_hash_block, new_hash_block, 1)

    readme = readme.replace(
        "3. 三个文件必须同为 v3；不要将 v3 的 `default.xex` 与 v2 的 `LINKDATA_BNS.LNK` 混用（码表不同）。",
        "3. 三个文件必须同为 v4；v4 的 `default.xex` 与 v3 相同（未改），但 BNS 必须使用 v4；不要将 v4 的 BNS 与 v2/v3 的 `default.xex` 或旧 BNS 混用（码表/内容不同）。",
        1,
    )
    readme = readme.replace(
        "3. **预渲染图像/影片中的日文**（按要求不处理）：包括主菜单模式标题与底部说明、任务/关卡标题、阵营横幅、「任務選択／ステージ／報酬玉／所持玉／傭兵Lv.／仕官先／名刀一覧／よろず屋／階層選択／難易度選択／戦闘開始」等界面标签、「1階／0両」、确认框「はい／いいえ」、角色属性标签（階級/勲功/称号/体力/無双/攻撃力/防御力）等。它们不在 XEX 字符串表中，属于贴图/美术字。",
        "3. **预渲染图像/影片中的日文**：v4 已完成 182 个关卡典故正文文字页（1024×2048）的简体替换（146 关 PC 官方文案转写 + 36 关猛将传角色重译）。其余预渲染内容仍为日文：各关**标题美术字**（金色书法字，如「長篠撤退戦」「桶狭間の戦い」）、主菜单模式标题与底部说明、任务/关卡标题、阵营横幅、「任務選択／ステージ／報酬玉／所持玉／傭兵Lv.／仕官先／名刀一覧／よろず屋／階層選択／難易度選択／戦闘開始」等界面标签、「1階／0両」、确认框「はい／いいえ」、角色属性标签（階級/勲功/称号/体力/無双/攻撃力/防御力）以及影片内嵌文字等。它们不在 XEX 字符串表中，属于贴图/美术字。",
        1,
    )

    # section 八: add v4 screenshots + reports
    old8 = """  - `10`–`18`：v2 统一字体、读档界面、事典列表/详情等实机截图；
  - `19`–`29`：v3 实机截图（罗马音读音、佣兵任务/战斗、无限城、双六教程、战斗移动/镜头/暂停回归、最终版读档）。"""
    new8 = """  - `10`–`18`：v2 统一字体、读档界面、事典列表/详情等实机截图；
  - `19`–`29`：v3 实机截图（罗马音读音、佣兵任务/战斗、无限城、双六教程、战斗移动/镜头/暂停回归、最终版读档）；
  - `30`–`34`：v4 实机截图（真田幸村第一话、上杉谦信第一话、柴田胜家第一话的简体典故页与对照总图 `34_v4_narrative_evidence_sheet.png`）。"""
    assert old8 in readme
    readme = readme.replace(old8, new8, 1)
    old_wb = """### 工作区 QA 报告（`analysis/xbox_writeback/`）"""
    new_wb = """### v4 关卡典故 QA 报告（`analysis/prerender_probe/xbox_narrative/`）

- `README.md`（完整技术报告）、`CORRECTIONS.md`（96 处 OCR 修订清单）、`pairing.json`（146 关 PC↔Xbox 配对）
- `stage_texts_final.json`（146 关简体文本）、`moushouden/stage_texts_36.json`（36 关重译文本）
- `moushouden/ocr_jp.txt`（36 页日文原稿 OCR）、`ocr_finalized.json` / `qa_flags.txt`（146 关 OCR 与质检）
- `v4/build_v4_report.json`（182 关归档构建与回读校验）、`test_screens/v4_evidence/`（实机截图）

### 工作区 QA 报告（`analysis/xbox_writeback/`）"""
    assert old_wb in readme
    readme = readme.replace(old_wb, new_wb, 1)

    old9 = "- **v3（本版）**：新增 2,199 条 XEX 文本（技能/武器效果说明、佣兵演武、无限城、大富翁/双六、收尾清理与补漏）；949 条读音转赫本式罗马音；保留共享槽位与零填充安全边界；建立 v2 回退基线并通过 XEX 差异安全审计与最终版实机回归。"
    new9 = old9.replace("- **v3（本版）**：", "- **v3**：") + "\n- **v4（本版）**：补全全部 182 个关卡典故预渲染文字页的简体中文化（146 关 PC 官方文案 OCR→简体并重渲染；36 关猛将传新增武将日文原页 OCR→重译→重渲染）；BNS 追加 182 条 raw payload 重新编码；标题美术字等其余预渲染图像/影片未改；建立 v3、v4 整游戏基线并通过 Xenia 实机回归（真田幸村/上杉谦信/柴田胜家第一话）。"
    assert old9 in readme
    readme = readme.replace(old9, new9, 1)
    (DIST / "README.md").write_text(readme, encoding="utf-8")
    print("README v4 written", len(readme))

    # ---- baseline PATCH docs ----
    shutil.copyfile(DIST / "README.md", V4B / "PATCH_README_v4.md")
    shutil.copyfile(DIST / "delivery_manifest.json", V4B / "PATCH_MANIFEST_v4.json")
    shutil.copyfile(DIST / "SHA256SUMS.txt", V4B / "PATCH_SHA256SUMS_v4.txt")
    print("baseline PATCH docs copied")


if __name__ == "__main__":
    main()
