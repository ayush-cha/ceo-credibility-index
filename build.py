"""Validate the quarterly study and build an offline dashboard."""
import json
from storage import ROOT, ledger, COMPANIES
from scoring import quality, research


def score(row):
    low, high, actual = [float(row[k]) if "." in str(row[k]) else int(row[k]) for k in ('low', 'high', 'actual')]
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
        row.update(quality(row))
        row['guidance_basis'] = ('outlook translation' if ticker == 'UBER' and row['quarter'].startswith('2026')
                                 and row['metric'] == 'Adjusted EBITDA' else COMPANIES[ticker].get("basis", "direct range"))
    return sorted(rows, key=lambda r: (r['quarter'], r['metric']))


def render():
    rows = load()
    template = (ROOT / 'template.html').read_text(encoding='utf8')
    from layout import layout
    page = template.replace('__ROWS__', json.dumps(rows)).replace('__RESEARCH__', json.dumps(research(rows)))
    return layout(page, 'uber.html')


def render_research():
    from peers import profiles
    records = profiles()
    for record in records:
        record['history'] = [r for r in load(record['ticker']) if r['metric'] == record['metric']]
    payload = json.dumps(records, separators=(',', ':')).replace('<', r'\u003c')
    from layout import layout
    page = (ROOT/'research.html.in').read_text(encoding='utf8').replace('DATASET', payload).replace('__COUNT__',str(len(records)))
    return layout(page, 'index.html')


if __name__ == '__main__':
    from peers import render_peers
    from language import render_language
    (ROOT / "language.html").write_text(render_language(), encoding="utf8")
    (ROOT / "compare.html").write_text(render_peers(), encoding="utf8")
    (ROOT / 'index.html').write_text(render_research(), encoding='utf8')
    (ROOT / 'uber.html').write_text(render(), encoding='utf8')
