# 第三题　相似日校准与次日光伏功率预测

[协作首页](../README.md) · [实验报告](report.md) · [两页汇报及讲稿](slides.pptx) · [完整指标表](results/metrics.csv)

负责人 `Shijieeeee`　分支 `q3-forecast`　组内仓库 [Tongji-SP-2026/Wanxiang](https://github.com/Tongji-SP-2026/Wanxiang)

在 2025 年 12 月的 12 个默认验证样本上，三站平均 nMAE 为 **1.5364%**，原版岭回归为 1.8383%。本题独立使用课程学生包，无需安装万象的两个项目包，也不调用在线服务。教师保留的盲测真值未参与本实验。

## 最短复跑路径

1. 从课程发放的 `Wanxiang_PV_Student.zip` **仅取出 train.csv**，放到 `coursework/q3/src/train.csv`。仓库中已含原始 `run.py` 和本组的 `solution.py`，请把原版学生包解压到其他目录，以免覆盖本组预测代码。数据文件已加入 Git 忽略规则。
2. 使用独立 Python 环境，在 `coursework/q3` 目录安装依赖。Windows PowerShell 示例使用 Python 3.12。

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
cd src
..\.venv\Scripts\python.exe run.py
```

如果已有相应依赖，直接在 `src/` 运行 `python run.py`。Linux 或 macOS 把上述 Python 解释器路径改为 `./.venv/bin/python`，进入 src 后为 `../.venv/bin/python`。预期输出为

```text
SeasonalNaive validation nMAE = 2.4727%
solution validation nMAE = 1.5364%
```

在单独解压的**未修改学生包目录**运行相同命令，第二行应为原版岭回归的 1.8383%。也可用以下完整流程，在同一批样本上复算原版和新方法。

## 重建结果、核对接口和重绘图

在已装好依赖的环境中进入 `coursework/q3/src/` 依次执行。Windows 若未激活虚拟环境，将下面的 `python` 换成 `..\.venv\Scripts\python.exe`。

```bash
python evaluate.py
python check.py
python figures.py
```

- [evaluate.py](src/evaluate.py) 重建滚动开发、非重叠子集和默认验证的数值结果。原版岭回归使用相同的按站闭式解，原始驱动的 `solution` 一行始终对应目录中当前的 `solution.py`。
- [check.py](src/check.py) 在临时目录运行原版驱动，核对默认输出和两个输入文件的字节校验值。另用公开数据截至 9 月 26 日的部分拟合，按每站 12 个互不重叠的八天区间生成模拟输入。检查 3,456 个预测的顺序、长度、有限性、范围、换序与单独重放的一致性，并检查输入及模型是否保持不变。此步骤只检验接口。
- [figures.py](src/figures.py) 复算逐日误差、历史相关性与案例诊断，生成两张图。需系统安装微软雅黑、思源黑体、Noto Sans CJK SC 等一种简体中文字体。生成图像的像素可因字体而异。

## 评测入口和约束

- 必需文件为 [原始 run.py](src/run.py)、[solution.py](src/solution.py) 和本地 `train.csv`。入口本身只依赖 NumPy 与 pandas，Matplotlib 仅用于作图。
- 评测时 `fit(train)` 从传入数据构建训练日库，估计三个站点各自的功率系数。每个站至少有两天完整训练数据。程序不自行加载训练文件。
- `predict(models, history, forecast)` 只用 672 行历史中最后 96 行的实测辐照度波动、次日预报、场站与装机容量。按传入顺序一次输出 96 个 MW 值，夜间保留。所有样本采用同一套参数与规则，预测函数不更新模型。
- 教师的文件输入入口为 `python run.py CASE_DIR predictions.csv`。其中 `CASE_DIR` 包含按 `case_id` 分组的 `history.csv` 和 `forecast.csv`。本组未获得真实盲测样本，复核者可用 `check.py` 自动测试该调用方式。
- 实跑环境为 Windows 11、Python 3.12.15、NumPy 2.3.5、pandas 3.0.1、Matplotlib 3.11.2。数值流程无随机抽样，未使用随机种子。依赖见 [requirements.txt](requirements.txt)。原始驱动的 SHA-256 为 `707fcc7cef9b00340715a107bdee42982b26ab0ae95f6ff0ac5e788cb762108d`。

## 结果索引

| 文件 | 复核内容 |
| --- | --- |
| [metrics.csv](results/metrics.csv) | 三种评测口径、七个方法的分站及平均 nMAE，单位为百分数。full_gain_pp 为对照减完整模型，单位为百分点 |
| [splits.csv](results/splits.csv) | 每次拟合的训练截止日、预测区间、步长 |
| [case_errors.csv](results/case_errors.csv) | 各站日 nMAE，开发期 nonoverlap 为真的 90 行是 720 行的子集 |
| [development.csv](results/development.csv) | 六个开发时段的结果、单因素参数敏感性 |
| [default_predictions.csv](results/default_predictions.csv) | 12 个默认站日共 1,152 行预测。使用 site 和 time 与本地原始数据一对一关联 |
| [case_diagnostics.csv](results/case_diagnostics.csv) | 默认验证各站日的强度、日电量与峰值。实测量仅用于事后解释 |
| [history_acf.csv](results/history_acf.csv) | 1 月 1 日至 11 月 29 日逐站实测波动指标的 1 至 7 天滞后相关系数 |

`naive` 为前一日同刻，`ridge` 为学生包原版，`raw_weather` 为直接把预报代入功率转换，`no_curvature` 的相似度只用预报日强度，`no_history` 去掉昨日波动，`no_shape` 不叠加预报日内偏离，`full` 为完整模型。相同误差计平局，胜负次数之和可能小于样本数。
