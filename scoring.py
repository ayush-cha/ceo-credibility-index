"""Descriptive range quality, directional error and trailing snapshots."""
from statistics import mean, pstdev
from storage import quarter_id


def quality(row):
    half = row["width"] / 2
    miss = max(0, abs(row["error"]) - half)
    return dict(outside=miss, loss=half + 2 * miss)


def profile(rows):
    if not rows:
        raise ValueError("At least one observation required")
    errors = [r["error"] for r in rows]
    n = len(errors)
    quarters = sorted({r['quarter'] for r in rows})
    bias = mean(errors)
    above = sum(e > 0 for e in errors)
    below = sum(e < 0 for e in errors)
    label = "Mixed direction"
    if len(quarters) < 4:
        label = "Limited history"
    elif bias >= 1 and above * 3 >= n * 2:
        label = "Conservative guidance"
    elif bias <= -1 and below * 3 >= n * 2:
        label = "Optimistic guidance"
    elif abs(bias) < 1:
        label = "Low net bias"
    return dict(score=100 / (1 + mean(quality(r)["loss"] for r in rows) / 5),
                dispersion=pstdev(errors), bias=bias, label=label, n=n,
                quarters=len(quarters), positive=above, negative=below)


def windows(rows):
    qs = sorted({r["quarter"] for r in rows})
    if any(quarter_id(b) - quarter_id(a) != 1 for a, b in zip(qs, qs[1:])):
        raise ValueError("Discontinuous history")
    return [dict(start=qs[i-3], end=q, **profile([r for r in rows if qs[i-3] <= r['quarter'] <= q]))
            for i, q in enumerate(qs) if i >= 3]


def research(rows):
    data = {}
    for metric in [""] + sorted({r["metric"] for r in rows}):
        selected = [r for r in rows if not metric or r["metric"] == metric]
        periods = {"", selected[-1]["quarter"]} | {r["quarter"][:4] for r in selected}
        data[metric] = dict(history=windows(selected), periods={
            key: profile([r for r in selected if r["quarter"].startswith(key)])
            for key in sorted(periods)})
    return data
