# 第二题　预测方法比较与分场景误差分析

[作业首页](../README.md) · [分题报告](report.md) · [分题幻灯片](slides.pptx) · [完整实验报告](../report/)

## 研究目标与主要结果

本题在第一题的 32 个测试窗口上增加 AutoLGBM，比较三种模型在不同预报辐照度变化幅度下的平均绝对误差（MAE）。三种模型均使用历史功率，气象预报仅用于划分场景。**小变化场景中前日基线的 MAE 最低，大变化场景中岭回归的 MAE 最低。**

| 场景 | 窗口数 | 每个模型的预测点数 | SeasonalNaive（MW） | AutoRidge（MW） | AutoLGBM（MW） |
| --- | ---: | ---: | ---: | ---: | ---: |
| 小变化 | 10 | 960 | 0.160214 | 0.203952 | 1.077684 |
| 大变化 | 22 | 2,112 | 0.469313 | 0.416907 | 0.822325 |
| 全部 | 32 | 3,072 | 0.372719 | 0.350358 | 0.902125 |

## 数据与实验设计

本题使用 [PVOD 00 号场站](../../packages/energy-expert/dataset/PVOD/station00.csv)清洗后的 15,802 个连续观测点。时间戳沿用原始记录，各阶段边界见[第一题时间划分](../q1/results/splits.csv)。

| 数据集 | 时间范围 | 用途 |
| --- | --- | --- |
| 训练集（9,481 点） | 2018-12-31 01:30 至 2019-04-08 19:30 | 91 个滚动窗口调参，确定场景阈值 |
| 验证集（3,160 点） | 2019-04-08 19:45 至 2019-05-11 17:30 | 32 个窗口按 MAE 排名 |
| 测试集（3,161 点） | 2019-05-11 17:45 至 2019-06-13 15:45 | 32 个完整窗口评估预测误差 |

对每个 96 点窗口，将预报辐照度 `nwp_globalirrad` 与前一天同时刻的预报值逐点相减，再对差值取绝对值并求平均，得到指标 D。窗口按起报时刻 `origin` 对齐。

从训练集首行起每 96 点划为一段，跳过首段和末尾不足 96 点的部分。其余 97 段的 D 中位数为 **13.8525 W/m²**。D 小于或等于该阈值的窗口归入小变化场景，其余归入大变化场景。

## 运行环境

实验使用 Windows x64、Python 3.11.18 和 uv 0.14.0。项目[依赖锁定文件](../../packages/energy-expert/uv.lock)记录 LightGBM 4.6.0、MLForecast 1.0.2、StatsForecast 2.0.2 和 Optuna 4.5.0 等版本。调参使用 `TPESampler(seed=0)`，LightGBM 采用单线程，绘图种子为 42。

## 复现步骤

在仓库根目录打开 Windows PowerShell。先运行[三模型滚动评测](../../packages/energy-expert/examples/pvod_models_pipeline.py)，再执行[场景划分](src/scenarios.py)与[误差分析](src/analyze.py)。

```powershell
python -m pip install uv==0.14.0
cd packages/energy-expert
python -m uv sync --locked --group dev --python 3.11.18
$env:PYTHONUTF8 = "1"
python -m uv run python examples/pvod_models_pipeline.py dataset/PVOD/station00.csv --models SeasonalNaive AutoRidge AutoLGBM --h 96 --step 96 --season-length 96 --num-samples 3 --top-k 3 --plot --plot-seed 42 --output outputs/q2
cd ../..
.\packages\energy-expert\.venv\Scripts\python.exe coursework/q2/src/scenarios.py
.\packages\energy-expert\.venv\Scripts\python.exe coursework/q2/src/analyze.py
```

原始评测输出位于 `packages/energy-expert/outputs/q2/`。`--top-k 3` 保留三种单模型。分析程序按场站、起报时刻、目标时刻和预测步长对齐数据，排除集成预测行。

## 结果与核验

- [训练段 D 值](results/train_chunk_D.csv)、[场景配置](results/scenario_config.json)和[测试窗口分组](results/test_window_scenarios.csv)记录阈值及各窗口所属场景。
- [三模型逐点预测](results/test_forecasts_3models.csv.gz)共 9,216 条。[样本对齐检查](results/alignment_checks.json)核对每窗点数、重复记录、实测值和预测值的有效性。
- [分场景误差表](results/scenario_error_table.csv)列出 MAE 和 RMSE。[指标复算](results/mae_reconciliation.csv)按各场景点数加权，并与[原始评测结果](results/official_run/)核对。
- [逐窗误差](results/window_mae.csv)、[昼夜诊断](results/model_diagnostics.csv)与[岭回归权重拟合](results/ridge_two_day_fit.json)用于解释模型差异。图表包括[分场景 MAE](figures/scenario_mae.png)、[最大误差窗口](figures/worst_window.png)和[随机抽取的五个窗口](figures/official_test_windows.png)。

表中采用 Windows 实验结果。Linux 复现实验中，SeasonalNaive 和 AutoRidge 的分场景 MAE、RMSE 与 Windows 结果在六位小数上保持一致。AutoLGBM 的整体测试 MAE 在 Windows 和 Linux 上分别为 0.902125 MW 和 0.903343 MW。
