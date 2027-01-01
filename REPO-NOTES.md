# 仓库内容说明（REPO NOTES）

本仓库是《战国无双2 with 猛将传》（Xbox 360 日版《戦国無双2 with 猛将伝》）非官方简体中文汉化项目的**工程产物仓库**：文档、工具链、翻译底稿/映射、PC↔Xbox 对齐数据、术语审计、OCR/质检数据、构建与验证报告。

> **状态（2027-01-02）：v5 正式版已完成（作者本地）；本仓库同步 v1→v5 全部可公开的工程产物，并包含 2027-01-02 工作区清理记录。**
>
> | 版本 | 形式 / 本地位置（均未上传） | 说明 |
> | --- | --- | --- |
> | **v5** | `dist/xbox360_cn_patch_v5/` 三文件补丁；`baselines/v5_full_game/game/` 整游戏基线（112 文件、7,927,692,600 B） | 最新正式版。在 v4 基础上只改 **18 条 XEX 术语**并改用 **等线常规体 21px 字库**；BNS 仅更新字库入口 17，正文/典故页不变 |
> | v4 | `dist/xbox360_cn_patch/` 三文件补丁；`baselines/v4_full_game/game/` 整游戏基线（112 文件、7,919,301,944 B） | 历史版本。补全 **182 个关卡典故正文预渲染页**；BNS 重新编码；`default.xex` 与 v3 相同 |
> | v3 | `baselines/v3_full_game/game/`（112 文件、6,492,607,800 B） | 纯文本汉化最终版；只读保留 |
> | v2 | `dist/xbox360_cn_patch_v2_baseline/`（三文件 + 说明） | 统一字体 + 2,109 条 XEX 文本；补丁基线 |
> | v1 | 仅历史记录（BNS 全量文本） | 已被 v2/v3 覆盖 |
>
> - 原始 Xbox 360 日版 ISO 未修改，SHA-256 `9bff55b4…d73f9`（7,835,492,352 B）；从 ISO 解包出的原始游戏目录 `sources/xbox360_jpn_extracted/` 原始三文件（`default.xex`、BNS IDX/LNK）未被补丁改写。
> - v5 验证：18 条 XEX 术语逐条静态校验；XEX basefile 相对 v4 仅 42 字节变化（全部在 18 个槽位内）；BNS 正文 25,628/25,628 行校验通过；等线 21px 下实际使用字符零越界；实机验证存储提示、读档、无限城菜单/委托/战斗 HUD/暂停界面，清理后从 v5 基线再次启动到开场影片。
> - v4 实机验证：Xenia canary 中 真田幸村 第一话、上杉谦信 第一话、柴田胜家 第一话 的典故页显示与滚动正常；v3/v4 基线独立性核查通过（`baselines/INDEPENDENCE_CHECK_v3_v4.md`）。
> - **2027-01-02 清理**：工作区删除 v4/v5 重复完整游戏副本、两个自建 7z 包与早期实验游戏数据；每个版本只保留 `baselines/` 下一份完整基线。当前 v5 Xenia 测试环境指向 v5 基线。详见 [WORKSPACE_CLEANUP_2027-01-02.md](WORKSPACE_CLEANUP_2027-01-02.md)。
> - 关键哈希见根目录 [SHA256SUMS.txt](SHA256SUMS.txt)；v5/v4/v3 全量文件哈希见对应 `baselines/*/SHA256SUMS.txt`。

## 已包含

### 1. 文档

- `README.md`（本仓库总览）、`REPO-NOTES.md`、`GITHUB-PUSH.md`、`SHA256SUMS.txt`、`WORKSPACE_CLEANUP_2027-01-02.md`（工作区清理记录）。
- v5 文档：
  - `dist/xbox360_cn_patch_v5/README.md`（v5 交付说明：18 条术语、等线 21px 字库、校验、安装、已知限制）、`delivery_manifest.json`、`SHA256SUMS.txt`；
  - `baselines/v5_full_game/` 的 README、`PATCH_README_v5.md`、`PATCH_MANIFEST_v5.json`、`PATCH_SHA256SUMS_v5.txt`、`SHA256SUMS.txt`；
  - `baselines/INDEPENDENCE_CHECK_v4_v5.md`（v4/v5 基线独立性核查及清理备注）；
  - `analysis/xbox_writeback/v5/README.md`（v5 构建、验证与实机记录）；
  - `analysis/term_audit/README.md`、`term_audit_report.md`、`term_glossary.json`、`V5_APPLIED.md`（本轮改动所依据的词表/审计与实际应用说明）。
- 历史交付与基线说明（镜像工作区原路径）：
  - `dist/xbox360_cn_patch/README.md`（v4 正式交付说明：范围/安装/校验/QA/已知限制；等同 `baselines/v4_full_game/PATCH_README_v4.md`）、`delivery_manifest.json`、`SHA256SUMS.txt`；
  - `dist/xbox360_cn_patch_v2_baseline/README.md`、`RESTORE_V2.md`、清单与哈希；
  - `baselines/README.md`、`INDEPENDENCE_CHECK_v3_v4.md`、`baselines/v3_full_game/` 与 `baselines/v4_full_game/` 的 README/补丁 README/清单/哈希（不含 `game/`）。
- 专题报告：
  - `analysis/prerender_probe/xbox_narrative/README.md`（182 关典故页完整技术报告）、`CORRECTIONS.md`（146 关 OCR 修订 96 处清单）；
  - `NARRATIVE_PRERENDER_LOCALIZATION.md`（摘要）、`PC_MOVIE_SUBTITLE_VERIFICATION.md`（PC 电影字幕来源/时间轴核对）；
  - `analysis/pc_xbox_alignment/TRANSLATION_GUIDE.md`、`analysis/text_inventory/README.md`；
  - `analysis/xbox_writeback/terminology_review.md`、`sysmes_extra_review_a.md`、`sysmes_extra_review_b.md`、`v3_cleanup_final_review.txt`、`v3_cleanup_audit.txt` 等评审记录；
  - `experiments/README.md`、`experiments/xbox_narrative_batch/README.md`、`experiments/xbox_narrative_v4/README.md`（实验目录已清理，仅保留说明）。

### 2. 工具链（全部为本项目自写脚本）

- `analysis/pc_xbox_alignment/`（5 个）：`build_alignment.py`、`build_final_plan.py`、`build_translation_jobs.py`、`finalize_plan.py`、`validate_translations.py`。
- `analysis/text_inventory/`：`build_inventory.py`、`smu2lib.py`（BNS 解析库等）。
- `analysis/xbox_writeback/`（16 个）：`text_codec.py`、`bns_patch.py`、`xbox_text_writer.py`、`apply_xex_strings.py`、`collect_xex_overlay.py`、`pack_xex.py`、`verify_xex_safety.py`、`build_final_font.py`、`test_font3.py`、`test_font22.py`、`make_delivery.py`、`verify_final_archive.py`，以及 v3 补漏/清理脚本（`add_v3_*`、`normalize_v3_terms.py`、`write_v3_misc_tr.py`）。
- `analysis/xbox_writeback/v5/`（8 个 v5 专用脚本）：`build_xex_overlay_v5.py`、`build_font_v5.py`、`apply_xex_strings_v5.py`、`pack_xex_v5.py`、`build_bns_v5.py`、`verify_bns_rows_v5.py`、`verify_v5.py`、`make_delivery_v5.py`；`text_codec.py` 已支持传入 v5 overlay 路径并校验码表一致。
- `analysis/term_audit/term_audit.py`：只读术语审计脚本（读现有对齐/词表/字库码表，输出分层候选报告）；`term_glossary.json` 为 18 个概念的基础词表。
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
- v5 术语与字库数据：
  - `analysis/xbox_writeback/v5/term_overrides_v5.json`（18 条改动的唯一来源：Tier、槽位、短名、证据）、`xex_term_changes_v5.csv`（改动清单）；
  - `analysis/xbox_writeback/v5/xex_overlay_translations_v5.json`（4,308 条最终文本）、`xex_overlay_report_v5.json`、`xex_string_apply_report_v5.json`；
  - `analysis/xbox_writeback/v5/final_font/char_code_map.json`、`font_stats.json`、`xex_stats.json`；
  - `analysis/xbox_writeback/v5/bns_font_patch_report_v5.json`、`final_archive_verify_v5.json`（25,628 行）、`verification_v5.json`（50 项静态检查）；
  - `analysis/term_audit/term_audit_report.{md,json}`、`term_audit_findings.csv`（30 条分层 findings）、`term_glossary.json`、`V5_APPLIED.md`。
- `analysis/prerender_probe/xbox_narrative/`：
  - `pairing.json`（146 关 PC↔Xbox 配对）、`layout_scan.json`、`stage_texts_final.json`（146 关简体文本）、`stage_2941_text.json`；
  - OCR 中间/QA：`ocr_finalized.json`（`rapid`/`tess`/`win` 三引擎对照与 final）、`ocr_compare.json`、`ocr_rapid_pages.json`、`ocr_rapid_pages2.json`、`ocr_lines_meta.json`、`ocr_mismatches.txt`、`ocr_tess.tsv`、`ocr_win.tsv`、`qa_flags.txt`、`ocr_pass2_diffs.txt`；
  - 猛将传 36 关：`moushouden/moushouden_layout.json`、`moushouden/ocr_jp.{json,txt}`（日文原页 OCR 406 行）、`moushouden/stage_texts_36.json`（简体重译 406 行 / 176 段）、`moushouden/render/render_report.json`；
  - 渲染/构建报告：`batch/batch_report.json`（146 关）、`render_batch/render_batch_report.json`、`render/render_report.json`、`prototype/prototype_report.json`、`v4/build_v4_report.json`、`v4/final_verify.json`、`v4/independence_check.json`。
- 其它：`analysis/reference_data/`（`SW2_BNS.ref`、`SW2_DNS.ref`、`pc_official_text_query.txt`）、`analysis/hashes-sha256-originals.txt`（原始 ISO/PC/Xbox 原始文件哈希）。

### 4. 校验与哈希

- 根目录 `SHA256SUMS.txt`：v5/v4/v3/v2 补丁三文件、v5/v4/v3 整游戏基线的关键哈希、v5 字库/覆盖层/basefile 哈希、历史实验副本记录（标注已于 2027-01-02 清理）、原始 ISO/原始游戏关键文件、PC 原始文件哈希。
- `baselines/v5_full_game/SHA256SUMS.txt`、`baselines/v4_full_game/SHA256SUMS.txt`、`baselines/v3_full_game/SHA256SUMS.txt`：各 112 个游戏文件的完整 SHA-256 清单（仅哈希记录，文件本体未入库）。
- `dist/xbox360_cn_patch_v5/SHA256SUMS.txt`、`dist/xbox360_cn_patch/SHA256SUMS.txt`、`dist/xbox360_cn_patch_v2_baseline/SHA256SUMS.txt`：各版本三文件哈希。
- 所有哈希均为 SHA-256 小写十六进制；本仓库中的 22 个原 UTF-16LE `.txt`（`analysis/hashes-sha256-originals.txt`、`analysis/reference_data/pc_official_text_query.txt` 与 `analysis/xbox_writeback/` 的审计记录）已转为 UTF-8，其它文本未改内容。

## 未包含（因体积 / 版权 / 隐私 / 环境原因，保留在作者本地）

| 内容 | 本地位置（示例） | 原因 |
| --- | --- | --- |
| 原始 ISO、提取的游戏目录 | 原始 ISO；`sources/xbox360_jpn_extracted/game/`（PC 试玩副本 `experiments/pc_playtest/` 已于 2027-01-02 清理） | 游戏文件、Volume 级体积、版权 |
| 可玩目录与完整基线 | 清理后完整游戏目录仅有 `baselines/v3_full_game/game/`、`baselines/v4_full_game/game/`、`baselines/v5_full_game/game/`（各 112 文件）以及原始 `sources/xbox360_jpn_extracted/game/`；`build/xenia_test/`、`build/xenia_v5_test/` 为本地 Xenia 测试环境。原 `build/final_stage/game/`、`build/v5_stage/game/`、`experiments/*/game/` 已清理 | 游戏文件、数 GB 级、版权 |
| 补丁二进制 | `dist/xbox360_cn_patch_v5/{default.xex,data/}`、`dist/xbox360_cn_patch/{default.xex,data/}`、`dist/xbox360_cn_patch_v2_baseline/{default.xex,data/}`、各基线 `game/default.xex` 与 BNS IDX/LNK、`analysis/xbox_writeback/v5/final_font/{*.bin,*.xex}`、`analysis/xbox_writeback/v5/bns/` | 游戏派生二进制；由游戏文件 + 本仓库脚本/数据在本地重建，哈希见 `SHA256SUMS.txt` |
| 截图、演示图、解码文字页/立绘/背景、渲染页、字体预览 | `dist/*/screenshots/`、`analysis/prerender_probe/**` 的 PNG/WebP（`pc_pages/`、`ocr_lines/`、`ocr_pages_full*/`、`render_batch/`、`moushouden/` 图片、`test_screens/`、`ps3_probe/`、`ps3_new/`、`preview/` 等）、`analysis/xbox_writeback/**/*.png`、`analysis/xbox_writeback/v5/final_font/*.png`、`final_font/*.bin|*.xex` | 游戏派生素材，版权 + 体积 |
| 原始文本 dump / 全量提取清单 | `analysis/text_inventory/output/`（原始 CSV/JSON 清单）、`analysis/samples/`、`analysis/xbox_writeback/*.tsv`（`xex_strings_cp932.tsv`、`xex_display_strings.tsv`、`pc_exe_strings_*.tsv`）、`analysis/prerender_probe/*.txt`（探测输出）、`analysis/iso_listing/`（extract-xiso 原始文件列表）、`analysis/xbox_writeback/test_font3_xenia_log_digest.txt` | 原始游戏文本大表/工具输出、版权/体积；翻译所需的工作数据已另行入库 |
| 运行日志、缓存、存档、模拟器配置 | `*.log`、`__pycache__/`、`*.pyc`、`*.pkl`、`build/xenia_test/`、`build/xenia_v5_test/`（本地 Xenia 配置/存档；原实验用 Xenia 已清理）、`analysis/prerender_probe/narrative_dump/`、`mem_textures*/`、`movies/`、`dictionary/` 等 | 隐私/环境/临时数据 |
| 第三方工具与库 | `tools/`（Ghidra 12.2、JDK 25、REA、RapidOCR 3.10.1 环境、Tesseract 5.4、uv、7zip、extract-xiso、unrar、下载缓存）、`analysis/vendor/`（OpenCC、fontTools）、`analysis/xbox_writeback/vendor/`（LZP2-tools、xex2 二进制模块）、`references/`（extract-xiso 源码、koei-linkdata-tools、Scarlet `G1TG.cs` 等） | 第三方版权/许可、二进制、体积；仅本地使用，未再分发 |
| 重复/较旧的中间文件 | `analysis/pc_xbox_alignment/final_build/xbox_rows_master.csv`（与 `xbox_rows_final_text.csv` 字节相同）、`xbox_rows_full.csv`（较旧副本）、`xbox_strings_to_translate_usable.csv`（与 `xbox_strings_to_translate.csv` 相同）、`analysis/prerender_probe/xbox_narrative/prototype/*.bin`、`render/page_2941_cn_bc3.pkl`、`analysis/xbox_writeback/default_basefile.bin`、`test_roundtrip.xex`、`final_font/*.bin` 等 | 冗余或可本地重建，减少仓库体积 |

说明：

- 文档中提及的 `screenshots/…`、`preview_contact.png`、`test_screens/…` 等图片路径均指作者本地文件，未随仓库分发；文字报告、数据与脚本不受影响。
- 文档/脚本中出现的 `C:\Users\…`、`C:\MYFILES\…`、`C:\Program Files\…` 等为作者本机环境路径，仅作复现参考，不含账号、密钥、邮箱、存档等隐私数据。
- 本仓库全部为文本文件（约 32.8 MiB，最大单文件约 9.1 MB），没有超 GitHub 限制的文件、没有二进制/图片/游戏素材。

## 2027-01-02 工作区清理

完整记录见根目录 [WORKSPACE_CLEANUP_2027-01-02.md](WORKSPACE_CLEANUP_2027-01-02.md)。摘要：

- 删除 v4 重复完整游戏副本 `build/final_stage/game/`、`experiments/xbox_narrative_v4/game/`，以及 v5 重复副本 `build/v5_stage/game/`（均与对应基线 112/112 文件 SHA-256 相同）；每个版本只保留 `baselines/` 下一份完整基线。
- 删除自建 7z 包 `baselines/v4_full_game.7z`、`build/v5_stage.7z`。
- 删除早期实验数据：`experiments/xbox_narrative_batch/game/`（146 关批量中间态）、`experiments/xbox_narrative_probe/`（单关原型 + 实验 Xenia）、`experiments/pc_playtest/`（PC 试玩副本）；`experiments/` 仅保留 README。
- 实际释放约 28.3 GB（可用空间 17.44 → 45.78 GB）；被删目录逻辑体积约 49.7 GiB，部分为与 `sources/` 共享的硬链接。
- 清理后：v3/v4/v5 基线全量校验通过（各 112/112），v4/v5 官方补丁与基线一致，原始 Xbox 源哈希不变；v5 静态验证 50/50、BNS 25,628 行通过；Xenia v5 配置已改指 v5 基线并实测可启动。
- 影响：旧实验游戏输入已删除，v4 中间重建脚本（`build_batch.py`、`build_v4.py` 等）如要重跑，需先重新生成中间输入；最终 v4/v5 基线与成果完整保留。

## 复现与构建

### 依赖

- **游戏数据（自备，合法副本）**：Xbox 360 日版游戏提取目录；PC 官方繁体中文版（146 关文字来源）；PS3 汉化版/原版（仅用于 36 关方案的可行性评估，最终未采用其文字页）。
- **Python**：主流程 Python 3.12+（作者用 3.15）；`numpy`、`Pillow`；`analysis/vendor/` 中的 OpenCC、fontTools（本地副本）；XEX 打包/校验需带 `xex2` 的 Python 3.12 与 `analysis/xbox_writeback/vendor`（本地）；BC3 编解码为自写 `bc3.py`。
- **OCR**：RapidOCR 3.10.1（PP-OCRv6，`tools/rapidocr_env`）、Tesseract 5.4（chi_tra/chi_sim/eng/jpn，`tools/tesseract/portable`）、Windows OCR（`winocr_batch.ps1`）。
- **写回/分析**：Xenia canary；Ghidra 12.2 + REA（`tools/analysis-env.ps1` 配置）；koei-linkdata-tools / Scarlet `G1TG.cs` 参考；7zip；`extract-xiso`；uv。
- **字体**：v4 典故页重渲染使用 `C:\Windows\Fonts\msyhbd.ttc`（微软雅黑 Bold）；v5 XEX 字库使用 `C:\Windows\Fonts\Deng.ttf`（DengXian Regular / 等线常规体，21px）。字体文件均不随仓库分发。

### 主要流程（脚本均在本仓库；原始数据与中间图片需本地准备）

0. **v5 增量（当前版本）**：`analysis/term_audit/term_audit.py` + `term_glossary.json` 生成只读审计报告 → `analysis/xbox_writeback/v5/build_xex_overlay_v5.py` 从 v4 overlay 应用 18 条 Tier A/C 覆盖 → `build_font_v5.py` 用等线 21px 重建字库（校验码表与 v4 一致）→ `apply_xex_strings_v5.py` → `pack_xex_v5.py` → `build_bns_v5.py` 仅替换 BNS 入口 17 → `verify_bns_rows_v5.py`、`verify_v5.py`、`make_delivery_v5.py`。清理后 `verify_v5.py` / `make_delivery_v5.py` 直接核对 `baselines/v5_full_game/`，不再依赖 `build/v5_stage/`。
1. **文本盘点与对齐**：`analysis/text_inventory/build_inventory.py`（生成原始文本清单，输出未入库）→ `analysis/pc_xbox_alignment/build_alignment.py` → `build_translation_jobs.py` → 翻译底稿（`translated/`）→ `finalize_plan.py` / `build_final_plan.py` → `validate_translations.py`。产物口径见 `final_build/master_summary.json`（29,158 行）。
2. **BNS 文本写回**：`analysis/xbox_writeback/xbox_text_writer.py`、`bns_patch.py`（append-only raw payload）、`text_codec.py`；v3 清理/补漏脚本 `add_v3_missed_jobs.py`、`add_v3_rest.py`、`normalize_v3_terms.py`、`write_v3_misc_tr.py`。
3. **XEX 文本写回**：`collect_xex_overlay.py` / `xex_*` 映射 → `apply_xex_strings.py` → `pack_xex.py` → `verify_xex_safety.py`；交付：`make_delivery.py`、`verify_final_archive.py`。字库构建见 `build_final_font.py`。
4. **典故页（182 关）**：`analysis/prerender_probe/xbox_narrative/`：
   - 版式/配对：`layout_scan.py` → `pairing.py`（146 关 PC↔Xbox，立绘 MSE=0.000）；
   - 146 关：`ocr_prep.py` → `ocr_tess.py` / `winocr_batch.ps1` / `ocr_rapid_all.py` → `ocr_rapid_pass2.py` → `ocr_finalize.py` → `ocr_correct.py` → `render_all.py` → `build_batch.py`；
   - 36 关猛将传：`xb_moushouden_extract.py` → `moushouden_ocr.py` → `moushouden_translate.py` → `moushouden_render.py`（PS3 评估见 `ps3_text_probe.py`，结论为网点页不可用）；
   - 合并 v4：`build_v4.py`（v3 base + 146 批量 payload + 36 新编码 → 182 条 append）→ Xenia 验证 → `update_delivery_v4.py`（交付文档/清单/截图/基线同步，截图仅本地）。
5. **验证**：v5 使用 `analysis/xbox_writeback/v5/verify_v5.py`、`verify_bns_rows_v5.py`、`verification_v5.json`、`final_archive_verify_v5.json`；v4 使用 `verify_final_archive.py`、`verify_xex_safety.py`、`v4/build_v4_report.json`、`v4/final_verify.json`、`baselines/INDEPENDENCE_CHECK_v3_v4.md`、各版本 `SHA256SUMS.txt`。

> 上述脚本的路径约定沿用原工作区（`analysis/…`、`build/…`、`experiments/…`、`sources/…`）。原始游戏目录、`build/*_stage/`、`experiments/*/game/`、派生图片等未入库，2027-01-02 清理后本地也不再保留这些中间副本；复现前需在本地准备/重建对应数据；脚本中的硬编码路径（如 `C:\MYFILES\…`、`C:\Users\…`）按本机环境调整。完整参数与阶段说明见各脚本头部注释、`dist/xbox360_cn_patch_v5/README.md`、`dist/xbox360_cn_patch/README.md`、`analysis/prerender_probe/xbox_narrative/README.md`。

## 校验与验证摘要（v5）

- **XEX**：`default.xex` 5,595,136 B；解包 basefile 相对 v4 仅 42 字节不同，全部在 18 个术语槽位内，槽位外 0 字节；18 条新字符串逐条解码正确；码表区间和字库描述符与 v4 相同；`xex2.verify` 与 basefile 回读通过。
- **字库**：DengXian Regular 21px；22×22 字格、46×46 网格；4,089 码位（与 v4 完全一致）；等线渲染 4,042 个 + 保留 47 个原符号；无 fallback；实际使用的 2,853 个有墨迹字符全部在字格内（v4 有 2,532 个使用中字符越界）；10 个当前未使用的旧字符有 ≤1px 越界并已记录在 `font_stats.json`。
- **BNS**：仅入口 17 变化；LNK 3,570,841,600 → 3,579,232,256 B；v4 LNK 前缀逐字节一致；`final_archive_verify_v5.json` 25,628/25,628 行通过、0 失败；`verification_v5.json` 50/50 项通过。
- **清理后复核**：v3/v4/v5 基线各 112/112 通过；v4/v5 补丁与对应基线一致；原始 Xbox 源哈希不变；清理后用 Xenia 从 `baselines/v5_full_game/game/default.xex` 启动到开场影片。
- 未在真实 Xbox 360 主机上测试；18 条术语改动均通过静态逐条校验，但实机画面未逐一遇到全部术语。

## 校验与验证摘要（v4 历史）

- 182 条写入后回读 payload 全部一致（bad=0）；3,166 条未改动条目的索引一致；原 LNK 前缀逐字节一致。
- 总扇区 1,046,947 → 1,743,575；`LINKDATA_BNS.LNK` 3,570,841,600 B；`default.xex` 未改。
- 36 页新编码 PSNR：R min 38.53 / 中位 40.15 dB，A min 49.1 / 中位 50.6 dB；146 页此前报告 RGB 中位 39.88 dB、alpha 中位 50.03 dB。
- v4 整游戏基线 112 文件逐个 SHA-256 校验通过；清理前与 `build/final_stage/game/` 完全一致（该重复副本已于 2027-01-02 清理）；v3 基线 112 文件校验通过（未被 v4 改动）；dist 三文件哈希通过；v4 与 v3 基线无软链接/硬链接、互不共享（见独立性核查）。
- 实机：Xenia canary 中 真田幸村 第一话（XB2941）、上杉谦信 第一话（XB2965，146 关批量验证，v4 含同一 payload）、柴田胜家 第一话（XB3117，猛将传新增）显示简体正文与滚动正常。未在真实 Xbox 360 上测试。

## 目录统计

- 收录：**307 个文本文件，约 34.35 MB（32.76 MiB）**（v5 更新后）；最大文件 `analysis/pc_xbox_alignment/final_build/xbox_rows_final_text.csv`（9,105,096 B）。
- 全部为本项目文档/脚本/翻译与 QA 数据；无图片、无音频/视频、无游戏二进制、无第三方工具。
- 22 个原 UTF-16LE 文本已无损转为 UTF-8（`.txt`），其余文件按原样收录；`.gitignore` 已列出上述排除项，供后续更新时自动过滤。

## 说明

- 本项目为非官方、非商业粉丝汉化项目，仅供学习交流；游戏本体及相关素材版权归 Koei Tecmo / ω-Force 等权利人所有，本仓库不包含任何游戏文件。
- 译文、映射数据与脚本请勿用于商业用途；如权利人提出异议，将删除相关内容。
- 详细免责声明见 [README.md](README.md)。
