import unittest
import json
from commitments import disclosure_candidates, ROOT, extract, tracker
from language import analysis


class CommitmentTests(unittest.TestCase):
    def setUp(self):
        self.calls = analysis()['calls']
        data = json.loads((ROOT/'data/commitments.json').read_text())
        self.targets = data['targets']
        self.events = data['disclosures']

    def run_tracker(self, cutoff='2026-12-29'):
        return [r for r in tracker(self.calls,self.targets,self.events,cutoff) if r["ticker"]!="MSFT"]

    def test_multi_deadline(self):
        text = ('We expect approximately 500 fully driverless vehicles on Uber by year-end '
                'and more than 1,000 by the end of 2028.')
        candidates = extract(text,'UBER','2027-08-01')
        self.assertEqual([(r['amount'],r['due']) for r in candidates],
                         [(500,'2027-12-31'),(1000,'2028-12-31')])
        self.assertFalse(extract('If demand rises, '+text,'UBER','2027-08-01'))
        self.assertFalse(extract(text,'META','2027-08-01'))

    def test_calendar_and_duplicates(self):
        s = 'We aim for over 300 fully driverless vehicles on Uber by Q1 2028. '
        rows = extract(s+s,'UBER','2027-05-10')
        self.assertEqual([(r['op'],r['due']) for r in rows],[('>','2028-03-31')])
        self.assertFalse(extract(s,'UBER','2028-04-01'))
        self.assertFalse(extract("We don’t expect to have 100 fully driverless vehicles on Uber by year-end.",'UBER','2026-01-01'))
        t = 'By the end of this month, we expect to have Cobalt 200 racks in over 15 data centers.'
        self.assertEqual(extract(t,'MSFT','2026-07-29')[0]['due'],'2026-07-31')
        self.assertEqual(tracker(self.calls,self.targets,self.events)[0]['status'],'Needs evidence')

    def test_other_rules(self):
        self.assertEqual(extract('Zoox to launch on Uber in Las Vegas later this month.',
                                 'UBER','2028-02-14')[0]['due'],'2028-02-29')
        self.assertEqual(extract('On track to be live in up to 20 cities by the end of the year.',
                                 'UBER','2026-04-01')[0]['op'],'up to')
        self.assertEqual(extract('Muse is expensive. We expect to improve its cost efficiency by '
                                 'more than 4x in the next year.', 'META','2026-09-12')[0]['amount'],4)

    def test_snapshot_and_missing(self):
        self.assertEqual([r['status'] for r in self.run_tracker()],['Met']+['Pending']*4)
        self.events.clear()
        self.assertEqual(self.run_tracker()[0]['status'],'Needs evidence')
        self.assertEqual(self.run_tracker('2028-01-01')[-1]['status'],'Needs evidence')

    def test_launch_date_not_publication(self):
        self.events[0]['published']='2026-12-12'
        self.assertEqual(self.run_tracker()[0]['status'],'Met')
        self.events[0]['observed']='2026-12-01'
        self.assertEqual(self.run_tracker()[0]['status'],'Missed')

    def test_strict_threshold_and_approximation(self):
        event=self.events[0]
        event.update(metric='fleet', due='2027-12-31',observed='2027-12-31',
                     published='2028-01-20',actual=2000)
        self.assertEqual(self.run_tracker('2028-01-20')[-1]['status'],'Missed')
        event.update(actual=2001)
        self.assertEqual(self.run_tracker('2028-01-20')[-1]['status'],'Met')
        event.update(due='2026-12-31',observed='2026-12-31',actual=698)
        self.assertIn('Review',[r['status'] for r in self.run_tracker('2028-01-20')])

    def test_reject_invalid_evidence(self):
        for change in [dict(url='https://example.org'),dict(published='2027-01-01'),
                       dict(observed='2026-11-01'),dict(actual=0)]:
            with self.assertRaises(ValueError):
                tracker(self.calls,self.targets,[dict(self.events[0],**change)])
        self.events*=2
        with self.assertRaises(ValueError):
            self.run_tracker()

    def test_disclosure_review(self):
        rows = tracker(self.calls,self.targets,[])
        def scan(text):
            return disclosure_candidates(text,'UBER','2027-01-04',
                                         'https://www.uber.com/release',rows)
        disclosure='As of 2026-12-31, we had 715 fully driverless vehicles on Uber.'
        self.assertEqual(scan(disclosure)[0]['actual'],715)
        self.assertEqual(scan(disclosure.replace('12-31','12-30')),[])
        self.assertEqual(scan(disclosure.replace('had','expect')),[])
        with self.assertRaises(ValueError):
            scan(disclosure+' '+disclosure.replace('715','720'))
        self.assertTrue(all(r['evidence'] is None for r in rows))
