"""第二题：样本对齐检查、分场景误差表、最大误差窗口与对比图。

输入为官方滚动评测同一次运行的 test_comparison_forecasts.csv 与 scenarios.py 的窗口分组。
只用三种单模型，排除 MedianEnsemble / WeightedEnsemble。
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

MODELS = ["SeasonalNaive", "AutoRidge", "AutoLGBM"]
H = 96


def check(fc: pd.DataFrame, raw: pd.DataFrame) -> dict:
    out = {}
    out["rows_per_model"] = fc.groupby("model").size().to_dict()
    out["duplicates_on_model_origin_ds_lead"] = int(fc.duplicated(["model", "origin", "ds", "lead"]).sum())
    keys = {m: set(map(tuple, g[["origin", "ds", "lead"]].astype(str).to_numpy())) for m, g in fc.groupby("model")}
    base = keys[MODELS[0]]
    out["same_points_across_models"] = all(keys[m] == base for m in MODELS)
    per_win = fc.groupby(["model", "origin"]).size()
    out["windows_per_model"] = fc.groupby("model")["origin"].nunique().to_dict()
    out["all_windows_have_96_points"] = bool((per_win == H).all())
    out["lead_range_ok"] = bool(fc["lead"].between(1, H).all())
    out["ds_equals_origin_plus_lead"] = bool(
        (fc["ds"] == fc["origin"] + pd.to_timedelta(15 * fc["lead"], unit="min")).all())
    y = fc.pivot_table(index=["origin", "ds"], columns="model", values="y")
    out["y_identical_across_models"] = bool(np.allclose(y.max(axis=1), y.min(axis=1)))
    truth = raw.set_index("ds")["y"].reindex(fc["ds"]).to_numpy()
    out["y_matches_raw_csv"] = bool(np.allclose(fc["y"].to_numpy(), truth))
    out["y_pred_finite"] = bool(np.isfinite(fc["y_pred"]).all())
    out["n_negative_predictions"] = fc.loc[fc["y_pred"] < 0].groupby("model").size().to_dict()
    out["abs_error_consistent"] = bool(np.allclose(fc["absolute_error"], (fc["y"] - fc["y_pred"]).abs()))
    return out


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--csv", default="packages/energy-expert/dataset/PVOD/station00.csv")
    p.add_argument("--examples", default="packages/energy-expert/examples")
    p.add_argument("--run", default="packages/energy-expert/outputs/q2")
    p.add_argument("--results", default="coursework/q2/results")
    p.add_argument("--figures", default="coursework/q2/figures")
    a = p.parse_args()
    run, res, fig = Path(a.run), Path(a.results), Path(a.figures)
    fig.mkdir(parents=True, exist_ok=True)

    import sys
    sys.path.insert(0, a.examples)
    from pvod_split_pipeline import load_station
    raw = load_station(a.csv)

    fc = pd.read_csv(run / "test_comparison_forecasts.csv", parse_dates=["ds", "origin"])
    fc = fc.loc[fc["model"].isin(MODELS)].copy()
    scen = pd.read_csv(res / "test_window_scenarios.csv", parse_dates=["origin"])
    fc = fc.merge(scen[["origin", "D", "scenario"]], on="origin", how="left", validate="many_to_one")
    assert fc["scenario"].notna().all()

    # 本次运行三种单模型的全部测试预测，随结果一起入库（与主表同一轮）
    fc.drop(columns=["D", "scenario"]).to_csv(res / "test_forecasts_3models.csv.gz", index=False)

    checks = check(fc, raw)
    (res / "alignment_checks.json").write_text(json.dumps(checks, indent=2, ensure_ascii=False, default=str))
    print(json.dumps(checks, indent=2, ensure_ascii=False, default=str))

    # 分场景误差表（点加权 MAE / RMSE）
    rows = []
    for (scn, m), g in fc.groupby(["scenario", "model"]):
        rows.append({"scenario": scn, "model": m, "n_windows": g["origin"].nunique(), "n_points": len(g),
                     "MAE": g["absolute_error"].mean(), "RMSE": np.sqrt(g["squared_error"].mean())})
    for m, g in fc.groupby("model"):
        rows.append({"scenario": "all", "model": m, "n_windows": g["origin"].nunique(), "n_points": len(g),
                     "MAE": g["absolute_error"].mean(), "RMSE": np.sqrt(g["squared_error"].mean())})
    table = pd.DataFrame(rows)
    order = {"small": 0, "large": 1, "all": 2}
    table = table.sort_values(["scenario", "model"], key=lambda s: s.map(order) if s.name == "scenario"
                              else s.map({m: i for i, m in enumerate(MODELS)}))
    table.to_csv(res / "scenario_error_table.csv", index=False)

    # 与官方汇总核对：点加权合并两场景 MAE 应等于全测试 MAE
    off = pd.read_csv(run / "test_comparison_scores.csv").set_index("model")
    recon = []
    for m in MODELS:
        t = table[(table.model == m) & (table.scenario != "all")]
        mae = (t.MAE * t.n_points).sum() / t.n_points.sum()
        recon.append({"model": m, "weighted_MAE_from_scenarios": mae, "official_MAE": off.loc[m, "mae"],
                      "abs_diff": abs(mae - off.loc[m, "mae"]), "official_RMSE": off.loc[m, "rmse"]})
    pd.DataFrame(recon).to_csv(res / "mae_reconciliation.csv", index=False)

    wide = table.pivot(index="model", columns="scenario", values="MAE").loc[MODELS, ["small", "large", "all"]]
    print(table.to_string(index=False))
    print(pd.DataFrame(recon).to_string(index=False))

    # 诊断：白天 / 夜间（实测为 0）误差、预测范围
    diag = []
    for m, g in fc.groupby("model"):
        night = g["y"] == 0
        diag.append({"model": m, "day_MAE": g.loc[~night, "absolute_error"].mean(),
                     "night_MAE": g.loc[night, "absolute_error"].mean(),
                     "n_day": int((~night).sum()), "n_night": int(night.sum()),
                     "pred_min": g["y_pred"].min(), "pred_max": g["y_pred"].max(),
                     "n_pred_below_-1e-6": int((g["y_pred"] < -1e-6).sum()),
                     "actual_max": g["y"].max()})
    diag = pd.DataFrame(diag).set_index("model").loc[MODELS]
    diag.to_csv(res / "model_diagnostics.csv")
    print(diag.round(4).to_string())

    # 结构检验：官方适配器只给 ML 模型传 unique_id/ds/y（不含 NWP）。
    # 检验 AutoRidge 预测是否等于前两天同刻实测的线性组合 a*y(t-1d) + b*y(t-2d)。
    yy = raw.set_index("ds")["y"]
    rd = fc[fc.model == "AutoRidge"]
    X = np.column_stack([yy.reindex(rd.ds - pd.Timedelta(days=1)).to_numpy(),
                         yy.reindex(rd.ds - pd.Timedelta(days=2)).to_numpy()])
    coef, *_ = np.linalg.lstsq(X, rd.y_pred.to_numpy(), rcond=None)
    resid = rd.y_pred.to_numpy() - X @ coef
    fit = {"model": "AutoRidge", "form": "y_pred = a*y(t-1d) + b*y(t-2d), no intercept",
           "a": float(coef[0]), "b": float(coef[1]),
           "R2": float(1 - resid.var() / rd.y_pred.var()), "max_abs_resid": float(np.abs(resid).max())}
    (res / "ridge_two_day_fit.json").write_text(json.dumps(fit, indent=2))
    print("AutoRidge two-day fit:", {k: round(v, 4) if isinstance(v, float) else v for k, v in fit.items()})

    # 窗口级 MAE；三方法均值最高的窗口
    wmae = fc.groupby(["origin", "model"])["absolute_error"].mean().unstack()[MODELS]
    wmae["mean_of_3"] = wmae[MODELS].mean(axis=1)
    wmae = wmae.join(scen.set_index("origin")[["D", "scenario"]])
    daily_energy = fc[fc.model == MODELS[0]].groupby("origin")["y"].sum() * 0.25
    wmae["actual_energy_sum_y_x_0.25h"] = daily_energy
    wmae.sort_values("mean_of_3", ascending=False).to_csv(res / "window_mae.csv")
    worst = wmae["mean_of_3"].idxmax()
    print("worst window origin:", worst, wmae.loc[worst].to_dict())
    print("worst window max prediction:",
          fc[fc.origin == worst].groupby("model")["y_pred"].max().round(3).to_dict(),
          "actual max:", round(fc[fc.origin == worst]["y"].max(), 3))

    # 最大误差窗口：实测、三种预测、前一日实测；下图为预报辐照度与实测辐照度
    w = fc[fc.origin == worst]
    ds = pd.DatetimeIndex(sorted(w.ds.unique()))
    rawi = raw.set_index("ds")
    f, (ax1, ax2) = plt.subplots(2, 1, figsize=(10, 7), sharex=True)
    ax1.plot(ds, w[w.model == MODELS[0]].sort_values("ds")["y"], "k-", lw=2.2, label="Actual")
    colors = {"SeasonalNaive": "#4C72B0", "AutoRidge": "#DD8452", "AutoLGBM": "#55A868"}
    for m in MODELS:
        g = w[w.model == m].sort_values("ds")
        extra = " = previous-day actual" if m == "SeasonalNaive" else ""
        ax1.plot(ds, g["y_pred"], color=colors[m], lw=1.4,
                 label=f"{m}{extra} (window MAE {wmae.loc[worst, m]:.2f})")
    ax1.set_ylabel("Power (MW)")
    ax1.set_title(f"Largest-error test window, origin {worst:%Y-%m-%d %H:%M} (CSV timestamps)\n"
                  f"D = {wmae.loc[worst, 'D']:.1f} W/m², scenario = {wmae.loc[worst, 'scenario']}")
    ax1.legend(fontsize=8, loc="upper left")
    ax1.grid(alpha=0.3)
    ax2.plot(ds, rawi[["nwp_globalirrad"]].reindex(ds), color="#C44E52", label="NWP global irradiance (forecast day)")
    ax2.plot(ds, rawi["nwp_globalirrad"].reindex(ds - pd.Timedelta(days=1)).to_numpy(), color="#C44E52",
             ls=":", label="NWP global irradiance (previous day)")
    ax2.plot(ds, rawi["lmd_totalirrad"].reindex(ds), color="#8172B2", label="Measured total irradiance (LMD)")
    ax2.set_ylabel("Irradiance (W/m²)")
    ax2.set_xlabel("Time")
    ax2.legend(fontsize=8, loc="upper left")
    ax2.grid(alpha=0.3)
    f.autofmt_xdate()
    f.tight_layout()
    f.savefig(fig / "worst_window.png", dpi=160)

    # 场景 MAE 柱状图
    f, ax = plt.subplots(figsize=(6.5, 4))
    x = np.arange(2)
    for i, m in enumerate(MODELS):
        ax.bar(x + (i - 1) * 0.26, wide.loc[m, ["small", "large"]], 0.26, color=colors[m], label=m)
    n = table[(table.model == MODELS[0])].set_index("scenario")
    ax.set_xticks(x, [f"Small change\n({n.loc['small','n_windows']} windows)",
                      f"Large change\n({n.loc['large','n_windows']} windows)"])
    ax.set_ylabel("Test MAE (MW)")
    ax.set_title("Test MAE by NWP-change scenario (station00)")
    ax.legend(fontsize=8)
    ax.grid(axis="y", alpha=0.3)
    f.tight_layout()
    f.savefig(fig / "scenario_mae.png", dpi=160)


if __name__ == "__main__":
    main()
