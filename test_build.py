import unittest
from collections import Counter
from statistics import mean
from build import ROOT, score, load, render


class GuidanceTest(unittest.TestCase):
    def test_inclusive_endpoints(self):
        for actual, expected in [(89,'Below'), (90,'Inside'), (110,'Inside'), (111,'Above')]:
            self.assertEqual(score(dict(low=90, high=110, actual=actual))['result'], expected)

    def test_signed_error(self):
        s = score(dict(low=90, high=110, actual=95))
        self.assertEqual((s['error'], s['width']), (-5, 20))

    def test_width_is_scale_and_actual_independent(self):
        for scale, actual in [(1, 101), (10, 1100)]:
            self.assertEqual(score(dict(low=90*scale, high=110*scale, actual=actual))['width'], 20)

    def test_width_by_metric(self):
        rows = [r for r in load() if not r['quarter'].startswith('2026')]
        for metric, expected in [(None, 4.338827), ('Gross Bookings', 3.437973),
                                 ('Adjusted EBITDA', 5.239681)]:
            subset = [r for r in rows if not metric or r['metric'] == metric]
            self.assertAlmostEqual(mean(r['width'] for r in subset), expected, places=5)

    def test_invalid_range(self):
        for low in (0, -1, 100, 101):
            with self.assertRaises(ValueError):
                score(dict(low=low, high=100, actual=100))

    def test_sample(self):
        rows = [r for r in load() if not r['quarter'].startswith('2026')]
        self.assertEqual(Counter(r['result'] for r in rows), {'Above':4,'Inside':12})
        self.assertAlmostEqual(mean(abs(r['error']) for r in rows), 1.82, places=2)
        self.assertAlmostEqual(mean(r['error'] for r in rows), 1.78, places=2)
        self.assertTrue(all(max(abs(r['error']),r['width']/2)<=8 and
                            min(r['error'],-r['width']/2)>=-4 for r in rows))

    def test_2026_actuals_and_basis(self):
        rows = [r for r in load() if r['quarter'].startswith('2026')]
        self.assertEqual(len(rows), 6)
        self.assertEqual([r['actual'] for r in rows], [2481, 53720, 2819, 58022, 2963, 59819])
        self.assertEqual(Counter(r['result'] for r in rows), {'Above': 5, 'Inside': 1})
        self.assertEqual(Counter(r['guidance_basis'] for r in rows),
                         {'outlook translation': 3, 'direct range': 3})
        self.assertIn('2026 (Q1–Q3)', render())

    def test_release_chain(self):
        rows = load()
        for row in rows[2:]:
            prev = rows[rows.index(row)-2]
            self.assertEqual(prev['reported'], row['issued'])
            self.assertEqual(prev['results_url'], row['guidance_url'])

    def test_dashboard_labels_the_hit_rate(self):
        html = render()
        self.assertIn('Guidance hit rate', html)
        self.assertIn("inside+' inside / '+above+' above / '+below+' below'", html)
        self.assertNotIn('Accuracy index', html)

    def test_static_build_matches_source(self):
        self.assertEqual((ROOT / 'uber.html').read_text(encoding='utf8'), render())


if __name__ == '__main__':
    unittest.main()


class ResearchNavigationTests(unittest.TestCase):
    def test_research_navigation(self):
        from layout import PAGES
        from build import render_research
        self.assertEqual((ROOT/'index.html').read_text(), render_research())
        for page, _ in PAGES:
            html = (ROOT/page).read_text()
            self.assertIn(f'href="{page}" aria-current="page"', html)
            if page == 'index.html':
                for href, _ in PAGES:
                    self.assertIn(f'href="{href}"',html)
                continue
            self.assertIn('color-scheme:dark', html)
            for href, label in PAGES:
                self.assertIn(f'href="{href}"', html)
                self.assertIn(label, html)
            self.assertNotIn('__HEADER__', html)
            self.assertNotIn('__THEME__', html)
