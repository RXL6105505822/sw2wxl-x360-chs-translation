# v2 回退基线

本目录是 v2 交付的完整快照（统一雅黑粗体 + 2,109 条 XEX 文本 + BNS 全量），用于在 v3 出现回归时回退。

## 回退方法
1. 关闭 Xenia/游戏进程。
2. 将本目录的 `default.xex` 与 `data/linkdata/LINKDATA_BNS.IDX`、`LINKDATA_BNS.LNK` 覆盖到 `dist/xbox360_cn_patch/`（或 `build/final_stage/game/`）同名位置。
3. 用 `SHA256SUMS.txt` 核对哈希即可确认回到 v2。

v2 校验和（与 SHA256SUMS.txt 一致）：
- default.xex: 663de279534d120026c0e45a9d242a92773d1464ec611a16a983bb5b77cad38a
- LINKDATA_BNS.IDX: a368c0ae1069b8621edf66e3e1de3a87f17ddcca479d182fcf1e27f5552c145e
- LINKDATA_BNS.LNK: 8be72e3e49a4b0e510d596dcb8eb935de2af81be196e3d040ecfd3a16ceef1a7
