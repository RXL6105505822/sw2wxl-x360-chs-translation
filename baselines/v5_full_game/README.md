# v5 完整游戏文件夹回退基线

- **版本**：v5（2027-01-01）
- **来源**：由 v4 基线完整复制后替换三文件生成的 v5 构建副本；原 `build/v5_stage/game/` 已在 2027-01-02 清理时删除（与基线逐字节相同），**本基线是唯一完整的 v5 游戏副本**，可直接作为可玩目录或回退目录。
- **内容**：完整游戏文件夹快照，含 `default.xex`、`data/`（linkdata、movie、bgm）与 `$SystemUpdate/`，共 **112 个文件、7,927,692,600 字节（7.383 GiB）**。
- **相对 v4**：仅 3 个文件变化——`default.xex`（18 条术语对齐）、`data/linkdata/LINKDATA_BNS.IDX`、`data/linkdata/LINKDATA_BNS.LNK`（仅字库入口 17 更新）；其余 **109 个文件与 v4 基线逐字节相同**。BNS 正文、词典、182 关典故页均未改动。
- **校验**：`SHA256SUMS.txt` 为全部 112 个文件的 SHA-256；与阶段目录及交付补丁逐文件一致。
- **状态**：本目录为**不可覆盖的回退基线**。v3、v4 基线保持只读保留；后续版本不得在本目录上改写，请新建 `baselines/v6_full_game/` 等新目录。

## 核心文件哈希（v5）

- `game/default.xex`：`e09ec26cedf66a8186c436d4fcb4c197330cea5aa9bb96552c454b5773e8df33`（5,595,136 字节）
- `game/data/linkdata/LINKDATA_BNS.IDX`：`c9b1896c7f689485d27874fe666be97b298d8e7e0f8cd1258d30ffa076dad0db`（53,584 字节）
- `game/data/linkdata/LINKDATA_BNS.LNK`：`384c2ea7e3a639f8c09a2268a6ab6b9783d8c5facb3cefd6be2ac631e849a45b`（3,579,232,256 字节）

`SHA256SUMS.txt` 自身哈希：`ca62791873f09a2e23174a67ea1048c4881071d5ecd3b49d5cce3a8a2fa7bb86`。

交付说明与机器可读清单见本目录的 `PATCH_README_v5.md`、`PATCH_MANIFEST_v5.json`、`PATCH_SHA256SUMS_v5.txt`（原始位置为 `dist/xbox360_cn_patch_v5/`）。

## 回退 / 使用方式

1. 关闭 Xenia / 游戏进程。
2. 需要回退 v5 时：直接使用本目录的 `game/` 作为可玩目录，或将其完整覆盖到目标游戏目录，或只覆盖 `default.xex`、`data/linkdata/LINKDATA_BNS.IDX`、`LINKDATA_BNS.LNK` 三个文件。
3. 用 `SHA256SUMS.txt` 核对（可在 `game/` 目录下执行校验）。
4. 需要回退 v4：使用 `baselines/v4_full_game/game/` 整套（v4 补丁目录 `dist/xbox360_cn_patch/` 也仍完整保留）。
5. 需要回退 v3：使用 `baselines/v3_full_game/game/` 整套。

## 独立性

- v5 基线 `game/` 的 112 个文件全部为普通文件、`nlink = 1`；与 v4 基线、原始 `sources/xbox360_jpn_extracted/game/` 均无共享文件 ID。清理前的独立性核查记录见 [`../INDEPENDENCE_CHECK_v4_v5.md`](../INDEPENDENCE_CHECK_v4_v5.md)（其中提到的 `build/v5_stage/game` 后续已删除）。
- v5 Xenia 测试环境 `build/xenia_v5_test/` 的 `recent.toml` 在清理后指向本目录的 `game/default.xex`。

## 历史基线

- v2：`dist/xbox360_cn_patch_v2_baseline/`（补丁三文件 + 说明；相对原版只改三个文件）。
- v3：`baselines/v3_full_game/`（完整游戏文件夹，112 文件，6,492,607,800 字节；v3 文本汉化）。
- v4：`baselines/v4_full_game/`（完整游戏文件夹，112 文件，7,919,301,944 字节；新增 182 关典故页；含 v4 文档）。
- v5：本目录（仅术语对齐 18 条 + 等线字库）。

## 后续版本规则（自 v3 起）

- 每个新版本发布前，必须先把**整个游戏文件夹**复制到 `baselines/<版本>_full_game/game/`，并生成全量 `SHA256SUMS.txt`。
- 旧版本基线目录只读保留，不得覆盖、清理或“就地升级”。
- 任何预渲染图片/影片等非纯文本实验，先在独立的实验副本中进行，验证通过并正式发版时再形成新的完整基线。
