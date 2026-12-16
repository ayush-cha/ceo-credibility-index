"""Descriptive range quality, directional error and trailing snapshots."""
from statistics import mean, pstdev
from storage import quarter_id


WEIGHTS = dict(delivery=40, accuracy=25, consistency=20, precision=15)


def credit(distance):
    """A five-point error halves credit. Inputs are percentages of midpoint."""
    return 100 / (1 + distance / 5)


def quality(row):
    half = row["width"] / 2
    error = row["error"]
    shortfall = max(0, -error - half)
    beat = max(0, error - half)
    return dict(outside=shortfall + beat, shortfall=shortfall, beat=beat,
                delivery_credit=credit(shortfall))


def composite(rows):
    facts = [quality(r) for r in rows]
    errors = [r["error"] for r in rows]
    quarters = {r["quarter"] for r in rows}
    parts = dict(delivery=mean(f["delivery_credit"] for f in facts),
                 accuracy=credit(mean(abs(e) for e in errors)),
                 consistency=credit(pstdev(errors)) if len(quarters) > 1 else None,
                 precision=credit(mean(r["width"] / 2 for r in rows)))
    total = None
    if parts["consistency"] is not None:
        total = sum(parts[k] * w for k, w in WEIGHTS.items()) / 100
    big = {r["quarter"] for r, f in zip(rows, facts) if f["beat"] >= 5 - 1e-10}
    return dict(score=total, components=parts, large_beats=len(big),
                delivered=sum(f["shortfall"] < 1e-10 for f in facts),
                beats=sum(f["beat"] > 1e-10 for f in facts))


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
    return dict(**composite(rows),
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
