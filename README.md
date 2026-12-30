# 《战国无双2 with 猛将传》Xbox 360 简体中文汉化项目

目标：为 Xbox 360 日版《戦国無双2 with 猛将伝》（Sengoku Musou 2 with Moushouden）制作简体中文补丁。翻译以官方 PC 繁体中文版（仅该版本）为主要参考：能够逐条确认对应的文本复用并转简体，PC 无对应或需调整的按 Xbox 360 日文源文重译。图片、标题美术字与影片按约定范围处理。

> **当前版本：v4（2026-12-30）**
>
> - **v4 正式交付**：补全全部 **182 个关卡典故（章节开场滚动文字）正文预渲染页**的简体中文化：
>   - **146 关**（24 名本传角色）：PC 官方繁体中文文字页 OCR → 人工核图/规则修订 96 处 → 转简体并按 v3 术语统一 → 同版式重渲染；
>   - **36 关**（猛将传新增 6 名武将 × 6 话：前田利家、长宗我部元亲、伽罗奢、今川义元、佐佐木小次郎、柴田胜家）：PC 无对应文案；PS3 汉化版同位置文字页为 4×4 粗网点渲染，实测无法可靠 OCR/人眼辨识，改为 **Xbox 日文原页 OCR（406 行）→ 重译为简体**（按原页段/行结构）。
>   - 通过 append-only 方式向 BNS 追加 **182 条** raw payload：`LINKDATA_BNS.LNK` 2,144,147,456 → **3,570,841,600 B**，`LINKDATA_BNS.IDX` 53,584 B（大小不变）；`default.xex` 与 v3 相同。未改动条目 3,166 条的索引与原 LNK 前缀逐字节一致。
>   - Xenia canary 实机验证：真田幸村 第一话「長篠撤退戦」、上杉谦信 第一话「川中島の戦い」、柴田胜家 第一话「桶狭間の戦い」均正常显示简体正文与滚动。
>   - **v3 基线保持不变**；v4 另建完整整游戏基线。
> - **v3（2026-12-29）**：BNS 全量文本（25,628 行写回）、XEX 4,308 条内置文本（系统/读档/事典/技能/佣兵演武/无限城/大富翁等）、949 条纯假名读音改赫本式罗马音；字体自 v2 起统一为微软雅黑粗体。
> - **未处理**：通信对战相关文本、成就/奖杯、各关金色标题美术字、主菜单/任务标题/阵营横幅/界面标签等其它预渲染图像与影片中的日文；详见 v4 交付说明第七节。
> - **验证范围**：Xenia canary（`canary_experimental@451f91556 on Oct 24 2026`）；未在真实 Xbox 360 主机上测试。
>
> **补丁二进制与整游戏基线保留在作者本地**（游戏文件、截图等不上传）：
> - `dist/xbox360_cn_patch/`：v4 正式补丁三文件 + 说明/清单/哈希/截图；
> - `baselines/v4_full_game/`：v4 完整游戏文件夹（112 文件、7,919,301,944 B = 7.375 GiB，含全量 SHA256SUMS）；
> - 哈希见本仓库 [SHA256SUMS.txt](SHA256SUMS.txt)，v4 整游戏基线见 [baselines/v4_full_game/](baselines/v4_full_game/README.md)。

## 本仓库是什么

本仓库是汉化项目的**工程产物仓库**：文档、工具链、翻译底稿与映射、PC↔Xbox 对齐数据、OCR/质检数据、构建与验证报告。**本仓库不含任何游戏文件**：原始 ISO、解包游戏目录、BNS/XEX 补丁二进制、截图/影片/字体/贴图等素材均保留在作者本地。入库范围与排除清单见 [REPO-NOTES.md](REPO-NOTES.md)。

### 快速入口

- [v4 交付说明（范围、安装、校验、QA、已知限制）](dist/xbox360_cn_patch/README.md)
- 整游戏基线：[全部基线索引](baselines/README.md) · [v4](baselines/v4_full_game/README.md) · [v3](baselines/v3_full_game/README.md) · [v2 补丁基线](dist/xbox360_cn_patch_v2_baseline/README.md)
- 关卡典故预渲染页：[技术报告](analysis/prerender_probe/xbox_narrative/README.md) · [OCR 修订清单](analysis/prerender_probe/xbox_narrative/CORRECTIONS.md) · [摘要](NARRATIVE_PRERENDER_LOCALIZATION.md)
- 翻译与术语：[翻译指南](analysis/pc_xbox_alignment/TRANSLATION_GUIDE.md) · [术语评审](analysis/xbox_writeback/terminology_review.md) · [v3 收尾复核](analysis/xbox_writeback/v3_cleanup_final_review.txt)
- [PC 电影字幕核对](PC_MOVIE_SUBTITLE_VERIFICATION.md)
- [v3/v4 基线独立性核查](baselines/INDEPENDENCE_CHECK_v3_v4.md) · [仓库说明](REPO-NOTES.md) · [推送说明](GITHUB-PUSH.md)
- 实验记录：[146 关批量实验](experiments/xbox_narrative_batch/README.md) · [182 关 v4 实验副本](experiments/xbox_narrative_v4/README.md)

## v4 核心哈希（补丁与整游戏基线在作者本地）

| 文件 | 大小 | SHA-256 |
|---|---:|---|
| `default.xex`（v3 = v4，未改） | 5,595,136 | `54013de4b87a7e3ee4f0eda92b7c25835355694ab1846069b8011bcb6d4a2099` |
| `LINKDATA_BNS.IDX`（v4） | 53,584 | `24900b3bdb2d82ee870fde21e2ba30b993e78155e3e6dfb9edffdc65cbe3379e` |
| `LINKDATA_BNS.LNK`（v4） | 3,570,841,600 | `cc13a37f6e7cd6203a93cdf12a5e2b5c44d300a88742fc9f7a78c780811ba7be` |

- v4 整游戏基线：112 文件、7,919,301,944 B；逐文件与 `build/final_stage/game/` 一致，`SHA256SUMS.txt` 全量校验 0 不一致。
- v3 基线（只读保留）：`default.xex` 同 v4；IDX `a368c0ae…c145e`；LNK `6a338199…7cf42`（2,144,147,456 B）。
- 其余版本与原始文件哈希见 [SHA256SUMS.txt](SHA256SUMS.txt)。

## 仓库结构

```
.
├─ README.md                         本文件（项目总览）
├─ REPO-NOTES.md                     入库/排除清单、复现说明、统计
├─ GITHUB-PUSH.md                    本仓库推送与内容政策
├─ SHA256SUMS.txt                    本地交付与关键产物的 SHA-256 记录
├─ NARRATIVE_PRERENDER_LOCALIZATION.md   182 关典故页汉化摘要
├─ PC_MOVIE_SUBTITLE_VERIFICATION.md     PC 电影字幕来源/时间轴核对
├─ analysis/
│  ├─ pc_xbox_alignment/             PC↔Xbox 对齐、翻译计划、22 批翻译底稿、6,589 个翻译单元、最终主表
│  ├─ prerender_probe/               预渲染图像探测；xbox_narrative/ 为 182 关典故页完整流程
│  ├─ text_inventory/                BNS 解析库与文本盘点工具
│  ├─ xbox_writeback/                BNS/XEX/字体写回、校验、交付工具；XEX 翻译映射与质检数据
│  └─ reference_data/                文件名表、PC 官方文本查询记录
├─ baselines/                        回退基线说明、补丁清单与哈希（不含 game/ 游戏文件）
├─ dist/                             v4/v2 交付说明、清单与哈希（不含补丁二进制与截图）
├─ experiments/                      146 关与 182 关实验说明（不含实验游戏副本）
└─ tools/analysis-env.ps1            本地 Ghidra/REA/extract-xiso 环境变量脚本（工具本体不在仓库）
```

## 复现与依赖（概要）

- **必须自备**：合法取得的 Xbox 360 日版游戏提取目录（运行/重建用）；PC 官方繁体中文版（146 关文字来源）；第三方工具与库（Ghidra、REA、RapidOCR、Tesseract、OpenCC、fontTools、xex2、LZP2-tools 等，均不在仓库，详见 [REPO-NOTES.md](REPO-NOTES.md)）。
- **Python**：主流程 Python 3.12+（实际使用 3.15）；XEX 打包/校验需带 `xex2` 模块的 Python 3.12 环境。依赖 `numpy`、`Pillow`；渲染字体为系统 `msyhbd.ttc`（微软雅黑 Bold，不随仓库分发）。
- **文本线**：`analysis/text_inventory/` 解析游戏文本 → `analysis/pc_xbox_alignment/` 对齐/计划/翻译/校验 → `analysis/xbox_writeback/` 写回 BNS 与 XEX 并验证。翻译底稿、映射与最终主表已在仓库中。
- **典故页线**：`analysis/prerender_probe/xbox_narrative/`：版式测量 → 146 关 PC↔Xbox 配对 → OCR/修订 → 渲染 → 36 关猛将传提取/OCR/重译/渲染 → `build_v4.py` 合并 182 条 → Xenia 验证。详见[技术报告](analysis/prerender_probe/xbox_narrative/README.md)。
- 仓库中的脚本按原工作区结构保留相对路径（`analysis/…`、`build/…`、`experiments/…`、`sources/…`）；原始游戏数据、提取页图与实验副本未入库，需在本地按同名结构准备后方可重现。详细步骤与限制见 [REPO-NOTES.md](REPO-NOTES.md)。

## 使用方式（补丁不在本仓库）

1. 自备合法 Xbox 360 日版《戦国無双2 with 猛将伝》提取目录；
2. 在作者本地 `dist/xbox360_cn_patch/` 取得 v4 三文件，关闭模拟器后覆盖到提取目录同名位置（`default.xex`、`data/linkdata/LINKDATA_BNS.IDX`、`LINKDATA_BNS.LNK`）；
3. 三文件必须同为 v4；v4 的 `default.xex` 与 v3 相同，但不要与 v3/v2 的旧 BNS 混用；
4. 可用 Xenia 等模拟器加载。回退：v3 用 `baselines/v3_full_game/game/` 整套（本地），v2 用 `dist/xbox360_cn_patch_v2_baseline/` 三文件（本地）。完整安装/回退说明见 [v4 交付说明](dist/xbox360_cn_patch/README.md)。

## 版本历史

- **v1**：BNS 全量文本汉化（25,628 行）。
- **v2**：统一微软雅黑粗体（4,058 码位）；新增 2,109 条 XEX 文本（系统/读档/按键帮助/条件/称号/地点/图注/词条/武器/人名等）；实机验证系统、读档、事典与战斗演示。
- **v3（2026-12-29）**：新增 2,199 条 XEX 文本（技能/武器效果说明、佣兵演武、无限城、大富翁/双六、收尾清理与补漏）；949 条读音改赫本式罗马音；保留共享槽位与零填充安全边界；建立 v3 整游戏基线；XEX 差异安全审计与最终版实机回归。
- **v4（2026-12-30）**：补全 182 / 182 关典故正文预渲染页（146 关 PC 官方文案 + 36 关猛将传日文原页重译）；BNS 追加 182 条 raw payload；建立 v4 整游戏基线并完成 v3/v4 基线独立性核查；Xenia 实机回归。

## 版权与免责声明

- 本项目为非官方、非商业粉丝汉化与研究项目，与原作权利方 Koei Tecmo / ω-Force 无关联；游戏本体、商标、文本、图像、音乐及相关知识产权归其权利人所有。
- **本仓库不包含任何游戏文件**（ISO、游戏目录、补丁二进制、游戏文本原始转储、截图、影片、字体、贴图等）；请使用自备合法游戏副本。文中出现的本地路径（如 `C:\Users\…`、`C:\MYFILES\…`）为作者环境，仅作复现参考。
- 仓库中的译文、映射与脚本仅供学习交流，请勿用于商业用途；如权利人认为内容不当，请联系删除。
