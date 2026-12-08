import numpy as np
from sklearn.isotonic import IsotonicRegression


def fit(raw):
    rpm = np.array([p["rpm"] for p in raw])
    angles = np.array([p["angle_deg"] for p in raw])
    weights = np.array([3 if p["source"] == "index_pin" else 1 for p in raw])
    fitted = IsotonicRegression(increasing=True).fit_transform(rpm, angles, sample_weight=weights)
    rmse = float(np.sqrt(np.average((fitted - angles)**2, weights=weights)))
    knots = [(int(x), float(y), float(z)) for x, y, z in zip(rpm, angles, fitted, strict=True)]
    return knots, rmse


def assemble(sets, limit):
    curves = {}
    audits = []
    for direction, raw in sets.items():
        curves[direction], rmse = fit(raw)
        audits.append(rmse)
    peak = max(abs(up[2] - down[2]) for up, down in zip(curves["up"], curves["down"], strict=True))
    rmse = max(audits)
    issue = None
    if peak > limit:
        issue = "Directional hysteresis exceeds this dial's display tolerance"
    elif rmse > 2.5:
        issue = "Weighted angular correction exceeds 2.5 degrees RMS"
    return curves, peak, rmse, issue


def blind_points(up, down):
    intervals = [(a, b) for a, b in zip(up, up[1:]) if b["rpm"] - a["rpm"] >= 2]
    pick = [intervals[len(intervals)//3], intervals[2*len(intervals)//3]]
    by_speed = {row["rpm"]: row["fitted_deg"] for row in down}
    observations = []
    for lower, upper in pick:
        a, b = lower["rpm"], upper["rpm"]
        rpm = (a + b) // 2
        frac = (rpm - a) / (b - a)
        rising = lower["fitted_deg"] + frac * (upper["fitted_deg"] - lower["fitted_deg"])
        falling = by_speed[a] + frac * (by_speed[b] - by_speed[a])
        observations.append((rpm, rising, falling))
    return observations
