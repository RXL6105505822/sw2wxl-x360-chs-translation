# 关卡典故预渲染文字汉化（v4）— 摘要

> 详细报告见 [analysis/prerender_probe/xbox_narrative/README.md](analysis/prerender_probe/xbox_narrative/README.md)。
> **状态（2026-12-30）：182 / 182 个关卡包已完成，并已并入 v4 正式交付与整游戏基线。** v3 基线、v2 基线、PC/Xbox 原始资料均未改动。
>
> **2027-01-02 清理备注**：`build/final_stage/game`、`build/v5_stage/game` 与 `experiments/` 下的旧完整游戏副本已删除；v4 完整游戏只保留 `baselines/v4_full_game/game/`，v4 Xenia 测试环境 `build/xenia_test/` 指向该基线。本文其余涉及旧实验副本的路径均为历史记录，构建脚本与报告保留在 `analysis/prerender_probe/xbox_narrative/`。

## 做了什么

1. **定位载体**：章节典故画面（「長篠撤退戦」等）的滚动正文不是文本，而是每关间章包里的 **1024×2048 预渲染贴图**。
   - Xbox：`LINKDATA_BNS` 条目内第一个 1024×2048 G1TG（BC3/DXT5，16 位字大端）。
   - PC：`ScriptData/intermission/IMxx_yy.bin`（146 个，24 角色）；Xbox 共 182 个（30 角色）。
   - 真田幸村 第一话「長篠撤退戦」=`IM00_00` ↔ XB **2941**；上杉谦信 第一话「川中島の戦い」=`IM05_00` ↔ XB **2965**。
2. **配对**：按角色立绘分组，146 个 PC 关卡与 Xbox **2941–3086** 全部匹配（MSE=0.000）；Xbox **3087–3122**（6 组×6 关）为猛将传新增，PC 无对应。
3. **文本（146 关）**：对 PC 官方繁体文字页做 OCR（RapidOCR PP-OCRv6 整页为主 + Tesseract/Windows OCR/第二遍 RapidOCR 交叉校验），共 1,411 行；人工核图 + 规则修订 96 处（详见 [CORRECTIONS.md](analysis/prerender_probe/xbox_narrative/CORRECTIONS.md)），再转简体并按 v3 术语统一（长筱、铁炮、夹击、立花訚千代 等）。
4. **文本（36 关猛将传）**：PS3 汉化版同位置确有 182 个间章包，但文字页为 **4×4 粗网点半色调**，多种去网/放大/多引擎 OCR 均无法可靠还原，故按「灵活切换」策略改为 **Xbox 日文原页 OCR（RapidOCR，406 行）→ 重译为简体**，严格保持原页段/行结构。6 名武将为：前田利家、长宗我部元亲、伽罗奢、今川义元、佐佐木小次郎、柴田胜家（各 6 话）。
5. **重渲染**：与日文原页同版式的 588×1050 卡片、行距 42、段间空行；统一微软雅黑粗体 33px；超宽行逐行横向压缩（182 页中 min xscale 0.818）。RGB 反色层 + alpha 掩码按 Xbox 原页约定生成，自写 BC3 编码器（146 页 RGB 中位 39.88 dB / alpha 50.03 dB；36 页 R 中位 40.15 dB / A 中位 50.6 dB）。
6. **写回 v4**：从 v3 基线出发，仅替换每关文字页 G1TG 的像素数据；append-only 追加 **182 条**到 BNS（IDX 53,584 B 不变；LNK 2,144,147,456 → **3,570,841,600 B**；总扇区 1,046,947 → 1,743,575）。回读 182 条全等；3,166 条未改条目索引一致；原 LNK 前缀逐字节一致。
7. **实机验证（Xenia canary）**：v4 最终归档中 **柴田胜家 第一话**（猛将传）、**真田幸村 第一话**（本传）显示新译文与滚动正常；**上杉谦信 第一话**在 146 关批量验证过，v4 包含同一 payload。
   证据：[Xenia v4 对照总图](dist/xbox360_cn_patch/screenshots/34_v4_narrative_evidence_sheet.png)、[批量对照图](analysis/prerender_probe/xbox_narrative/test_screens/batch_evidence/xenia_batch_evidence_sheet.png)。

## 结果与产物

| 项目 | 值 |
|---|---|
| 已完成 | **182 / 182** 个关卡包（30 角色） |
| 文本合计 | **1,817 行 / 782 段 / 25,633 字**（146 关 1,411 行 606 段；36 关 406 行 176 段） |
| 标题美术字 | 未改（保留原版金色书法字，如「長篠撤退戦」）；属美术图范围 |
| 正式交付（v4） | `dist/xbox360_cn_patch/`（`default.xex` + v4 BNS + README/manifest/SHA256SUMS/截图） |
| 可玩/基线目录（v4） | `baselines/v4_full_game/game/`（唯一完整副本；原 `build/final_stage/game/` 已清理） |
| 整游戏基线 | `baselines/v4_full_game/`（112 文件、7,919,301,944 B = 7.375 GiB，全量 SHA256SUMS） |
| 历史基线 | `baselines/v3_full_game/`（未动）、`dist/xbox360_cn_patch_v2_baseline/`（未动） |
| 实验副本 | 原 `experiments/xbox_narrative_v4/game/` 与 v4 基线逐字节相同，已于 2027-01-02 清理；保留 README |
| 测试运行目录 | `build/xenia_test/`（清理后 `recent.toml` 指向 `baselines/v4_full_game/game/default.xex`；原实验用 Xenia 已清理） |
| 单关/146 关实验 | 原 `experiments/xbox_narrative_probe/game/`、`experiments/xbox_narrative_batch/game/` 已于 2027-01-02 清理；保留 README |

### v4 哈希

- `default.xex`：5,595,136 B，`54013de4b87a7e3ee4f0eda92b7c25835355694ab1846069b8011bcb6d4a2099`（与 v3 相同，未改）
- `LINKDATA_BNS.IDX`：53,584 B，`24900b3bdb2d82ee870fde21e2ba30b993e78155e3e6dfb9edffdc65cbe3379e`
- `LINKDATA_BNS.LNK`：3,570,841,600 B，`cc13a37f6e7cd6203a93cdf12a5e2b5c44d300a88742fc9f7a78c780811ba7be`
- v3 历史基线：IDX `a368c0ae…c145e`；LNK `6a338199…7cf42`（见 `baselines/v3_full_game/`）。

## 后续可选

1. **标题美术字**如需简体化，需另行重绘/替换（不在本批“正文文字页”范围内）。
2. 其余预渲染图像/影片中的日文（主菜单模式标题、任务/关卡标题、阵营横幅、界面标签、影片内嵌文字等）仍为日文。
3. PS3 汉化版网点文字页不可用；若日后获得非网点高清 PS3 译稿，可作为 36 关译文校对参考。
4. 36 关译文如需润色，改 `moushouden_translate.py` 后重跑译/渲染/构建，并按规则另建 v5 与 v5 基线（v4 基线已冻结，不得原地改）。
