# 术语/名词对齐只读审计（v4 基线）

本目录是新开的**只读审计工作区**：为《战国无双2 with 猛将传》Xbox 360 汉化版建立 PC 多源术语词表、扫描 Xbox 内部名词/字形不一致，并输出候选报告。**不修改** `build/`、`dist/`、`baselines/`、XEX/BNS 数据或任何游戏文件；所有输出都在本目录内。

> 后续应用：v5 已应用 Tier A 16 条与 Tier C 2 条短名，其余未动；见 [V5_APPLIED.md](V5_APPLIED.md)。本目录报告仍是审计时快照。

> 生成日期：2027-01-01
> 策略：**宁缺毋滥**。只挑“在 Xbox 汉化版里明显对不上”的名词/名词性短语，PC 官中只作参考（非硬性）；如果 Xbox 各处已经一致，即使与 PC 不同也不改。PC 自身有例外（如无限城 PC 原文 `牢人`、正文个别 `海賊`）时保留并登记例外。

## 文件

| 文件 | 说明 |
|---|---|
| `term_audit.py` | 只读审计脚本（读现成数据 + 词表 → 写 3 个报告文件） |
| `term_glossary.json` | 人工整理的概念词表：JP 形式、PC/项目简体、槽位短名、证据、例外、Tier/决策 |
| `term_audit_report.md` | **主报告（先看这个）**：分层候选、超槽项、决策项、例外、覆盖统计 |
| `term_audit_findings.csv` | 机器可读 findings（位置/当前/建议/槽位字节/理由） |
| `term_audit_report.json` | 完整机器可读数据（证据计数、自动名称表覆盖、词表等） |

运行方式（建议 Python 3.12+，本次用 3.15）：

```powershell
cd C:\path\to\sengomu2
C:\Python315\python.exe analysis\term_audit\term_audit.py
```

脚本只读取：

- `analysis/xbox_writeback/xex_overlay_translations.json`
- `analysis/xbox_writeback/xex_display_strings.tsv`
- `analysis/xbox_writeback/pc_exe_strings_big5.tsv`
- `analysis/text_inventory/output/pc_tw_text.csv`
- `analysis/text_inventory/output/pc_caption_table.csv`
- `analysis/pc_xbox_alignment/final_build/xbox_rows_final_text.csv`
- `analysis/prerender_probe/xbox_narrative/stage_texts_final.json`
- `analysis/prerender_probe/xbox_narrative/moushouden/stage_texts_36.json`
- `analysis/xbox_writeback/text_codec.py`（只读导入，用于 XEX 字节/码表校验）

## 当前结果摘要

- **Tier A（高置信、槽位/码表通过，候选，未应用）：16 条**
  - `auto:army_horse` 7 条内部不一致 + PC 对齐：`牢人众→浪人众`、`海贼→海盗`、5 条 `连合军→联合军`（反织田/反石田/织田/上杉/连合军）。
  - `auto:generic_names` 1 条：`隐密→细作`。
  - 残留日文新字体 8 条：`亲実→亲实`、`宗実→宗实`、`信実→信实`、`长実→长实`、`成実→成实`、`歳久→岁久`、`団右卫门→团右卫门`、`木曽→木曾`。
  - 全部实测在 XEX 槽位内（字节数 ≤ 原槽位），且字库/码表已有对应字。
- **Tier B（PC-only 差异，无 Xbox 内部冲突，默认不改/可选）：2 条**
  - `漁師→渔夫`、`鹿之介→鹿介`（PC 名称表写法；槽位可放，但按“宁缺毋滥”默认不动）。
- **Tier C（内部不一致 + PC 写法超槽，需短名/例外策略）：2 条待定 + 6 条暂按短名接受**
  - 待定：`お館様`（当前“御馆样” vs PC/BNS“主公大人”，6B 槽放不下 8B；候选短名“主公”）；`隠密頭`（当前“隐密头” vs “细作头目”，6B 放不下 8B；候选短名“细作头”）。
  - 暂按短名接受：`守備頭→守备头`、`詰所頭→诘所头`（PC/BNS 四字“守备头目/诘所头目”超槽）；`賊→贼`、`忍→忍`、`使番→使番`、`物見→物见`（PC 词更长，XEX 短名保留）。
- **Tier D（歧义/PC 无对应/与既有润色冲突，不自动改）：4 个概念**
  - `公家`（XEX“贵族” vs BNS“公家”）、`乱破`（XEX“乱破” vs PC 对话“忍者”，BNS 事典刻意解释“乱破”）、`異名`（XEX“异名” vs BNS“外号/绰号”）、`挟击/夹击`（PC 用 `挾擊`=挟击，v3 典故页曾统一为夹击，BNS/XEX 目前混用）。
- **Tier O（附带错字/字形候选，非名词）：10 条**
  - BNS `遗撼` 9 行 → `遗憾`；`暗千代` 1 行 → `訚千代`。XEX/典故页未发现这两个错字。
- **BNS 正文**：在限制为“名称标签 `[..名词..]`”上下文后，未发现额外名词级 mismatch（PC 复用与既有翻译整体已对齐）；词典/词源条目、PC 自身例外已白名单排除。
- **例外白名单**：BNS `X19256/X19257`（PC 原文 `牢人` 的无限城语句）、`X01326/X01327`（牢人/浪人词源事典）、PC BNS 2110 句子的 `海賊`（名称表仍按 `海盜→海盗`）等。

## 方法要点

1. **PC 多源参考**：PC exe Big5 名称表（12,140 行，其中 ≥2 汉字 3,718 条）+ PC BNS 中文正文（15,803 行）+ PC 字幕（818 条）+ PC 典故页（146 页）。仅用 PC exe 会把大量 PC 未收录的人名/军势名误判为错误（`auto:main_names` 与 exe 的 22 条差异全部能在 PC BNS 找到佐证）。
2. **XEX 名称表按类别/同序锚点对齐**：不是简单字面 t2s。`auto:army_horse` 与 PC 军势/军马表基本同序；`auto:generic_names` 与 PC 通用名表同序（如 `隠密→細作`、`隠密頭→細作頭目`、`守備頭→守備頭目`、`詰所頭→詰所頭目` 均可由 PC 表/BNS 确认）。PC 无对应（如 11 个复合军势名、`今川軍`/`長宗我部軍`）不判错。
3. **Xbox 内部一致性优先**：Tier A 先看 Xbox 是否自己不一致（如 XEX“海贼” vs BNS/典故页“海盗”；XEX“连合军” vs BNS“联合军”；XEX“隐密” vs BNS“细作”；残留日文新字体 vs BNS 简体），PC 用来确认方向。
4. **BNS 名称标签上下文**：只对 `[..名词..]` 标签自动报名词级问题；普通句子中的同义/语境译法（如 `隠密行動→秘密行动`、`忍者`、`お館様→主公大人` 的叙事句）不自动改，避免“宁缺毋滥”的反面。
5. **XEX 安全校验**：`text_codec.build_codec()` 计算槽位字节（ASCII 1B、非 ASCII 2B），检查缺字；16 条 Tier A 均通过。超槽项只列短名候选，不自动改。
6. **词表/决策分层**：A=内部不一致+PC证据+槽位通过；B=仅 PC 不同、无内部冲突（默认不改）；C=内部不一致但 PC 写法超槽；D=歧义/PC冲突；O=错字。详细定义在 `term_glossary.json` 的 `meta.tiers`。

## 自动名称表覆盖（说明 PC exe 单源不足）

| 类别 | 总数 | PC exe 一致（字形归一后） | 纯 OpenCC t2s 一致 | 不一致 | 词表覆盖 | PC BNS/典故页佐证 | 仍未解决 |
|---|---:|---:|---:|---:|---:|---:|---:|
| auto:main_names | 32 | 10 | 10 | 22 | 0 | 22 | 0 |
| auto:army_horse | 60 | 39 | 39 | 21 | 8 | 3 | 11 |
| auto:weapons | 240 | 161 | 161 | 79 | 0 | 4 | 75 |
| auto:generic_names | 684 | 582 | 575 | 102 | 10 | 22 | 74 |
| auto:manual_extra | 7 | 7 | 7 | 0 | 0 | 0 | 0 |

- XEX 4,308 条中，与 PC exe 规范化一致：纯 t2s **1,712** 条，含字形归一 **1,719** 条；与 PC linkdata 一致 0 条。与 PC exe 的“不一致”并不都等于错误（PC 名称表覆盖不全/PC 无对应）。
- 未解决项（武器 75、通用名 74、部分复合军势等）保持不动；后续可继续扩展 PC 武器表/名称表对齐后再评估，不建议现在猜测。
- BNS 主表：29,158 行；`reuse_pc` 16,560 + `reuse_tm_exact` 1,566 + `translate` 7,521 + `keep_original` 3,511。当前未发现可确认的 BNS 名词级需改项；orthography 候选 10 条（非名词）。

## 需要拍板/后续执行的事项

1. **Tier A 16 条**：确认后可作为首批修改（只涉及 XEX overlay；必须重跑安全审计与 Xenia 回归）。
2. **Tier C 短名**：`お館様`（御馆样/主公/主公大人，槽位 6B）、`隠密頭`（隐密头/细作头，槽位 6B）以及 `守備頭/詰所頭` 是否维持短名；这属于“PC 对齐 vs 槽位/语气”的策略决定。
3. **Tier D**：`挟击/夹击` 需先定项目统一标准（PC 官方为“挟击”，既有 v3 典故页已改“夹击”）；`公家`、`乱破`、`異名` 建议维持现状/不改。
4. **Tier B**：`漁師→渔夫`、`鹿之介→鹿介` 是 PC-only 差异；按“宁缺毋滥”默认不改，若想更多贴 PC 可列入后续。
5. **Tier O**：`遗撼→遗憾`、`暗千代→訚千代` 如要修，可与名词批分开做（仅 BNS 文本，无需动 XEX/字库）。
6. **后续扩展**：可继续做 XEX `job:*` 的 PC 对齐（尤其 `v3_sugo_*`/`v3_skill`/`v3_merc_c`/`geog`/`titles`/`terms_*`）与 `auto:weapons`/`auto:generic_names` 未解决项；先扩充词表/表级对齐，再逐条确认。

## 本轮边界

- 只读：脚本运行只写本目录的 `term_audit_report.{md,json}` 与 `term_audit_findings.csv`；**没有**写任何游戏文件、`build/`、`dist/`、`baselines/` 或 XEX/BNS 数据，也没有改 GitHub 仓库。
- 报告是首轮高置信审计，不声称穷尽所有翻译问题；未确认项和例外均已明确列出。
- 若后续实施修改，按既有规则：XEX 重跑 `collect_xex_overlay.py` → `apply_xex_strings.py` → `verify_xex_safety.py` → `pack_xex.py` → Xenia 回归；BNS 走主表/写回校验；生成 v5 与新基线，v4 基线保持只读不动。
