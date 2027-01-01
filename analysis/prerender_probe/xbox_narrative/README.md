# Xbox 360《战国无双2 with 猛将传》关卡典故预渲染文字汉化（v4 最终版）

> 状态：**182 / 182 个关卡包已完成简体中文替换**（146 关 PC 官方文案转写 + 36 关猛将传新增武将重译），已并入 **v4 正式交付**（`dist/xbox360_cn_patch/`）与整游戏基线（`baselines/v4_full_game/`），并在 Xenia 实机验证 真田幸村、上杉谦信、柴田胜家 第一话。
> `baselines/v3_full_game/` 原样保留；实验游戏副本已于 2027-01-02 清理，`experiments/` 仅保留说明文档，构建报告/脚本仍在本目录。
>
> **2027-01-02 清理备注**：`build/final_stage/game`、`build/v5_stage/game` 以及 `experiments/*/game` 旧完整游戏副本已删除；v4 完整游戏现只保留在 `baselines/v4_full_game/game/`，v4 Xenia 测试环境为 `build/xenia_test/`（指向该基线）。本目录的构建脚本与报告保留作记录；依赖旧实验游戏目录的中间步骤需先按脚本重建相应输入。

## 1. 结论速览

| 项目 | 结果 |
|---|---|
| 载体 | 每关一个间章包：Xbox `LINKDATA_BNS` 条目内 13/14 张 G1TG 0040，其中**第一个 1024×2048 图**是整页预渲染文字（非文本表） |
| 对应关系 | PC `LINKDATA_DNS_TWN` → `ScriptData/intermission/IMxx_yy.bin`（146 个，24 角色）；Xbox 182 个（30 角色） |
| 配对 | 立绘缩略图 MSE=0.000：146 个 PC 关卡 = Xbox 条目 **2941–3086**（前 24 组）；Xbox **3087–3122**（6 组×6 关）为猛将传新增，PC 无对应 |
| 首关定位 | 真田幸村 第一话「長篠撤退戦」= PC `IM00_00`（DNS 258）↔ Xbox BNS **2941** |
| 文本来源 | 146 关：PC 官方繁体中文页 OCR → 简体化（OpenCC + v3 术语）→ 按 PC 页原始段/行结构重渲染；36 关：Xbox 日文原页 OCR（406 行）→ 重译为简体（PS3 汉化版同位置为 4×4 网点，实测 OCR 不可用） |
| 最终结果 | **182 页 / 1,817 行 / 782 段**全部替换（146 页 1,411 行 606 段；36 页 406 行 176 段） |
| 正式归档 | `dist/xbox360_cn_patch/`（`default.xex` + v4 BNS IDX/LNK）；`baselines/v4_full_game/game/` 为 v4 唯一完整可玩/基线目录（原 `build/final_stage/game/` 已清理） |
| 整游戏基线 | `baselines/v4_full_game/`（112 文件、7.375 GiB，全量 SHA256SUMS）；v3 基线 `baselines/v3_full_game/` 未改 |
| 实机验证 | Xenia：真田幸村 第一话（XB2941）、上杉谦信 第一话（XB2965）、柴田胜家 第一话（XB3117）均显示简体中文，滚动、立绘、地图、背景切换正常 |

## 2. 技术发现

### 2.1 资源形态与定位

- 章节典故画面（标题美术字 + 立绘 + 地图/战场背景 + 半透明暗面板内白字向上滚动）的正文是 **1024×2048 预渲染贴图**，放在每关的间章包里；不是 TL、不是 BNS 文本表。
- Xbox 间章包结构（G1TG 0040，大端）：第一个 1024×2048 图 = 文字页；第二个 1024×2048 图 = 角色立绘；另有 512×128/256×128 标题美术字、1024×1024 背景等。
- **字节序**：Xbox `G1TG 0040` 的 BC3 数据是“每 16 位字大端”。`stored = swab16(标准BC3)`；解码时先 `swab16` 再按 DDS DXT5 解。PC `GT1G 0500` 为标准小端 BC3（直接解）。
- **通道约定（两者极性相反）**：
  - PC 页：RGB 直接是显示色（笔画芯 ~206 浅灰、描边 ~41 深灰、卡底 255 白、卡外 0），alpha = 笔画+约2px描边覆盖率。
  - Xbox 页：RGB 为反色层（芯 ~41、描边 ~206、卡底 255、卡外 0），alpha 同上；着色器按 `屏幕 = (255-RGB)×A + 面板×(1-A)` 合成 → 浅灰字 + 深灰描边。
  - 新页按 **Xbox 约定**生成（芯 41 / 描边 206 / 卡底 255），实机效果与 PC 官图一致。
- **版式**：卡片 588×1050（贴图内 (0,0)–(587,1049)）；行距 42px；段间空 1 行（下一段首行 = 上段末行 + 84px）；首行字顶 y=5；左边界 x=6。PC 官方页对超长行做逐行横向压缩（长行每字约 26px），短行正常。

### 2.2 PC ↔ Xbox 配对

`pairing.py`：按“第二个 1024×2048 图（立绘）”缩略图分组，PC 24 组与 Xbox 前 24 组逐一匹配，MSE 全部 **0.000**（第二候选 > 3000），组内同序对应。详见 `pairing.json`（`entry_pairs` 146 条）。

| Xbox 组 | 条目 | PC 组 | 话数 |
|---|---|---|---|
| 0 | 2941–2946 | IM00 | 6 |
| … | … | … | … |
| 14 | 3025–3031 | IM19 | 7 |
| 15 | 3032–3038 | IM20 | 7 |
| 23 | 3081–3086 | IM28 | 6 |
| **未匹配** | **3087–3122** | —（猛将传新增，6 组×6） | 36 |

## 3. 流程（146 关 PC 配对）

### 3.1 OCR 文本提取（`ocr_*.py`）

PC 官图 OCR 难点：字形为“浅色笔画芯 + 深色描边”，直接 OCR 会把描边当空心字。解决：取 `alpha>160 & R>128` 的**笔画芯**二值化（黑字白底、2×放大），OCR 识别率极高。

- 主引擎：**RapidOCR 3.10.1（PP-OCRv6）整页检测+识别**（`ocr_rapid_all.py`，146 页 / 1411 行全部 1:1 检出，无缺行/多行）。
- 交叉校验：Tesseract 5.4 chi_tra（`ocr_tess.py`）、Windows OCR zh-Hans（`winocr_batch.ps1`）、第二遍 RapidOCR（宽阈值笔画图，`ocr_rapid_pass2.py`）。
- 质检：三引擎比对（`ocr_finalize.py`，212 行三引擎不一致，抽查显示 RapidOCR 几乎全对）；两遍 RapidOCR 仅 **9 行**不同，其中 8 行为已知待修项，新发现 1 行（IM05_04「龙虎斗」）。
- 人工核图：对可疑行生成 PC 原图对照表（`ocr_test/review_0.png`、`review_1.png` 等）逐条确认。
- 修订：`ocr_correct.py` → **96 处**（详见 `CORRECTIONS.md`）：著→着 60、己→已 12、挟击→夹击 10、暗千代→訚千代 6、豊臣→丰臣 1、。。→。1、其他 6（争门→争斗、城砦一→城砦— 等）。
- 简繁与术语：OpenCC t2s + 覆盖 `长筿→长筱`、`铁砲→铁炮`；与 v3 译文核对（大坂 204 次、姊川 56 次、夹击 15 次、立花訚千代 27 次、宁宁、贱岳、杂贺孙市、岛津义弘、直江兼续、丰臣秀赖 等一致）。保留 PC 官方用词（坏灭、名族、島津家義弘 等）。
- 最终文本：`stage_texts_final.json`（146 页，blocks 按 PC 原页段/行结构）。

### 3.2 渲染（`render_page_general.py` / `render_all.py`）

- 字体：`C:/Windows/Fonts/msyhbd.ttc`（微软雅黑 Bold，与 v3 字库同源），**统一 33px**（墨迹高 ~33px，接近 Xbox 日文原页 31–32px；PC 原页 35px）。
- 规则：固定网格（行距 42、段间空行、首行 y=5、左 x=6），**仅对超出卡片宽度的行做横向压缩**（`min_xscale=0.818`，最大右边界 582 ≤ 584，最大底 793 ≤ 1040）；236/1411 行被压缩，其余保持原宽。
- 生成：RGB 反色层（填 41/描边 206/底 255）+ alpha（填充+2px 描边覆盖率），卡外 (0,0,0,0)。
- 编码：自写 numpy BC3/DXT5 编码器（`bc3.py`），`stored = swab16(标准BC3)`。往返质量：RGB 中位 PSNR 39.88 dB（min 38.08），alpha 中位 50.03 dB（min 48.25）。
- 产物：`render_batch/IMxx_yy_rgba.png`（146 张 1024×2048）、`_preview.png`（面板模拟预览）、`render_batch_report.json`。
- 抽查：`render_batch/batch_preview_contact.png`。

### 3.3 写回（`build_batch.py`，146 关批量实验）

- 基址：`build/final_stage/game`（v3）。实验目录：`experiments/xbox_narrative_batch/game`（除 BNS.IDX/LNK 外均为指向 v3 的硬链接，**不要原地改写**）。
- 每条目：解压 → 仅替换第一个 1024×2048 G1TG 的像素数据（`hdr_off+8` 起 2,097,152 B），其余 G1TG/字节逐一断言不变 → append-only raw 写入新 LNK，更新 IDX。
- 结果：追加 **146 条**，总扇区 1,046,947 → **1,601,023**；LNK 2,144,147,456 B → **3,278,895,104 B**（+1,134,747,648 B ≈ 1.06 GiB）；IDX 53,584 B 不变大小。
- 回读校验：146 条 `raw` 全部与预期 payload 相等（bad=0）；**3087–3122 共 36 条逐字节等于 base**；`default.xex` 未改。

### 3.4 实机验证（146 关批量实验）

- 原型单关：`experiments/xbox_narrative_probe/game`（仅 XB 2941），已验证正文 5 段全部滚动显示。
- 批量版：`experiments/xbox_narrative_batch/game`：
  - 真田幸村 第一话「長篠撤退戦」：段落 1「天正三年 (1575)，武田信玄逝世之后，/继承其衣钵的胜赖，/为实现其父的遗志而强行上洛。」与段落 4「在铁炮三段的一齐射击面前，/战国最强的武田骑马军团，/便毫无反抗余地地坏灭了。」正常显示。
  - 上杉谦信 第一话「川中島の戦い」：开头「拥有神之军略的越后之龙—上杉谦信。」及中段「…永禄四年 (1561)，/再度展开了第四次的交战。」正常显示（2 行组版式）。
- 证据截图：`test_screens/batch_evidence/xenia_batch_evidence_sheet.png`（另有单帧 PNG）。

## 4. 猛将传新增 36 关（XB 3087–3122）

### 4.1 PS3 汉化版评估（已实测，弃用）

- PS3 汉化版 `EX_LINKDATA_PS3`（BLJM61092）BNS **3265–3446** 恰有 182 个连续间章包，数量与 Xbox 一致；包内顺序不同（例如 3360 = 長篠撤退戦）。PS3 目录内无额外译文文档。
- PS3 汉化版文字页 alpha 为 **4×4 粗网点半色调**：字形由低值灰块（36–43/73）与白色网点（255）构成，有效笔画覆盖率极低。实测直接二值化、低阈值（8–110）、高斯模糊（σ 1–2.5）、形态学闭运算/膨胀（3×3/5×5）、中值滤波（5×5）、4×4 块均值/最大值池化、灰度反色放大、2–3× 放大、多组阈值与 RapidOCR 多参数（Tesseract 亦试）均无法稳定识别（多数返回 0 行或乱码）；放大后连人眼亦难辨。
- PS3 原版页 alpha 是清晰日文（可作对位），但汉化页不可用。PS3 贴图 RGB/alpha 为 PS3 专用布局（棋盘/噪声），无法用于立绘像素配对。
- **结论：不套用 PS3 文字页，改走「Xbox 日文原页 OCR + 重译」**（用户已授权按 OCR 效果灵活切换）。
- 探测脚本/产物：`ps3_text_probe.py`、`ps3_probe/`、`ps3_new/`（保留为评估记录）。

### 4.2 角色与关卡（6 名猛将传武将 × 6 话）

| BNS 条目 | 武将 | 关卡（6 话） |
|---|---|---|
| 3087–3092 | 前田利家 | 桶狭间之战、金崎撤退战、大坂湾之战、四国征伐、贱岳之战、天正御前仕合 |
| 3093–3098 | 长宗我部元亲 | 四国征伐、九州征伐、小田原城攻略战、杭濑川之战、关原之战、信长四国征伐 |
| 3099–3104 | 伽罗奢 | 姊川之战、三方原之战、大坂湾之战、杂贺攻伐、大坂屋敷脱出战、贱岳之变乱入 |
| 3105–3110 | 今川义元 | 川中岛之战、小谷城防卫战、九州征伐、小田原城攻略战、关原之战、桶狭间之战 |
| 3111–3116 | 佐佐木小次郎 | 海贼讨伐战、杭濑川之战、关原之战、京洛动乱、大坂之阵、天正御前仕合乱入 |
| 3117–3122 | 柴田胜家 | 桶狭间之战、长筱之战、小谷城攻略战、武田歼灭战、贱岳之战、本能寺之变 |

### 4.3 日文原页 OCR 与重译

- `xb_moushouden_extract.py`：从 36 包提取标题、立绘、文字页 RGB/alpha，并实测每页行框/段结构 → `moushouden/moushouden_layout.json`、`text_{eid}_rgb.png`、`titles_3087_3122.png`、`portraits_groups.png`。
- `moushouden_ocr.py`：RapidOCR PP-OCRv6 整页（白底合成、裁 700×1300、2× 放大）→ `moushouden/ocr_jp.json`、`ocr_jp.txt`。**36 页识别行数全部等于版式实测行数**（合计 406 行）。个别 OCR 小瑕疵（如 3087「だるう」、引号『」）在翻译时按原文语义处理；3094 末行 OCR 为「121」，人工核图确认为「豊臣軍先鋒として上陸した。」；3095 末段已放大核对。
- `moushouden_translate.py`：36 页简体译文，严格保持原页 `block_sizes` 与行结构（程序校验 0 问题）→ `moushouden/stage_texts_36.json`（36 页、406 行、176 段、4,780 字，最长行 21 字）。术语与 v3 统一：东海道第一弓取、伽罗奢、细川忠兴、野一色赖母、岩流岛、蹴鞠、贱岳之变、姊川、桶狭间、金崎、大坂、关原、长筱、织田信长、羽柴秀吉/丰臣秀吉、柴田胜家、前田利家、长宗我部元亲、今川义元、佐佐木小次郎 等；保留原页人名/地名（信亲、信孝 等）。
- `moushouden_render.py`：使用与 146 关相同的 `render_page_general.py`（33px 统一字号 + 逐行横向压缩）→ `moushouden/render/XB{eid}_rgba.png`、`_preview.png`、`render_report.json`。36 页 406 行中仅 13 行压缩（min xscale **0.8324**），最大右边界 582、最大底 836，无溢出；`preview_contact.png` 抽查通过。

### 4.4 并入 v4 归档（`build_v4.py`）

- 以 v3 `build/final_stage/game`（BNS）为 base，146 条复用已校验的 `experiments/xbox_narrative_batch` payload，36 条新编码（BC3 → G1TG 替换），经 `bns_patch.patch_archive` append-only 写至 `experiments/xbox_narrative_v4/game` 验证，再正式发布。
- 结果：追加 **182 条**；总扇区 1,046,947 → **1,743,575**；LNK 2,144,147,456 → **3,570,841,600 B**；IDX 53,584 B。回读 182 条 payload 全等（bad=0）；3,166 条未改条目索引一致；原 LNK 前缀逐字节一致；36 页 PSNR：R min 38.53 / 中位 40.15 dB，A min 49.1 / 中位 50.6 dB。报告 `v4/build_v4_report.json`。
- 正式写入：`build/final_stage/game/data/linkdata/`、`dist/xbox360_cn_patch/data/linkdata/`；`default.xex` 与 v3 相同、未改。随后整夹复制建立 `baselines/v4_full_game/` 并生成全量 `SHA256SUMS.txt`。

## 5. 实机验证（Xenia canary，v4 最终归档）

- **猛将传 柴田胜家 第一话「桶狭間の戦い」**（XB 3117）：「永禄三年 (1560)，／东海道第一弓取‧今川义元／率领大军从骏府出发，目标直指京都。」以及中段「胜家等人的军队连今川军的十分之一都不到。然而，胜家为守护织田家，毅然迎向了今川的大军。」正常显示。
- **本传 真田幸村 第一话「長篠撤退戦」**（XB 2941）：换装 v4 后回归正常。
- **本传 上杉谦信 第一话「川中島の戦い」**（XB 2965）：146 批量验证过，v4 包含同一 payload（逐字节相同）。
- 证据：`test_screens/v4_evidence/XB3117_chaibata_01..05.webp`、`XB2941_yukimura_01/02.webp`、`batch_evidence/batch_IM05_00_scroll_00.png`；交付截图 `dist/xbox360_cn_patch/screenshots/30`–`34`。
- 启动（清理后现行路径）：`build/xenia_test/xenia_canary.exe`，其 `recent.toml` 已指向 `baselines/v4_full_game/game/default.xex`；也可直接加载该基线 `default.xex`。存档槽 1 有 32 名武将（含猛将传 6 名）；Start = 键盘 X 可跳过影片；真田幸村默认，右移 4 次 = 上杉谦信，左移 1 次（名单末尾）= 柴田胜家。无手柄时键盘映射 A=`;`、B=`'`、方向=Ctrl+W/A/S/D。

## 6. 归档哈希

| 文件 | 大小 | SHA-256 |
|---|---:|---|
| v3 base `LINKDATA_BNS.IDX`（未改，历史） | 53,584 | `a368c0ae1069b8621edf66e3e1de3a87f17ddcca479d182fcf1e27f5552c145e` |
| v3 base `LINKDATA_BNS.LNK`（未改，历史） | 2,144,147,456 | `6a338199932a496719b22354e3cf595248f2dee3436ba4600bf62cdc4407cf42` |
| `default.xex`（v3 = v4，未改） | 5,595,136 | `54013de4b87a7e3ee4f0eda92b7c25835355694ab1846069b8011bcb6d4a2099` |
| 146 关批量实验 `LINKDATA_BNS.IDX` | 53,584 | `fd5a9a78d0fe5b1427147165b8a73b5135fbe6854e3b4996e4962b147473eda9` |
| 146 关批量实验 `LINKDATA_BNS.LNK` | 3,278,895,104 | `187f07c0c9381ce3124a4b7c0537e67ae5eb83e2d9f5f9eaa48b047dc8a91e9f` |
| **v4 最终 `LINKDATA_BNS.IDX`** | 53,584 | `24900b3bdb2d82ee870fde21e2ba30b993e78155e3e6dfb9edffdc65cbe3379e` |
| **v4 最终 `LINKDATA_BNS.LNK`** | 3,570,841,600 | `cc13a37f6e7cd6203a93cdf12a5e2b5c44d300a88742fc9f7a78c780811ba7be` |

v4 的 `dist/xbox360_cn_patch/` 与 `baselines/v4_full_game/game/` 的 BNS 哈希一致；原 `build/final_stage/game/` 曾为同一内容的第三份副本，已于 2027-01-02 清理。v3 基线只读保留。

## 7. 未完成 / 后续建议

1. **标题美术字**（每包 512×128/256×128 金色书法字，如「長篠撤退戦」）：属美术图，本轮未改，保留日文原版；如要彻底本地化需另做书法字重绘/替换。
2. **其余预渲染图像/影片中的日文**：主菜单模式标题与底部说明、任务/关卡标题、阵营横幅、界面标签、角色属性标签、影片内嵌文字等，不在本批“典故正文文字页”范围内。
3. **36 关译文如需润色**：改 `moushouden_translate.py` → 重跑 `moushouden_translate.py`、`moushouden_render.py`，再以 v3 `build/final_stage/game` 为 base 重跑 `build_v4.py`；注意 v4 基线已冻结，后续修改须另建 v5 并新建基线，不得原地改写 v4 基线。
4. **PS3 汉化版文字页**资料已在 `ps3_probe/`、`ps3_new/` 留档；若以后获得非网点高清 PS3 译稿，可作为校对参考。
5. 146 关 OCR 流程的 96 处修订及保留项见 `CORRECTIONS.md`；如发现个别文本仍需润色，可改 `stage_texts_final.json` 后重跑 `render_all.py` 与 `build_v4.py`（同 v5 规则）。

## 8. 目录与文件清单

```
analysis/prerender_probe/xbox_narrative/
  README.md                    本文件
  CORRECTIONS.md               OCR 文本修订清单（96 处 + 保留项）
  bc3.py                       BC3/DXT5 编码器、swab16、DDS 头/解码
  pairing.py / pairing.json    PC↔Xbox 配对
  layout_scan.py / layout_scan.json   版式测量
  pc_pages/                    PC 文字页解码 RGBA（146 张，IM{c}_{s}_pc.png）
  ocr_prep.py / ocr_lines/     1411 行 fill-only 裁剪图（2×）
  ocr_tess.py / ocr_tess.tsv   Tesseract chi_tra 结果
  winocr_batch.ps1 / ocr_win.tsv  Windows OCR zh-Hans 结果
  ocr_rapid_all.py / ocr_rapid_pages.json   RapidOCR PP-OCRv6 主识别（146 页）
  ocr_rapid_pass2.py / ocr_rapid_pages2.json 宽阈值第二遍
  ocr_finalize.py / ocr_finalized.json / qa_flags.txt  三引擎汇总与 212 行分歧表
  ocr_pass2_diffs.txt          两遍 RapidOCR 的 9 行差异
  ocr_correct.py / stage_texts_final.json  修订与最终文本库（146 关）
  ocr_test/                    对照图（review_0/1.png、ellipsis_zoom.png 等）
  render_page_general.py       通用版式渲染器（固定 33px + 逐行压缩）
  render_all.py / render_batch/  146 页渲染、预览、报告
  build_stage.py / prototype/  单关原型（XB 2941）产物
  build_batch.py / batch/batch_report.json  146 关批量写回报告
  xb_moushouden_extract.py / moushouden/   36 关标题/立绘/文字页提取、版式、日文页
  moushouden_ocr.py / moushouden/ocr_jp.{json,txt}   36 页日文原页 OCR
  moushouden_translate.py / moushouden/stage_texts_36.json   36 页重译文本
  moushouden_render.py / moushouden/render/   36 页渲染、预览、报告
  ps3_text_probe.py / ps3_probe/ / ps3_new/   PS3 汉化版文字页评估（网点不可用）
  build_v4.py / v4/build_v4_report.json   182 关 v4 归档构建与回读校验
  update_delivery_v4.py        v4 交付文档/截图/清单/基线同步脚本
  test_screens/                Xenia 实机截图（prototype、batch_evidence、v4_evidence）
experiments/xbox_narrative_probe/       已清理（原单关原型与实验 Xenia）
experiments/xbox_narrative_batch/game   已清理（仅保留 README；146 关批量实验）
experiments/xbox_narrative_v4/game      已清理（仅保留 README；与 v4 基线逐字节相同）
dist/xbox360_cn_patch/                  v4 正式交付（三文件 + README/manifest/SHA256SUMS/截图）
baselines/v4_full_game/                 v4 整游戏基线（完整 112 文件 + 全量 SHA256SUMS）
NARRATIVE_PRERENDER_LOCALIZATION.md     根目录摘要文档
```

## 9. 工具与系统痕迹（透明说明）

- OCR 工具：`tools/rapidocr_env`（uv Python 3.12 + rapidocr 3.10.1）、`tools/tesseract/portable`（Tesseract 5.4 + chi_tra/chi_sim/eng/jpn，jpn.traineddata 为本次下载）、`tools/uv`；Windows OCR 为系统能力。
- Tesseract 安装器早期曾静默安装到系统 `C:\Program Files\Tesseract-OCR`（工作区 `tools/tesseract/portable` 为独立副本）；如需系统干净可卸载系统安装，不影响本管线。
- 原版 PC 游戏目录、Xbox 原始解包目录、`sources/`、PS3 汉化版/原版目录均仅只读访问、未改动。
- v4 发布后，`build/final_stage/game`、`dist/xbox360_cn_patch`、`baselines/v4_full_game` 已更新为 v4；`baselines/v3_full_game` 与 v2 基线未动。
