# 推送到 GitHub 的说明

本目录（`sengomu2-gh`）是对外整理的**工程产物仓库目录**，已按发布规则从主工作区 `sengomu2` 筛选复制。目标仓库：

```
https://github.com/RXL6105505822/sw2wxl-x360-chs-translation.git
```

- 目标仓库在 2026-12-30 首次推送前为**空仓库**；本次初始推送分支 `main`。
- 本地 git 身份：`ps3trans-agent <agent@local>`（与同作者 ps3trans 发布仓库一致，仅为提交者标识）。
- 账号 `RXL6105505822` 的凭据由 Git Credential Manager 管理；仓库内不保存任何 PAT/令牌。

## 后续更新推送

```powershell
cd C:\Users\ranxi\Documents\deepseek-harness\sengomu2-gh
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

1. 新文件先确认不属于「排除清单」（见下）；`.gitignore` 已覆盖常见游戏文件、图片、日志、第三方工具目录。
2. 检查大小：`git ls-files -s` 后可用脚本统计；单文件必须 < 100 MB（当前最大约 9.1 MB）。
3. 检查敏感信息：不要提交令牌、Cookie、存档、模拟器配置、账号信息、个人文档；提交前做一次关键词扫描。
4. 复核哈希：若本地补丁/基线有变化，同步更新 `SHA256SUMS.txt` 与相关 README/manifest，并重新跑校验。
5. 更新 `REPO-NOTES.md` 的版本状态与统计；更新 `README.md` 的当前版本说明。

## 仓库内容政策

- **不含任何游戏文件/大文件/模拟器/第三方工具**：
  - 原始 ISO、`sources/` 解包目录、`build/`、`baselines/*/game/`、`experiments/*/game/`、`experiments/pc_playtest/`（PC 游戏副本）、`dist/*/data/`、`dist/*/default.xex`、补丁二进制、XEX/BNS 文件、`.pkl`、`.bin` 等；
  - 截图、解码/渲染图片、立绘、字体预览、影片、音频等游戏派生素材（`*.png`/`*.webp`/`*.jpg`/`*.wmv` 等）；
  - 原始文本 dump（`analysis/text_inventory/output/`、`analysis/samples/`、`analysis/xbox_writeback/*.tsv`、`analysis/prerender_probe/*.txt` 探测输出）；
  - 运行日志、缓存、存档、Xenia 配置（`*.log`、`__pycache__/`、`experiments/xbox_narrative_probe/xenia/`、`build/xenia_test/`）；
  - 第三方工具/库：`tools/`（除 `analysis-env.ps1`）、`analysis/vendor/`、`analysis/xbox_writeback/vendor/`、`references/`。
- **包含**：本项目的说明/报告（README、交付 README、基线说明、独立性核查、narrative 技术报告与修订清单、翻译指南、术语评审等）；自写脚本（对齐/翻译/OCR/渲染/写回/校验/构建）；翻译底稿、翻译单元、映射与对齐数据；最终主表与 QA 报告；哈希清单。
- 规则同样适用于下次更新；`sengomu2` 主工作区是本地完整数据，`sengomu2-gh` 只保留可公开的工程文本。

## 推送后确认

```powershell
git ls-remote origin
git log --oneline -3
git status -sb
git ls-files | Measure-Object
```

并在 GitHub 网页确认：
- 默认分支为 `main`，根目录有 `README.md`、`REPO-NOTES.md`、`SHA256SUMS.txt`；
- `analysis/` 下为脚本与翻译/QA 数据，`baselines/`、`dist/` 下只有文档/清单/哈希（无 `game/`、`data/`、`screenshots/`）；
- 仓库体积约 32 MiB（269 个文件、31.95 MiB），无二进制/图片文件。

## 本次释出范围（v4，2026-12-30）

- 文档与代码：v1→v4 全部可公开工程产物（见 `REPO-NOTES.md` 的「已包含」）；
- 翻译数据：PC↔Xbox 对齐/计划、22 批翻译底稿、6,589 条翻译单元、最终 29,158 行主表、XEX 4,308 条显示文本映射、182 关典故页文本与 OCR/QA、猛将传 36 关日文 OCR 与重译；
- 本地保留：v4 补丁三文件、v4 整游戏基线、v3/v2 基线、全部游戏/图片/日志/第三方工具；
- 关键哈希：见 `SHA256SUMS.txt` 与 `baselines/*/SHA256SUMS.txt`。
