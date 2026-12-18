# 第二题 · 预测方法比较与误差分析

[返回协作说明](../README.md)　·　负责人 `deansalim`　·　分支 `q2-analysis`

## 可以先做场景划分

沿用[第一题的环境、数据清洗和滚动配置](../q1/README.md)。对照[第一题分支的结果](https://github.com/Tongji-SP-2026/Wanxiang/tree/q1-reproduction/coursework/q1/results)核实时间边界和预测文件格式。等待结果期间可以先写分组脚本。

建议比较预报辐照度相对前一日变化小和变化大两种场景。对每个 96 点窗口，计算 `nwp_globalirrad` 与之前 96 点对应值的平均绝对差。阈值用训练段内相邻完整窗口的差值中位数，固定后应用到验证和测试窗口。测试时按 `origin` 对齐，不能直接按自然日分组。这个指标反映预报曲线的变化，实际天气需另用观测核对。

## 三模型评测

第三种方法建议用 AutoLGBM。在仓库根目录开始，已按第一题说明安装环境时可跳过同步依赖的步骤。

```bash
git rev-parse HEAD
cd packages/energy-expert
uv sync --locked --group dev
uv run python examples/pvod_models_pipeline.py dataset/PVOD/station00.csv --models SeasonalNaive AutoRidge AutoLGBM --h 96 --step 96 --season-length 96 --num-samples 3 --top-k 3 --plot --output outputs/q2
cd ../..
```

从 `packages/energy-expert/outputs/q2/test_comparison_forecasts.csv` 取本次运行的三种单模型预测，排除额外的集成行。按 `origin`、`ds` 和 `lead` 核对三种方法使用相同的点，每个完整窗口应有 96 点。

## 本题交付

- [ ] 在本页补充实际配置、命令、版本、种子、场景规则、阈值和各组样本量。
- [ ] 将评测、分组统计和绘图脚本放在 [src/](src/)，至少三种方法、两类场景的误差表放在 [results/](results/)。同一场景的窗口与指标保持一致，建议以 MAE 为主。
- [ ] 选一段误差较大的时间，说明选取规则，在 [figures/](figures/) 放功率对比图。结合气象或功率变化讨论可能原因和各方法适用条件。
- [ ] 提交 `report.md` 和 `slides.pptx`。三题合并后，由本题负责人[汇总汇报 PPT](../slides/)。
