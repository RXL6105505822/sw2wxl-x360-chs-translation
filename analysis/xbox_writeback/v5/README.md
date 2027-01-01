# v5 构建与验证记录（2027-01-01）

本目录保存 v5 的**构建脚本、覆盖层、字库、BNS 补丁、验证报告与实机截图**。v5 以冻结的 v4 为基线，仅应用术语审计的 Tier A 16 条 + Tier C 2 条，并把字库从 Microsoft YaHei Bold 22px 改为 DengXian Regular 21px。**不修改** v4 补丁/基线、原始 Xbox 源目录、BNS 正文与 v4 典故页。

## 1. 结果摘要

| 项目 | 值 |
|---|---|
| 版本 | v5（基线 v4） |
| XEX 字符串 | 4,308 条；本轮改 18 条（Tier A 16 + Tier C 2） |
| 字体 | DengXian Regular（等线）21px |
| 字格 | 22×22；46×46；2 页；4,089 码位；容量 4,232；剩余 143 |
| 实际使用字符越界 | 0（2,853 个实际由等线渲染的活跃字符） |
| 未使用旧字符越界 | 10 个（≤1px；均不在补丁文本中） |
| XEX basefile 相对 v4 | 42 字节变化，全部在 18 个术语槽位内 |
| BNS 相对 v4 | 仅入口 17（字库）变化；LNK 追加 8,390,656 字节 |
| BNS 文本行校验 | 25,628 / 25,628，0 失败 |
| 静态检查 | 50 项，全部通过（`verification_v5.json`） |
| 实机 | Xenia canary：存储提示、读档、无限城菜单/委托/战斗/暂停界面正常 |

v5 交付：`dist/xbox360_cn_patch_v5/`；v5 可玩/完整副本：`baselines/v5_full_game/game/`（清理后唯一完整副本；112 文件、7,927,692,600 字节；全量 `SHA256SUMS.txt` 哈希 `ca62791873f09a2e23174a67ea1048c4881071d5ecd3b49d5cce3a8a2fa7bb86`）。2027-01-02 清理时已删除逐字节相同的 `build/v5_stage/game/` 副本。

## 2. 文件清单

| 路径 | 说明 |
|---|---|
| `term_overrides_v5.json` | 18 条改动的唯一来源（Tier、短名、完整写法、槽位证据） |
| `build_xex_overlay_v5.py` | 从 v4 overlay 生成 v5 overlay；校验 18 条且无其他变化 |
| `xex_overlay_translations_v5.json` / `xex_overlay_report_v5.json` | v5 XEX 4,308 条最终文本与报告 |
| `xex_term_changes_v5.csv` | 18 条改动机器可读清单 |
| `build_font_v5.py` | 等线 21px 字库与 basefile 构建；生成字体与裁切审计 |
| `final_font/entry17_font_v5.bin` | 新字库（BNS 入口 17 的 payload，0x800030 字节） |
| `final_font/basefile_cn.bin` | 含新码表/描述符、未写入字符串的 basefile |
| `final_font/basefile_cn_full.bin` | 写入 v5 字符串后的 basefile |
| `final_font/default_cn.xex` | v5 XEX |
| `final_font/font_stats.json` / `xex_stats.json` | 字库与 XEX 构建统计 |
| `final_font/font_sample_preview.png` / `font_atlas_preview.png` | 字库预览 |
| `apply_xex_strings_v5.py` | 把 v5 字符串写入 v5 basefile |
| `xex_string_apply_report_v5.json` | 字符串写回报告 |
| `pack_xex_v5.py` | 从原始 XEX 重打包 v5 XEX |
| `build_bns_v5.py` | 从 v4 BNS 生成 v5 BNS（仅追加新字库入口 17） |
| `bns/LINKDATA_BNS.{IDX,LNK}` | v5 BNS 输出 |
| `bns_font_patch_report_v5.json` | BNS 字库替换报告 |
| `verify_bns_rows_v5.py` / `final_archive_verify_v5.json` | 25,628 行独立校验 |
| `verify_v5.py` / `verification_v5.json` | 50 项端到端静态校验 |
| `screenshots/` | v5 Xenia 实机截图与 v4/v5 对照 |
| `make_delivery_v5.py` | 组装 v5 交付目录、基线文档与 SHA256 清单 |

## 3. 为什么字体选 DengXian Regular 21px

按实际使用字符统计（44×44 大画布检测，判断是否有墨迹越出 22×22 字格）：

| 版本 | 字体/字号 | 实际由该字体渲染的活跃字符 | 越界字符 | 其中下沿越界 |
|---|---|---:|---:|---:|
| v4 | Microsoft YaHei Bold 22px | 2,872 | 2,532 | 2,531 |
| v5 | DengXian Regular 21px | 2,853（另有 1 个全角空格无墨迹） | **0** | **0** |

- v4 的告警与用户反馈一致：大量字形下沿越界，视觉上较粗、较大。
- DengXian 在 22px 时，当前使用字符中有 85 个字形会向上越界 1px；改用 21px 后实际使用字符零越界。因此选 **21px**（不是 22px）。
- 在实际使用字符之外，全字库中仍有 10 个**当前未使用**的旧字符（`￣ ｜ ‰ ｇ ｊ ｐ ｑ ｙ ず 覧`）有 ≤1px 越界；它们不出现在 BNS/XEX 补丁文本中，保留原样不影响现有汉化。此事实记录在 `font_stats.json`，未隐藏。
- 字重方面，等线常规体明显比雅黑粗体细。按全字库主字形粗略统计（alpha > 8 的像素均值），v4 约 313.8、v5 约 186.3，约减少四成；这是辅助指标，实际观感以截图为准。

## 4. 关键安全设计

1. **不覆盖 v4**：所有 v5 输出都在本目录、`dist/xbox360_cn_patch_v5/`、`build/xenia_v5_test/`、`baselines/v5_full_game/`。清理后 `baselines/v5_full_game/game/` 是唯一完整 v5 副本；原 `build/v5_stage/game/` 已删除。
2. **只改 18 个 XEX 槽位**：v5 overlay 从 v4 overlay 复制，脚本证明除 18 条外所有条目相等；`apply_xex_strings_v5.py` 仅在这些槽位内写字符串。解包 basefile 与 v4 只差 42 字节，全部在 18 个槽位内。
3. **BNS 正文不重编码**：v5 活跃字符集合减少了 4 个旧字（団/実/曽/歳）、没有新增字符，且它们都是原字库中已有的码位；`build_font_v5.py` 断言 v5 与 v4 的合并码表/char→code 映射完全相同，BNS 正文编码因此继续有效。
4. **BNS 追加式替换字库**：从 v4 基线 BNS 复制 LNK 并只在末尾追加新字库，IDX 仅入口 17 的扇区/大小/总数变化；v4 前缀逐字节一致，182 关典故页与全部文本 payload 不动。
5. **XEX 重打包的差异说明**：v5 XEX 由原始 XEX 重打包，压缩流整体重新生成，因此原始文件字节差异很大；真正的内容安全以解包 basefile 精确比对为准（42 字节，槽位外 0）。`xex2.verify` 与 basefile roundtrip 均通过。
6. **不碰源与 v4**：verify 脚本检查原始 Xbox `default.xex`/`LINKDATA_BNS.LNK` 哈希、v4 基线全量 `SHA256SUMS` 哈希、v4 三文件（基线/交付/可玩目录）哈希、v4 字库哈希均未变化。

## 5. 术语变更

Tier A（16 条）：

- 军势名（7）：`海賊→海盗`、`牢人衆→浪人众`、`反織田連合軍→反织田联合军`、`反石田連合軍→反石田联合军`、`織田連合軍→织田联合军`、`上杉連合軍→上杉联合军`、`連合軍→联合军`
- 通用名（1）：`隠密→细作`
- 日文新字体归一（8）：`親実→亲实`、`宗実→宗实`、`信実→信实`、`長実→长实`、`歳久→岁久`、`団右衛門→团右卫门`、`成実→成实`、`木曽→木曾`

Tier C（2 条，按短名）：

- `お館様`：`御馆样→主公`（PC/BNS 完整形式“主公大人”需 8B，槽位 6B）
- `隠密頭`：`隐密头→细作头`（PC/BNS 完整形式“细作头目”需 8B，槽位 6B）

未应用：Tier B（2）、Tier O（10，BNS）、Tier D（4 个概念）。证据见词表与审计报告。

## 6. 复现命令

在仓库根目录执行（需 Python 3.12+，含 `xex2`、`numpy`、`Pillow`；`fontTools`/`opencc` 从 `analysis/vendor` 导入，`xex2` 在 `analysis/xbox_writeback/vendor`）：

```powershell
$py = 'C:\path\to\python312\python.exe'
& $py analysis\xbox_writeback\v5\build_xex_overlay_v5.py
& $py analysis\xbox_writeback\v5\build_font_v5.py
& $py analysis\xbox_writeback\v5\apply_xex_strings_v5.py
& $py analysis\xbox_writeback\v5\pack_xex_v5.py
& $py analysis\xbox_writeback\v5\build_bns_v5.py
& $py analysis\xbox_writeback\v5\verify_bns_rows_v5.py
& $py analysis\xbox_writeback\v5\verify_v5.py
```

注意：

- `build_bns_v5.py` 以 `baselines/v4_full_game/game/data/linkdata/` 为只读输入；重新运行时会重建 `v5/bns/` 下两个文件（仅限本目录的 v5 输出）。
- `verify_v5.py` 现在直接核对分析目录产物与冻结的 `baselines/v5_full_game/game/`（清理后不再有 `build/v5_stage/`）。重建时应把新产物与冻结基线对照，而不是改写基线；如需发布新版本，应新建 v6 目录与基线。`make_delivery_v5.py` 同样只校验并更新 v5 交付文档/清单，不写基线游戏文件。
- `verify_bns_rows_v5.py` 依赖于 `final_font/entry17_font_v5.bin` 与 `v5/bns/`，应在 `build_bns_v5.py` 之后执行。

## 7. 实机验证

- 独立 Xenia 副本：`build/xenia_v5_test/`（由 `build/xenia_test/` 复制，清理后 `recent.toml` 指向 `baselines/v5_full_game/game/default.xex`）。
- 验证画面与截图见 `screenshots/`：
  - `v5_storage_prompt_dengxian21.png`
  - `v5_load_screen_dengxian21.png` / `v5_load_screen_dengxian21_1924w.png`
  - `compare_v4_v5_load_dialog.png`
  - `v5_infinite_castle_character_select.png`
  - `v5_infinite_castle_floor_select.png`
  - `v5_infinite_castle_mission_detail.png`
  - `v5_infinite_castle_mission_confirm.png`
  - `v5_infinite_castle_battle_hud.png`
  - `v5_infinite_castle_pause_menu.png`
- 测试过程：存储提示 → 读档（槽 1，32 名武将）→ 主菜单 → 无限城 → 角色选择（真田幸村）→ 1 阶 → “森兰丸之请求” → 战斗 → 暂停菜单。
- 2027-01-02 清理后，使用更新后的 `build/xenia_v5_test/` 直接从 `baselines/v5_full_game/game/default.xex` 启动并进入开场影片，确认 v5 基线可作为可玩目录运行。
- 18 条术语改动并未逐一在实机画面中遇到；它们由 XEX 字符串静态校验逐条确认。字体与 UI 在以上实际画面中验证。

## 8. 已知限制

- 未在真实 Xbox 360 硬件上测试。
- 等线 21px 下 10 个未使用的旧字符仍有 ≤1px 越界；实际使用字符零越界。
- 任何预渲染图像/影片/标题美术字仍为 v4 状态（本轮未触碰）。
- v5 的 XEX 通过重打包生成，压缩后文件字节与 v4 差异大是正常现象；内容级安全由 basefile 比对证明。
