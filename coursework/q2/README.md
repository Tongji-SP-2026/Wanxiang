# 第二题 · 预测方法比较与误差分析

[返回协作说明](../README.md)　·　负责人 `deansalim`　·　分支 `q2-analysis`

## 实际运行环境（2026-12-19）

| 项 | 值 |
| --- | --- |
| 仓库提交 | `q2-analysis` @ `b313b31ec2f9bc29160665b95304fde1005d7cb5`（运行时 HEAD） |
| 系统 | Windows（版本 10.0.26300），cmd；交叉复核另在 Linux 6.18 x86_64 上运行 |
| Python | 3.11.18（uv 0.14.0 按 `uv sync --locked --group dev` 创建 `.venv`，与系统 Python 无关） |
| 主要依赖 | lightgbm 4.6.0 · mlforecast 1.0.2 · statsforecast 2.0.2 · scikit-learn 1.6.1 · optuna 4.5.0 · pandas 2.1.4 · numpy 1.26.4（以 `uv.lock` 为准） |
| 数据 | `packages/energy-expert/dataset/PVOD/station00.csv`，经 `examples/pvod_split_pipeline.py::load_station` 去重并截取最后缺口之后的连续区间（15,802 行） |
| 随机种子 | ML 模型调参使用 mlforecast 默认 `optuna.TPESampler(seed=0)`，LightGBM `num_threads=1`；绘图窗口 `--plot-seed 42`（默认值） |

时间划分（`results/official_run/selection.json`，沿用 CSV 原始时间戳，不推断时区）：

| 段 | 起止 | 用途 |
| --- | --- | --- |
| 训练（9,481 点） | 2018-12-31 01:30 – 2019-04-08 19:30 | 内部滚动调参（91 个内窗），也用于确定场景阈值 |
| 验证（3,160 点） | 2019-04-08 19:45 – 2019-05-11 17:30 | 32 窗，按 MAE 排名选型 |
| 测试（3,161 点） | 2019-05-11 17:45 – 2019-06-13 15:45 | 32 窗 × 96 点 = 3,072 点，仅评估 |

## 复现步骤（Windows cmd，仓库根目录）

```cmd
git switch q2-analysis
cd packages\energy-expert
python -m uv sync --locked --group dev
set PYTHONUTF8=1
python -m uv run python examples/pvod_models_pipeline.py dataset/PVOD/station00.csv --models SeasonalNaive AutoRidge AutoLGBM --h 96 --step 96 --season-length 96 --num-samples 3 --top-k 3 --plot --output outputs/q2
cd ..\..
packages\energy-expert\.venv\Scripts\python coursework/q2/src/scenarios.py
packages\energy-expert\.venv\Scripts\python coursework/q2/src/analyze.py
```

Linux/macOS 把 `.venv\Scripts\python` 换成 `.venv/bin/python`。若需代理访问 GitHub/PyPI，先设置 `HTTP_PROXY`、`HTTPS_PROXY` 与 `git config http.proxy`。

## 场景规则

对每个 96 点窗口计算 `D = mean |nwp_globalirrad(t) − nwp_globalirrad(t−96)|`（预报辐照度较前一日的平均绝对变化，W/m²）。
阈值取训练段 D 的中位数：从训练段首行起每 96 点切一段，略过首段（无前一段）和不满 96 点的尾段，共 97 段，**阈值 = 13.85 W/m²**。
`D ≤ 阈值` 为小变化，否则为大变化。测试窗口按 `origin` 对齐，不按自然日截断。阈值在查看测试误差之前确定，之后未调整。
D 衡量的是预报曲线的变化，不等于真实天气分类。官方 ML 适配器只向模型传入 `unique_id`、`ds`、`y`，NWP 只用于划分场景，不进入任何模型。

测试段样本量：小变化 10 窗（960 点），大变化 22 窗（2,112 点）。测试段（5–6 月）大变化窗口占比明显高于训练段的 50%。

## 文件

| 路径 | 内容 |
| --- | --- |
| `src/scenarios.py` | 场景指标 D、训练段阈值、测试窗口分组 |
| `src/analyze.py` | 对齐与一致性检查、分场景 MAE/RMSE 表、与官方汇总核对、最大误差窗口及作图 |
| `results/scenario_config.json` | 阈值、规则、边界、各组窗口数 |
| `results/train_chunk_D.csv` · `results/test_window_scenarios.csv` | 训练段各段 D；测试窗口的 D 和分组 |
| `results/ridge_two_day_fit.json` | AutoRidge 预测对前两天同刻实测的线性拟合（系数、R²、最大残差） |
| `results/model_diagnostics.csv` | 三方法白天/夜间 MAE、预测最小最大值、明显负值个数 |
| `results/alignment_checks.json` | 三模型同点、每窗 96 点、无重复、实测与原始 CSV 一致、预测均有限 |
| `results/scenario_error_table.csv` | 三方法 × 两场景（及全部）的窗口数、点数、MAE、RMSE |
| `results/mae_reconciliation.csv` | 分场景点加权 MAE 与 `test_comparison_scores.csv` 的差（≤1e-16） |
| `results/window_mae.csv` | 每个测试窗口的三方法 MAE，按均值降序 |
| `results/test_forecasts_3models.csv.gz` | 由 `analyze.py` 从同一轮官方输出导出的三种单模型全部测试预测（已排除集成行），与主表同源 |
| `results/official_run/` | 官方脚本输出精选：`selection.json`、验证/测试得分、分 lead 误差、运行日志 |
| `figures/scenario_mae.png` · `figures/worst_window.png` · `figures/official_test_windows.png` | 场景 MAE 柱状图；最大误差窗口；官方脚本随机 5 窗图 |

功率单位：与第一题一致按 MW（依据见 report.md 文献 [2]）。

**可复现性核对**
- 同平台：Linux 上同命令运行两次，全部测试预测逐点相同。
- 跨平台：Windows（本仓库结果来源）与 Linux 相比，SeasonalNaive、AutoRidge 的分场景测试 MAE、RMSE 在 6 位小数上一致，三模型验证集 MAE 一致；AutoLGBM 测试 MAE 为 0.902125 与 0.903343，差 0.0012，推测为 LightGBM 跨平台数值差异。
- 与第一题交叉核对：与杨征航独立运行的第一题结果相比，数据 SHA-256、划分点数和边界相同，AutoRidge 0.350358、SeasonalNaive 0.372719 一致，逐窗 MAE 最大差约 7×10⁻¹⁶。
