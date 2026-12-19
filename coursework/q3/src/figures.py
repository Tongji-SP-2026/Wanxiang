"""Rebuild diagnostic tables and report figures after evaluate.py."""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager
import numpy as np
import pandas as pd

import solution
from evaluate import OUT, HERE, load

FIG = HERE.parent / "figures"
INK, TEAL, AMBER = "#173354", "#007C73", "#BB5720"
PALE = "#DAE3E9"


def diagnostics():
    df, _ = load()
    train = df[df.time < "2025-11-30"]
    _, bank, labels = solution.fit(train)
    acf = []
    for site, d in train.groupby("site"):
        rough = solution.roughness(d.lmd_ghi.to_numpy().reshape(-1, 96))
        for lag in range(1, 8):
            acf.append(dict(site=site, lag=lag, pairs=len(rough)-lag,
                            correlation=np.corrcoef(rough[:-lag], rough[lag:])[0, 1]))
    pd.DataFrame(acf).to_csv(OUT / "history_acf.csv", index=False, float_format="%.8f",
                             lineterminator="\n")
    predicted = pd.read_csv(OUT / "default_predictions.csv", parse_dates=["time"])
    joined = predicted.merge(df, on=["site", "time"], validate="one_to_one")
    assert len(joined) == 12 * 96
    joined["date"] = joined.time.dt.strftime("%Y-%m-%d")
    errors = pd.read_csv(OUT / "case_errors.csv")
    scores = errors[errors.fold == "default"].copy()
    rows = []
    for (site, date), d in joined.groupby(["site", "date"]):
        assert len(d) == 96 and d.time.is_monotonic_increasing
        row = scores[(scores.site == site) & (scores.date == date)].iloc[0]
        for name in ("ridge", "no_history", "full"):
            loss = ((d[name + "_mw"] - d.power_mw).abs() / d.capacity_mw).mean() * 100
            assert abs(loss - row[name]) < 1e-7
        history = df[(df.site == site) & (df.time < d.time.min())].tail(96)
        x = d.nwp_ghi.to_numpy()
        k = solution.level(x)
        q = [k, solution.roughness(x), solution.curvature(d.nwp_temp.to_numpy()),
             solution.roughness(history.lmd_ghi.to_numpy())]
        median = solution.analog_level(bank, labels, np.array(q))
        w = solution.FORECAST_LEVEL_WEIGHT
        rows.append(dict(site=site, date=date, k_observed=solution.level(d.lmd_ghi.to_numpy()),
                         k_forecast=k, k_adjusted=(1-w)*median + w*k,
                         measured_mwh=d.power_mw.sum() / 4, ridge_mwh=d.ridge_mw.sum() / 4,
                         full_mwh=d.full_mw.sum() / 4, measured_peak_mw=d.power_mw.max(),
                         ridge_peak_mw=d.ridge_mw.max(), full_peak_mw=d.full_mw.max()))
    pd.DataFrame(rows).to_csv(OUT / "case_diagnostics.csv", index=False, float_format="%.8f",
                              lineterminator="\n")
    scores["gain"] = scores.ridge - scores.full
    return scores, joined


def draw(scores, joined):
    FIG.mkdir(exist_ok=True)
    available = {f.name for f in font_manager.fontManager.ttflist}
    font = next((f for f in ["Microsoft YaHei", "Noto Sans CJK SC", "Source Han Sans SC",
                             "PingFang SC", "SimHei", "Noto Sans SC"] if f in available), None)
    if not font:
        raise RuntimeError("Install a Simplified Chinese font such as Noto Sans CJK SC.")
    plt.rcParams.update({"font.family": font, "font.size": 11, "text.color": INK,
                         "axes.labelcolor": INK, "axes.titlecolor": INK,
                         "xtick.color": INK, "ytick.color": INK, "axes.unicode_minus": False,
                         "axes.spines.top": False, "axes.spines.right": False,
                         "axes.spines.left": False, "axes.edgecolor": PALE})
    fig, axes = plt.subplots(1, 2, figsize=(11, 4.25))
    for ax, index, label in zip(axes, [scores.gain.idxmax(), scores.gain.idxmin()],
                                ["改善最大", "退步最大"]):
        row = scores.loc[index]
        d = joined[(joined.site == row.site) & (joined.date == row.date)]
        for key, color, text, ls in [("power_mw", INK, "实测", "-"),
                                      ("ridge_mw", AMBER, "原版岭回归", "--"),
                                      ("full_mw", TEAL, "相似日校准", "-")]:
            ax.plot(np.arange(96)/4, d[key], label=text, color=color, ls=ls, lw=2.2)
        ax.set_title(f"{label}    {row.site} 站   {row.date}", loc="left", pad=14, fontsize=13)
        ax.set_xlim(5, 20)
        ax.set_xticks([6, 9, 12, 15, 18], ["06:00", "09:00", "12:00", "15:00", "18:00"])
        ax.set_ylim(0, d[["power_mw", "full_mw", "ridge_mw"]].max().max()*1.19)
        ax.set_ylabel("功率（MW）")
        ax.set_axisbelow(True)
        ax.grid(axis="y", color=PALE)
        ax.set_xlabel(f"全天 nMAE    岭回归 {row.ridge:.2f}%    校准后 {row.full:.2f}%", labelpad=11)
    fig.legend(*axes[0].get_legend_handles_labels(), ncol=3, loc="upper center", frameon=False)
    fig.subplots_adjust(top=.78, left=.075, right=.98, bottom=.18, wspace=.23)
    fig.savefig(FIG / "extreme_cases.png", dpi=180, bbox_inches="tight", pad_inches=.14)
    plt.close(fig)

    fig, ax = plt.subplots(figsize=(9.5, 5.5))
    scores = scores.reset_index(drop=True)
    yy = np.arange(12)[::-1]
    for site_index in range(3):
        i = 4*site_index
        if i:
            ax.axhline(yy[i]+.5, xmin=0, xmax=1, color=PALE)
    for i, value in enumerate(scores.gain):
        color = TEAL if value > 0 else AMBER
        ax.barh(yy[i], value, color=color, height=.60)
        ax.text(value + (.05 if value>0 else -.05), yy[i], f"{value:+.2f}", va="center",
                color=color, ha="left" if value>0 else "right", fontsize=10)
    ax.set_xlim(-2.55, 2.55)
    ax.set_ylim(-.7, 11.7)
    ax.axvline(0, color=INK, lw=.8)
    ax.set_yticks(yy, scores.site + " 站    " + scores.date.str.slice(5).str.replace("-", "/", regex=False))
    ax.tick_params(axis="y", length=0, pad=9)
    ax.set_xlabel("原版岭回归 nMAE 减去校准模型 nMAE（百分点）", labelpad=10)
    ax.set_title("12 月验证期中，6 个站日改善，6 个站日退步", loc="left", pad=16,
                 fontsize=15, weight="bold")
    ax.spines["bottom"].set_visible(False)
    ax.set_axisbelow(True)
    ax.grid(axis="x", color=PALE)
    fig.subplots_adjust(left=.13, right=.98, top=.88, bottom=.15)
    fig.savefig(FIG / "paired_gain.png", dpi=180, bbox_inches="tight", pad_inches=.15)
    plt.close(fig)


if __name__ == "__main__":
    draw(*diagnostics())
