"""Build comparable four-release samples from reviewed rows only."""
from statistics import mean, median
from scoring import profile
from leadership import attach
from storage import COMPANIES, ROOT, quarter_id

GROUPS = {'Revenue':'Total revenue', 'Net sales':'Total revenue',
          'Gross Bookings':'Gross bookings','Product revenue':'Product revenue'}


def sample(ticker, rows):
    company = COMPANIES[ticker]
    metric = company['metrics'][0]
    items = [r for r in rows if r['metric'] == metric][-4:]
    if len(items) != 4 or len({r['reported'] for r in items}) != 4:
        raise ValueError(f'{ticker} needs four separate reports')
    for prev, cur in zip(items, items[1:]):
        if (quarter_id(cur['quarter']) != quarter_id(prev['quarter']) + 1 or
                prev['reported'] != cur['issued'] or prev['results_url'] != cur['guidance_url']):
            raise ValueError(f'{ticker} broken release sequence')
    return dict(sector=company["sector"], ticker=ticker, name=company['name'], metric=metric, group=GROUPS[metric],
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


def render_peers():
    import json
    from build import load
    records = benchmark([attach(sample(t,load(t))) for t in COMPANIES])
    encoded = json.dumps(records, separators=(',', ':')).replace('<', r'\u003c')
    return (ROOT/'peers.html.in').read_text(encoding='utf8').replace('__DATA__',encoded)
