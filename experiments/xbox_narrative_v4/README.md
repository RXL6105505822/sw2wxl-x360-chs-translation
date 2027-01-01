# v4 实验副本：182 关关卡典故简体中文页

> **2027-01-02 清理**：本目录的 `game/` 已删除（清理前核对与 `baselines/v4_full_game/game/` 112/112 文件逐字节相同）；仅保留本 README 作历史记录。当前 v4 唯一完整游戏目录为 `baselines/v4_full_game/game/`，Xenia 测试环境为 `build/xenia_test/`；`build_v4.py` 等构建脚本仍在 `analysis/prerender_probe/xbox_narrative/`，但旧实验输入数据已随清理删除。

- **这是什么**：在 v3（`build/final_stage/game`）基础上，替换全部 **182 个关卡包**的文字页贴图（Xbox BNS 条目 **2941–3122**），正文改为简体中文：146 关由 PC 官方繁体中文文案 OCR 转写；36 关猛将传新增武将（6 名×6 话）由 Xbox 日文原页 OCR 后重译。
- **状态**：本目录是 v4 发布前的实验验证副本（`build_v4.py` 的输出）；**v4 已正式发布**，正式文件在 `dist/xbox360_cn_patch/`、`build/final_stage/game/`，整游戏基线为 `baselines/v4_full_game/`。
- **没有改什么**：`default.xex`、其余贴图、标题美术字、立绘、背景、音视频均保持原样（与 v3 相同）。
- **目录说明**：`game/default.xex`、`game/data/*` 等除 `data/linkdata/LINKDATA_BNS.{IDX,LNK}` 外，全部是指向 v3/v4 build 的**硬链接**（节省空间）。请勿在此目录中原地修改这些文件；`game/data/linkdata/LINKDATA_BNS.IDX`、`LINKDATA_BNS.LNK` 是本实验的独立副本（真实文件）。
- **哈希**：
  - `LINKDATA_BNS.IDX` 53,584 B `24900b3bdb2d82ee870fde21e2ba30b993e78155e3e6dfb9edffdc65cbe3379e`
  - `LINKDATA_BNS.LNK` 3,570,841,600 B `cc13a37f6e7cd6203a93cdf12a5e2b5c44d300a88742fc9f7a78c780811ba7be`
  - 与正式 `dist/xbox360_cn_patch/`、`build/final_stage/game/`、`baselines/v4_full_game/game/` 的 BNS 哈希一致。
- **怎么玩**：Xenia 便携目录 `experiments/xbox_narrative_probe/xenia/` 的 `recent.toml` 已指向最终 v4（`build/final_stage/game/default.xex`）；也可直接加载本目录 `game/default.xex`。存档槽 1 有 32 名武将（含猛将传 6 名）；「無双演武」→ 真田幸村（默认）/ 上杉谦信（右移 4 次）/ 柴田胜家（左移 1 次，名单末尾）→ 第一话；章节过场可按键盘 **X（Start）** 跳过，直达典故文字页。无手柄时 A=`;`、B=`'`、方向=Ctrl+W/A/S/D。
- **验证**：Xenia 中已验证 柴田胜家 第一话（XB3117，猛将传新增）、真田幸村 第一话（XB2941，v4 回归）；上杉谦信 第一话（XB2965）在 146 关批量阶段验证，v4 包含同一 payload。证据见 `analysis/prerender_probe/xbox_narrative/test_screens/v4_evidence/` 与 `dist/xbox360_cn_patch/screenshots/30`–`34`。
- **详述**：`analysis/prerender_probe/xbox_narrative/README.md`（含 `v4/build_v4_report.json`）；根目录摘要 `NARRATIVE_PRERENDER_LOCALIZATION.md`。
