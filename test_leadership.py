from datetime import date
import unittest

from build import load
from leadership import AS_OF, TERMS, attach, incumbent
from peers import COMPANIES, sample


class LeadershipTests(unittest.TestCase):
    def test_registry_and_score(self):
        self.assertEqual(set(TERMS), set(COMPANIES))
        for t in COMPANIES:
            data = sample(t,load(t))
            score = data['score']
            result = attach(data)
            self.assertEqual(result['score'],score)
            self.assertTrue(all(r['guide_ceo'] and r['result_ceo'] for r in result['rows']))

    def test_change_between_releases(self):
        nxp = attach(sample('NXPI',load('NXPI')))
        self.assertEqual(nxp['in_term'],3)
        self.assertEqual(nxp['rows'][0]['guide_ceo'],'Kurt Sievers')
        self.assertEqual(nxp['rows'][0]['result_ceo'],'Rafael Sotomayor')
        self.assertTrue(nxp['rows'][0]['transition'])

    def test_return_separates_terms(self):
        nv = attach(sample('NVDA',load('NVDA')))
        self.assertEqual(nv['in_term'],0)
        self.assertEqual(nv['rows'][-1]['result_ceo'],'Colette Kress')
        self.assertEqual(nv['current']['name'],'Jensen Huang')
        self.assertTrue(incumbent(TERMS['NVDA'],date(2026,11,12))['interim'])
        self.assertEqual(incumbent(TERMS['NVDA'],date(2026,11,23)),nv['current'])

    def test_unknown_date(self):
        with self.assertRaises(ValueError):
            incumbent(TERMS['CRM'],date(2001,5,3))
        with self.assertRaises(ValueError):
            incumbent(TERMS['AMD'],date(AS_OF.year+1,1,1))
