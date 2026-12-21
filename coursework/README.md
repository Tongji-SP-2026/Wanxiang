# 《随机过程》期末作业｜次日光伏功率预测的滚动评测与相似日校准

[实验报告（PDF）](report/随机过程期末实验报告_Tongji-SP-2026_次日光伏功率预测.pdf) · [实验报告（Word）](report/随机过程期末实验报告_Tongji-SP-2026_次日光伏功率预测.docx) · [课堂汇报（PPT，11 页）](slides/随机过程期末汇报_Tongji-SP-2026_次日光伏功率预测.pptx)

提交小组为 [Tongji-SP-2026](https://github.com/Tongji-SP-2026)，项目仓库为 [Tongji-SP-2026/Wanxiang](https://github.com/Tongji-SP-2026/Wanxiang)。

本组复现了明月·万象项目的光伏功率滚动评测流程，分析预报辐照度的日际变化如何影响不同模型的预测误差，并设计了利用次日气象预报和前一日实测波动的相似日校准算法。

## 主要结果

| 题目 | 实验结果 | 数据与图表 |
| --- | --- | --- |
| 第一题　滚动评测 | 在 32 个测试窗口中，岭回归的平均绝对误差（MAE）为 0.3504 MW，较前日基线的 0.3727 MW 降低 6.00%。 | [测试指标](q1/results/test_comparison_scores.csv) · [首窗功率曲线](q1/figures/window_example.png) |
| 第二题　场景误差分析 | 预报辐照度变化较小的 10 个窗口中，前日基线的 MAE 最低（0.160 MW）。变化较大的 22 个窗口中，岭回归的 MAE 最低（0.417 MW）。 | [三种模型的分场景误差](q2/results/scenario_error_table.csv) · [阴转晴案例](q2/figures/worst_window.png) |
| 第三题　相似日校准 | 在 12 月的 12 个模拟站日上，完整模型的归一化平均绝对误差（nMAE）为 1.5364%，较原版岭回归的 1.8383% 相对降低 16.43%。单独加入前日波动特征后，平均 nMAE 降低 0.0244 个百分点。 | [分站与消融结果](q3/results/metrics.csv) · [逐站日误差](q3/results/case_errors.csv) |

## 实验复现

各题的复现说明列出了运行环境、依赖安装步骤、执行命令和预期输出。下文的文件路径均以仓库根目录为起点。

| 复现说明 | 运行环境与依赖 | 主要程序 |
| --- | --- | --- |
| [第一题](q1/README.md) | Python 3.11.18 · [依赖清单](q1/requirements.txt) | [滚动评测](q1/src/run.py) · [结果检查](q1/src/check.py) |
| [第二题](q2/README.md) | Python 3.11.18 · LightGBM 4.6.0 · [依赖锁定文件](../packages/energy-expert/uv.lock) | [三模型评测](../packages/energy-expert/examples/pvod_models_pipeline.py) · [场景划分](q2/src/scenarios.py) · [误差分析](q2/src/analyze.py) |
| [第三题](q3/README.md) | Python 3.12 · [依赖清单](q3/requirements.txt) | [课程评测入口](q3/src/run.py) · [自研算法](q3/src/solution.py) · [滚动验证与消融](q3/src/evaluate.py) · [接口检查](q3/src/check.py) |

**第一、二题**共用仓库内的 [PVOD 00 号场站数据](../packages/energy-expert/dataset/PVOD/station00.csv) 和[时间划分](q1/results/splits.csv)。采样间隔为 15 分钟，预测长度和滚动步长均为 96 个点。第二题仅用气象预报划分场景，三种模型的输入均为历史功率。

**第三题**使用课程提供的三个模拟场站数据。请从课程学生包 `Wanxiang_PV_Student.zip` 中仅提取 `train.csv`，放入 `coursework/q3/src/`，保留仓库内的 `run.py` 和 `solution.py`。原始学生包及该数据文件未随仓库发布。验证时先将各站全天 MAE 除以该站装机容量，再对三站等权平均。

## 成员分工

| 成员 | 主要工作 | 交叉复核与汇总 |
| --- | --- | --- |
| 杨征航（[YeohZH](https://github.com/YeohZH)） | 复现滚动评测流程，核对数据划分与逐点误差 | 复跑第三题，汇总实验报告 |
| 林仁浩（[deansalim](https://github.com/deansalim)） | 比较三种模型的分场景误差，分析阴转晴案例 | 复核第一题，整合课堂汇报材料 |
| 郑诗洁（[Shijieeeee](https://github.com/Shijieeeee)，组长） | 设计相似日校准算法，开展滚动验证与消融实验 | 核对第二题的样本对齐，统筹实验、报告审校与代码合并 |
