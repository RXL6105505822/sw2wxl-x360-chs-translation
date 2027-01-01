# 《战国无双2 with 猛将传》Xbox 360 简体中文汉化项目

目标：为 Xbox 360 日版《戦国無双2 with 猛将伝》（Sengoku Musou 2 with Moushouden）制作简体中文补丁。翻译以官方 PC 繁体中文版（仅该版本）为主要参考：能够逐条确认对应的文本复用并转简体，PC 无对应或需调整的按 Xbox 360 日文源文重译。图片、标题美术字与影片按约定范围处理。

> **当前版本：v5（2027-01-01）**
>
> - **v5 的改动只有两类**：
>   - **术语对齐 18 条 XEX 字符串**：Tier A 16 条（`海盗`、`浪人众`、`反织田联合军`、`反石田联合军`、`织田联合军`、`上杉联合军`、`联合军`、`细作`、`亲实`、`宗实`、`信实`、`长实`、`岁久`、`团右卫门`、`成实`、`木曾`）+ Tier C 2 条采用槽位短名（`お館様→主公`、`隠密頭→细作头`）。
>   - **字库由 Microsoft YaHei Bold 22px 改为 DengXian Regular 21px（等线常规体）**：实际使用字符全部落在 22×22 字格内（v4 有 2,532 个使用中字符越界，主要为下沿裁切）；笔画更细、字号略小；字库码表仍为 4,089 码位，与 v4 完全一致。
> - **v5 未改动**：BNS 正文、词典、182 关典故页、Tier B/O/D；v5 的 BNS 仅追加新字库入口 17，XEX 重打包后 basefile 仅 42 字节变化且全部位于 18 个术语槽位内。
> - **v4 已有内容继续保留**：182 个关卡典故正文预渲染页（146 关 PC 官方文案 OCR 转写 + 36 关猛将传日文原页 OCR 重译）、BNS 全量文本（25,628 行）、XEX 4,308 条内置文本、949 条读音罗马音。
> - **未处理**：通信对战相关文本、成就/奖杯、各关金色标题美术字、主菜单/任务标题/阵营横幅/界面标签等其它预渲染图像与影片中的日文；详见 v5 交付说明与已知限制。
> - **验证范围**：Xenia canary（`canary_experimental@451f91556 on Oct 24 2026`）验证存储提示、读档、无限城菜单/委托/战斗 HUD/暂停界面；清理后再次从 v5 基线启动到开场影片。18 条术语逐条静态校验，未逐一在实机画面中遇到；未在真实 Xbox 360 主机上测试。
> - **2027-01-02 工作区清理**：已删除 v4/v5 的重复完整游戏副本、两个自建 7z 包和早期实验游戏副本；每个版本只保留 `baselines/` 下一份完整基线。详见 [WORKSPACE_CLEANUP_2027-01-02.md](WORKSPACE_CLEANUP_2027-01-02.md)。
>
> **补丁二进制与整游戏基线保留在作者本地**（游戏文件、截图等不上传）：
> - `dist/xbox360_cn_patch_v5/`：v5 正式补丁三文件 + 说明/清单/哈希/截图；
> - `baselines/v5_full_game/`：v5 完整游戏文件夹（112 文件、7,927,692,600 B = 7.383 GiB，含全量 SHA256SUMS）；清理后是唯一完整 v5 副本；
> - v4 补丁、v4/v3/v2 基线仍完整保留在本地；哈希见本仓库 [SHA256SUMS.txt](SHA256SUMS.txt)。

## 本仓库是什么

本仓库是汉化项目的**工程产物仓库**：文档、工具链、翻译底稿与映射、PC↔Xbox 对齐数据、术语审计、OCR/质检数据、构建与验证报告。**本仓库不含任何游戏文件**：原始 ISO、解包游戏目录、BNS/XEX 补丁二进制、截图/影片/字体/贴图等素材均保留在作者本地。入库范围与排除清单见 [REPO-NOTES.md](REPO-NOTES.md)。

### 快速入口

- **v5**：[交付说明（范围、安装、校验、QA）](dist/xbox360_cn_patch_v5/README.md) · [v5 整游戏基线](baselines/v5_full_game/README.md) · [v5 构建与验证记录](analysis/xbox_writeback/v5/README.md) · [全部基线索引](baselines/README.md)
- **术语治理**：[术语审计主报告](analysis/term_audit/term_audit_report.md) · [词表](analysis/term_audit/term_glossary.json) · [v5 实际应用情况](analysis/term_audit/V5_APPLIED.md) · [18 条改动清单](analysis/xbox_writeback/v5/xex_term_changes_v5.csv)
- **清理记录**：[2027-01-02 工作区清理](WORKSPACE_CLEANUP_2027-01-02.md)
- **历史版本**：[v4 交付说明](dist/xbox360_cn_patch/README.md) · [v4 整游戏基线](baselines/v4_full_game/README.md) · [v3 基线](baselines/v3_full_game/README.md) · [v2 补丁基线](dist/xbox360_cn_patch_v2_baseline/README.md)
- **v4 内容**：[182 关典故页技术报告](analysis/prerender_probe/xbox_narrative/README.md) · [OCR 修订清单](analysis/prerender_probe/xbox_narrative/CORRECTIONS.md) · [摘要](NARRATIVE_PRERENDER_LOCALIZATION.md)
- **其他**：[翻译指南](analysis/pc_xbox_alignment/TRANSLATION_GUIDE.md) · [PC 电影字幕核对](PC_MOVIE_SUBTITLE_VERIFICATION.md) · [仓库说明](REPO-NOTES.md) · [推送说明](GITHUB-PUSH.md) · [独立性核查](baselines/INDEPENDENCE_CHECK_v4_v5.md)

## v5 核心哈希（补丁与整游戏基线在作者本地）

| 文件 | 大小 | SHA-256 |
|---|---:|---|
| `default.xex`（v5） | 5,595,136 | `e09ec26cedf66a8186c436d4fcb4c197330cea5aa9bb96552c454b5773e8df33` |
| `LINKDATA_BNS.IDX`（v5） | 53,584 | `c9b1896c7f689485d27874fe666be97b298d8e7e0f8cd1258d30ffa076dad0db` |
| `LINKDATA_BNS.LNK`（v5） | 3,579,232,256 | `384c2ea7e3a639f8c09a2268a6ab6b9783d8c5facb3cefd6be2ac631e849a45b` |

- v5 整游戏基线：112 文件、7,927,692,600 B；`baselines/v5_full_game/SHA256SUMS.txt` 全量校验 0 失败，文件哈希 `ca62791873f09a2e23174a67ea1048c4881071d5ecd3b49d5cce3a8a2fa7bb86`。
- v5 字库 payload SHA-256：`7ef72829592802bc432b81e94504b5e6422af301117664ac2309b5d8be0eb1b7`；与 v4 码表一致。
- v4 历史核心哈希：`default.xex` `54013de4…a2099`；`LINKDATA_BNS.IDX` `24900b3b…379e`；`LINKDATA_BNS.LNK` `cc13a37f…a7be`（3,570,841,600 B）。
- v3 / v2 与原始文件哈希见 [SHA256SUMS.txt](SHA256SUMS.txt)。

## 仓库结构

```
.
├─ README.md                         本文件（项目总览）
├─ REPO-NOTES.md                     入库/排除清单、复现说明、统计
├─ GITHUB-PUSH.md                    本仓库推送与内容政策
├─ SHA256SUMS.txt                    本地交付与关键产物的 SHA-256 记录
├─ WORKSPACE_CLEANUP_2027-01-02.md   2027-01-02 工作区清理记录
├─ NARRATIVE_PRERENDER_LOCALIZATION.md   182 关典故页汉化摘要（v4）
├─ PC_MOVIE_SUBTITLE_VERIFICATION.md     PC 电影字幕来源/时间轴核对
├─ analysis/
│  ├─ pc_xbox_alignment/             PC↔Xbox 对齐、翻译计划、22 批翻译底稿、6,589 个翻译单元、最终主表
│  ├─ prerender_probe/               预渲染图像探测；xbox_narrative/ 为 182 关典故页完整流程
│  ├─ term_audit/                    v5 依据的只读术语审计：词表、脚本、30 条 findings、分层报告
│  ├─ text_inventory/                BNS 解析库与文本盘点工具
│  ├─ xbox_writeback/                BNS/XEX/字体写回、校验、交付工具；XEX 翻译映射与质检数据；v5/ 为 v5 专用构建与验证
│  └─ reference_data/                文件名表、PC 官方文本查询记录
├─ baselines/                        回退基线说明、补丁清单与哈希（不含 game/ 游戏文件）；v3/v4/v5 与独立性核查
├─ dist/                             v5/v4/v2 交付说明、清单与哈希（不含补丁二进制与截图）
├─ experiments/                      仅保留早期实验说明（原始实验游戏副本已清理）
└─ tools/analysis-env.ps1            本地 Ghidra/REA/extract-xiso 环境变量脚本（工具本体不在仓库）
```

## 复现与依赖（概要）

- **必须自备**：合法取得的 Xbox 360 日版游戏提取目录（运行/重建用）；PC 官方繁体中文版（146 关文字来源）；第三方工具与库（Ghidra、REA、RapidOCR、Tesseract、OpenCC、fontTools、xex2、LZP2-tools 等，均不在仓库，详见 [REPO-NOTES.md](REPO-NOTES.md)）。
- **Python**：主流程 Python 3.12+（实际使用 3.15）；XEX 打包/校验需带 `xex2` 模块的 Python 3.12 环境。依赖 `numpy`、`Pillow`。
- **字体**：v4 及 182 关典故页使用系统 `msyhbd.ttc`（微软雅黑 Bold）；v5 XEX 字库改用系统 `Deng.ttf`（DengXian Regular / 等线常规体，21px）。字体文件均不随仓库分发。
- **v5 构建**：`analysis/xbox_writeback/v5/` 提供术语覆盖层构建、字库构建、XEX 字符串写回/打包、BNS 字库入口替换、逐行校验与端到端验证脚本；`analysis/xbox_writeback/text_codec.py` 支持指定 v5 overlay。v5 只改 XEX 18 条字符串 + BNS 字库入口 17，BNS 正文与码表不变。
- **v4 典故页线**：`analysis/prerender_probe/xbox_narrative/`：版式测量 → 146 关 PC↔Xbox 配对 → OCR/修订 → 渲染 → 36 关猛将传提取/OCR/重译/渲染 → `build_v4.py` 合并 182 条 → Xenia 验证。详见[技术报告](analysis/prerender_probe/xbox_narrative/README.md)。
- 仓库中的脚本按原工作区结构保留相对路径（`analysis/…`、`build/…`、`experiments/…`、`sources/…`）；原始游戏数据、提取页图与实验副本未入库，需在本地按同名结构准备后方可重现。2027-01-02 清理后不再保留旧实验游戏中间副本，v4 中间步骤如需重跑须先按脚本重新生成输入。详细步骤与限制见 [REPO-NOTES.md](REPO-NOTES.md)。

## 使用方式（补丁不在本仓库）

1. 自备合法 Xbox 360 日版《戦国無双2 with 猛将伝》提取目录；
2. 在作者本地 `dist/xbox360_cn_patch_v5/` 取得 v5 三文件，关闭模拟器后覆盖到提取目录同名位置（`default.xex`、`data/linkdata/LINKDATA_BNS.IDX`、`LINKDATA_BNS.LNK`）；
3. 三文件必须同为 v5，勿与 v4/v3 的旧 BNS/XEX 混用；
4. 也可直接使用本地 `baselines/v5_full_game/game/` 作为可玩目录（清理后唯一完整 v5 副本；不要原地改动）；Xenia v5 测试环境 `build/xenia_v5_test/` 指向该基线。回退：v4 用 `baselines/v4_full_game/game/`，v3 用 `baselines/v3_full_game/game/`，v2 用 `dist/xbox360_cn_patch_v2_baseline/` 三文件（本地）。完整安装/回退说明见 [v5 交付说明](dist/xbox360_cn_patch_v5/README.md)。

## 版本历史

- **v1**：BNS 全量文本汉化（25,628 行）。
- **v2**：统一微软雅黑粗体（4,058 码位）；新增 2,109 条 XEX 文本（系统/读档/按键帮助/条件/称号/地点/图注/词条/武器/人名等）；实机验证系统、读档、事典与战斗演示。
- **v3（2026-12-29）**：新增 2,199 条 XEX 文本（技能/武器效果说明、佣兵演武、无限城、大富翁/双六、收尾清理与补漏）；949 条读音改赫本式罗马音；保留共享槽位与零填充安全边界；建立 v3 整游戏基线；XEX 差异安全审计与最终版实机回归。
- **v4（2026-12-30）**：补全 182 / 182 关典故正文预渲染页（146 关 PC 官方文案 + 36 关猛将传日文原页重译）；BNS 追加 182 条 raw payload；建立 v4 整游戏基线并完成 v3/v4 基线独立性核查；Xenia 实机回归。
- **v5（2027-01-01）**：术语对齐 18 条 XEX 字符串（Tier A 16 + Tier C 短名 2）；字库改为等线常规体 21px，修复字体偏大过粗与下沿裁切；BNS 仅更新字库入口 17；建立 v5 整游戏基线。
- **2027-01-02**：工作区清理——删除 v4/v5 重复完整游戏副本、两个自建 7z 包与早期实验数据；v3/v4/v5 基线各保留一份，更新 Xenia 配置与 v5 验证脚本。详见 [清理记录](WORKSPACE_CLEANUP_2027-01-02.md)。

## 版权与免责声明

- 本项目为非官方、非商业粉丝汉化与研究项目，与原作权利方 Koei Tecmo / ω-Force 无关联；游戏本体、商标、文本、图像、音乐及相关知识产权归其权利人所有。
- **本仓库不包含任何游戏文件**（ISO、游戏目录、补丁二进制、游戏文本原始转储、截图、影片、字体、贴图等）；请使用自备合法游戏副本。文中出现的本地路径（如 `C:\Users\…`、`C:\MYFILES\…`）为作者环境，仅作复现参考。
- 仓库中的译文、映射与脚本仅供学习交流，请勿用于商业用途；如权利人认为内容不当，请联系删除。
