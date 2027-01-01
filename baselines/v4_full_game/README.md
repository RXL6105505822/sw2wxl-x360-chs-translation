# v4 完整游戏文件夹回退基线

- **版本**：v4（最终交付版，2026-12-30）
- **来源**：原 `build/final_stage/game/`（v4 最终可玩目录；该重复副本已在 2027-01-02 清理，本目录 `game/` 是唯一完整 v4 副本）
- **内容**：完整游戏文件夹快照，含 `default.xex`、`data/`（linkdata、movie、bgm）与 `$SystemUpdate/`，共 **112 个文件、7,919,301,944 字节（7.375 GiB）**。
- **相对 v3**：新增 182 个关卡典故预渲染文字页的简体中文替换（BNS 重新编码；`default.xex` 与 v3 相同），其余内容不变。
- **校验**：`SHA256SUMS.txt` 为全部 112 个文件的 SHA-256；与源目录逐文件一致。
- **状态**：本目录为**不可覆盖的回退基线**。v3 基线 `baselines/v3_full_game/` 保持只读保留；后续版本不得在本目录上改写，请新建 `baselines/v5_full_game/` 等新目录。

## 核心文件哈希

- `game/default.xex`：`54013de4b87a7e3ee4f0eda92b7c25835355694ab1846069b8011bcb6d4a2099`（5,595,136 字节，与 v3 相同）
- `game/data/linkdata/LINKDATA_BNS.IDX`：`24900b3bdb2d82ee870fde21e2ba30b993e78155e3e6dfb9edffdc65cbe3379e`（53,584 字节）
- `game/data/linkdata/LINKDATA_BNS.LNK`：`cc13a37f6e7cd6203a93cdf12a5e2b5c44d300a88742fc9f7a78c780811ba7be`（3,570,841,600 字节）

v4 交付说明与机器可读清单见本目录的 `PATCH_README_v4.md`、`PATCH_MANIFEST_v4.json`（原始位置为 `dist/xbox360_cn_patch/`）。

## 回退 / 使用方式

1. 关闭 Xenia / 游戏进程。
2. 需要回退 v4 时：直接使用本目录的 `game/` 作为可玩目录，或将其完整覆盖到目标游戏目录，或只覆盖 `default.xex`、`data/linkdata/LINKDATA_BNS.IDX`、`LINKDATA_BNS.LNK` 三个文件。
3. 用 `SHA256SUMS.txt` 核对（可在 `game/` 目录下执行校验）。
4. 需要回退 v3：优先直接使用 `baselines/v3_full_game/game/` 整套；若已有单独的自备游戏目录，也可将其 BNS 两个文件覆盖到该副本的 `data/linkdata/`。不要覆盖任何版本基线目录。v3 与 v4 的 `default.xex` 相同，但 BNS 不可混用。

## 历史基线

- v3：`baselines/v3_full_game/`（整游戏文件夹，112 文件，6,492,607,800 字节；含 v3 补丁文档）。
- v2：`dist/xbox360_cn_patch_v2_baseline/`（补丁三文件 + 说明；v2 相对原版只改三个文件）。

## 后续版本规则（自 v3 起）

- 每个新版本发布前，必须先把**整个游戏文件夹**复制到 `baselines/<版本>_full_game/game/`，并生成全量 `SHA256SUMS.txt`。
- 旧版本基线目录只读保留，不得覆盖、清理或“就地升级”。
- 任何预渲染图片/影片等非纯文本实验，先在独立的实验副本中进行，验证通过并正式发版时再形成新的完整基线。
