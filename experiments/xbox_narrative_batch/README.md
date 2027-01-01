# 批量实验：146 关关卡典故简体中文页（v4 候选）

> **历史实验副本（已被取代）**：146 关成果已并入 v4 正式交付。最终 182 关版本见 `dist/xbox360_cn_patch/` 与 `baselines/v4_full_game/`；本目录仅保留作 146 关批量阶段的记录，请勿用于试玩。
>
> **2027-01-02 清理**：本目录的 `game/` 完整游戏副本已删除，仅保留本 README 作历史记录。当前 v4 唯一完整游戏目录为 `baselines/v4_full_game/game/`，Xenia 测试环境为 `build/xenia_test/`（指向该基线）。相关构建脚本与报告仍在 `analysis/prerender_probe/xbox_narrative/`；旧批量实验的中间输入不再保留。

- **这是什么**：在 v3（`build/final_stage/game`）基础上，仅替换 146 个关卡包的文字页贴图（Xbox BNS 条目 2941–3086，对应 PC `IM00`–`IM28` 的 146 个关卡），正文改为简体中文。
- **没有改什么**：`default.xex`、其余贴图、标题美术字、立绘、背景、音视频、猛将传新增 36 关（XB 3087–3122）均保持原样；v3 的 `build/final_stage/game`、`baselines/`、`dist/`、`sources/`、原 PC 目录未改。
- **目录说明**：
  - `game/default.xex`、`game/data/*` 等除 `data/linkdata/LINKDATA_BNS.{IDX,LNK}` 外，全部是指向 `build/final_stage/game` 的**硬链接**（节省空间）。请勿在此目录中原地修改这些文件，否则会影响 v3。
  - `game/data/linkdata/LINKDATA_BNS.IDX`、`LINKDATA_BNS.LNK` 是本实验的独立副本（真实文件）。
- **哈希**：
  - `LINKDATA_BNS.IDX` 53,584 B `fd5a9a78d0fe5b1427147165b8a73b5135fbe6854e3b4996e4962b147473eda9`
  - `LINKDATA_BNS.LNK` 3,278,895,104 B `187f07c0c9381ce3124a4b7c0537e67ae5eb83e2d9f5f9eaa48b047dc8a91e9f`
- **怎么玩**：运行 `experiments/xbox_narrative_probe/xenia/xenia_canary.exe`（其 `recent.toml` 已指向本目录的 `default.xex`）。存档槽 1 有 32 名武将；选择「無双演武」→ 真田幸村（默认）/ 上杉谦信（右移 4 次）→ 普通 → 第一话；章节过场影片可按键盘 **X（Start）** 跳过，直达典故文字页。
- **验证**：Xenia 中已验证真田幸村第一话（IM00_00，15 行 5 段）与上杉谦信第一话（IM05_00，10 行 2 行组）正文为简体中文且滚动正常。截图见 `analysis/prerender_probe/xbox_narrative/test_screens/batch_evidence/`。
- **详述**：`analysis/prerender_probe/xbox_narrative/README.md`；根目录摘要 `NARRATIVE_PRERENDER_LOCALIZATION.md`。
