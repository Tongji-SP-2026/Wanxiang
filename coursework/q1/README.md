# 第一题 · 复现 Agentic Workflow

[返回协作说明](../README.md)　·　负责人 `YeohZH`　·　分支 `q1-reproduction`

## 先把环境和划分交给第二题

在小组仓库根目录打开终端，使用[路线 B](../../packages/energy-expert/) 自带的 [PVOD 数据](../../packages/energy-expert/dataset/PVOD/) 和[滚动评测入口](../../packages/energy-expert/examples/pvod_models_pipeline.py)。下面是建议起始命令。若尚未安装 uv，可先运行 `python -m pip install uv`。

```bash
git rev-parse HEAD
cd packages/energy-expert
uv sync --locked --group dev
uv run python --version
uv run python examples/quickstart.py
uv run python examples/pvod_models_pipeline.py dataset/PVOD/station00.csv --models SeasonalNaive AutoRidge --h 96 --step 96 --season-length 96 --num-samples 3 --top-k 2 --plot --output outputs/q1
cd ../..
```

结果在 `packages/energy-expert/outputs/q1/`。将以下文件放到本题 [results/](results/) 后先推送一版，通知第二题负责人查看。

- `selection.json` 记录实际时间边界和选出的配置。提交前检查有无个人本机路径。
- `validation_scores.csv` 和 `test_comparison_scores.csv` 用于列出两种方法的排名与测试误差。
- 把 `test_comparison_forecasts.csv` 中一个完整窗口的两种方法记录导出为 `window_example.csv`，保留真实值、预测值、时间、预测起点、步长和模型名。只读 `test_scores.csv` 会漏掉另一种方法。

## 本题交付

- [ ] 在本页补充实跑时的 Git 提交号、操作系统、Python 和依赖版本、命令、参数与种子。说明训练段内调参、验证段排名、测试段评估的关系。
- [ ] 说明预测时能获得哪些数据、模型实际使用哪些列。默认的两种模型只使用功率历史。记录清洗后时间范围和滚动划分。
- [ ] 把复现实验及绘图脚本放入 [src/](src/)。在同一测试窗口对齐实测、SeasonalNaive 和 AutoRidge 三条曲线，原图放入 [figures/](figures/)。
- [ ] 提交 `report.md` 和 `slides.pptx`。三题合并后，由本题负责人[汇总实验报告](../report/)。
