# v3 / v4 基线独立性核查（2026-12-30）

> **2027-01-02 清理备注**：本文件是清理前的独立性与硬链接审计记录。清理时已删除 `build/final_stage/game/` 以及 `experiments/` 下的旧完整游戏副本；`baselines/v3_full_game/` 与 `baselines/v4_full_game/` 保留且未改写。清理后每个版本只保留一份完整基线，详见根目录 `WORKSPACE_CLEANUP_2027-01-02.md`。

## 结论

- **`baselines/v3_full_game/` 与 `baselines/v4_full_game/` 是两个完全独立的真实文件夹副本。**
  - 每个目录：7 个目录（含根）、**117 个文件**（112 个游戏文件 + 5 个说明/清单/哈希文档），全部为普通文件。
  - **117 / 117 个文件 `nlink = 1`**（无硬链接）；整棵树 **0 个重解析点**（无符号链接、无 junction、无挂载点）。
  - 两目录之间按“卷序列号 + File ID”比对：**共享文件 0 个**。
  - 与 `build/final_stage/game`、`dist/xbox360_cn_patch`、`dist/xbox360_cn_patch_v2_baseline`、`sources/xbox360_jpn_extracted/game`、3 个 `experiments/*/game` 交叉比对：**共享文件均为 0 个**。
  - 内容相同的文件（例如 `default.xex` 以及 109 个未改动素材）在 v3、v4 中是**各自独立的物理文件**（File ID 不同、`nlink = 1`）；BNS 两个文件的尺寸/内容本来就不同。
- 核查方法：Win32 `CreateFileW(FILE_FLAG_OPEN_REPARSE_POINT | FILE_FLAG_BACKUP_SEMANTICS)` + `GetFileInformationByHandle` 取卷序列号、File ID、`nNumberOfLinks`；`os.lstat` 检查 `FILE_ATTRIBUTE_REPARSE_POINT`；另用 PowerShell `Get-ChildItem -Recurse -Force | Where-Object { $_.Attributes -band ReparsePoint }` 与 `fsutil hardlink list` 抽样复核。原始数据见 `analysis/prerender_probe/xbox_narrative/v4/independence_check.json`。

## 关键文件身份（Win32）

| 文件 | v3 大小 / File ID / nlink | v4 大小 / File ID / nlink | 说明 |
|---|---|---|---|
| `game/default.xex` | 5,595,136 / 3096224743872808 / 1 | 5,595,136 / 562949954454189 / 1 | 内容相同（SHA-256 `54013de4…a2099`），物理独立 |
| `game/data/linkdata/LINKDATA_BNS.IDX` | 53,584 / 2814749767162177 / 1 | 53,584 / 281474977743542 / 1 | 内容不同（v3 `a368c0ae…c145e`；v4 `24900b3b…379e`） |
| `game/data/linkdata/LINKDATA_BNS.LNK` | 2,144,147,456 / 3096224743872835 / 1 | 3,570,841,600 / 281474977743544 / 1 | 内容不同（v3 `6a338199…7cf42`；v4 `cc13a37f…a7be`） |

（卷序列号均为 `1154051407`，即 `44C9-6D4F`。）

## 各目录交叉核验

| 目录 | 文件数 | 重解析点 | nlink 分布 | 与 v3 共享 | 与 v4 共享 |
|---|---:|---:|---|---:|---:|
| `baselines/v3_full_game` | 117 | 0 | 全部 1 | — | **0** |
| `baselines/v4_full_game` | 117 | 0 | 全部 1 | **0** | — |
| `build/final_stage/game` | 112 | 0 | 1×2、4×1、5×109 | 0 | 0 |
| `dist/xbox360_cn_patch` | 31 | 0 | 全部 1 | 0 | 0 |
| `dist/xbox360_cn_patch_v2_baseline` | 16 | 0 | 全部 1 | 0 | 0 |
| `sources/xbox360_jpn_extracted/game` | 112 | 0 | 1×3、5×109 | 0 | 0 |
| `experiments/xbox_narrative_v4/game` | 112 | 0 | 1×2、4×1、5×109 | 0 | 0 |
| `experiments/xbox_narrative_batch/game` | 112 | 0 | 1×2、4×1、5×109 | 0 | 0 |
| `experiments/xbox_narrative_probe/game` | 112 | 0 | 1×2、4×1、5×109 | 0 | 0 |

## 附带发现：工作目录之间的既有硬链接（不涉及 v3/v4 基线）

这些硬链接是早期为节省空间按设计建立的（文档中已有“实验目录勿原地改写”的说明），**不是本次 v4 发布产生的，也不影响两个基线**：

- **`build/final_stage/game`**：109 个未改动素材 `nlink = 5`（= build + 原始 sources + 3 个实验副本）；`default.xex` `nlink = 4`（= build + 3 个实验副本，**不在 sources 中**）；BNS IDX/LNK 为独立文件（`nlink = 1`）。
- **`sources/xbox360_jpn_extracted/game`**：109 个素材与 build/实验共享（`nlink = 5`）；但**原始 `default.xex`（原始 5,648,384 B）与原始 BNS IDX/LNK（LNK 2,063,675,392 B）都是 `nlink = 1` 的独立文件**，未被链接。
- **3 个 `experiments/*/game` 目录**：各自 110 个文件与 build 共享；各自的 BNS IDX/LNK 是独立副本。
- **`dist/xbox360_cn_patch`**、**`dist/xbox360_cn_patch_v2_baseline`**：全部独立（`nlink = 1`）。

### 风险与建议

- 对 v3/v4 基线：**无风险**，它们与任何工作目录都不共享物理文件；任何对 build/实验/sources 的改动都不会影响基线。
- 对原始资料：`sources` 的 109 个非关键素材与 `build`/实验副本共享存储。**若在 build 或实验目录中原地改写这些文件，sources 中对应文件也会被改写**。v4 发布只覆盖了 build 的 BNS IDX/LNK（二者在 build 中为独立文件）；`default.xex` 虽与 sources 的原始文件同名，但并非同一物理文件（File ID 不同），且 v4 未改它。因此本次发布未影响 sources 中任何文件。
- 如需彻底解耦：
  - **方案 A（推荐，省空间）**：把 `sources/xbox360_jpn_extracted/game` 的 109 个硬链接文件替换为字节相同的独立副本，约需 **4.04 GiB** 额外空间（当前空闲约 34.2 GiB）。
  - **方案 B**：把 `build` + 3 个实验副本的 109 个文件全部解链，并把 `default.xex`（当前在 build + 3 个实验间 `nlink=4`）也各自独立，约需 **16.2 GiB** 额外空间；即可让 build、实验、sources 三者互不共享。
- 两种方案都只改“文件是否为同一物理文件”，不改内容与哈希；当前尚未执行，待确认。
