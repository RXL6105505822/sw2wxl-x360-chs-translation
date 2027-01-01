# 工作区清理记录（2027-01-02）

本轮按用户要求清理工作区，范围仅限：重复的完整游戏文件夹、自建 7z 压缩包、以及不属于回退基线的早期实验数据。清理前已逐项核对哈希、链接、构建脚本、Xenia 配置与文档引用；**v3/v4/v5 回退基线、v4/v5 官方补丁交付、原始 Xbox 源目录与构建文档/代码均保留**。

## 1. 结果摘要

- 磁盘可用空间：约 **17.44 GB → 45.78 GB**，实际释放约 **28.34 GB**。
- 被删除目录/文件的逻辑体积合计 **53,379,399,110 字节（49.71 GiB）**；实际释放小于逻辑体积，原因是部分被删文件与 `sources/` 或其他保留副本共享硬链接，以及 7z 本身是压缩文件。
- 清理后完整游戏目录只剩：
  - `baselines/v3_full_game/game/`
  - `baselines/v4_full_game/game/`
  - `baselines/v5_full_game/game/`
  - 以及原始资料 `sources/xbox360_jpn_extracted/game/`（非发布副本）。
- `dist/xbox360_cn_patch/`、`dist/xbox360_cn_patch_v2_baseline/`、`dist/xbox360_cn_patch_v5/` 是补丁交付/基线目录（只含三文件或补丁+文档），不是重复的完整游戏文件夹，保留。
- 工作区中已无 `.7z` 文件。

## 2. 删除清单

### 2.1 重复完整游戏副本（保留基线一份）

| 删除目录 | 文件数 / 字节 | 与保留副本的核对结果 |
|---|---:|---|
| `build/final_stage/game/` | 112 / 7,919,301,944 B | 与 `baselines/v4_full_game/game/` 112/112 文件 SHA-256 相同 |
| `experiments/xbox_narrative_v4/game/` | 112 / 7,919,301,944 B | 与 `baselines/v4_full_game/game/` 112/112 文件 SHA-256 相同 |
| `build/v5_stage/game/` | 112 / 7,927,692,600 B | 与 `baselines/v5_full_game/game/` 112/112 文件 SHA-256 相同 |

保留：`baselines/v4_full_game/game/`、`baselines/v5_full_game/game/`；v3 只有 `baselines/v3_full_game/game/` 一份完整副本，未发现重复。

### 2.2 自建 7z 压缩包

| 删除文件 | 大小 |
|---|---:|
| `baselines/v4_full_game.7z` | 4,740,887,451 B |
| `build/v5_stage.7z` | 4,741,735,030 B |

这两个文件是完整游戏目录的压缩产物；在文档/脚本引用扫描中没有发现依赖（0 处）。

### 2.3 早期实验数据（不属回退基线；保留文档/代码）

| 删除内容 | 文件数 / 字节 | 说明 |
|---|---:|---|
| `experiments/pc_playtest/` | 93 / 5,731,617,291 B | PC 试玩副本；`SW2.exe` 哈希 `c01f0d29…a431a` 与原始 PC 可执行文件一致；构建脚本未引用（0 处） |
| `experiments/xbox_narrative_probe/` | 156 / 6,771,507,402 B | 单关原型游戏副本 + 旧实验 Xenia（含存档/缓存）；无保留文档位于该目录 |
| `experiments/xbox_narrative_batch/game/` | 112 / 7,627,355,448 B | 146 关批量中间态；BNS IDX/LNK 哈希 `fd5a9a78…3eda9` / `187f07c0…91e9f`；保留 `README.md` |

清理前已确认：

- 单关原型 / 146 关批量 / v4 实验副本均为 v4 发布过程中的中间产物，最终 182 关成果完整保存在 v4 基线中。
- 146 关批量和单关原型的 BNS 中间态与 v4 最终 BNS 不同；最终 182 关结果在 `baselines/v4_full_game/game/`。
- 构建脚本仍保留在 `analysis/prerender_probe/xbox_narrative/`；如果重新执行 `build_batch.py` / `build_v4.py`，需要先重新生成相应的实验输入目录（原实验完整游戏副本已按要求删除）。

保留的 `experiments/` 内容：

- `experiments/README.md`（新增清理说明）
- `experiments/xbox_narrative_batch/README.md`
- `experiments/xbox_narrative_v4/README.md`

## 3. 依赖修复与文档更新

1. **Xenia 配置**
   - `build/xenia_test/recent.toml` → `baselines/v4_full_game/game/default.xex`
   - `build/xenia_v5_test/recent.toml` → `baselines/v5_full_game/game/default.xex`
   - 清理后用更新后的 `build/xenia_v5_test/` 直接从 v5 基线启动，成功进入游戏开场影片，确认该路径可运行。原实验用 Xenia 已删除。
2. **v5 构建/验证脚本**
   - `analysis/xbox_writeback/v5/verify_v5.py`：去掉对 `build/final_stage` 的依赖；改为检查分析目录产物与冻结的 v5 基线；清理后重新运行：**50 项检查全部通过**。
   - `analysis/xbox_writeback/v5/make_delivery_v5.py`：去掉对 `build/v5_stage` 的依赖；改为核对 build 输出与 v5 基线，重新生成 `delivery_manifest.json` 和基线文档副本。重新运行通过。
   - `analysis/xbox_writeback/v5/verification_v5.json`、`dist/xbox360_cn_patch_v5/delivery_manifest.json`、`baselines/v5_full_game/PATCH_MANIFEST_v5.json` 已更新为 50 项检查（原 53 项中含 3 项已删除 v4 stage 的检查）。
3. **文档**
   - 更新了根 `README.md`、v5 README、v3/v4/v5 基线 README、v5 交付说明、v4/v2 历史回退说明、`NARRATIVE_PRERENDER_LOCALIZATION.md`、`analysis/prerender_probe/xbox_narrative/README.md`、实验 README，以及两个独立性核查文档的清理备注。
   - 清理后现行路径均指向 `baselines/*/game/`；历史构建细节保留，但已用清理备注说明旧实验副本不再存在。
   - 未改写任何版本基线的游戏文件；仅更新了基线内的说明文档以反映单副本状态。

## 4. 清理后验证

| 检查 | 结果 |
|---|---|
| v3 基线全量（112 文件） | 112/112 通过；`SHA256SUMS.txt` SHA-256 `5ebd8e3a…74f87` |
| v4 基线全量（112 文件） | 112/112 通过；`SHA256SUMS.txt` SHA-256 `1fd56563…8eafdc` |
| v5 基线全量（112 文件） | 112/112 通过；`SHA256SUMS.txt` SHA-256 `ca627918…7bb86` |
| v4 官方补丁 vs v4 基线 | 三文件哈希全部一致 |
| v5 官方补丁 vs v5 基线 | 三文件哈希全部一致 |
| v5 静态验证 | 50/50 通过（含 XEX basefile 仅 42 字节槽位内变化、字体实际使用字符零越界、BNS 仅入口 17 变化） |
| v5 BNS 正文 | 25,628/25,628 行通过，0 失败 |
| 原始 Xbox 源 | `default.xex` 哈希 `04b69475…1a8cb`、`LINKDATA_BNS.LNK` 哈希 `98879c83…94c078` 与清理前一致 |
| Xenia v5 实机路径 | 清理后已从 `baselines/v5_full_game/game/default.xex` 启动到开场影片 |
| 残留 7z | 0 |
| 残留完整游戏副本 | 仅 v3/v4/v5 基线 + 原始 sources；无 `build/*_stage/game`、无 `experiments/*/game` |

## 5. 明确保留（未删）

- `baselines/v3_full_game/`、`baselines/v4_full_game/`、`baselines/v5_full_game/`：整游戏回退基线。
- `dist/xbox360_cn_patch/`（v4 官方交付）、`dist/xbox360_cn_patch_v5/`（v5 官方交付）、`dist/xbox360_cn_patch_v2_baseline/`（v2 补丁基线）。
- `sources/xbox360_jpn_extracted/`：原始 Xbox 解包资料（只读）。
- `analysis/` 全部构建脚本、审计报告、数据、证据截图与 `tools/`、`references/`。
- `build/xenia_test/`、`build/xenia_v5_test/`：两套 Xenia 测试配置与存档副本。
- `dist` 中的补丁三文件虽与基线对应文件内容相同，但它们属于正式交付/安装包，不是完整游戏文件夹；本轮未删除。若后续希望进一步压缩空间，可另行决定是否只保留补丁压缩包或仅保留基线。

## 6. 后续注意

- 现在试玩 v5 请使用 `build/xenia_v5_test/`（指向 v5 基线），或复制 `baselines/v5_full_game/game/` 到独立目录；**不要原地修改基线**。
- 试玩 v4 使用 `build/xenia_test/`（指向 v4 基线）。
- 后续若要修改 v5，请新建 v6 与 `baselines/v6_full_game/`，不要原地覆盖 v5 基线。
- 历史 v4 中间重建脚本依赖的 `experiments/*/game` 中间输入已删除；最终 v4/v5 结果与基线不受影响。
