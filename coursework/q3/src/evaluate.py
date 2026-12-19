"""Time-ordered evaluation. This module is never imported by the blind driver."""
from pathlib import Path
import numpy as np
import pandas as pd

import solution

HERE = Path(__file__).resolve().parent
OUT = HERE.parent / "results"
DATA = HERE / "train.csv"
DAY = 96
INPUTS = ["site", "time", "capacity_mw", "nwp_ghi", "nwp_temp"]
METHODS = ("naive", "ridge", "raw_weather", "no_curvature", "no_history", "no_shape", "full")
# One-factor checks around the final configuration, only on development days.
H = solution.BANDWIDTH
CHECKS = {
    "wider_ghi": dict(bandwidth=(H[0], .02, H[2], H[3])),
    "wider_temp": dict(bandwidth=(H[0], H[1], .4, H[3])),
    "narrow_history": dict(bandwidth=(*H[:3], .05)),
    "wide_history": dict(bandwidth=(*H[:3], .2)),
    "all_shape": dict(shape_weight=1.0),
}


def load():
    df = pd.read_csv(DATA, parse_dates=["time"])
    assert df.columns[:5].tolist() == INPUTS and not df.isna().any().any()
    sites = dict(tuple(df.groupby("site")))
    assert set(sites) == {"A", "B", "C"}
    for d in sites.values():
        assert d.capacity_mw.nunique() == 1 and d.capacity_mw.iloc[0] > 0
        grid = pd.date_range("2025-01-01", periods=365 * DAY, freq="15min")
        assert pd.DatetimeIndex(d.time).equals(grid)
    return df, sites


def ridge_fit(train):
    # Exact no-intercept, per-site baseline from the unmodified student package.
    coefficients = {}
    for site, d in train.groupby("site"):
        x = d.nwp_ghi.to_numpy() / 1000
        y = (d.power_mw / d.capacity_mw).to_numpy()
        coefficients[site] = (x @ y) / (x @ x + 1.0)
    return coefficients


def forecast_all(model, ridge, history, forecast, sensitivity):
    site = forecast.site.iloc[0]
    capacity = forecast.capacity_mw.to_numpy()
    x = forecast.nwp_ghi.to_numpy() / 1000
    args = model, history, forecast
    pred = dict(
        naive=history.power_mw.to_numpy()[-DAY:],
        ridge=capacity * np.clip(ridge[site] * x, 0, 1),
        raw_weather=solution.calibrated(*args, raw=True),
        no_curvature=solution.calibrated(*args, bandwidth=(H[0], None, None, None)),
        no_history=solution.calibrated(*args, bandwidth=(*H[:3], None)),
        no_shape=solution.calibrated(*args, shape_weight=0.0),
        full=solution.predict(*args),
    )
    if sensitivity:
        for key, config in CHECKS.items():
            pred[key] = solution.calibrated(*args, **config)
    for key, value in pred.items():
        if value.shape != (DAY,) or not np.isfinite(value).all():
            raise ValueError(f"Invalid prediction: {key}")
    assert ((pred["full"] >= 0) & (pred["full"] <= capacity)).all()
    return pred


def evaluate():
    df, sites = load()
    cases, predictions, splits = [], [], []
    # Zero-based day offsets. Each fold fits only the preceding prefix.
    blocks = [(f"D{i + 1}", 90 + 40 * i, 40) for i in range(6)]
    blocks.append(("default", 333, 32))
    for fold, start, length in blocks:
        public_check = fold == "default"
        cutoff = df.time.min() + pd.Timedelta(days=start)
        train = df[df.time < cutoff]
        model = solution.fit(train)
        ridge = ridge_fit(train)
        first = 7 if public_check else 0
        step = 8 if public_check else 1
        splits.append(dict(fold=fold, train_end=str(train.time.max().date()),
                           first_target=str((cutoff + pd.Timedelta(days=first)).date()),
                           last_target=str((cutoff + pd.Timedelta(days=length-1)).date()),
                           stride_days=step, training_days=start))
        for site, d in sites.items():
            for j in range(first, length, step):
                i = (start + j) * DAY
                history = d.iloc[i - 7 * DAY:i].copy()
                forecast = d.iloc[i:i + DAY][INPUTS].copy()
                assert history.time.max() < forecast.time.min()
                assert train.time.max() < forecast.time.min()
                pred = forecast_all(model, ridge, history, forecast, not public_check)
                # Targets only enter the evaluator after all predictions are available.
                truth = d.power_mw.iloc[i:i + DAY].to_numpy()
                cap = forecast.capacity_mw.iloc[0]
                losses = {key: np.mean(np.abs(v - truth)) / cap * 100
                          for key, v in pred.items()}
                cases.append(dict(fold=fold, site=site, date=str(forecast.time.iloc[0].date()),
                                  nonoverlap=(j % 8 == 7), **losses))
                if public_check:
                    predictions.append(pd.DataFrame(dict(
                        site=site, time=forecast.time.to_numpy(), ridge_mw=pred["ridge"],
                        no_history_mw=pred["no_history"], full_mw=pred["full"])))
    all_cases = pd.DataFrame(cases)
    dev = all_cases[all_cases.fold != "default"]
    holdout = all_cases[all_cases.fold == "default"]
    spaced = dev[dev.nonoverlap]
    assert (len(dev), len(spaced), len(holdout)) == (720, 90, 12)
    summary = []
    for split, group in [("development", dev), ("development_8d", spaced), ("default", holdout)]:
        for name in METHODS:
            by_site = group.groupby("site")[name].mean()
            assert group.groupby("site").size().nunique() == 1
            delta = group[name] - group.full
            summary.append(dict(split=split, method=name, cases=len(group), **by_site.to_dict(),
                                nmae=by_site.mean(), full_wins=int((delta > 0).sum()),
                                full_losses=int((delta < 0).sum()), full_gain_pp=delta.mean()))
    summary = pd.DataFrame(summary)
    OUT.mkdir(exist_ok=True)
    def save(table, filename):
        table.to_csv(OUT / filename, index=False, float_format="%.10f", lineterminator="\n")
    save(summary, "metrics.csv")
    save(pd.DataFrame(splits), "splits.csv")
    save(all_cases[["fold", "site", "date", "nonoverlap", *METHODS]], "case_errors.csv")
    save(pd.concat(predictions, ignore_index=True), "default_predictions.csv")
    save(dev.groupby("fold")[list(METHODS) + list(CHECKS)].mean().reset_index(), "development.csv")
    print(summary.to_string(index=False, float_format="%.6f"))
    print(holdout[["site", "date", "naive", "ridge", "no_history", "full"]].to_string(index=False))


if __name__ == "__main__":
    evaluate()
