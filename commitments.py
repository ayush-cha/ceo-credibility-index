"""Extract candidate milestones from CEO openings and reconcile reviewed evidence."""
import calendar
from datetime import date
import json
import re
from urllib.parse import urlsplit
from storage import ROOT

AS_OF = '2026-12-29'
METRICS = {
    'zoox': ('UBER', 'Zoox rides available through Uber in Las Vegas', 'launch'),
    'fleet': ('UBER', 'Fully driverless vehicles on Uber', 'vehicles'),
    'cities': ('UBER', 'Cities with live autonomous rides on Uber', 'cities'),
    'muse': ('META', 'Muse cost efficiency improvement', '×'),
}
CEOS = {'UBER': 'Dara Khosrowshahi', 'META': 'Mark Zuckerberg'}


def extract(text, ticker, issued):
    """Screen one CEO opening. Review context and dates before saving candidates."""
    d = date.fromisoformat(issued)
    end = f'{d.year}-12-31'
    text = ' '.join(text.lower().replace('‐','-').split())
    rows = []

    def add(metric, op, amount, due):
        rows.append(dict(metric=metric, op=op, amount=amount, due=due))

    for s in re.split(r'(?<=[.!?])\s+', text):
        if re.search(r"\b(not|no longer|never|unlikely|if)\b|n't\b", s):
            continue
        if ticker == 'UBER':
            if re.search(r'zoox to launch on uber in las vegas later this month', s):
                add('zoox','event',1,d.replace(day=calendar.monthrange(d.year,d.month)[1]).isoformat())
            city = re.search(r'on track to be live in up to ([\d,]+) cities by the end of the year', s)
            if city:
                add('cities','up to',int(city[1].replace(',','')),end)
            fleet = re.search(r'we expect (approximately |more than |at least )?([\d,]+) fully driverless vehicles on uber by (?:year-end|the end of (20\d\d))',s)
            if fleet:
                ops = {'approximately ':'≈','more than ':'>','at least ':'≥',None:'='}
                add('fleet',ops[fleet[1]],int(fleet[2].replace(',','')),fleet[3]+'-12-31' if fleet[3] else end)
                extra = re.match(r' and (more than |at least |approximately )([\d,]+) by the end of (20\d\d)',s[fleet.end():])
                if extra:
                    add('fleet',ops[extra[1]],int(extra[2].replace(',','')),extra[3]+'-12-31')
        if ticker == 'META' and 'muse' in text:
            m = re.search(r'we expect to improve (?:its|muse.s) cost efficiency by more than (\d+)x in the next year',s)
            if m:
                add('muse','>',int(m[1]),d.replace(year=d.year+1,day=min(d.day,calendar.monthrange(d.year+1,d.month)[1])).isoformat())
    return rows


def outcome(target, evidence, cutoff):
    if not evidence:
        return 'Pending' if target['due'] > cutoff else 'Needs evidence'
    op, goal, actual = target['op'], target['amount'], evidence['actual']
    if op == 'event':
        return 'Met' if actual == 1 and evidence['observed'] <= target['due'] else 'Missed'
    if op in ('≈','up to') or target['metric']=='muse':
        return 'Review'
    passed = {'>':actual>goal, '≥':actual>=goal, '=':actual==goal}
    return 'Met' if passed[op] else 'Missed'


def tracker(calls, records, disclosures, cutoff=AS_OF):
    sources = {(r['ticker'],r['quarter']):r for r in calls}
    entries = {}
    for r in records:
        metric, due = r['metric'], r['due']
        ticker, title, unit = METRICS[metric]
        call = sources[ticker,r['quarter']]
        key = (metric,call['date'],due)
        allowed = {'zoox':['event'],'cities':['up to'],'fleet':['≈','>','≥','='],'muse':['>']}
        if (key in entries or not call['date'] <= cutoff or date.fromisoformat(due) < date.fromisoformat(call['date'])
                or r['op'] not in allowed[metric] or type(r['amount']) != int or r['amount'] <= 0
                or type(r['page']) != int or r['page'] < 1):
            raise ValueError('Invalid or duplicate commitment')
        entries[key] = dict(**r,ticker=ticker,title=title,unit=unit,issued=call['date'],
                            ceo=CEOS[ticker],source=call['url']+'#page='+str(r['page']), evidence=None)
    for e in disclosures:
        r = entries[e['metric'],e['issued'],e['due']]
        url = urlsplit(e['url'])
        hosts = {'UBER':{'www.uber.com','investor.uber.com'},'META':{'investor.atmeta.com','about.fb.com'}}
        observed, published = map(date.fromisoformat,[e['observed'],e['published']])
        if (re.search(r'[\s"<>]', e["url"]) or url.scheme != 'https' or url.netloc not in hosts[r['ticker']] or r['evidence']
                or not date.fromisoformat(r['issued']) < observed <= published <= date.fromisoformat(cutoff)
                or type(e['actual']) not in (int,float) or not 0 <= e['actual'] < float('inf')
                or (r['op']=='event' and (e['actual'] not in (0,1) or (not e['actual'] and e['observed']<r['due'])))
                or (r['op']!='event' and e['observed'] != r['due'])):
            raise ValueError('Invalid or conflicting outcome evidence')
        r['evidence']=e
    for r in entries.values():
        r['status']=outcome(r,r['evidence'],cutoff)
    return sorted(entries.values(),key=lambda r:r['due'])


def load_tracker(calls):
    data=json.loads((ROOT/'data/commitments.json').read_text())
    return dict(asOf=AS_OF,rows=tracker(calls,data['targets'],data['disclosures']))


if __name__ == '__main__':
    import sys
    ticker, issued = sys.argv[1:]
    print(json.dumps(extract(sys.stdin.read(),ticker,issued),indent=2,ensure_ascii=False))
