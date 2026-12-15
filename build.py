"""Validate the quarterly study and build an offline dashboard."""
import json
from storage import ROOT, ledger


def score(row):
    low, high, actual = [int(row[k]) for k in ('low', 'high', 'actual')]
    if low <= 0 or high <= low or actual < 0:
        raise ValueError('Invalid range or actual')
    mid = (low + high) / 2
    return dict(low=low, high=high, actual=actual, mid=mid,
                result='Below' if actual < low else 'Above' if actual > high else 'Inside',
                error=100 * (actual - mid) / mid,
                width=100 * (high - low) / mid)


def load(ticker="UBER"):
    rows = ledger(ticker)
    for row in rows:
        row.update(score(row))
        row['guidance_basis'] = ('outlook translation' if ticker == 'UBER' and row['quarter'].startswith('2026')
                                 and row['metric'] == 'Adjusted EBITDA' else 'direct range')
    return sorted(rows, key=lambda r: (r['quarter'], r['metric']))


def render():
    return (ROOT / 'template.html').read_text(encoding='utf8').replace('__ROWS__', json.dumps(load()))


if __name__ == '__main__':
    (ROOT / 'index.html').write_text(render(), encoding='utf8')
