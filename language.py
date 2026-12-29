"""Model CEO opening remarks using only a small, auditable vocabulary."""
from collections import Counter
import json
from math import log
import re
from storage import ROOT, quarter_id
from build import load

VOCAB = set("""confident confidence convinced certainly clearly clear definitely absolutely believe
will expect expects expecting anticipate certain optimistic strong excited committed momentum
uncertain uncertainty depends dependent risk risks could might may maybe potentially likely
unlikely hope hopefully probably possible possibly roughly approximately around early
think should would expect targeting plan plans aim aiming""".split())


def features(text):
    """One sparse record per sentence containing a cue. Never persist full transcripts."""
    if not text.strip():
        raise ValueError('Missing opening remarks')
    text = ' '.join(text.lower().replace('’', "'").split())
    text = re.sub(r"\b(we|it|i|you|they)'ll\b", r"\1 will", text)
    text = text.replace("won't", "will not")
    sentences = re.split(r'(?<=[.!?])\s+', text)
    records = {}
    for i, sentence in enumerate(sentences, 1):
        words = re.findall(r"[a-z']+", sentence)
        tokens = sorted(VOCAB.intersection(words))
        if tokens:
            if set(words).intersection({"never","no","not","don't","isn't","can't","doesn't"}):
                tokens.append('negation')
            records[str(i)] = tokens
    return dict(words=len(re.findall(r"[a-z']+", text)), sentences=len(sentences), cues=records)


LABELS = ('firm', 'qualified', 'other')


def train(records):
    """Multinomial naive Bayes. Learn vocabulary and priors on training calls only."""
    docs = Counter()
    counts = {label: Counter() for label in LABELS}
    vocab = set()
    for r in records:
        if r['split'] != 'train':
            continue
        for i, tokens in r['cues'].items():
            label = r['labels'][i]
            docs[label] += 1
            counts[label].update(tokens)
            vocab.update(tokens)
    if set(docs) != set(LABELS):
        raise ValueError('Missing training class')

    def predict(tokens):
        def score(label):
            total = counts[label].total() + len(vocab)
            return log(docs[label]/docs.total()) + sum(
                log((counts[label][t]+1)/total) for t in tokens if t in vocab)
        return max(LABELS, key=score)
    return predict


def analysis():
    records = json.loads((ROOT/'data/calls.json').read_text())
    seen = set()
    for r in records:
        t, q = r['ticker'], r['quarter']
        if (t,q) in seen or r['split'] != ('external' if t=='MSFT' else 'test' if q=='2026Q3' else 'train'):
            raise ValueError('Invalid split or duplicate call')
        seen.add((t,q))
        if t == 'MSFT':
            expected = f'https://www.microsoft.com/en-us/investor/events/fy-{q[:4]}/earnings-fy-{q[:4]}-q{q[-1]}'
            if r['url'] != expected or r['date'] != {'2026Q4':'2026-07-29','2027Q1':'2026-10-28'}[q]:
                raise ValueError('Unexpected Microsoft source')
        else:
            host = {'UBER':'s23.q4cdn.com/407969754','META':'s21.q4cdn.com/399680738'}[t]
            if not r['url'].startswith('https://'+host+'/files/') or not r['url'].endswith('.pdf'):
                raise ValueError('Unexpected transcript origin')
        if set(r['labels']) != set(r['cues']) or not set(r['labels'].values()) <= set(LABELS):
            raise ValueError('Invalid annotation')
        for i,tokens in r['cues'].items():
            if not 1 <= int(i) <= r['sentences'] or not tokens or set(tokens)-VOCAB-{'negation'}:
                raise ValueError('Invalid cue record')
        if t != 'MSFT':
            r['date'] = next(row['reported'] for row in load(t) if row['quarter']==q)
    predict = train(records)
    matrix = {c:dict.fromkeys(LABELS,0) for c in LABELS}
    external = {c:dict.fromkeys(LABELS,0) for c in LABELS}
    previous = {}
    for r in sorted(records,key=lambda a:a['date']):
        predictions = {i:predict(ts) for i,ts in r['cues'].items()}
        if r['split']!='train':
            check = external if r['split']=='external' else matrix
            for i,v in predictions.items():
                check[r['labels'][i]][v] += 1
        r['predictions'] = predictions
        r['counts'] = dict(Counter(r['labels'].values()))
        r['previous'] = previous.get(r['ticker'])
        previous[r['ticker']] = r['quarter']
    return dict(calls=records,matrix=matrix,external=external)


def render_language():
    from commitments import load_tracker
    data = analysis()
    data["tracker"] = load_tracker(data["calls"])
    payload = json.dumps(data,separators=(',',':')).replace('<',r'\u003c')
    from layout import layout
    page = (ROOT/'language.html.in').read_text().replace('__DATA__',payload)
    return layout(page, 'language.html')


if __name__ == '__main__':
    import sys
    # Input is the opening CEO turn alone, after stripping running headers.
    print(json.dumps(features(sys.stdin.read()), indent=2))
