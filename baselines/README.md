# 版本回退基线

自 v3 起，每个正式版本需保留**整个游戏文件夹**，不得覆盖。

| 版本 | 基线位置 | 形态 | 说明 |
|---|---|---|---|
| v2 | `dist/xbox360_cn_patch_v2_baseline/` | 补丁三文件 + 说明/截图/清单 | v2 相对原版仅改动 XEX 与 BNS 三个文件，其余素材未动 |
| v3 | `baselines/v3_full_game/` | **完整游戏文件夹**（112 文件，6.047 GiB）+ 全量 SHA256SUMS | v3 纯文本汉化的整夹回退基线（只读保留） |
| v4 | `baselines/v4_full_game/` | **完整游戏文件夹**（112 文件，7.375 GiB）+ 全量 SHA256SUMS | v4 在 v3 基础上补全 182 个关卡典故文字页（BNS 重新编码；`default.xex` 与 v3 相同）；含 `PATCH_README_v4.md` / `PATCH_MANIFEST_v4.json` / `PATCH_SHA256SUMS_v4.txt` |
| v5 | `baselines/v5_full_game/` | **完整游戏文件夹**（112 文件，7.383 GiB，7,927,692,600 B）+ 全量 SHA256SUMS | v5 在 v4 基础上只改 18 条 XEX 术语并改用等线 21px 字库；BNS 正文/典故页不变，仅字库入口 17 更新；含 `PATCH_README_v5.md` / `PATCH_MANIFEST_v5.json` / `PATCH_SHA256SUMS_v5.txt`；清理后为唯一完整 v5 副本 |

v4 核心哈希：`default.xex` `54013de4…a2099`（同 v3）；`LINKDATA_BNS.IDX` `24900b3b…379e`；`LINKDATA_BNS.LNK` `cc13a37f…a7be`（3,570,841,600 B）。

v5 核心哈希：`default.xex` `e09ec26c…8df33`；`LINKDATA_BNS.IDX` `c9b1896c…0db`；`LINKDATA_BNS.LNK` `384c2ea7…9a45b`（3,579,232,256 B）。v5 相对 v4 仅 `default.xex` 与 BNS 两个文件（IDX/LNK）变化，其余 109 个文件逐字节相同。

独立性核查：v3、v4 基线均为 `nlink=1` 的真实独立副本，详见 [INDEPENDENCE_CHECK_v3_v4.md](INDEPENDENCE_CHECK_v3_v4.md)；v5 基线清理前与 v4 基线、v5 阶段目录互不共享文件，详见 [INDEPENDENCE_CHECK_v4_v5.md](INDEPENDENCE_CHECK_v4_v5.md)（其中 v5 阶段目录已在 2027-01-02 清理时删除）。

2027-01-02 清理：v4 与 v5 在 `build/`、`experiments/` 下的逐字节相同完整游戏副本已删除；每个版本只保留本目录下的一份完整基线。v3/v4/v5 基线、v2 补丁基线、v4/v5 补丁交付均保留；详见根目录 [WORKSPACE_CLEANUP_2027-01-02.md](../WORKSPACE_CLEANUP_2027-01-02.md)。

规则：

1. 新版本先复制整个游戏文件夹到 `baselines/<版本>_full_game/game/`，生成全量 `SHA256SUMS.txt`，再发布。
2. 历史基线目录只增不改；不得覆盖。
3. 预渲染图片/影片等实验在独立实验副本中进行，不触碰基线；正式纳入版本后再冻结新基线。
