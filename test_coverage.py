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
