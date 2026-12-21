# 第三题　相似日校准与次日光伏功率预测

[作业首页](../README.md) · [分题报告](report.md) · [分题幻灯片](slides.pptx) · [完整实验报告](../report/)

## 研究目标与主要结果

本题研究在次日气象预报相近的条件下，前一日实测辐照度的波动能否进一步改善功率预测。2025 年 12 月的默认验证覆盖 3 个模拟场站、4 个日期，共 12 个站日。各站先将全天平均绝对误差除以装机容量，再对三站等权平均。

| 方法 | A 站 | B 站 | C 站 | 三站平均 nMAE |
| --- | ---: | ---: | ---: | ---: |
| 前日基线 | 1.9538% | 2.0780% | 3.3862% | 2.4727% |
| 原版岭回归 | 1.8259% | 2.0220% | 1.6672% | 1.8383% |
| 移除前日波动特征 | 1.5751% | 1.1296% | 1.9773% | 1.5607% |
| 完整模型 | 1.6552% | 1.0887% | 1.8651% | 1.5364% |

完整模型较原版岭回归的平均 nMAE **相对降低 16.43%**。单独加入前日波动特征后，平均 nMAE 降低 **0.0244 个百分点**，其中 4 个站日误差下降、8 个站日误差上升。

## 数据与实验设计

[相似日校准算法](src/solution.py)根据次日预报辐照强度、辐照度和气温的波动，以及前一日实测辐照度波动，为历史日期分配权重。相似日实测强度的加权中位数和次日预报强度按 9∶1 组合，得到校准后的日强度。模型结合日内辐照曲线和气温，逐站估算功率。

- `fit(train)` 使用传入的训练数据建立历史日样本库，估计各站功率系数。每站至少需要两天完整训练数据。
- `predict(models, history, forecast)` 从 672 行历史数据的最后 96 行提取前日实测波动，结合次日预报、场站和装机容量，按输入顺序输出 96 个功率值（MW），含夜间时段。预测期间模型参数固定。
- 4 至 11 月的滚动开发集包含 6 个时段、720 个站日，用于模型选择。上表报告 12 月本地验证结果。

## 运行环境

实验使用 Windows 11、Python 3.12.15、NumPy 2.3.5、pandas 3.0.1 和 Matplotlib 3.11.2。[依赖清单](requirements.txt)包含独立运行所需的软件包。Matplotlib 仅用于绘图，中文图表可使用微软雅黑、思源黑体或 Noto Sans CJK SC。

## 复现步骤

从课程发放的 `Wanxiang_PV_Student.zip` 中**仅提取 `train.csv`**，放入 `coursework/q3/src/`，保留仓库中的[原始评测入口](src/run.py)和[自研模型](src/solution.py)。

在仓库根目录打开 Windows PowerShell，使用 Python 3.12 建立独立环境并运行默认验证。

```powershell
cd coursework/q3
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
cd src
..\.venv\Scripts\python.exe run.py
```

预期输出如下。

```text
SeasonalNaive validation nMAE = 2.4727%
solution validation nMAE = 1.5364%
```

在同一窗口的 `coursework/q3/src/` 目录继续执行以下命令，重建结果、核验预测接口并生成图表。

```powershell
..\.venv\Scripts\python.exe evaluate.py
..\.venv\Scripts\python.exe check.py
..\.venv\Scripts\python.exe figures.py
```

[评估脚本](src/evaluate.py)在同一批样本上复算原版岭回归、完整模型和各对照方法。[接口检查](src/check.py)校验原始入口与训练数据，使用 36 个模拟案例检查 3,456 个预测值的顺序、长度、有限性、范围和独立重放的一致性。[绘图脚本](src/figures.py)生成历史相关性与案例诊断结果。

使用外部评测样本时，执行 `..\.venv\Scripts\python.exe run.py CASE_DIR predictions.csv`，将 `CASE_DIR` 替换为包含 `history.csv` 与 `forecast.csv` 的目录。两个文件均按 `case_id` 标识样本。

## 结果与核验

| 文件 | 内容 |
| --- | --- |
| [metrics.csv](results/metrics.csv) | 三种评测口径、七个方法的分站及平均 nMAE，单位为百分数。full_gain_pp 为对照减完整模型，单位为百分点 |
| [splits.csv](results/splits.csv) | 每次拟合的训练截止日、预测区间、步长 |
| [case_errors.csv](results/case_errors.csv) | 各站日 nMAE，开发期 nonoverlap 为真的 90 行是 720 行的子集 |
| [development.csv](results/development.csv) | 六个开发时段的结果、单因素参数敏感性 |
| [default_predictions.csv](results/default_predictions.csv) | 12 个默认站日共 1,152 行预测。使用 site 和 time 与本地原始数据一对一关联 |
| [case_diagnostics.csv](results/case_diagnostics.csv) | 默认验证各站日的强度、日电量与峰值。实测量仅用于事后解释 |
| [history_acf.csv](results/history_acf.csv) | 1 月 1 日至 11 月 29 日逐站实测波动指标的 1 至 7 天滞后相关系数 |

[极端案例](figures/extreme_cases.png)与[配对误差差异](figures/paired_gain.png)展示各站日的预测表现。

`naive` 为前一日同刻，`ridge` 为学生包原版，`raw_weather` 为直接把预报代入功率转换，`no_curvature` 的相似度只用预报日强度，`no_history` 去掉昨日波动，`no_shape` 不叠加预报日内偏离，`full` 为完整模型。相同误差计平局，胜负次数之和可能小于样本数。
