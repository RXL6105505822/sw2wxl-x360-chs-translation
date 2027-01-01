# 推送到 GitHub 的说明

本目录（`sengomu2-gh`）是对外整理的**工程产物仓库目录**，已按发布规则从主工作区 `sengomu2` 筛选复制。目标仓库：

```
https://github.com/RXL6105505822/sw2wxl-x360-chs-translation.git
```

- 目标仓库在 2026-12-30 首次推送前为**空仓库**；初始推送及后续均使用 `main` 分支。
- 本地 git 身份：`ps3trans-agent <agent@local>`（与同作者 ps3trans 发布仓库一致，仅为提交者标识）。
- 账号 `RXL6105505822` 的凭据由 Git Credential Manager 管理；仓库内不保存任何 PAT/令牌。
- 当前同步状态：**v5（2027-01-01）+ 2027-01-02 工作区清理记录**。

## 后续更新推送

```powershell
cd C:\path\to\sengomu2-gh
git status --short
git add -A
git commit -m "描述你的更新"
git push origin main
```

- 若凭据过期：`git push` 会调用 Git Credential Manager 弹出 GitHub 登录（账号 RXL6105505822）；或临时使用 PAT：
  `git push https://RXL6105505822:<PAT>@github.com/RXL6105505822/sw2wxl-x360-chs-translation.git main`
  （令牌仅用于本次命令，不要写入文件/截图/提交历史）。
- 若远端有新提交：先 `git pull --rebase origin main`，再 `git push origin main`。
- 若网络需要代理：仅在本仓库 `.git/config` 中设置 `http.proxy` / `https.proxy`，不要把代理配置或凭据提交进仓库。

## 更新前的内容检查

1. 新文件先确认不属于「排除清单」（见下）；`.gitignore` 已覆盖常见游戏文件、图片、日志、第三方工具目录，也覆盖 v5 的 `final_font/*.bin`、`final_font/*.xex`、`bns/*.IDX`、`bns/*.LNK`、`screenshots/*.png`。
2. 检查大小：单文件必须 < 100 MB（当前最大约 9.1 MB）。
3. 检查敏感信息：不要提交令牌、Cookie、存档、模拟器配置、账号信息、个人文档；提交前做一次关键词扫描。
4. 复核哈希：若本地补丁/基线有变化，同步更新 `SHA256SUMS.txt` 与相关 README/manifest，并重新跑校验。
5. 更新 `REPO-NOTES.md` 的版本状态与统计；更新 `README.md` 的当前版本说明。

## 仓库内容政策

- **不含任何游戏文件/大文件/模拟器/第三方工具**：
  - 原始 ISO、`sources/` 解包目录、`build/`、`baselines/*/game/`、`experiments/*/game/`、`experiments/pc_playtest/`、`dist/*/data/`、`dist/*/default.xex`、补丁二进制、XEX/BNS 文件、`.pkl`、`.bin` 等；
  - 截图、解码/渲染图片、立绘、字体预览、影片、音频等游戏派生素材（`*.png`/`*.webp`/`*.jpg`/`*.wmv` 等）；
  - 原始文本 dump（`analysis/text_inventory/output/`、`analysis/samples/`、`analysis/xbox_writeback/*.tsv`、`analysis/prerender_probe/*.txt` 探测输出）；
  - 运行日志、缓存、存档、Xenia 配置（`*.log`、`__pycache__/`、`build/` 等）；
  - 第三方工具/库：`tools/`（除 `analysis-env.ps1`）、`analysis/vendor/`、`analysis/xbox_writeback/vendor/`、`references/`。
- **包含**：本项目的说明/报告（README、交付 README、基线说明、独立性核查、narrative 技术报告与修订清单、翻译指南、术语审计与词表、清理记录等）；自写脚本（对齐/翻译/OCR/渲染/写回/校验/构建/术语审计）；翻译底稿、翻译单元、映射与对齐数据；最终主表与 QA 报告；哈希清单。
- 规则同样适用于下次更新；`sengomu2` 主工作区是本地完整数据，`sengomu2-gh` 只保留可公开的工程文本。

## 推送后确认

```powershell
git ls-remote origin
git log --oneline -3
git status -sb
git ls-files | Measure-Object
```

并在 GitHub 网页确认：
- 默认分支为 `main`，根目录有 `README.md`、`REPO-NOTES.md`、`SHA256SUMS.txt`、`WORKSPACE_CLEANUP_2027-01-02.md`；
- `analysis/` 下为脚本与翻译/QA/术语审计数据，`baselines/`、`dist/` 下只有文档/清单/哈希（无 `game/`、`data/`、`screenshots/`）；
- 仓库无二进制/图片/游戏文件，体积约 33 MiB。

## 本次释出范围（v5，2027-01-02 更新）

- 文档与代码：v1→v5 全部可公开工程产物，并包含 2027-01-02 工作区清理记录（见根目录 `WORKSPACE_CLEANUP_2027-01-02.md`）。
- v5 新增：18 条术语对齐（Tier A 16 + Tier C 短名 2）的覆盖层、改动清单、词表/审计报告、等线 21px 字库构建脚本与统计、XEX/BNS 校验报告、v5 交付与基线文档；`analysis/xbox_writeback/text_codec.py` 支持指定 v5 overlay。
- 清理记录：工作区删除 v4/v5 重复完整游戏副本、两个自建 7z 包、早期实验数据；每个版本只保留一份完整基线。
- 本地保留：v5/v4/v3 整游戏基线、v5/v4 官方补丁、v2 补丁基线、全部游戏/图片/日志/第三方工具。
- 关键哈希：见 `SHA256SUMS.txt` 与 `baselines/*/SHA256SUMS.txt`。

## 上次释出范围（v4，2026-12-30）

- 文档与代码：v1→v4 全部可公开工程产物；
- 翻译数据：PC↔Xbox 对齐/计划、22 批翻译底稿、6,589 条翻译单元、最终 29,158 行主表、XEX 4,308 条显示文本映射、182 关典故页文本与 OCR/QA、猛将传 36 关日文 OCR 与重译；
- 本地保留：v4 补丁三文件、v4 整游戏基线、v3/v2 基线、全部游戏/图片/日志/第三方工具。
