"""Extract candidate milestones from CEO openings and reconcile reviewed evidence."""
import calendar
from datetime import date
import json
import re
from urllib.parse import urlsplit
from storage import ROOT

AS_OF = '2026-12-29'
METRICS = {
    'cobalt': ('MSFT', 'Data centres with Cobalt 200 racks', 'sites'),
    'zoox': ('UBER', 'Zoox rides available through Uber in Las Vegas', 'launch'),
    'fleet': ('UBER', 'Fully driverless vehicles on Uber', 'vehicles'),
    'cities': ('UBER', 'Cities with live autonomous rides on Uber', 'cities'),
    'muse': ('META', 'Muse cost efficiency improvement', '×'),
}
CEOS = {'MSFT':'Satya Nadella','UBER': 'Dara Khosrowshahi', 'META': 'Mark Zuckerberg'}


def extract(text, ticker, issued):
    """Screen one CEO opening. Review context and dates before saving candidates."""
    d = date.fromisoformat(issued)
    end = f'{d.year}-12-31'
    text = ' '.join(text.lower().replace(chr(8217), chr(39)).replace('‐','-').split())
    rows = []

    def add(metric, op, amount, due):
        rows.append(dict(metric=metric, op=op, amount=amount, due=due))

    for s in re.split(r'(?<=[.!?])\s+', text):
        if re.search(r"\b(not|no longer|never|unlikely|if)\b|n't\b", s):
            continue
        if ticker == 'MSFT':
            m = re.search(r'by the end of this month,? we expect to have (?:our )?cobalt 200 racks in over ([0-9,]+) data ?cent(?:er|re)s',s)
            if m:
                add('cobalt','>',int(m[1].replace(',','')),d.replace(day=calendar.monthrange(d.year,d.month)[1]).isoformat())
        if ticker == 'UBER':
            if re.search(r'zoox to launch on uber in las vegas later this month', s):
                add('zoox','event',1,d.replace(day=calendar.monthrange(d.year,d.month)[1]).isoformat())
            city = re.search(r'on track to be live in up to ([\d,]+) cities by the end of the year', s)
            if city:
                add('cities','up to',int(city[1].replace(',','')),end)
            amount = r'(approximately |about |more than |over |at least )?(\d+(?:,\d{3})*)'
            deadline = r'(year-end|(?:the )?end of (?:this year|20\d{2})|q[1-4] 20\d{2})\b'
            fleet = re.search(r'we (?:expect|target|aim for) (?:to have )?'+amount+
                              r' fully driverless vehicles on uber by '+deadline,s)
            if fleet:
                ops = {'approximately ':'≈','about ':'≈','more than ':'>','over ':'>','at least ':'≥',None:'='}
                for match in [fleet, *re.finditer(r' and '+amount+r' by '+deadline,s[fleet.end():])]:
                    when = match[3]
                    year = int(when[-4:]) if when[-4:].isdigit() else d.year
                    month = int(when[1])*3 if when.startswith('q') else 12
                    due = date(year,month,calendar.monthrange(year,month)[1])
                    if due >= d:
                        add('fleet',ops[match[1]],int(match[2].replace(',','')),due.isoformat())
        if ticker == 'META' and 'muse' in text:
            m = re.search(r'we expect to improve (?:its|muse.s) cost efficiency by more than (\d+)x in the next year',s)
            if m:
                add('muse','>',int(m[1]),d.replace(year=d.year+1,day=min(d.day,calendar.monthrange(d.year+1,d.month)[1])).isoformat())
    return [dict(row) for row in dict.fromkeys(tuple(r.items()) for r in rows)]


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
        allowed = {'cobalt':['>'],'zoox':['event'],'cities':['up to'],'fleet':['≈','>','≥','='],'muse':['>']}
        if (key in entries or not call['date'] <= cutoff or date.fromisoformat(due) < date.fromisoformat(call['date'])
                or r['op'] not in allowed[metric] or type(r['amount']) != int or r['amount'] <= 0
                or (r['page'] is not None if ticker=='MSFT' else type(r['page']) != int or r['page'] < 1)):
            raise ValueError('Invalid or duplicate commitment')
        entries[key] = dict(**r,ticker=ticker,title=title,unit=unit,issued=call['date'],
                            ceo=CEOS[ticker],source=call['url']+('#page='+str(r['page']) if r['page'] else ''), evidence=None)
    for e in disclosures:
        r = entries[e['metric'],e['issued'],e['due']]
        url = urlsplit(e['url'])
        hosts = {'MSFT':{'www.microsoft.com','azure.microsoft.com'},'UBER':{'www.uber.com','investor.uber.com'},'META':{'investor.atmeta.com','about.fb.com'}}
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


def disclosure_candidates(text, ticker, published, url, rows):
    """Propose evidence only. A reviewer must confirm dates, units and identity."""
    date.fromisoformat(published)
    if ticker != 'UBER' or urlsplit(url).netloc not in ('www.uber.com','investor.uber.com') or not url.startswith('https://'):
        raise ValueError('Expected an Uber disclosure')
    observations = {}
    for sentence in re.split(r'(?<=[.!?])\s+', ' '.join(text.lower().split())):
        if re.search(r"\b(not|planned|expect|could|may|would|if|will|aim|target)\b|n['’]t", sentence):
            continue
        if re.search(r'starting today, riders in las vegas can be matched with a zoox fully autonomous robotaxi through the uber app\b',sentence):
            observations.setdefault(('zoox',published),set()).add(1)
        m = re.search(r'as of (20\d\d-\d\d-\d\d), (?:we had|there were) (\d+(?:,\d{3})*) fully driverless vehicles on uber\b', sentence)
        if m and date.fromisoformat(m[1]) <= date.fromisoformat(published):
            observations.setdefault(('fleet',m[1]),set()).add(int(m[2].replace(',','')))
    result=[]
    for (metric,observed),values in observations.items():
        if len(values)!=1:
            raise ValueError('Conflicting observations require review')
        for row in rows:
            if row['metric'] != metric or row['issued'] >= observed or row['evidence']:
                continue
            if metric=='fleet' and observed!=row['due']:
                continue
            result.append(dict(metric=metric,issued=row['issued'],due=row['due'],
                               observed=observed,published=published,actual=next(iter(values)),url=url))
    return result


if __name__ == '__main__':
    import sys
    import argparse
    parser=argparse.ArgumentParser()
    parser.add_argument('ticker',choices=CEOS)
    parser.add_argument('date',type=date.fromisoformat)
    parser.add_argument('--disclosure-url')
    args=parser.parse_args()
    if args.disclosure_url:
        from language import analysis
        rows=load_tracker(analysis()['calls'])['rows']
        result=disclosure_candidates(sys.stdin.read(),args.ticker,args.date.isoformat(),args.disclosure_url,rows)
    else:
        result=extract(sys.stdin.read(),args.ticker,args.date.isoformat())
    print(json.dumps(result,indent=2,ensure_ascii=False))
