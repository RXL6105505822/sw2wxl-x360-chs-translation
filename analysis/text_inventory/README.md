# PC 与 Xbox 360 文本清单

本目录保存当前路线所需的 PC 官方繁体中文版与 Xbox 360 日版文本清单，以及只读解析库 `smu2lib.py`。当前只参考或复用 PC 版，PS2/PS3 数据及专用分析已从工作区移除。

`output/` 是 PC→Xbox 对齐的输入，已固化，不需要为了继续翻译而重跑。`build_inventory.py` 是早期混合提取脚本，仍带有已停用的 PS3 比较分支，当前流程不调用它。

## 输出文件

- `output/all_text_strings.csv`：PC（含 SW2.exe 字幕表）与 Xbox 的全部抽取行。
- `output/pc_tw_text.csv`：PC 文本行，字幕行的 `archive=pc_tw_exe`。
- `output/xbox360_jpn_text.csv`：Xbox 日文文本行（28,891 行，其中可用 25,388 行）。
- `output/pc_tw_entries.csv`：PC 文本条目级清单。
- `output/pc_caption_table.csv`：SW2.exe 中 818 条官方中文字幕。
- `output/pc_caption_timing_usage.csv`：PC 71 个字幕时码文件共 818 行，含时码、caption ID、文字和 SW2.exe 偏移。
- `output/xbox360_jpn_entries.csv`：Xbox 文本容器清单。
- `output/inventory_summary.json`：机器可读汇总、方法和限制。

## 数据口径

- `offset` / `raw_len`：解压后条目内的字节偏移和原始字节数，不是 LNK 文件偏移。
- `decoded_raw`：严格解码后的原始文本表示（含控制字节）。
- `text`：清理控制前缀后、仍保留显示标签和占位符的文本。
- `han` / `kana`：汉字（CJK Unified）和假名数量。
- `is_placeholder`：通常为 `00ダミー`，不计入可用文本。
- `extraction_method`：`nul_clean`、`caption_table`、`sw2_exe_caption_pointer_table`、`telop_scan`、`dictionary_lexer`。

## 当前统计

- PC：17,958 条文本行，其中可用 17,844 条；436 个条目加 1 张 SW2.exe 字幕表。
- Xbox 360：28,891 条文本行，其中可用 25,388 条；617 个文本容器。
- PC 电影字幕的独立来源验证见 [PC_MOVIE_SUBTITLE_VERIFICATION.md](../../PC_MOVIE_SUBTITLE_VERIFICATION.md)。

总体的 PC→Xbox 对齐与待译批次见 [pc_xbox_alignment](../pc_xbox_alignment/)。
