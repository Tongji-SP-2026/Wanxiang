# 第一题　次日光伏功率预测的滚动评测

[作业首页](../README.md) · [分题报告](report.md) · [分题幻灯片](slides.pptx) · [完整实验报告](../report/)

## 研究目标与主要结果

本题复现明月·万象项目的路线 B，比较前日基线（SeasonalNaive）与自动调参岭回归（AutoRidge）在仅使用历史功率时的预测表现。岭回归在验证集和测试集上的平均绝对误差（MAE）均较低，测试 MAE 相对前日基线降低 **6.00%**。

| 模型 | 验证 MAE（MW） | 测试 MAE（MW） | 测试 RMSE（MW） |
| --- | ---: | ---: | ---: |
| SeasonalNaive | 0.508167 | 0.372719 | 0.775818 |
| AutoRidge | 0.499290 | 0.350358 | 0.697265 |

## 数据与实验设计

[PVOD 00 号场站](../../packages/energy-expert/dataset/PVOD/station00.csv)的采样间隔为 15 分钟。去重并截取最后一个缺口后的连续区间，共得到 15,802 个观测点。按时间顺序划分训练集、验证集和测试集，分别包含 9,481、3,160 和 3,161 个点。

- 预测长度、滚动步长和日周期均为 96 个点。验证集和测试集各含 32 个完整窗口，每个模型在每个阶段产生 3,072 个预测值。
- AutoRidge 使用 672 个历史点，在训练集的 91 个滚动窗口上评估 3 组配置。MLForecast 使用 Optuna 的 `TPESampler(seed=0)`。
- 按验证 MAE 排名，保留两种模型。测试前合并训练集和验证集重新拟合，测试期间固定参数，逐窗更新历史输入。

## 运行环境

实验使用 Windows x64、Python 3.11.18 和 uv 0.14.0。[依赖清单](requirements.txt)固定了 MLForecast 1.0.2、StatsForecast 2.0.2、Optuna 4.5.0 等软件包的版本。

## 复现步骤

在仓库根目录打开 Windows PowerShell，执行以下命令。第一题使用独立环境 `.venv-q1`，与第二题的项目环境分开。

```powershell
python -m pip install uv==0.14.0
python -m uv venv --python 3.11.18 .venv-q1
python -m uv pip install --python .\.venv-q1\Scripts\python.exe -r coursework/q1/requirements.txt
.\.venv-q1\Scripts\python.exe coursework/q1/src/run.py
```

[运行入口](src/run.py)自动设置源码路径、UTF-8 编码、无界面绘图和单线程计算环境，依次执行合成序列示例、[滚动评测](../../packages/energy-expert/examples/pvod_models_pipeline.py)和[结果校验](src/check.py)。合成序列示例应选中 `weekly`。评测程序将原始输出写入 `packages/energy-expert/outputs/q1/`，校验程序更新本题的结果表和图。

已有上述原始输出时，可在仓库根目录单独执行校验。

```powershell
.\.venv-q1\Scripts\python.exe coursework/q1/src/run.py --check-only
```

## 结果与核验

- [数据核查](results/data_audit.json)、[时间划分](results/splits.csv)和[模型配置](results/selection.json)记录了原始文件校验值、时间边界与所选参数。
- [验证排名](results/validation_scores.csv)和[测试指标](results/test_comparison_scores.csv)列出两种单模型的得分。原始输出中的 `test_scores.csv` 只列出验证排名第一的模型。
- [逐点复算](results/checks.csv)与[逐窗 MAE](results/test_window_mae.csv)用于核验实测功率、前日基线及两阶段 MAE 和 RMSE。校验程序采用 10⁻¹² 的绝对误差容限。
- [首窗预测明细](results/window_example.csv)和[功率对比图](figures/window_example.png)固定展示首个测试窗口。起报时间为 2019 年 5 月 11 日 17:30，首个目标时刻为 17:45。项目脚本另以种子 42 随机选取 5 个窗口绘图。
