"""Audit official forecasts against station00 and export Q1 tables."""
import hashlib
import json
import re
from pathlib import Path
import matplotlib.pyplot as plt
from matplotlib import font_manager
import numpy as np
import pandas as pd
from examples.pvod_split_pipeline import load_station

Q1 = Path(__file__).resolve().parents[1]
EE = Q1.parents[1] / "packages" / "energy-expert"
RAW = EE / "dataset/PVOD/station00.csv"
OUT = EE / "outputs/q1"
RES = Q1 / "results"
MODELS = ["SeasonalNaive", "AutoRidge"]
H = 96
DT = pd.Timedelta(minutes=15)


def require(condition, message):
    if not condition:
        raise ValueError(message)


def data_audit(meta):
    raw = pd.read_csv(RAW, parse_dates=["date_time"])
    ts = raw.date_time.sort_values().drop_duplicates().reset_index(drop=True)
    gaps = ts.diff() > DT
    clean = load_station(RAW).set_index("ds").y
    expected = ts[ts >= ts[gaps].iloc[-1]] if gaps.any() else ts
    require(clean.index.equals(pd.DatetimeIndex(expected)), "cleaning mismatch")
    n = len(clean)
    i = int(.6 * n)
    j = i + int(.2 * n)
    parts = {"train": clean[:i], "validation": clean[i:j], "test": clean[j:]}
    rows = []
    for name, series in parts.items():
        start, end = series.index[[0, -1]]
        for suffix, value in [("start", start), ("end", end)]:
            k = f"{name}_{suffix}"
            if k != "train_start":
                require(pd.Timestamp(meta["boundaries"][k]) == value, k)
        count = meta["inner_n_windows"] if name == "train" else len(series) // H
        rows.append([name, start, end, len(series), count, len(series)-count*H])
    audit = dict(sha256=hashlib.sha256(RAW.read_bytes()).hexdigest(),
                 raw_rows=len(raw), raw_start=str(ts.min()), raw_end=str(ts.max()),
                 duplicate_rows=len(raw)-len(ts), clean_rows=n,
                 gaps=[dict(before=str(ts[k-1]), after=str(ts[k]),
                            missing=int((ts[k]-ts[k-1]) // DT)-1) for k in ts[gaps].index])
    splits = pd.DataFrame(rows, columns=["phase", "start", "end", "rows", "windows",
                                        "initial_train_or_unused_tail"])
    return clean, parts, audit, splits


def check_phase(phase, frame, scores, target, clean):
    n = len(target) // H * H
    grid = target.index[:n]
    checks = []
    for model in MODELS:
        f = frame.loc[frame.model == model].sort_values(["origin", "lead"])
        require(len(f) == n and f.unique_id.eq("PVOD").all(), model + " row count or id")
        require(f.ds.is_unique and pd.DatetimeIndex(f.ds).equals(grid), model + " target grid")
        np.testing.assert_array_equal(f.lead, np.arange(n) % H + 1)
        require((f.origin + f.lead * DT == f.ds).all(), model + " origins")
        require(np.isfinite(f[["y", "y_pred"]]).all().all(), model + " nonfinite")
        np.testing.assert_allclose(f.y, target.iloc[:n], rtol=0, atol=1e-12)
        if model == "SeasonalNaive":
            np.testing.assert_allclose(f.y_pred, clean.loc[grid - H*DT], atol=1e-7)
        error = f.y.to_numpy() - f.y_pred.to_numpy()
        mae, rmse = np.abs(error).mean(), np.sqrt(np.mean(error ** 2))
        row = scores.loc[model]
        require((row.n_origins, row.n_predictions) == (n//H, n), model + " score count")
        np.testing.assert_allclose([mae, rmse], [row.mae, row.rmse], atol=1e-12, rtol=0)
        checks.append([phase, model, n, mae, rmse, abs(mae-row.mae), abs(rmse-row.rmse)])
    return checks


def plot(window):
    fonts = {f.name for f in font_manager.fontManager.ttflist}
    family = next((f for f in ["Microsoft YaHei", "Noto Sans CJK SC", "PingFang SC",
                               "SimHei", "WenQuanYi Zen Hei"] if f in fonts), None)
    if family:
        plt.rcParams.update({"font.family": family, "axes.unicode_minus": False})
    fig, ax = plt.subplots(figsize=(11, 4.6), layout="constrained")
    base = window[window.model == MODELS[0]]
    ax.plot(base.ds, base.y, color="#142F48", lw=2.4, label="实测功率" if family else "Observed")
    for model, color, style in zip(MODELS, ["#CB631C", "#00847F"], ["--", "-."]):
        f = window[window.model == model]
        ax.plot(f.ds, f.y_pred, color=color, lw=2, ls=style, label=model)
    ticks = base.ds.iloc[[0, 13, 25, 37, 49, 61, 73, 85, 95]]
    ax.set_xticks(ticks, ticks.dt.strftime("%m-%d\n%H:%M"))
    ax.set_ylabel("光伏功率（MW）" if family else "Power (MW)", fontsize=12)
    ax.set_xlabel("记录时间（2019 年）" if family else "Recorded time (2019)", fontsize=11)
    ax.margins(x=.01, y=.12)
    ax.grid(axis="y", color="#DFE7EC")
    ax.spines[["top", "right", "left"]].set_visible(False)
    ax.legend(loc="lower center", bbox_to_anchor=(.5, 1), ncol=3, frameon=False, fontsize=12)
    fig.savefig(Q1 / "figures/window_example.png", dpi=220)
    plt.close(fig)


def main():
    # Remove unstable Python object addresses, preserving transformation names.
    text = (OUT / "selection.json").read_text(encoding="utf-8")
    meta = json.loads(re.sub(r" object at 0x[0-9a-fA-F]+>", ">", text))
    clean, parts, audit, splits = data_audit(meta)
    scores, checks = {}, []
    for phase, filename in [("validation", "validation_scores.csv"),
                            ("test", "test_comparison_scores.csv")]:
        table = pd.read_csv(OUT / filename).set_index("model").loc[MODELS]
        scores[phase] = table.sort_values("mae")
        files = ([f"validation_{model}.csv" for model in MODELS] if phase == "validation"
                 else ["test_comparison_forecasts.csv"])
        df = pd.concat([pd.read_csv(OUT / f, parse_dates=["ds", "origin"]) for f in files])
        df = df[df.model.isin(MODELS)].copy()
        checks += check_phase(phase, df, table, parts[phase], clean)
        if phase == "test":
            window = df[df.origin == df.origin.min()].sort_values(["lead", "model"])
            by_window = (df.assign(error=(df.y - df.y_pred).abs())
                         .groupby(["origin", "model"]).error.mean().unstack())
    require(scores["validation"].index.tolist() == meta["selected_models"], "validation rank")
    require(meta["selected_model"] == meta["selected_models"][0], "winner")
    scores["validation"].insert(0, "rank", [1, 2])
    scores["validation"].to_csv(RES / "validation_scores.csv")
    scores["test"].to_csv(RES / "test_comparison_scores.csv")
    window[["unique_id", "origin", "ds", "lead", "model", "y", "y_pred"]].to_csv(
        RES / "window_example.csv", index=False)
    by_window.to_csv(RES / "test_window_mae.csv")
    splits.to_csv(RES / "splits.csv", index=False)
    pd.DataFrame(checks, columns=["phase", "model", "n", "mae", "rmse", "mae_abs_diff",
                                 "rmse_abs_diff"]).to_csv(RES / "checks.csv", index=False)
    for file, obj in [("selection", meta), ("data_audit", audit)]:
        (RES / f"{file}.json").write_text(json.dumps(obj, indent=2) + "\n", encoding="utf-8")
    plot(window)
    print(splits.to_string(index=False))
    print("Checked all validation and test forecasts. Test scores:")
    print(scores["test"].to_string())


if __name__ == "__main__":
    main()
