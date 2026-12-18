# 第三题 · 次日光伏功率预测

[返回协作说明](../README.md)　·　负责人 `Shijieeeee`　·　分支 `q3-forecast`

## 本地准备

本题独立使用课程学生包。第一次运行时，将包里的 `run.py`、`solution.py`、`train.csv` 放在本题 [src/](src/) 下。已有自研代码时，先在独立目录复现基线，避免覆盖 `solution.py`。从仓库根目录执行以下命令。

```bash
cd coursework/q3/src
python -m pip install numpy pandas
python run.py
cd ../../..
```

保存原版两条基线的本地结果。保留原始 `run.py`，在 `solution.py` 中实现 `fit(train)` 和 `predict(models, history, forecast)`。本目录已忽略学生包和原始模拟数据，复跑时按课程渠道取得数据。额外验证脚本与评测入口分开。

## 本题交付

- [ ] 先明确研究问题、假设与验证方案。按时间划分，在相同样本上比较前一日同刻、原版岭回归和自研方法。至少完成一项消融或一次失败案例分析。
- [ ] 仅使用传入的训练数据、同站过去七天的 672 行历史和预测日的 96 行预报。一次返回按时序排列的 96 个有限功率值（MW），数组形状为 `(96,)`。各样本用同一算法，不共享测试信息。
- [ ] 在 [results/](results/) 保存分站和三站平均 nMAE，夜间也计分。注明本地验证范围，正式盲测由教师另行执行。原图放在 [figures/](figures/)。
- [ ] 补充实跑命令、依赖及版本、随机种子、数据路径和离线复跑结果。提交原始驱动、预测代码、必要的其他源文件、`report.md` 和 `slides.pptx`。
