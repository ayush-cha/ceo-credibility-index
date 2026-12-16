"""Dated company leadership context. Never changes the underlying forecast score."""
import json
import calendar
from datetime import date
from urllib.parse import urlsplit
from storage import ROOT

AS_OF = date(2026, 12, 16)
TERMS = json.loads((ROOT / 'data/leadership.json').read_text(encoding='utf8'))


def bounds(value):
    parts = list(map(int, value.split('-')))
    if len(parts) == 1:
        return date(parts[0], 1, 1), date(parts[0], 12, 31)
    if len(parts) == 2:
        return date(*parts, 1), date(*parts, calendar.monthrange(*parts)[1])
    day = date.fromisoformat(value)
    return day, day


def incumbent(terms, when):
    if when > AS_OF:
        raise ValueError('Update leadership evidence before extending the cutoff')
    for term in reversed(terms):
        earliest, latest = bounds(term['since'])
        if when >= latest:
            return term
        if when >= earliest:
            raise ValueError('Appointment date too imprecise for this observation')
    raise ValueError('No leadership evidence for date')


def attach(record):
    terms = TERMS[record['ticker']]
    last = date.min
    for term in terms:
        start, end = bounds(term['since'])
        url = urlsplit(term['source'])
        if start <= last or end > AS_OF or url.scheme != 'https' or not url.hostname:
            raise ValueError('Invalid leadership record')
        last = end
    current = incumbent(terms, AS_OF)
    record.update(terms=terms, current=current, in_term=0)
    for r in record['rows']:
        issued = incumbent(terms, date.fromisoformat(r['issued']))
        reported = incumbent(terms, date.fromisoformat(r['reported']))
        r.update(guide_ceo=issued['name'], result_ceo=reported['name'],
                 transition=issued != reported, current_term=issued == current)
        record['in_term'] += int(issued == current)
    return record
