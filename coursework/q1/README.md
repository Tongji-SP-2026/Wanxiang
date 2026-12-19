# 第一题　复现光伏功率滚动预测

[小组分工](../README.md) · [报告](report.md) · [汇报与讲稿](slides.pptx) · [三线图](figures/window_example.png)

## 给第二题的交接

本题在小组分支 `q1-reproduction` 的基准提交 `b313b31ec2f9bc29160665b95304fde1005d7cb5` 上运行。两题共用仓库内 `packages/energy-expert/dataset/PVOD/station00.csv`。请按 [时间边界](results/splits.csv) 和 [首窗样例](results/window_example.csv) 核对样本。样例是长表，每个模型 96 行，第一行的预测起点为 2019-05-11 17:30，目标为 17:45。

- 每 15 分钟一条，按时间顺序切分 9,481 / 3,160 / 3,161 点。预测长度、步长、日周期均为 96。AutoRidge 上下文为 672 点，训练内 91 窗，尝试 3 组配置。
- 验证、测试分别有 32 个完整窗口，每模型各计 3,072 点。验证按 MAE 排名。AutoRidge 和 SeasonalNaive 的测试 MAE 分别为 0.350358、0.372719 MW。
- 第二题加入第三种方法时，把 `--top-k` 调到至少 3 并另设输出目录。新增模型可能改变最小训练长度，需对照 `inner_n_windows`。若有变化，按共同设置重跑所有方法。若用组内建议的 AutoLGBM，在精简环境中另装锁定的 `uv pip install lightgbm==4.6.0`，直接运行官方脚本前设置 `$env:PYTHONPATH = (Get-Location).Path`（在 energy-expert 目录）。该扩展未在第一题测试。场景分析按 `unique_id,origin,ds,lead` 对齐，过滤集成行。

## 复跑环境

2026-12-19 实测 Windows x64（系统版本 10.0.26300）、CPython 3.11.18、uv 0.14.0。NumPy 1.26.4、pandas 2.1.4、SciPy 1.15.3、scikit-learn 1.6.1、MLForecast 1.0.2、StatsForecast 2.0.2、Optuna 4.5.0、Matplotlib 3.10.6。随附 [本次环境的 44 个包](requirements.txt)。

本机使用 uv 导出 `uv.lock` 的生产依赖约束，再仅安装两个模型所需的包。没有安装深度学习与分布式开发套件，没有调用 LLM。uv 对锁定的 fugue 0.9.5 给出 Databricks 兼容性撤回警告，本地 CPU 评测通过。

在仓库根目录打开 PowerShell，已有环境可进入 `packages/energy-expert` 后直接执行最后一行。若 uv 尚未安装，先用 Python 执行 `python -m pip install uv`。本机另有作业目录下的 `.tools/bin/uv.exe`。

```powershell
git rev-parse HEAD
cd packages/energy-expert
uv venv --python 3.11.18 .venv
uv pip install -r ../../coursework/q1/requirements.txt
.venv/Scripts/python ../../coursework/q1/src/run.py
```

本机首次安装使用的等价约束命令如下，工作目录为 `packages/energy-expert`，`.tools` 位于仓库外的作业目录。

```powershell
../../../.tools/bin/uv export --frozen --no-dev --no-emit-project --no-hashes --no-header --no-annotate --output-file ../../../.tools/constraints.txt --quiet
../../../.tools/bin/uv venv --python 3.11 .venv
../../../.tools/bin/uv pip install -c ../../../.tools/constraints.txt mlforecast statsforecast matplotlib optuna scikit-learn pandas joblib
```

## 入口和校验

[src/run.py](src/run.py) 设置项目源码路径、UTF-8、无界面绘图和单线程 BLAS，然后调用以下命令。使用当前虚拟环境的 Python。Linux 或 macOS 将 `.venv/Scripts/python` 换为 `.venv/bin/python`，依赖可按本机平台从锁文件导出。

```powershell
$env:PYTHONPATH = (Get-Location).Path
.venv/Scripts/python examples/quickstart.py
.venv/Scripts/python examples/pvod_models_pipeline.py dataset/PVOD/station00.csv --models SeasonalNaive AutoRidge --h 96 --step 96 --season-length 96 --context 672 --num-samples 3 --top-k 2 --plot --plot-seed 42 --output outputs/q1
.venv/Scripts/python ../../coursework/q1/src/run.py --check-only
```

- quickstart 的合成序列应选中 weekly。正式数据只读，结果在 `outputs/q1/`。复跑会更新同名输出和本题图表。原始脚本和模型源码保持不变。
- MLForecast 1.0.2 在 `auto.py` 默认使用 Optuna 的 `TPESampler(seed=0)`。官方随机展示 5 窗用种子 42。报告固定用首窗，不随机抽取。SeasonalNaive 无随机参数。
- [check.py](src/check.py) 读取官方结果，核对清洗、完整网格、逐点真值、前日基线、验证顺序和两阶段 MAE、RMSE。每个差值须在 1e-12 内。只复查现有输出时加 `--check-only`，如上最后一行。
- [数据核查](results/data_audit.json) 记录本地文件 SHA-256 和缺口。[配置](results/selection.json) 仅去除 Python 对象地址。[验证表](results/validation_scores.csv) 增加名次，[测试表](results/test_comparison_scores.csv) 只保留两个单模型。`test_scores.csv` 仅含验证冠军。
- [逐点复算](results/checks.csv) 和 [逐窗 MAE](results/test_window_mae.csv) 支撑报告数字。时间沿用原表，MW 的文献依据见报告。图使用微软雅黑等中文字体，未安装时回退英文标注。
