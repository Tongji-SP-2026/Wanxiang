# 课堂汇报汇总

[协作说明](../README.md)　·　汇总人 `deansalim`　·　使用 `q2-analysis` 分支

同步合并后的 `origin/main`，从 [q1](../q1/)、[q2](../q2/)、[q3](../q3/) 取每题的 `slides.pptx` 和原图。本目录存放合并后的课堂汇报 PPT。

| 讲解顺序 | 建议篇幅 | 核心内容 | 建议时长 |
| --- | --- | --- | --- |
| 第一题 | 第 1–2 页 | 次日预测问题、滚动评测流程、排名与功率曲线 | 1 分 40 秒 |
| 第二题 | 第 3–4 页 | 场景划分、三种方法比较、大误差案例 | 1 分 50 秒 |
| 第三题 | 第 5–6 页 | 研究假设、算法设计、验证与局限、主要结论 | 3 分 10 秒 |

总时长 7 分钟，建议讲 6 分 40 秒，留 20 秒切换和收尾。试讲前检查图例、坐标、单位和引用，核对报告与 PPT 数字一致。区分 PVOD 测试误差和模拟场站本地验证误差。

## 汇总结果

- [`slides.pptx`](slides.pptx)：共 11 页。顺序为封面、第一题分页、第一题 2 页、第二题分页、第二题 2 页、第三题分页、第三题 2 页、结束页，演讲备注随页保留。封面、分页和结束页不单独讲解，不占 7 分钟正文时间。
- [`frames/`](frames/)：封面、三张分页和结束页，与正文同一模板。仓库公开，封面和结束页只写姓名；汇报用的带学号版本只保存在本地，不入库。
- [`merge_slides.py`](merge_slides.py)：由各题的 `slides.pptx` 和 `frames/` 重新生成汇总 PPT（`python-pptx==1.0.2`）。各题改动后，在仓库根目录运行：

```bash
python coursework/slides/merge_slides.py coursework/slides/frames/cover.pptx coursework/slides/frames/q1_section.pptx coursework/q1/slides.pptx coursework/slides/frames/q2_section.pptx coursework/q2/slides.pptx coursework/slides/frames/q3_section.pptx coursework/q3/slides.pptx coursework/slides/frames/ending.pptx coursework/slides/slides.pptx
```
