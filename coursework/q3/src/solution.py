"""Day-ahead PV forecasting. Public interface: fit(train), predict(models, history, forecast)."""
import numpy as np

POINTS = 96
# Gaussian bandwidths in feature order: irradiance index, GHI curvature,
# temperature curvature, preceding observed GHI curvature.
BANDWIDTH = (1.0, 0.010, 0.20, 0.10)
SHAPE_EXPONENT = 1.2
FORECAST_LEVEL_WEIGHT = 0.10
SHAPE_WEIGHT = 0.50


def curvature(v):
    return np.linalg.norm(np.diff(v, n=2, axis=-1), axis=-1)


def roughness(ghi):
    """Dimensionless second-difference norm for a single day or many days."""
    return curvature(ghi) / np.maximum(np.linalg.norm(ghi, axis=-1), 1e-12)


def level(ghi):
    """Daylength-adjusted irradiance index, not daily energy."""
    n = np.maximum((ghi > 0).sum(axis=-1), 1)
    return ghi.sum(axis=-1) / n**2


def template(x):
    """Daylight-only profile with total mass n**2, zero for all-dark days."""
    active = x > 0
    n = active.sum()
    if n == 0:
        return np.zeros_like(x)
    phase = (np.arange(n) + 0.5) / n
    bell = np.sin(np.pi * phase) ** SHAPE_EXPONENT
    result = np.zeros_like(x)
    result[active] = n**2 * bell / bell.sum()
    return result


def response_features(ghi, temperature):
    g = ghi / 1000.0
    return np.stack((g, g * (temperature - 20.0) / 10.0, g**2), axis=-1)


def fit(train):
    """Learn the weather library and site-specific conversion from training rows only."""
    bank, targets, coefficients = [], [], {}
    for site, frame in train.groupby("site"):
        frame = frame.sort_values("time")
        if len(frame) < POINTS * 2 or len(frame) % POINTS:
            raise ValueError("Training requires at least two complete days per site")

        def days(name):
            return frame[name].to_numpy(dtype=float).reshape(-1, POINTS)

        obs = days("lmd_ghi")
        design = response_features(obs, days("lmd_temp")).reshape(-1, 3)
        power = (days("power_mw") / days("capacity_mw")).ravel()
        coefficients[site] = np.linalg.lstsq(design, power, rcond=None)[0]
        # Compute lags before pooling to avoid crossing site boundaries.
        nwp = days("nwp_ghi")[1:]
        bank.append(np.column_stack((
            level(nwp), roughness(nwp), curvature(days("nwp_temp")[1:]),
            roughness(obs[:-1]),
        )))
        targets.append(level(obs[1:]))
    labels = np.concatenate(targets)
    # Sort once. Every subsequent weighted median is a cumulative sum.
    order = np.argsort(labels, kind="stable")
    return coefficients, np.concatenate(bank)[order], labels[order]


def analog_level(bank, labels, query, bandwidth=BANDWIDTH):
    """Use None for a dropped coordinate in a controlled ablation."""
    scale = np.array([0.0 if h is None else 1.0 / h for h in bandwidth])
    distance = np.sum(((bank - query) * scale) ** 2, axis=1)
    weight = np.exp(-0.5 * (distance - distance.min()))
    cumulative = np.cumsum(weight)
    return labels[np.searchsorted(cumulative, 0.5 * cumulative[-1])]


def calibrated(models, history, forecast, *, bandwidth=BANDWIDTH,
               shape_weight=SHAPE_WEIGHT, raw=False):
    """Predict without updating fitted state. Optional settings are for local ablations."""
    coefficients, bank, labels = models
    x = forecast["nwp_ghi"].to_numpy(dtype=float)
    t = forecast["nwp_temp"].to_numpy(dtype=float)
    if raw:
        corrected = x
    else:
        last = history["lmd_ghi"].to_numpy(dtype=float)[-POINTS:]
        k = level(x)
        query = np.array([k, roughness(x), curvature(t), roughness(last)])
        median = analog_level(bank, labels, query, bandwidth)
        k_star = (1 - FORECAST_LEVEL_WEIGHT) * median + FORECAST_LEVEL_WEIGHT * k
        profile = template(x)
        corrected = np.maximum(k_star * profile + shape_weight * (x - k * profile), 0)
    ratio = response_features(corrected, t) @ coefficients[forecast["site"].iloc[0]]
    return np.clip(ratio, 0.0, 1.0) * forecast["capacity_mw"].to_numpy(dtype=float)


def predict(models, history, forecast):
    """Return one full day in MW, in forecast order, using one fixed rule for all cases."""
    return calibrated(models, history, forecast)
