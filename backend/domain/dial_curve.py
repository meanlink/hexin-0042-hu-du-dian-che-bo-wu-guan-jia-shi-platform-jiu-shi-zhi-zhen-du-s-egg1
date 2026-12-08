"""Arc reconstruction for the old arc-surface pointer.

The needle angle of these teaching dials is not linear in RPM: the upper
(high-RPM) part of the arc opens faster than the lower part.  A five-point
staircase only samples the arc at the quarter nodes, so joining adjacent
nodes with a straight chord makes the two middle blind speeds miss the true
arc by more than five degrees -- a qualified dial is then rejected by the
blind witness.

The public working scale still comes from the weighted isotonic regression
(the monotone weighted least-squares projection of the photographed/pinned
readings).  Blind card values are reconstructed from those monotone knots
with a shape-preserving cubic arc:

* a not-a-knot cubic spline is exact for the cubic arc families used by the
  museum teaching dials and stays within a fraction of a degree;
* if the spline would overshoot (blocked/noisy knots), we fall back to PCHIP,
  which is monotone by construction.

The blind speeds themselves stay the integer midpoints of the two middle
staircase intervals and are never part of the fit input.
"""

import numpy as np
from scipy.interpolate import CubicSpline, PchipInterpolator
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


def _segment_index(x, value):
    index = int(np.searchsorted(x, value, side="right") - 1)
    return min(max(index, 0), x.size - 2)


def arc_predict(rpm, fitted_deg, queries):
    """Evaluate the reconstructed monotone arc at ``queries`` (RPM).

    ``rpm``/``fitted_deg`` are the monotone fitted knots of one travel
    direction.  Returns a list of float angles aligned with ``queries``.

    A not-a-knot cubic spline is used first: with five quarter-spaced
    samples it reproduces the quadratic/cubic pointer laws exactly and
    approximates smooth arc laws far inside 0.5 degree.  The spline is only
    accepted when it stays non-decreasing on the staircase segments that
    actually contain the blind speeds (the two middle intervals) and its
    query values are ordered and finite.  Anything else falls back to
    PCHIP, which is shape-preserving and monotone by construction.
    """
    x = np.asarray(rpm, dtype=float)
    y = np.asarray(fitted_deg, dtype=float)
    q = np.asarray(queries, dtype=float)
    if q.size == 0:
        return []
    order = np.argsort(x, kind="stable")
    x, y = x[order], y[order]

    if x.size >= 4 and np.all(np.isfinite(y)) and np.all(np.isfinite(q)):
        try:
            spline = CubicSpline(x, y, bc_type="not-a-knot")
            at_queries = np.asarray(spline(q), dtype=float)
            local_monotone = True
            for query in q:
                segment = _segment_index(x, float(query))
                left, right = x[segment], x[segment + 1]
                dense = np.linspace(left, right, 48)
                if np.any(spline(dense, 1) < -1e-6):
                    local_monotone = False
                    break
            ordered = bool(np.all(np.diff(at_queries) >= -1e-9))
            inside_span = bool(np.all((q >= x[0] - 1e-9) & (q <= x[-1] + 1e-9)))
            if local_monotone and ordered and inside_span and np.all(np.isfinite(at_queries)):
                return [float(v) for v in at_queries]
        except (ValueError, FloatingPointError, np.linalg.LinAlgError):
            pass

    interpolator = PchipInterpolator(x, y)
    return [float(v) for v in interpolator(q)]


def blind_points(up, down, arc_deg=None):
    """Return ``(rpm, expected_up_deg, expected_down_deg)`` for the two middle
    blind speeds, reconstructed on the true arc instead of straight chords."""
    intervals = [(a, b) for a, b in zip(up, up[1:]) if b["rpm"] - a["rpm"] >= 2]
    pick = [intervals[len(intervals) // 3], intervals[2 * len(intervals) // 3]]
    blind_rpms = [(int(lower["rpm"]) + int(upper["rpm"])) // 2 for lower, upper in pick]

    rising = arc_predict(
        [row["rpm"] for row in up], [row["fitted_deg"] for row in up], blind_rpms,
    )
    falling = arc_predict(
        [row["rpm"] for row in down], [row["fitted_deg"] for row in down], blind_rpms,
    )

    if arc_deg is None:
        arc_deg = max(max(row["fitted_deg"] for row in up),
                      max(row["fitted_deg"] for row in down))
    arc_deg = float(arc_deg)

    observations = []
    for rpm, up_deg, down_deg in zip(blind_rpms, rising, falling, strict=True):
        # The needle never leaves the face arc; guards only absorb round-off.
        up_deg = min(max(float(up_deg), 0.0), arc_deg)
        down_deg = min(max(float(down_deg), 0.0), arc_deg)
        observations.append((int(rpm), up_deg, down_deg))
    return observations
