"""第二题场景划分：预报辐照度相对前一日的变化量 D。

对每个 96 点窗口，D = mean_t |nwp_globalirrad(t) - nwp_globalirrad(t - 96 步)|。
阈值 = 训练段内（从训练段首行起每 96 点切一段，略过首段与不满 96 点的尾段）D 的中位数。
D <= 阈值 记为 small（小变化），否则 large（大变化）。
阈值只由训练段确定，固定后应用于验证、测试窗口；不使用任何测试误差。
nwp_globalirrad 是预测时可得的气象预报，计算 D 不使用预测时刻之后的实测信息。
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

H = 96
COL = "nwp_globalirrad"


def load_frame(csv_path: str, examples_dir: str) -> pd.DataFrame:
    sys.path.insert(0, examples_dir)
    from pvod_split_pipeline import load_station  # 与官方流程同一清洗

    return load_station(csv_path)


def train_threshold(frame: pd.DataFrame, train_end: pd.Timestamp) -> tuple[float, pd.DataFrame]:
    train = frame.loc[frame["ds"] <= train_end, COL].to_numpy()
    n_chunks = len(train) // H  # 丢弃不满 96 点的尾段
    chunks = train[: n_chunks * H].reshape(n_chunks, H)
    d = np.abs(chunks[1:] - chunks[:-1]).mean(axis=1)  # 略过首段（无前一段）
    starts = frame["ds"].iloc[np.arange(1, n_chunks) * H].to_numpy()
    table = pd.DataFrame({"chunk_start": starts, "D": d})
    return float(np.median(d)), table


def window_d(frame: pd.DataFrame, ds: pd.Series) -> float:
    g = frame.set_index("ds")[COL]
    cur = g.reindex(ds).to_numpy()
    prev = g.reindex(pd.DatetimeIndex(ds) - pd.Timedelta(minutes=15 * H)).to_numpy()
    return float(np.mean(np.abs(cur - prev)))


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--csv", default="packages/energy-expert/dataset/PVOD/station00.csv")
    p.add_argument("--examples", default="packages/energy-expert/examples")
    p.add_argument("--selection", default="packages/energy-expert/outputs/q2/selection.json")
    p.add_argument("--forecasts", default="packages/energy-expert/outputs/q2/test_comparison_forecasts.csv")
    p.add_argument("--out", default="coursework/q2/results")
    a = p.parse_args()

    frame = load_frame(a.csv, a.examples)
    sel = json.loads(Path(a.selection).read_text())
    b = sel["boundaries"]
    train_end = pd.Timestamp(b["train_end"])
    thr, train_tab = train_threshold(frame, train_end)

    fc = pd.read_csv(a.forecasts, parse_dates=["ds", "origin"])
    rows = []
    for origin, g in fc.groupby("origin"):
        ds = pd.Series(sorted(g["ds"].unique()))
        d = window_d(frame, ds)
        rows.append({"origin": origin, "n_ds": len(ds), "D": d,
                     "scenario": "small" if d <= thr else "large"})
    win = pd.DataFrame(rows)

    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    win.to_csv(out / "test_window_scenarios.csv", index=False)
    train_tab.to_csv(out / "train_chunk_D.csv", index=False)
    cfg = {"indicator": f"mean |{COL}(t) - {COL}(t-96)| per 96-point window",
           "threshold_rule": "median of train-segment chunk D (skip first chunk and incomplete tail)",
           "threshold_W_m2": thr, "n_train_chunks": len(train_tab),
           "boundaries": b,
           "test_windows": win["scenario"].value_counts().to_dict()}
    (out / "scenario_config.json").write_text(json.dumps(cfg, indent=2, ensure_ascii=False, default=str))
    print(json.dumps(cfg, indent=2, ensure_ascii=False, default=str))


if __name__ == "__main__":
    main()
