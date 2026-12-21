# 随机过程期末作业 · 三人协作说明

[实验报告](report/) · [课堂汇报 PPT](slides/随机过程期末汇报_Tongji-SP-2026_次日光伏功率预测.pptx)

我们用 [Tongji-SP-2026/Wanxiang](https://github.com/Tongji-SP-2026/Wanxiang) 这一份组织仓库协作。**三个分支已经建好。每人使用自己的 GitHub 账号，在自己的分支提交，再向本组的 `main` 提 Pull Request（PR）。**

| 负责人 | 任务和目录 | 切换分支，在仓库根目录执行 | 汇总分工 |
| --- | --- | --- | --- |
| [YeohZH](https://github.com/YeohZH) | [第一题 · 工作流复现](q1/) | `git switch q1-reproduction` | 合并[实验报告](report/) |
| [deansalim](https://github.com/deansalim) | [第二题 · 方法比较和误差分析](q2/) | `git switch q2-analysis` | 合并[汇报 PPT](slides/) |
| [Shijieeeee](https://github.com/Shijieeeee) | [第三题 · 自主算法与验证](q3/) | `git switch q3-forecast` | 复核、合并 PR 和最终提交 |

## 1. 下载代码，切到自己的分支

首次使用时，在准备存放项目的文件夹里打开终端。

```bash
git clone https://github.com/Tongji-SP-2026/Wanxiang.git
cd Wanxiang
```

已经克隆过小组仓库的同学直接进入原来的 `Wanxiang` 文件夹。先检查工作区和远端。

```bash
git status -sb
git remote get-url origin
git fetch origin
```

确认 `origin` 指向 `Tongji-SP-2026/Wanxiang`。如果之前下载的是上游原项目，请另选空目录克隆小组仓库，保留原来的文件。已有未提交改动时先保存好，再切换分支。

**执行表格中自己那一条 `git switch` 命令**，然后运行 `git branch --show-current` 核对分支名。以后每次开工，在个人分支且工作区干净时运行 `git pull --ff-only`，同步自己的远端进度。

## 2. 各自交哪些文件

下面以第一题为例。第二题和第三题使用相同结构，把 `q1` 换成 `q2` 或 `q3`。

| 位置 | 放什么 |
| --- | --- |
| `coursework/q1/src/` | 本题新增的实验、分析和绘图脚本，第三题的评测入口也放在本题 `src/` 下 |
| `coursework/q1/results/` | 支撑报告的结果表、必要的配置和复现记录 |
| `coursework/q1/figures/` | 可直接用于报告和幻灯片的原图，标明坐标、单位和图例 |
| `coursework/q1/README.md` | 补全实际环境、依赖版本、数据位置、运行命令、关键参数和随机种子 |
| `coursework/q1/report.md` | 自己的报告小节，含方法、实验设置、结果、局限和引用，可附 Word 源稿 |
| `coursework/q1/slides.pptx` | 本题约两页幻灯片，附讲解要点 |

**前两题的交接**　第一题先推送时间划分、命令、环境版本和一份结果样例。第二题可直接查看[第一题分支的结果目录](https://github.com/Tongji-SP-2026/Wanxiang/tree/q1-reproduction/coursework/q1/results)，核对后在自己分支跑三种模型。第三题独立使用课程学生包。

本仓库公开可见。提交前检查文件内容、截图及 Git 提交邮箱。课程原始压缩包、模拟数据、私人信息、密钥、虚拟环境和模型缓存留在本地。程序生成的 `outputs/` 已被 Git 忽略，需交付的表和图请选好后复制到 `results/` 和 `figures/`。

## 3. 提交并发起组内 PR

在仓库根目录操作。下面是第一题的示例，其余两人分别使用 `git add -- coursework/q2`、`git add -- coursework/q3`。提交说明写本次实际完成的内容。

```bash
git status -sb
git add -- coursework/q1
git diff --cached --stat
git commit -m "补充第一题滚动评测命令和验证排名"
git push
```

提交前确认当前分支是自己的分支，暂存文件都属于本次工作。若 Git 提示分支分叉、合并冲突或拒绝推送，请保留现场，把报错和 `git status -sb` 发到组内，避免强推覆盖他人提交。

推送后点自己的比较链接，再选 **Create pull request**。首次推送实际改动前，比较页显示没有差异是正常的。

[第一题发起 PR](https://github.com/Tongji-SP-2026/Wanxiang/compare/main...q1-reproduction?expand=1) · [第二题发起 PR](https://github.com/Tongji-SP-2026/Wanxiang/compare/main...q2-analysis?expand=1) · [第三题发起 PR](https://github.com/Tongji-SP-2026/Wanxiang/compare/main...q3-forecast?expand=1)

- **目标仓库和分支**　左侧 base 选 `Tongji-SP-2026/Wanxiang` 的 `main`。右侧 compare 选同一仓库下自己的分支。特别注意别把 PR 发到上游 `SLAI-wanxiang-automl`。
- **PR 说明**　写明完成的工作、复跑命令、关键结果文件和待解决问题。还在修改时可先开 Draft。已有未合并 PR 时，继续向同一分支推送会更新该 PR。
- **复核与合并**　第二题负责人复跑第一题，第三题负责人检查第二题的样本对齐，第一题负责人复跑第三题。组长核对后合并到 `main`，保留个人分支供后续汇总使用。

## 4. 合并报告和 PPT

各题 PR 合并后，汇总人在自己的干净分支运行以下命令，把三题的最新材料同步到本地。

```bash
git fetch origin
git merge origin/main
```

若遇冲突先在组内核对。第一题负责人汇总到 [report/](report/)，用 `git add -- coursework/report` 暂存。第二题负责人汇总到 [slides/](slides/)，用 `git add -- coursework/slides` 暂存。分别提交、推送、再提组内 PR。合并前核对报告、幻灯片和结果表中的数字是否一致。

课程截止为 **2026 年 12 月 23 日 17:00（北京时间）**。最终由组长核对仓库可访问性和可复现性，向助教邮箱发送[小组仓库链接](https://github.com/Tongji-SP-2026/Wanxiang)。
