import copy
import unittest
from language import analysis, features, train, render_language, ROOT
from build import load
from peers import sample


class LanguageTests(unittest.TestCase):
    def test_features(self):
        a = features("We'll grow 2.5 percent. We may not. Hello.")
        self.assertEqual(a['sentences'], 3)
        self.assertEqual(a['cues'], {'1':['will'], '2':['may','negation']})
        with self.assertRaises(ValueError):
            features(' ')

    def test_holdout(self):
        records = analysis()['calls']
        changed = copy.deepcopy(records)
        for r in changed:
            if r['split']=='test':
                r['labels'].clear()
        first, second = train(records), train(changed)
        for r in records:
            for tokens in r['cues'].values():
                self.assertEqual(first(tokens), second(tokens))

    def test_matrix(self):
        data = analysis()
        self.assertEqual(len(data['calls']),7)
        self.assertEqual(sum(sum(row.values()) for row in data['matrix'].values()),46)
        self.assertEqual(sum(row[c] for c,row in data['matrix'].items()),34)
        external = data['external']
        self.assertEqual(sum(sum(row.values()) for row in external.values()),22)
        self.assertEqual(sum(row[c] for c,row in external.items()),17)
        for r in data['calls']:
            self.assertEqual(sum(r['counts'].values()),len(r['cues']))
            self.assertNotIn('body',r)

    def test_earlier_history(self):
        for t in ('AMD','META'):
            rows=load(t)
            self.assertEqual(rows[0]['quarter'],'2025Q3' if t=='AMD' else '2021Q4')
            self.assertEqual(sample(t,rows)['score'],sample(t,rows[1:])['score'])
            self.assertEqual(len(sample(t,rows)['trend']),2 if t=='AMD' else 17)

    def test_page(self):
        self.assertEqual(render_language(),(ROOT/'language.html').read_text())
