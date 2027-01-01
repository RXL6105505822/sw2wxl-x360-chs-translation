# experiments 目录说明（2027-01-02 清理后）

本目录原存放 v4 关卡典故汉化各阶段的实验游戏副本与测试环境。2027-01-02 工作区清理后，**所有旧完整游戏副本与实验用 Xenia 已删除**，仅保留两份历史说明：

- `xbox_narrative_batch/README.md`：146 关批量阶段记录（原 146 关 BNS 中间态副本已删除）。
- `xbox_narrative_v4/README.md`：v4 182 关实验副本记录（原游戏副本与 v4 基线逐字节相同，已删除）。

已完成清理、且不再保留游戏副本的早期实验目录：

- `xbox_narrative_probe/`（单关原型 + 实验 Xenia，已删除）
- `pc_playtest/`（PC 端试玩副本，已删除）

当前各版本唯一完整游戏目录为：

- v3：`../baselines/v3_full_game/game/`
- v4：`../baselines/v4_full_game/game/`（Xenia：`../build/xenia_test/`）
- v5：`../baselines/v5_full_game/game/`（Xenia：`../build/xenia_v5_test/`）

v4 关卡典故汉化的构建脚本、OCR 数据、渲染产物与报告仍完整保存在 `../analysis/prerender_probe/xbox_narrative/`；旧实验输入数据（146 关批量 BNS、单关 BNS、v4 实验 BNS）已按清理要求删除。v4 最终 182 关成果完整保存在 `../baselines/v4_full_game/game/` 与 `../dist/xbox360_cn_patch/`。总清理记录见 `../WORKSPACE_CLEANUP_2027-01-02.md`。
