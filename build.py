"""Validate the quarterly study and build an offline dashboard."""
from pathlib import Path
from datetime import date
import csv
import json
import re

ROOT = Path(__file__).resolve().parent


def score(row):
    low, high, actual = [int(row[k]) for k in ('low', 'high', 'actual')]
    if low <= 0 or high <= low or actual < 0:
        raise ValueError('Invalid range or actual')
    mid = (low + high) / 2
    return dict(low=low, high=high, actual=actual, mid=mid,
                result='Below' if actual < low else 'Above' if actual > high else 'Inside',
                error=100 * (actual - mid) / mid,
                width=100 * (high - low) / mid)


def load():
    with (ROOT / 'data/uber.csv').open(encoding='utf8') as f:
        rows = list(csv.DictReader(f))
    expected = {(f'{year}Q{q}', metric) for year in (2024, 2025, 2026)
                for q in range(1, 4 if year == 2026 else 5) for metric in ('Gross Bookings', 'Adjusted EBITDA')}
    for row in rows:
        key = row['quarter'], row['metric']
        if key not in expected:
            raise ValueError(f'Duplicate or unexpected entry {key}')
        expected.remove(key)
        if date.fromisoformat(row['issued']) >= date.fromisoformat(row['reported']):
            raise ValueError('Forecast must precede release')
        for field in ('guidance_url', 'results_url'):
            if not re.fullmatch(r'https://investor\.uber\.com/[a-zA-Z0-9./-]+', row[field]):
                raise ValueError('Invalid source URL')
        row.update(score(row))
        row['guidance_basis'] = ('outlook translation' if row['quarter'].startswith('2026')
                                 and row['metric'] == 'Adjusted EBITDA' else 'direct range')
    if expected:
        raise ValueError(f'Missing observations {expected}')
    return sorted(rows, key=lambda r: (r['quarter'], r['metric']))


def render():
    return (ROOT / 'template.html').read_text(encoding='utf8').replace('__ROWS__', json.dumps(load()))


if __name__ == '__main__':
    (ROOT / 'index.html').write_text(render(), encoding='utf8')
