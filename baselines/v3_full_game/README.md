# v3 完整游戏文件夹回退基线

- **版本**：v3（最终交付版，2026-12-29）
- **来源**：原 `build/final_stage/game/`（v3 最终可玩目录；该重复副本已在 2027-01-02 清理，本目录 `game/` 是唯一完整 v3 副本）
- **内容**：完整游戏文件夹快照，含 `default.xex`、`data/`（linkdata、movie、bgm）与 `$SystemUpdate/`，共 **112 个文件、6,492,607,800 字节（6.047 GiB）**。
- **校验**：`SHA256SUMS.txt` 为全部 112 个文件的 SHA-256；已逐文件与源目录比对，**0 不一致**。
- **状态**：本目录为**不可覆盖的回退基线**。后续版本不得在本目录上改写；如需更新，请新建 `baselines/v4_full_game/` 等新目录。

## 核心文件哈希

- `game/default.xex`：`54013de4b87a7e3ee4f0eda92b7c25835355694ab1846069b8011bcb6d4a2099`
- `game/data/linkdata/LINKDATA_BNS.IDX`：`a368c0ae1069b8621edf66e3e1de3a87f17ddcca479d182fcf1e27f5552c145e`
- `game/data/linkdata/LINKDATA_BNS.LNK`：`6a338199932a496719b22354e3cf595248f2dee3436ba4600bf62cdc4407cf42`

v3 交付说明与机器可读清单见本目录的 `PATCH_README_v3.md`、`PATCH_MANIFEST_v3.json`（原始位置为 `dist/xbox360_cn_patch/`）。

## 回退 / 使用方式

1. 关闭 Xenia / 游戏进程。
2. 需要回退 v3 时：直接使用本目录的 `game/` 作为可玩目录，或将其完整覆盖到目标游戏目录，或只覆盖 `default.xex`、`data/linkdata/LINKDATA_BNS.IDX`、`LINKDATA_BNS.LNK` 三个文件。
3. 用 `SHA256SUMS.txt` 核对（可在 `game/` 目录下执行校验）。
4. **不要**将 v3 的 XEX 与 v2 的 BNS.LNK 混用：v3 字库码表已变化，必须三个文件配套。

## v2 回退基线

v2 没有在此重复保存 6 GB 全夹：v2 相对原版仅修改了 `default.xex`、`data/linkdata/LINKDATA_BNS.IDX`、`LINKDATA_BNS.LNK` 三个文件，其余游戏素材未变；其完整三文件补丁基线、`RESTORE_V2.md`、截图与清单保存在 `dist/xbox360_cn_patch_v2_baseline/`。从本 v3 基线回退到 v2 时，用该目录三文件覆盖本 `game/` 的同名文件即可。

## 后续版本规则（自 v3 起）

- 每个新版本发布前，必须先把**整个游戏文件夹**复制到 `baselines/<版本>_full_game/game/`，并生成全量 `SHA256SUMS.txt`。
- 旧版本基线目录只读保留，不得覆盖、清理或“就地升级”。
- 任何预渲染图片/影片等非纯文本实验，先在独立的实验副本中进行，验证通过并正式发版时再形成新的完整基线。
