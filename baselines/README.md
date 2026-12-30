# 版本回退基线

自 v3 起，每个正式版本需保留**整个游戏文件夹**，不得覆盖。

| 版本 | 基线位置 | 形态 | 说明 |
|---|---|---|---|
| v2 | `dist/xbox360_cn_patch_v2_baseline/` | 补丁三文件 + 说明/截图/清单 | v2 相对原版仅改动 XEX 与 BNS 三个文件，其余素材未动 |
| v3 | `baselines/v3_full_game/` | **完整游戏文件夹**（112 文件，6.047 GiB）+ 全量 SHA256SUMS | v3 纯文本汉化的整夹回退基线（只读保留） |
| v4 | `baselines/v4_full_game/` | **完整游戏文件夹**（112 文件，7.375 GiB）+ 全量 SHA256SUMS | v4 在 v3 基础上补全 182 个关卡典故文字页（BNS 重新编码；`default.xex` 与 v3 相同）；含 `PATCH_README_v4.md` / `PATCH_MANIFEST_v4.json` / `PATCH_SHA256SUMS_v4.txt` |

v4 核心哈希：`default.xex` `54013de4…a2099`（同 v3）；`LINKDATA_BNS.IDX` `24900b3b…379e`；`LINKDATA_BNS.LNK` `cc13a37f…a7be`（3,570,841,600 B）。

独立性核查（2026-12-30）：v3、v4 均为 `nlink=1` 的真实独立副本，无软链接/junction/硬链接，互不共享文件；详见 [INDEPENDENCE_CHECK_v3_v4.md](INDEPENDENCE_CHECK_v3_v4.md)。

规则：

1. 新版本先复制整个游戏文件夹到 `baselines/<版本>_full_game/game/`，生成全量 `SHA256SUMS.txt`，再发布。
2. 历史基线目录只增不改；不得覆盖。
3. 预渲染图片/影片等实验在独立实验副本中进行，不触碰基线；正式纳入版本后再冻结新基线。
