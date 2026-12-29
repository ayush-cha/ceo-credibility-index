import unittest
from build import COMPANIES, load
from scoring import windows
from storage import connect


class CoverageTests(unittest.TestCase):
    def test_release_dates_and_ranges(self):
        for ticker in COMPANIES:
            rows = load(ticker)
            for metric in COMPANIES[ticker]['metrics']:
                series = [r for r in rows if r['metric'] == metric]
                self.assertGreaterEqual(len(series), 4)
                self.assertEqual(len(windows(series)),len(series)-3)
                for prev, cur in zip(series,series[1:]):
                    self.assertEqual(prev['reported'],cur['issued'])
                    self.assertEqual(prev['results_url'],cur['guidance_url'])

    def test_precision(self):
        db = connect(':memory:')
        self.addCleanup(db.close)
        value = db.execute("SELECT actual FROM observations WHERE ticker='LYFT' AND quarter='2026Q3'").fetchone()[0]
        self.assertEqual(value,5616.9)
        self.assertEqual(load('NVDA')[-1]['quarter'],'2027Q3')
        self.assertEqual(load('AMZN')[-1]['actual'],201944)

class PeerTests(unittest.TestCase):
    def test_groups(self):
        from peers import sample
        from collections import Counter
        entries = [sample(t, load(t)) for t in COMPANIES]
        self.assertEqual(Counter(x['group'] for x in entries),
                         {'Gross bookings':2,'Total revenue':28,'Product revenue':1})
        self.assertTrue(all(x['n'] == 4 for x in entries))
        self.assertEqual(sample('UBER',load())['hits'],1)
        self.assertEqual(sample('LYFT',load('LYFT'))['hits'],3)
        self.assertEqual(sample('NVDA',load('NVDA'))['latest'],'2026-11-17')

    def test_compare_file(self):
        from peers import ROOT,render_peers
        self.assertEqual((ROOT/'compare.html').read_text(encoding='utf8'),render_peers())

    def test_reject_partial_or_broken_history(self):
        from peers import sample
        rows=load('CRM')
        with self.assertRaises(ValueError):
            sample('CRM', rows[:-1])
        rows[-1]['issued']='2020-01-01'
        with self.assertRaises(ValueError):
            sample('CRM', rows)

    def test_sector_medians(self):
        from peers import benchmark, sample
        records = benchmark([sample(t,load(t)) for t in COMPANIES])
        by_ticker = {r['ticker']:r for r in records}
        self.assertEqual(by_ticker['UBER']['peer_score'],by_ticker['LYFT']['score'])
        self.assertEqual(by_ticker['NVDA']['peer_count'],8)
        self.assertEqual(by_ticker['CRM']['peer_count'],13)
        for t in ['SNOW','AMZN']:
            self.assertIsNone(by_ticker[t]['gap'])
        self.assertEqual(by_ticker['META']['peer_count'],3)


class TrendTests(unittest.TestCase):
    def test_bounds(self):
        from peers import wilson
        self.assertAlmostEqual(wilson(4,4)[0],51.01,2)
        self.assertAlmostEqual(wilson(0,4)[1],48.99,2)
        for k in range(5):
            lo, hi = wilson(k,4)
            self.assertTrue(0 <= lo <= k*25 <= hi <= 100)
        with self.assertRaises(ValueError):
            wilson(0,0)

    def test_rolling(self):
        from peers import sample
        for t,n in [('UBER',8),('LYFT',9),('MU',1)]:
            item = sample(t,load(t))
            self.assertEqual(len(item['trend']),n)
            self.assertEqual(item['trend'][-1]['score'],item['score'])
