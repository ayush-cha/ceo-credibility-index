import unittest

from alerts import changes, annotations
from build import load, score
from scoring import profile, quality, windows, research


def sample(errors):
    return [dict(quarter=f"2025Q{i+1}", error=e, width=4) for i, e in enumerate(errors)]


class ResearchTests(unittest.TestCase):
    def test_asymmetric_delivery(self):
        def result(actual):
            return quality(score(dict(low=95, high=105, actual=actual)))
        for actual in (95, 100, 105, 108, 130):
            self.assertEqual(result(actual)['delivery_credit'], 100)
        self.assertAlmostEqual(result(90)['delivery_credit'], 50)
        self.assertLess(result(80)['delivery_credit'], result(90)['delivery_credit'])
        beat, miss = profile(sample([10]*4)), profile(sample([-10]*4))
        self.assertGreater(beat['score'], miss['score'])
        self.assertEqual(beat['components']['accuracy'], miss['components']['accuracy'])
        self.assertEqual(beat['large_beats'],4)
        self.assertEqual(miss['large_beats'],0)

    def test_components_and_minimum_sample(self):
        self.assertIsNone(profile(sample([0])*2)['score'])
        data=sample([0]*4)
        for r in data:
            r['width']=10
        self.assertEqual(profile(data)['score'], 92.5)
        self.assertLess(profile(sample([0,4,-4,0]))['components']['consistency'],100)
        self.assertEqual(profile(sample([8,0])*2)['large_beats'],1)

    def test_micron(self):
        record=profile(load('MU'))
        self.assertEqual(record['delivered'],4)
        self.assertEqual(record['beats'],4)
        self.assertEqual(record['components']['delivery'],100)
        self.assertLess(record['components']['accuracy'],25)
        self.assertEqual(record['large_beats'],4)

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
