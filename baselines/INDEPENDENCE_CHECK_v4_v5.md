# v4 / v5 基线独立性核查（2027-01-01）

> **2027-01-02 清理备注**：本文件是清理前的独立性与硬链接审计记录。清理时已删除逐字节相同的 `build/v5_stage/game/`、`build/final_stage/game/` 及 `experiments/` 下的旧完整游戏副本；`baselines/v4_full_game/` 与 `baselines/v5_full_game/` 保留且未改写。清理后每个版本只保留一份完整基线，详见根目录 `WORKSPACE_CLEANUP_2027-01-02.md`。

## 结论

- **`baselines/v4_full_game/`、`baselines/v5_full_game/`、`build/v5_stage/game/` 是彼此独立的真实文件副本。**
  - v5 基线 `game/`：112 个游戏文件，全部 `nlink = 1`；与 v5 阶段目录、v4 基线、原始源目录的共享文件 ID 均为 **0**。
  - v5 阶段目录 `build/v5_stage/game/`：112 个文件，全部 `nlink = 1`；与 v5 基线、v4 基线、原始源目录共享文件 ID 均为 **0**。
  - v4 基线仍为 112 个文件、全部 `nlink = 1`，未受 v5 构建影响。
  - 原始 `sources/xbox360_jpn_extracted/game/` 仍为 112 个文件（109 个 `nlink=5`、3 个 `nlink=1`），其历史硬链接仅涉及 v4 阶段/实验目录，不涉及 v4 基线、v5 基线或 v5 阶段目录；v5 未改写原始源目录。
- 核查方法：Python `os.stat()` 读取 `st_nlink`、`st_dev`、`st_ino`；另用 `fsutil hardlink list` 与 `fsutil file queryfileid` 抽样复核。
- 数据来源：v5 交付脚本 `analysis/xbox_writeback/v5/make_delivery_v5.py` 的独立性与一致性检查（全部通过）。

## 文件数 / nlink 分布

| 目录 | 文件数 | nlink 分布 | 备注 |
|---|---:|---|---|
| `baselines/v5_full_game/game` | 112 | 全部 1 | v5 冻结基线 |
| `build/v5_stage/game` | 112 | 全部 1 | v5 可玩目录 |
| `baselines/v4_full_game/game` | 112 | 全部 1 | v4 冻结基线 |
| `sources/xbox360_jpn_extracted/game` | 112 | 109×5、3×1 | 原始资料；v4 阶段/实验共用部分素材 |
| `build/final_stage/game` | 112 | 109×5、2×1、1×4 | v4 可玩目录（历史硬链接） |

## 关键文件身份（File ID）

| 文件 | v5 基线 File ID | v5 阶段 File ID | 说明 |
|---|---|---|---|
| `default.xex` | `0x…0b00000008ecbb` | `0x…0f000000064945` | 内容相同，物理独立 |
| `data/linkdata/LINKDATA_BNS.IDX` | `0x…0500000008ecdd` | `0x…0b000000064980` | 内容相同，物理独立 |
| `data/linkdata/LINKDATA_BNS.LNK` | `0x…0500000008ecea` | `0x…0900000006498a` | 内容相同，物理独立 |

（`fsutil file queryfileid` 输出省略前导零；v5 基线这三个核心文件均只有自身一个硬链接。）

## 内容差异范围

- 以 `baselines/v4_full_game/SHA256SUMS.txt` 与 `baselines/v5_full_game/SHA256SUMS.txt` 逐项比较：
  - 仅 `default.xex`、`data/linkdata/LINKDATA_BNS.IDX`、`data/linkdata/LINKDATA_BNS.LNK` 三项哈希不同；
  - 其余 **109 个文件逐字节相同**；
  - v5 阶段目录 `build/v5_stage/game/` 与 v5 基线 SHA256 清单 **112/112 一致**。

## 风险与建议

- v5 基线可安全用于回退；后续若要修 v5 内容，应生成 v6 基线，不要原地改写 `baselines/v5_full_game/` 或 `build/v5_stage/`。
- `build/v5_stage/game/` 可继续用于试玩；对它的改动不会影响 v5 基线。
- 原始 `sources/` 的 109 个历史硬链接素材仍与 v4 阶段/实验共享；这是 v4 之前的既有状态，不影响 v5 基线与 v5 阶段目录。若后续需要彻底解耦原始资料，另行确认。
