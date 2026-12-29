"""Small, synthetic filings to exercise the network boundary offline."""
from datetime import date
import json
import unittest
from unittest.mock import patch
from tempfile import TemporaryDirectory
from pathlib import Path

from build import load

from edgar import discover
from extract import extract, exhibit_url
from pipeline import process, report
from storage import connect

ACC = '0001543151-26-000039'
PRIMARY = b'<tr><td>99.1</td><td><a href="release.htm">Press release</a></td></tr>'
RELEASE = b"""Uber Technologies, Inc.
Outlook for Q4 2026
Gross Bookings of $63.25 billion to $65.25 billion.
Our outlook translates to Adjusted EBITDA of $3.13 billion to $3.23 billion.
Financial and Operational Highlights for Third Quarter 2026
Three Months Ended September 30, (In millions, except percentages) 2025 2026
Gross Bookings $ 49,740 $ 59,819 20 %
Adjusted EBITDA (1) $ 2,256 $ 2,963 31 % Free cash flow"""


def feed(cik='0001543151', acc=ACC, form='8-K', items='2.02,9.01'):
    recent = dict(form=[form], items=[items], accessionNumber=[acc],
                  filingDate=['2026-11-04'], primaryDocument=['report.htm'])
    return lambda url: json.dumps(dict(cik=cik, filings=dict(recent=recent)))


class PipelineTests(unittest.TestCase):
    def setUp(self):
        self.db = connect(':memory:')
        self.addCleanup(self.db.close)

    def add(self, ticker='UBER', since=date(2026, 1, 1), **kwargs):
        return discover(self.db, ticker, since, feed(**kwargs))

    def run_extract(self, release=RELEASE):
        process(self.db, 'UBER', lambda url: PRIMARY if url.endswith('report.htm') else release)
        return report(self.db, 'UBER')[0]

    def test_isolation(self):
        self.add('AMD', cik='0000002488')
        self.add()
        process(self.db, 'AMD', lambda url: self.fail('unexpected download'))
        self.assertEqual(report(self.db, 'AMD')[0]['status'], 'review')
        self.assertEqual(report(self.db, 'UBER')[0]['status'], 'new')
        self.assertEqual(self.db.execute("SELECT COUNT(*) FROM observations WHERE ticker='UBER'").fetchone()[0], 22)

    def test_filters(self):
        self.assertEqual(self.add(items='12.02'), 0)
        self.assertEqual(self.add(form='10-Q'), 0)
        self.assertEqual(self.add(since=date(2026, 11, 5)), 0)
        with self.assertRaises(ValueError):
            self.add(cik='0001759509')

    def test_amendment(self):
        self.add(form='8-K/A')
        self.assertEqual(self.run_extract()['status'], 'review')

    def test_duplicate(self):
        self.assertEqual(self.add(), 1)
        self.assertEqual(self.add(), 0)
        item = self.run_extract()
        self.assertEqual(item['status'], 'pending')
        self.assertEqual(len(item['rows']), 4)
        self.assertEqual(item['note'], '2/4 source rows matched')
        self.assertEqual(len(item['digest']), 64)
        self.assertEqual(item, self.run_extract())
        self.assertEqual(self.db.execute('SELECT COUNT(*) FROM observations WHERE ticker="UBER"').fetchone()[0], 22)

    def test_refresh_saved_filing_offline(self):
        self.add()
        before = self.run_extract()
        self.assertEqual(before['status'], 'pending')
        # Synthetic next-quarter observations, never written to the reviewed CSV.
        ledger = load()
        for metric, low, high, basis in [
                ('Gross Bookings', 63250, 65250, 'direct range'),
                ('Adjusted EBITDA', 3130, 3230, 'outlook translation')]:
            ledger.append(dict(quarter='2026Q4', metric=metric, low=low, high=high,
                               actual=low, issued='2026-11-04', reported='2027-02-04',
                               guidance_url='fixture', results_url='fixture', guidance_basis=basis))
        with TemporaryDirectory() as folder:
            path = Path(folder) / 'audit.sqlite'
            disk = connect(path)
            self.db.backup(disk)
            disk.close()
            with patch('build.load', side_effect=lambda t: ledger if t == 'UBER' else []):
                db = connect(path)
            try:
                expected = dict(before, status='matched', note='4/4 source rows matched')
                self.assertEqual(report(db, 'UBER')[0], expected)
                process(db, 'UBER', self.fail)
                self.assertEqual(report(db, 'UBER')[0], expected)
            finally:
                db.close()
            db = connect(path)
            try:
                self.assertEqual(report(db, 'UBER')[0], before)
            finally:
                db.close()

    def test_cached_mismatch_and_recovery(self):
        self.add()
        before = self.run_extract()
        for change in [1, -1]:
            self.db.execute("UPDATE observations SET actual=actual+? WHERE ticker='UBER' "
                            "AND quarter='2026Q3' AND metric='Adjusted EBITDA'", (change,))
            process(self.db, 'UBER', self.fail)
            item = report(self.db, 'UBER')[0]
            if change == 1:
                self.assertEqual(item['status'], 'review')
                self.assertIn('Ledger mismatch', item['note'])
                self.assertEqual(item['rows'], before['rows'])
            else:
                self.assertEqual(item, before)

    def test_overlapping_accessions(self):
        self.add()
        self.run_extract()
        self.add(acc='0001543151-26-000040')
        self.run_extract()
        self.assertEqual(sorted(x['status'] for x in report(self.db, 'UBER')), ['pending','review'])

    def test_ledger_disagreement(self):
        self.add()
        row = self.run_extract(RELEASE.replace(b'2,963', b'2,964'))
        self.assertEqual(row['status'], 'review')
        self.assertEqual(row['rows'], [])

    def test_no_guessing(self):
        for bad in [RELEASE.replace(b'Q4', b'Q1'), RELEASE.replace(b'In millions', b'In thousands'),
                    RELEASE.replace(b'63.25', b'70'), RELEASE*2,
                    RELEASE.replace(b'2025 2026', b'2026 2025'), b'Access denied']:
            with self.assertRaises(ValueError):
                extract(bad)
        with self.assertRaises(ValueError):
            exhibit_url('https://www.sec.gov/x', PRIMARY.replace(b'release.htm', b'../other.htm'))

    def test_translation_and_units(self):
        a,b,c,d = extract(RELEASE)
        self.assertEqual(a[3:5], (63250,65250))
        self.assertEqual(b[5], 59819)
        self.assertEqual(c[6], 'outlook translation')
        self.assertEqual(d[5], 2963)

    def test_retry(self):
        self.add()
        def fail(url):
            raise TimeoutError('timeout')
        process(self.db, 'UBER', fail)
        self.assertEqual(report(self.db, 'UBER')[0]['status'], 'retry')
        self.assertEqual(self.run_extract()['status'], 'pending')


LYFT_RELEASE = b"""Lyft, Inc. Fourth Quarter 2026 Outlook
Gross Bookings of approximately $5.74 billion to $5.94 billion,
Financial and Operational Results Three Months Ended September 30, 2026
June 30, 2026 September 30, 2025 (in millions, except for percentages)
Active Riders 31.6 Rides 273.5 Gross Bookings $ 5,616.9 $ 5,504.2 $ 4,780.4"""


class LyftTests(unittest.TestCase):
    def test_annual_table(self):
        from extract import extract_lyft
        body = LYFT_RELEASE.replace(b'Fourth Quarter 2026', b"Q1'27").replace(
            b'Ended September 30, 2026', b'Ended Year Ended December 31, Dec. 31, 2026')
        guide, actual = extract_lyft(body)
        self.assertEqual((guide[0], actual[0]), ('2027Q1','2026Q4'))
        self.assertEqual(guide[3:5], (5740,5940))
        self.assertEqual(actual[5],5616.9)

    def test_reject_invalid_lyft(self):
        from extract import extract_lyft
        for word in [b'Lyft', b'September 30, 2026', b'in millions', b'5.74', b'billion']:
            with self.assertRaises(ValueError):
                extract_lyft(LYFT_RELEASE.replace(word, b'unknown'))


ZOOM_RELEASE = b"""Zoom Communications Reports Financial Results for the Third Quarter of Fiscal Year 2027
Fourth Quarter Fiscal Year 2027: Total revenue is expected to be between $1.293 billion and $1.298 billion
Statements of Operations (Unaudited, in thousands, except share and per share amounts)
Three Months Ended October 31, Nine Months Ended October 31, 2026 2025 2026 2025
Revenue $ 1,290,638 $ 1,229,835"""
OKTA_RELEASE = b"""Okta Announces Third Quarter Fiscal Year 2027 Financial Results
For the fourth quarter of fiscal 2027, the Company expects: Total revenue of $837 million to $841 million
Statements of Operations (dollars in millions, shares in thousands, except per share data) (unaudited)
Three Months Ended October 31, Nine Months Ended October 31, 2026 2025 2026 2025
Revenue: Subscription $ 820 $ 720 Professional services and other 14 22 Total revenue 834 742"""


class FiscalRevenueTests(unittest.TestCase):
    def test_january_year_end(self):
        from extract import ADAPTERS
        from storage import assessment
        db = connect(':memory:')
        self.addCleanup(db.close)
        for ticker, adapter, body, filed, bounds, value in [
            ('ZM', 'zoom', ZOOM_RELEASE, '2026-11-23', (1293,1298), 1290.638),
            ('OKTA', 'okta', OKTA_RELEASE, '2026-12-01', (837,841), 834)
        ]:
            rows = ADAPTERS[adapter](body)
            self.assertEqual(rows[0][:5], ('2027Q4','Revenue','guidance',*bounds))
            self.assertEqual(rows[1][5], value)
            self.assertEqual(assessment(db,ticker,ACC,filed,rows)[0], 'pending')
            with self.assertRaises(ValueError):
                assessment(db,ticker,ACC,filed,[('2028Q4',*rows[0][1:]),rows[1]])

    def test_rollover(self):
        from extract import ADAPTERS
        body = OKTA_RELEASE.replace(b'Third Quarter Fiscal Year 2027',b'Fourth Quarter and Fiscal Year 2026')
        body = body.replace(b'fourth quarter',b'first quarter').replace(b'October',b'January').replace(b'Nine',b'Twelve')
        self.assertEqual([r[0] for r in ADAPTERS['okta'](body)], ['2027Q1','2026Q4'])

    def test_reject_bad_evidence(self):
        from extract import ADAPTERS
        for body in [OKTA_RELEASE, ZOOM_RELEASE * 2] + [
            ZOOM_RELEASE.replace(token,b'unknown') for token in
            (b'thousands', b'billion', b'October 31', b'Fourth Quarter', b'2026 2025')]:
            with self.assertRaises(ValueError):
                ADAPTERS['zoom'](body)
