import unittest

from alerts import changes, annotations
from build import load, score
from scoring import profile, quality, windows, research


def sample(errors):
    return [dict(quarter=f"2025Q{i+1}", error=e, width=4) for i, e in enumerate(errors)]


class ResearchTests(unittest.TestCase):
    def test_cost(self):
        def result(actual):
            return quality(score(dict(low=95, high=105, actual=actual)))
        self.assertEqual(result(95), dict(outside=0, loss=5))
        self.assertEqual(result(105), result(95))
        self.assertEqual(result(108), result(92))
        self.assertEqual(result(108)['loss'], 11)
        self.assertEqual(profile([dict(quarter='2025Q1', error=0, width=10)])['score'], 50)

    def test_classification(self):
        for errors, label in [([1]*4, 'Conservative guidance'), ([-1]*4, 'Optimistic guidance'),
                              ([5, 5, -1, -1], 'Mixed direction'), ([0]*4, 'Low net bias'),
                              ([-3]*3, 'Limited history')]:
            self.assertEqual(profile(sample(errors))['label'], label)

    def test_minimum_counts_quarters(self):
        self.assertEqual(profile(sample([3]*3)*2)['label'], 'Limited history')

    def test_windows(self):
        result = research(load())
        combined = result['']['history']
        self.assertEqual(len(combined), 8)
        self.assertTrue(all(r['n'] == 8 for r in combined))
        self.assertEqual(combined[-1]['start'], '2025Q4')
        self.assertEqual(combined[0]['score'], profile(load()[:8])['score'])
        self.assertEqual(result['Adjusted EBITDA']['history'][0]['n'], 4)
        with self.assertRaises(ValueError):
            windows(sample([1]*4)[::2])

    def test_alert_transitions(self):
        key = ('UBER', '123')
        self.assertEqual(changes({key:'matched'}, {key:'matched'}), [])
        self.assertEqual(changes({key:'pending'}, {key:'matched'}), ['UBER 123 pending → matched'])
        notice, error = annotations(dict(changes=['added'], errors=['broken\n::notice::%']))
        self.assertTrue(notice.startswith('::notice'))
        self.assertIn('%0A', error)
        self.assertTrue(error.startswith('::error'))
