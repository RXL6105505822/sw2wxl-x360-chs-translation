# 仓库内容说明（REPO NOTES）

本仓库是《战国无双2 with 猛将传》（Xbox 360 日版《戦国無双2 with 猛将伝》）非官方简体中文汉化项目的**工程产物仓库**：文档、工具链、翻译底稿/映射、PC↔Xbox 对齐数据、OCR/质检数据、构建与验证报告。

> **状态（2026-12-30）：v4 正式版已完成并发布（作者本地）；本仓库同步全部可公开的工程产物。**
>
> | 版本 | 形式 / 本地位置（均未上传） | 说明 |
> | --- | --- | --- |
> | **v4** | `dist/xbox360_cn_patch/` 三文件补丁；`baselines/v4_full_game/game/` 整游戏基线（112 文件、7,919,301,944 B） | 最新正式版。在 v3 基础上补全 **182 个关卡典故正文预渲染页**；BNS 重新编码；`default.xex` 与 v3 相同 |
> | v3 | `baselines/v3_full_game/game/`（112 文件、6,492,607,800 B） | 纯文本汉化最终版；只读保留 |
> | v2 | `dist/xbox360_cn_patch_v2_baseline/`（三文件 + 说明） | 统一字体 + 2,109 条 XEX 文本；补丁基线 |
> | v1 | 仅历史记录（BNS 全量文本） | 已被 v2/v3 覆盖 |
>
> - 原始 Xbox 360 日版 ISO 未修改，SHA-256 `9bff55b4…d73f9`（7,835,492,352 B）；从 ISO 解包出的原始游戏目录 `sources/xbox360_jpn_extracted/` 原始三文件（`default.xex`、BNS IDX/LNK）未被补丁改写。
> - v4 实机验证：Xenia canary 中 真田幸村 第一话、上杉谦信 第一话、柴田胜家 第一话 的典故页显示与滚动正常；v3/v4 基线独立性核查通过（`baselines/INDEPENDENCE_CHECK_v3_v4.md`）。
> - 关键哈希见根目录 [SHA256SUMS.txt](SHA256SUMS.txt)；v4 全量文件哈希见 `baselines/v4_full_game/SHA256SUMS.txt`。

## 已包含

### 1. 文档

- `README.md`（本仓库总览）、`REPO-NOTES.md`、`GITHUB-PUSH.md`、`SHA256SUMS.txt`。
- 交付与基线说明（镜像工作区原路径）：
  - `dist/xbox360_cn_patch/README.md`（v4 正式交付说明：范围/安装/校验/QA/已知限制；等同 `baselines/v4_full_game/PATCH_README_v4.md`）、`delivery_manifest.json`、`SHA256SUMS.txt`；
  - `dist/xbox360_cn_patch_v2_baseline/README.md`、`RESTORE_V2.md`、清单与哈希；
  - `baselines/README.md`、`INDEPENDENCE_CHECK_v3_v4.md`、`baselines/v3_full_game/` 与 `baselines/v4_full_game/` 的 README/补丁 README/清单/哈希（不含 `game/`）。
- 专题报告：
  - `analysis/prerender_probe/xbox_narrative/README.md`（182 关典故页完整技术报告）、`CORRECTIONS.md`（146 关 OCR 修订 96 处清单）；
  - `NARRATIVE_PRERENDER_LOCALIZATION.md`（摘要）、`PC_MOVIE_SUBTITLE_VERIFICATION.md`（PC 电影字幕来源/时间轴核对）；
  - `analysis/pc_xbox_alignment/TRANSLATION_GUIDE.md`、`analysis/text_inventory/README.md`；
  - `analysis/xbox_writeback/terminology_review.md`、`sysmes_extra_review_a.md`、`sysmes_extra_review_b.md`、`v3_cleanup_final_review.txt`、`v3_cleanup_audit.txt` 等评审记录；
  - `experiments/xbox_narrative_batch/README.md`、`experiments/xbox_narrative_v4/README.md`。

### 2. 工具链（全部为本项目自写脚本）

- `analysis/pc_xbox_alignment/`（5 个）：`build_alignment.py`、`build_final_plan.py`、`build_translation_jobs.py`、`finalize_plan.py`、`validate_translations.py`。
- `analysis/text_inventory/`：`build_inventory.py`、`smu2lib.py`（BNS 解析库等）。
- `analysis/xbox_writeback/`（16 个）：`text_codec.py`、`bns_patch.py`、`xbox_text_writer.py`、`apply_xex_strings.py`、`collect_xex_overlay.py`、`pack_xex.py`、`verify_xex_safety.py`、`build_final_font.py`、`test_font3.py`、`test_font22.py`、`make_delivery.py`、`verify_final_archive.py`，以及 v3 补漏/清理脚本（`add_v3_*`、`normalize_v3_terms.py`、`write_v3_misc_tr.py`）。
- `analysis/prerender_probe/`：`live_mem_monitor.py`、`dump_narrative_texture.py`。
- `analysis/prerender_probe/xbox_narrative/`（22 个 `.py` + 3 个 `.ps1`）：
  - BC3/配对/版式：`bc3.py`、`pairing.py`、`layout_scan.py`；
  - OCR 与质检：`ocr_prep.py`、`ocr_tess.py`、`ocr_rapid_all.py`、`ocr_rapid_pass2.py`、`ocr_finalize.py`、`ocr_compare.py`、`ocr_correct.py`、`winocr_batch.ps1`、`winocr_test.ps1`、`ocr_lang_check.ps1`；
  - 渲染/写回：`render_page.py`、`render_page_general.py`、`render_all.py`、`build_stage.py`、`build_batch.py`、`build_v4.py`、`update_delivery_v4.py`；
  - 猛将传 36 关与 PS3 评估：`xb_moushouden_extract.py`、`moushouden_ocr.py`、`moushouden_translate.py`、`moushouden_render.py`、`ps3_text_probe.py`。
- `analysis/pc_xbox_align_probe.py`；`tools/analysis-env.ps1`（本地 Ghidra/REA/extract-xiso 环境变量脚本）。

### 3. 翻译与对齐数据

- `analysis/pc_xbox_alignment/`：
  - 计划/对齐：`xbox_translation_plan.csv`（28,891 行初始计划）、`translation_units.csv`（6,589 个翻译单元）、`xbox_strings_to_translate.csv`（7,429 行待译）、`scenario_line_map.csv`、`scenario_containers.csv`、`caption_line_map.csv`、`scenario_unmatched_pc_lines.csv`；
  - 翻译底稿：`jobs/batch_01..22.json`（22 批任务）、`translated/batch_01..22.json`、`translated/translated_units.json`（6,589 条，含 `source_text` + `translation`）；另有 97 个补充单元（`final_build/supplemental_candidates.csv`），最终统计 6,686 个去重单元；
  - 最终主表与 QA：`final_build/xbox_rows_final_text.csv`（29,158 行，含原文、计划状态、PC 来源、译文、`final_text`、`writeback`）、`master_summary.json`、`final_plan_summary.json`、`caption_line_map_corrected.csv`、`post_qa_corrections_applied.csv`、`skipped_rows.csv`、`supplemental_candidates.csv`、`unmatched_pc_scenario_rows.csv`；
  - 参考：`style_reference.json`、`tag_glossary.csv`、`batch_manifest.json`、`alignment_stats.json`、`validation_report.json`。
- `analysis/xbox_writeback/`：
  - XEX 翻译映射：`xex_jobs_*.json`（v2/v3 任务，含 949 条读音任务等）、`xex_tr_*.json`、`xex_overlay_translations.json`（4,308 条最终显示文本映射）、`event_inline_slots.json`、`event_inline_over_len.json`；
  - 修订/质检：`final_corrections_*.csv`、`row_corrections_*.csv`、`event_script_exception_review.csv`、`shortening_candidates.csv`、`xex_overlay_report.json`、`xex_string_apply_report.json`、`text_writeback_report.json`、`xex_safety_verify.json`、`final_archive_verify.json`、`final_font/{char_code_map,font_stats,xex_stats}.json`；
  - 审计记录（原 UTF-16LE，仓库中已转 UTF-8）：`xex_remaining_list.txt`、`xex_raw_missed.txt`、`xex_true_missed.txt`、`xex_untranslated_ptr_scan*.txt` 等。
- `analysis/prerender_probe/xbox_narrative/`：
  - `pairing.json`（146 关 PC↔Xbox 配对）、`layout_scan.json`、`stage_texts_final.json`（146 关简体文本）、`stage_2941_text.json`；
  - OCR 中间/QA：`ocr_finalized.json`（`rapid`/`tess`/`win` 三引擎对照与 final）、`ocr_compare.json`、`ocr_rapid_pages.json`、`ocr_rapid_pages2.json`、`ocr_lines_meta.json`、`ocr_mismatches.txt`、`ocr_tess.tsv`、`ocr_win.tsv`、`qa_flags.txt`、`ocr_pass2_diffs.txt`；
  - 猛将传 36 关：`moushouden/moushouden_layout.json`、`moushouden/ocr_jp.{json,txt}`（日文原页 OCR 406 行）、`moushouden/stage_texts_36.json`（简体重译 406 行 / 176 段）、`moushouden/render/render_report.json`；
  - 渲染/构建报告：`batch/batch_report.json`（146 关）、`render_batch/render_batch_report.json`、`render/render_report.json`、`prototype/prototype_report.json`、`v4/build_v4_report.json`、`v4/final_verify.json`、`v4/independence_check.json`。
- 其它：`analysis/reference_data/`（`SW2_BNS.ref`、`SW2_DNS.ref`、`pc_official_text_query.txt`）、`analysis/hashes-sha256-originals.txt`（原始 ISO/PC/Xbox 原始文件哈希）。

### 4. 校验与哈希

- 根目录 `SHA256SUMS.txt`：v4/v3/v2 补丁三文件、v4/v3 整游戏基线的关键哈希、146 关批量实验与 v4 实验副本、原始 ISO/原始游戏关键文件、PC 原始文件哈希。
- `baselines/v4_full_game/SHA256SUMS.txt`、`baselines/v3_full_game/SHA256SUMS.txt`：112 个游戏文件的完整 SHA-256 清单（仅哈希记录，文件本体未入库）。
- `dist/xbox360_cn_patch/SHA256SUMS.txt`、`dist/xbox360_cn_patch_v2_baseline/SHA256SUMS.txt`：各版本三文件哈希。
- 所有哈希均为 SHA-256 小写十六进制；本仓库中的 22 个原 UTF-16LE `.txt`（`analysis/hashes-sha256-originals.txt`、`analysis/reference_data/pc_official_text_query.txt` 与 `analysis/xbox_writeback/` 的审计记录）已转为 UTF-8，其它文本未改内容。

## 未包含（因体积 / 版权 / 隐私 / 环境原因，保留在作者本地）

| 内容 | 本地位置（示例） | 原因 |
| --- | --- | --- |
| 原始 ISO、提取的游戏目录 | 原始 ISO；`sources/xbox360_jpn_extracted/game/`；`experiments/pc_playtest/`（PC 官方繁体中文版游戏副本） | 游戏文件、Volume 级体积、版权 |
| 可玩目录与实验游戏副本 | `build/final_stage/game/`、`build/xenia_test/`、`baselines/v3_full_game/game/`、`baselines/v4_full_game/game/`、`experiments/*/game/` | 游戏文件、数 GB 级、版权 |
| 补丁二进制 | `dist/xbox360_cn_patch/{default.xex,data/}`、`dist/xbox360_cn_patch_v2_baseline/{default.xex,data/}`、各基线 `game/default.xex` 与 BNS IDX/LNK | 游戏派生二进制；由游戏文件 + 本仓库脚本/数据在本地重建，哈希见 `SHA256SUMS.txt` |
| 截图、演示图、解码文字页/立绘/背景、渲染页、字体预览 | `dist/*/screenshots/`、`analysis/prerender_probe/**` 的 PNG/WebP（`pc_pages/`、`ocr_lines/`、`ocr_pages_full*/`、`render_batch/`、`moushouden/` 图片、`test_screens/`、`ps3_probe/`、`ps3_new/`、`preview/` 等）、`analysis/xbox_writeback/**/*.png`、`final_font/*.bin|*.xex` | 游戏派生素材，版权 + 体积 |
| 原始文本 dump / 全量提取清单 | `analysis/text_inventory/output/`（原始 CSV/JSON 清单）、`analysis/samples/`、`analysis/xbox_writeback/*.tsv`（`xex_strings_cp932.tsv`、`xex_display_strings.tsv`、`pc_exe_strings_*.tsv`）、`analysis/prerender_probe/*.txt`（探测输出）、`analysis/iso_listing/`（extract-xiso 原始文件列表）、`analysis/xbox_writeback/test_font3_xenia_log_digest.txt` | 原始游戏文本大表/工具输出、版权/体积；翻译所需的工作数据已另行入库 |
| 运行日志、缓存、存档、模拟器配置 | `*.log`、`__pycache__/`、`*.pyc`、`*.pkl`、`experiments/xbox_narrative_probe/xenia/`（Xenia 配置/存档）、`build/xenia_test/`、`analysis/prerender_probe/narrative_dump/`、`mem_textures*/`、`movies/`、`dictionary/` 等 | 隐私/环境/临时数据 |
| 第三方工具与库 | `tools/`（Ghidra 12.2、JDK 25、REA、RapidOCR 3.10.1 环境、Tesseract 5.4、uv、7zip、extract-xiso、unrar、下载缓存）、`analysis/vendor/`（OpenCC、fontTools）、`analysis/xbox_writeback/vendor/`（LZP2-tools、xex2 二进制模块）、`references/`（extract-xiso 源码、koei-linkdata-tools、Scarlet `G1TG.cs` 等） | 第三方版权/许可、二进制、体积；仅本地使用，未再分发 |
| 重复/较旧的中间文件 | `analysis/pc_xbox_alignment/final_build/xbox_rows_master.csv`（与 `xbox_rows_final_text.csv` 字节相同）、`xbox_rows_full.csv`（较旧副本）、`xbox_strings_to_translate_usable.csv`（与 `xbox_strings_to_translate.csv` 相同）、`analysis/prerender_probe/xbox_narrative/prototype/*.bin`、`render/page_2941_cn_bc3.pkl`、`analysis/xbox_writeback/default_basefile.bin`、`test_roundtrip.xex`、`final_font/*.bin` 等 | 冗余或可本地重建，减少仓库体积 |

说明：

- 文档中提及的 `screenshots/…`、`preview_contact.png`、`test_screens/…` 等图片路径均指作者本地文件，未随仓库分发；文字报告、数据与脚本不受影响。
- 文档/脚本中出现的 `C:\Users\…`、`C:\MYFILES\…`、`C:\Program Files\…` 等为作者本机环境路径，仅作复现参考，不含账号、密钥、邮箱、存档等隐私数据。
- 本仓库全部为文本文件（约 32 MiB，最大单文件约 9.1 MB），没有超 GitHub 限制的文件、没有二进制/图片/游戏素材。

## 复现与构建

### 依赖

- **游戏数据（自备，合法副本）**：Xbox 360 日版游戏提取目录；PC 官方繁体中文版（146 关文字来源）；PS3 汉化版/原版（仅用于 36 关方案的可行性评估，最终未采用其文字页）。
- **Python**：主流程 Python 3.12+（作者用 3.15）；`numpy`、`Pillow`；`analysis/vendor/` 中的 OpenCC、fontTools（本地副本）；XEX 打包/校验需带 `xex2` 的 Python 3.12 与 `analysis/xbox_writeback/vendor`（本地）；BC3 编解码为自写 `bc3.py`。
- **OCR**：RapidOCR 3.10.1（PP-OCRv6，`tools/rapidocr_env`）、Tesseract 5.4（chi_tra/chi_sim/eng/jpn，`tools/tesseract/portable`）、Windows OCR（`winocr_batch.ps1`）。
- **写回/分析**：Xenia canary；Ghidra 12.2 + REA（`tools/analysis-env.ps1` 配置）；koei-linkdata-tools / Scarlet `G1TG.cs` 参考；7zip；`extract-xiso`；uv。
- **字体**：`C:\Windows\Fonts\msyhbd.ttc`（微软雅黑 Bold，用于典故页重渲染，不随仓库分发）。

### 主要流程（脚本均在本仓库；原始数据与中间图片需本地准备）

1. **文本盘点与对齐**：`analysis/text_inventory/build_inventory.py`（生成原始文本清单，输出未入库）→ `analysis/pc_xbox_alignment/build_alignment.py` → `build_translation_jobs.py` → 翻译底稿（`translated/`）→ `finalize_plan.py` / `build_final_plan.py` → `validate_translations.py`。产物口径见 `final_build/master_summary.json`（29,158 行）。
2. **BNS 文本写回**：`analysis/xbox_writeback/xbox_text_writer.py`、`bns_patch.py`（append-only raw payload）、`text_codec.py`；v3 清理/补漏脚本 `add_v3_missed_jobs.py`、`add_v3_rest.py`、`normalize_v3_terms.py`、`write_v3_misc_tr.py`。
3. **XEX 文本写回**：`collect_xex_overlay.py` / `xex_*` 映射 → `apply_xex_strings.py` → `pack_xex.py` → `verify_xex_safety.py`；交付：`make_delivery.py`、`verify_final_archive.py`。字库构建见 `build_final_font.py`。
4. **典故页（182 关）**：`analysis/prerender_probe/xbox_narrative/`：
   - 版式/配对：`layout_scan.py` → `pairing.py`（146 关 PC↔Xbox，立绘 MSE=0.000）；
   - 146 关：`ocr_prep.py` → `ocr_tess.py` / `winocr_batch.ps1` / `ocr_rapid_all.py` → `ocr_rapid_pass2.py` → `ocr_finalize.py` → `ocr_correct.py` → `render_all.py` → `build_batch.py`；
   - 36 关猛将传：`xb_moushouden_extract.py` → `moushouden_ocr.py` → `moushouden_translate.py` → `moushouden_render.py`（PS3 评估见 `ps3_text_probe.py`，结论为网点页不可用）；
   - 合并 v4：`build_v4.py`（v3 base + 146 批量 payload + 36 新编码 → 182 条 append）→ Xenia 验证 → `update_delivery_v4.py`（交付文档/清单/截图/基线同步，截图仅本地）。
5. **验证**：`verify_final_archive.py`、`verify_xex_safety.py`、`v4/build_v4_report.json`、`v4/final_verify.json`、`baselines/INDEPENDENCE_CHECK_v3_v4.md`、各版本 `SHA256SUMS.txt`。

> 上述脚本的路径约定沿用原工作区（`analysis/…`、`build/…`、`experiments/…`、`sources/…`）。由于原始游戏目录、`build/`、`experiments/*/game/`、派生图片等未入库，复现前需在本地准备对应数据；脚本中的硬编码路径（如 `C:\MYFILES\…`、`C:\Users\…`）按本机环境调整。完整参数与阶段说明见各脚本头部注释、`dist/xbox360_cn_patch/README.md`、`analysis/prerender_probe/xbox_narrative/README.md`。

## 校验与验证摘要（v4）

- 182 条写入后回读 payload 全部一致（bad=0）；3,166 条未改动条目的索引一致；原 LNK 前缀逐字节一致。
- 总扇区 1,046,947 → 1,743,575；`LINKDATA_BNS.LNK` 3,570,841,600 B；`default.xex` 未改。
- 36 页新编码 PSNR：R min 38.53 / 中位 40.15 dB，A min 49.1 / 中位 50.6 dB；146 页此前报告 RGB 中位 39.88 dB、alpha 中位 50.03 dB。
- v4 整游戏基线 112 文件逐个 SHA-256 校验通过，且与 `build/final_stage/game/` 完全一致；v3 基线 112 文件校验通过（未被 v4 改动）；dist 三文件哈希通过；v4 与 v3 基线无软链接/硬链接、互不共享（见独立性核查）。
- 实机：Xenia canary 中 真田幸村 第一话（XB2941）、上杉谦信 第一话（XB2965，146 关批量验证，v4 含同一 payload）、柴田胜家 第一话（XB3117，猛将传新增）显示简体正文与滚动正常。未在真实 Xbox 360 上测试。

## 目录统计

- 收录：**269 个文本文件、33,499,005 B（31.95 MiB）**；最大文件 `analysis/pc_xbox_alignment/final_build/xbox_rows_final_text.csv`（9,105,096 B）。
- 全部为本项目文档/脚本/翻译与 QA 数据；无图片、无音频/视频、无游戏二进制、无第三方工具。
- 22 个原 UTF-16LE 文本已无损转为 UTF-8（`.txt`），其余文件按原样收录；`.gitignore` 已列出上述排除项，供后续更新时自动过滤。

## 说明

- 本项目为非官方、非商业粉丝汉化项目，仅供学习交流；游戏本体及相关素材版权归 Koei Tecmo / ω-Force 等权利人所有，本仓库不包含任何游戏文件。
- 译文、映射数据与脚本请勿用于商业用途；如权利人提出异议，将删除相关内容。
- 详细免责声明见 [README.md](README.md)。
