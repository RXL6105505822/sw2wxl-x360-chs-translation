# 审计结果在 v5 中的应用情况（2027-01-01）

本目录的 `term_audit_report.md` / `term_audit_findings.csv` / `term_audit_report.json` 仍是**只读审计时的快照**（候选未应用状态）。v5 实际只应用了其中一部分：

| 层级 | 审计数量 | v5 处理 |
|---|---:|---|
| Tier A | 16 | **全部应用**（7 条军势名、1 条通用名、8 条残留日文字形） |
| Tier C | 2（review_short_form） | **全部应用，采用可选短名**：`お館様→主公`、`隠密頭→细作头` |
| Tier B | 2 | 不应用（默认不改） |
| Tier O | 10 | 不应用（BNS 错字，保留） |
| Tier D | 4 个概念 | 不应用（保留现状） |

- 实际改动清单与证据：`../xbox_writeback/v5/term_overrides_v5.json`、`xex_term_changes_v5.csv`。
- 构建、校验与实机结果：`../xbox_writeback/v5/README.md`、`verification_v5.json`。
- 交付目录：`../../dist/xbox360_cn_patch_v5/`；基线：`../../baselines/v5_full_game/`。
- 本轮另外完成字库替换（Microsoft YaHei Bold 22px → DengXian Regular 21px），不属于术语审计的替换项，详见 v5 README。
