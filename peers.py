"""Build comparable four-release samples from reviewed rows only."""
from statistics import mean, median
from scoring import profile, windows
from math import sqrt
from leadership import attach
from storage import COMPANIES, ROOT, quarter_id

GROUPS = {'Revenue':'Total revenue', 'Net sales':'Total revenue',
          'Gross Bookings':'Gross bookings','Product revenue':'Product revenue'}


def wilson(k, n):
    """95% Wilson bounds in percentage points."""
    if not 0 <= k <= n or not n:
        raise ValueError("Invalid counts")
    z = 1.95996398454
    center = k + z*z/2
    radius = z*sqrt(k*(1-k/n) + z*z/4)
    return [max(0, min(100, 100*(center+d)/(n+z*z))) for d in (-radius, radius)]


def sample(ticker, rows):
    company = COMPANIES[ticker]
    metric = company['metrics'][0]
    series = [r for r in rows if r['metric'] == metric]
    items = series[-4:]
    if len(items) != 4 or len({r['reported'] for r in items}) != 4:
        raise ValueError(f'{ticker} needs four separate reports')
    for prev, cur in zip(series, series[1:]):
        if (quarter_id(cur['quarter']) != quarter_id(prev['quarter']) + 1 or
                prev['reported'] != cur['issued'] or prev['results_url'] != cur['guidance_url']):
            raise ValueError(f'{ticker} broken release sequence')
    trend = [dict(end=w['end'], score=w['score']) for w in windows(series)]
    return dict(trend=trend, floor_ci=wilson(profile(items)['delivered'], len(items)),
                sector=company["sector"], ticker=ticker, name=company['name'], metric=metric, group=GROUPS[metric],
                latest=items[-1]['reported'], rows=items, **profile(items),
                hits=sum(r['result']=='Inside' for r in items),
                width=mean(r['width'] for r in items),
                mae=mean(abs(r['error']) for r in items))


def benchmark(records):
    """Leave the issuer out of its own same-metric, same-sector reference set."""
    for x in records:
        peers = [r for r in records if r["group"] == x["group"]
                 and r["sector"] == x["sector"] and r["ticker"] != x["ticker"]]
        x["peer_count"] = len(peers)
        x["peer_score"] = median(r["score"] for r in peers) if peers else None
        x["gap"] = x["score"] - x["peer_score"] if peers else None
    return records


def profiles():
    from build import load
    return benchmark([attach(sample(t, load(t))) for t in COMPANIES])


def render_peers():
    import json
    records = profiles()
    encoded = json.dumps(records, separators=(',', ':')).replace('<', r'\u003c')
    from layout import layout
    page = (ROOT/'peers.html.in').read_text(encoding='utf8').replace('__DATA__',encoded)
    return layout(page, 'compare.html')
