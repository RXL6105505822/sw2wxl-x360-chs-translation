# 术语对齐只读审计报告（v4 基线）

- 生成日期：2027-01-01
- 状态：**只读审计，未修改任何游戏文件、build/dist、基线或 XEX/BNS 数据**。
- 策略：**宁缺毋滥**；只列高置信的 Xbox 内部不一致或明显非简体字形；PC 官方译为参考，不作硬性覆盖目标；已对齐者即使与 PC 不同也不改。
- 脚本：`analysis/term_audit/term_audit.py`；词表：`analysis/term_audit/term_glossary.json`

## 1. 数据与策略摘要

- XEX overlay：4308 条；与 PC exe 规范化一致：纯 OpenCC t2s **1712** 条、字形归一后 **1719** 条；与 PC linkdata 一致 0 条。
- PC 可执行文件 Big5 抽取：12140 行，其中 ≥2 汉字 3718 条；PC BNS 中文正文 15803 行；PC 字幕 818 条；PC 典故页 146 页。
- BNS 主表：29158 行；直接 PC 复用 16,560 行 + TM 1,566 行；PC exe 字幕 775 行；其余为翻译。
- 词表概念 18 个；本次 findings 30 条（Tier A 16、B 2、C 2、O 10）；槽位受限记录 8 条。

### 分层定义

- **Tier A**：internal inconsistency + PC evidence (or clear non-simplified glyph) and XEX slot/codec passes -> auto-fix candidate, not applied
- **Tier B**：PC-only difference, no internal inconsistency, slot passes -> review/optional (default: do not change under 宁缺毋滥)
- **Tier C**：internal inconsistency + PC evidence but XEX slot too small for PC wording -> short-form policy / exception, not auto
- **Tier D**：ambiguous, PC has no counterpart, or PC conflicts with existing project style -> manual decision, do not auto-change
- **Tier O**：错字/字形候选（非名词）。

## 2. Tier A：高置信、槽位/码表通过（候选，未应用）

| 位置 | JP | 当前 | 建议 | 槽位/字节 | 说明 |
|---|---|---|---|---|---|
| XEX 173792 | 海賊 | 海贼 | 海盗 | 4/4 | XEX 173792 auto:army_horse uses 海贼 and conflicts with both PC name table and BNS/narrative. |
| XEX 173832 | 牢人衆 | 牢人众 | 浪人众 | 6/6 | XEX 150500 牢人→浪人 and 169132 牢人の捕縛→捕获浪人 already match PC; only XEX 173832 牢人衆 (auto:army_horse) uses 牢人众. |
| XEX 174024 | 反織田連合軍 | 反织田连合军 | 反织田联合军 | 12/12 | Affects 5 auto:army_horse entries (反織田/反石田/織田/上杉/連合軍). All fit PC wording in their XEX slots. |
| XEX 174040 | 反石田連合軍 | 反石田连合军 | 反石田联合军 | 12/12 | Affects 5 auto:army_horse entries (反織田/反石田/織田/上杉/連合軍). All fit PC wording in their XEX slots. |
| XEX 174056 | 織田連合軍 | 织田连合军 | 织田联合军 | 10/10 | Affects 5 auto:army_horse entries (反織田/反石田/織田/上杉/連合軍). All fit PC wording in their XEX slots. |
| XEX 174068 | 上杉連合軍 | 上杉连合军 | 上杉联合军 | 10/10 | Affects 5 auto:army_horse entries (反織田/反石田/織田/上杉/連合軍). All fit PC wording in their XEX slots. |
| XEX 174080 | 連合軍 | 连合军 | 联合军 | 6/6 | Affects 5 auto:army_horse entries (反織田/反石田/織田/上杉/連合軍). All fit PC wording in their XEX slots. |
| XEX 181580 | 隠密 | 隐密 | 细作 | 4/4 | XEX 181580 auto:generic_names uses 隐密; the unrelated 隐密 in BNS X19080 (PC 隱密) is not this unit term. |
| XEX 182012 | 親実 | 亲実 | 亲实 | 4/4 | 残留日文新字体；BNS/PC 使用简体字形 |
| XEX 183912 | 宗実 | 宗実 | 宗实 | 4/4 | 残留日文新字体；BNS/PC 使用简体字形 |
| XEX 185548 | 信実 | 信実 | 信实 | 4/4 | 残留日文新字体；BNS/PC 使用简体字形 |
| XEX 185876 | 長実 | 长実 | 长实 | 4/4 | 残留日文新字体；BNS/PC 使用简体字形 |
| XEX 186276 | 歳久 | 歳久 | 岁久 | 4/4 | 残留日文新字体；BNS/PC 使用简体字形 |
| XEX 186556 | 団右衛門 | 団右卫门 | 团右卫门 | 8/8 | 残留日文新字体；BNS/PC 使用简体字形 |
| XEX 187448 | 成実 | 成実 | 成实 | 4/4 | 残留日文新字体；BNS/PC 使用简体字形 |
| XEX 191876 | 木曽 | 木曽 | 木曾 | 4/4 | 残留日文新字体；BNS/PC 使用简体字形 |

## 3. Tier B：PC-only 差异（默认不改，可选）

| 位置 | JP | 当前 | PC 参考 | 槽位/字节 | 说明 |
|---|---|---|---|---|---|
| XEX 173800 | 漁師 | 渔师 | 渔夫 | 4/4 | No internal Xbox inconsistency found; PC-only difference. Under 宁缺毋滥, default is to leave unchanged unless a policy decision wants PC wording. |
| XEX 181440 | 鹿之介 | 鹿之介 | 鹿介 | 6/4 | No internal Xbox inconsistency found; PC name table has shorter 鹿介 and XEX slot 6B fits 鹿介 (4B). PC-only review item. |

## 4. Tier C：内部不一致 + PC 写法超槽（需短名/例外策略）

| 位置 | JP | 当前 | PC/BNS 写法 | PC 字节 | 槽位 | 短名候选 | 说明 |
|---|---|---|---|---|---|---|---|
| XEX 150984 | お館様 | 御馆样 | 主公大人 | 8 | 6 | 主公（4B，可放） | XEX job:geog contains glossary/linguistic headwords. Current 御馆样 is a literal gloss; PC/Bns use 主公大人. Slot-limited; candidate short form 主公 or keep 御馆样 as glossary gloss—needs decision. |
| XEX 181780 | 隠密頭 | 隐密头 | 细作头目 | 8 | 6 | 细作头（6B，可放） | Slot-limited; current XEX root 隐密 is non-PC. Candidate short form 细作头 (6B) would align the root but is not an attested standalone PC form; needs approval. |

已接受的 XEX 短名（当前与 PC/BNS 长名不同，但槽位受限，暂按短名记录）：

| XEX | JP | 当前 | PC/BNS 全称 | 槽位 | 当前是否接受 | 决策 |
|---|---|---|---|---|---|---|
| 150984 | お館様 | 御馆样 | 主公大人 | 6 | 否 | review_short_form |
| 181552 | 賊 | 贼 | 盗贼 | 2 | 是（短名） | slot_limited_keep_short |
| 181564 | 忍 | 忍 | 忍者 | 2 | 是（短名） | slot_limited_keep_short |
| 181640 | 使番 | 使番 | 传令兵 | 4 | 是（短名） | slot_limited_keep_short |
| 181656 | 物見 | 物见 | 侦察兵 | 4 | 是（短名） | slot_limited_keep_short |
| 181780 | 隠密頭 | 隐密头 | 细作头目 | 6 | 否 | review_short_form |
| 181844 | 守備頭 | 守备头 | 守备头目 | 6 | 是（短名） | slot_limited_accept_short |
| 181868 | 詰所頭 | 诘所头 | 诘所头目 | 6 | 是（短名） | slot_limited_accept_short |

## 5. Tier D：歧义/PC 无对应/与既有润色冲突（不自动改）

- **term.court**（review_context）：JP 公家；项目当前允许写法 公家, 贵族；PC 无直接对应。Context-dependent historical term; PC lacks a direct reference. Leave unchanged under 宁缺毋滥.
- **term.ninja**（review_context）：JP 乱破；项目当前允许写法 乱破, 忍者；PC 忍者。Historical term vs plain-language usage; the BNS dictionary intentionally explains 乱破. Leave unchanged pending terminology decision.
- **term.alias**（review_context）：JP 異名；项目当前允许写法 异名, 外号, 绰号；PC 異名, 外號。Context-dependent common word; PC itself varies. Leave unchanged.
- **term.pincer**（review_policy）：JP 挟撃；项目当前允许写法 夹击, 挟击；PC 挾擊。PC official uses 挟击 while the project's previous narrative normalization chose 夹击. This is a policy conflict, not a simple omission; decide one project standard before changing any.

## 6. 例外白名单（保留不改）

- army.ronin / BNS: ['X19256', 'X19257'] — PC 原文为 00[02%d]破、[01牢人]脅！ / 00[02%d]、[01牢人]脅！；PC 自身此处用牢人，保留
- army.ronin / BNS: ['X01326', 'X01327'] — 事典词条专门解释 牢人/浪人 的词源，不能用单一译名覆盖
- army.pirate / PC BNS:  — PC 正文 2110 的一条普通句子仍用 海賊（00我們的船，不會交給海賊的！）；名称/标签以 海盜 为准，正文原句不强改

## 7. 附带错字/字形候选（Tier O，非名词）

| ID | 错字 | 正字 | BNS 行数 | XEX | 典故页 | PC 证据 | 说明 |
|---|---|---|---:|---:|---:|---|---|
| typo.yihan | 遗撼 | 遗憾 | 9 | 0 | 0 | 遺憾: exe 6/bns 33 | BNS final still has 遗撼 while PC uses 遺憾; XEX uses 遗憾. Orthographic, not a noun. |
| typo.anqian | 暗千代 | 訚千代 | 1 | 0 | 0 | 誾千代: exe 4/bns 71 | BNS final has one 暗千代 while PC uses 誾千代 and the patch normally uses 訚千代. Orthographic/name typo. |

## 8. 自动名称表覆盖（PC exe 单源不足的量化）

| 类别 | 总数 | PC exe 一致（字形归一后） | 纯 OpenCC t2s 一致 | 不一致 | 被词表覆盖 | PC BNS/典故页可佐证 | 仍未解决 |
|---|---:|---:|---:|---:|---:|---:|---:|
| auto:main_names | 32 | 10 | 10 | 22 | 0 | 22 | 0 |
| auto:army_horse | 60 | 39 | 39 | 21 | 8 | 3 | 11 |
| auto:weapons | 240 | 161 | 161 | 79 | 0 | 4 | 75 |
| auto:generic_names | 684 | 582 | 575 | 102 | 10 | 22 | 74 |
| auto:manual_extra | 7 | 7 | 7 | 0 | 0 | 0 | 0 |

说明：PC exe 名称表不覆盖所有中文名（例如 main_names 的 22 条 exe 差异全部可在 PC BNS 找到佐证），因此不能按 exe 单源判错；未解决项保持不动。`字形归一后` 列包含日文新字体修正（実/歳/団/曽）后的匹配，`纯 OpenCC t2s` 列不含该修正。

## 9. 残留学形扫描

- XEX：8 条含日文新字体 実/歳/団/曽；已全部列入 Tier A。
- BNS：0 行；典故页：0 行。

## 10. 限制与下一步

- 本报告为只读审计，**未修改任何数据**；Tier A/B/C/O 均为候选，需确认后再进入修改流程。
- 报告不声称穷尽所有翻译问题；PC 自身存在例外（牢人/海賊等），词典/词源条目与短名对话有意差异已排除。
- XEX 修改必须走 `collect_xex_overlay.py` → `apply_xex_strings.py` → `verify_xex_safety.py` → `pack_xex.py` 与 Xenia 回归；BNS 修改走主表/写回校验；若实施应形成 v5 与新基线，v4 基线保持不动。
- 未确认项：auto:weapons 79 条 exe 差异、部分个人名/复合军势、job:* 中 PC 可对齐但尚未逐条核对的条目；下一轮可扩展词表/表级对齐后再评估。
