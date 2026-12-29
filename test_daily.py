import io
import sqlite3
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from unittest.mock import patch
from daily import main, run
from test_pipeline import feed, PRIMARY, RELEASE, LYFT_RELEASE, ZOOM_RELEASE, OKTA_RELEASE
from storage import COMPANIES


class DailyTests(unittest.TestCase):
    def setUp(self):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = Path(folder.name)
        self.calls = []

    def fetch(self, url):
        self.calls.append(url)
        if 'submissions' in url:
            return feed(cik=url.split('CIK')[1][:10])(url).replace('2026-11-04', '2026-11-05' if '1759509' in url else
                '2026-11-23' if '1585521' in url else '2026-12-01' if '1660134' in url else '2026-11-04')
        for cik, body in [('1585521', ZOOM_RELEASE), ('1660134', OKTA_RELEASE)]:
            if f'/{cik}/' in url:
                return PRIMARY if url.endswith('report.htm') else body
        if '/1759509/' in url:
            return PRIMARY if url.endswith('report.htm') else LYFT_RELEASE
        self.assertIn('/1543151/', url)
        return PRIMARY if url.endswith('report.htm') else RELEASE

    def test_missing_contact_stops_before_scan(self):
        with patch.dict('os.environ', {'SEC_USER_AGENT': ''}), patch('daily.run') as scan:
            with self.assertRaises(SystemExit):
                main()
            scan.assert_not_called()

    def test_daily_repeat(self):
        first = run(self.folder, self.fetch)
        self.assertFalse(first['errors'])
        self.assertEqual(len(first['changes']), len(COMPANIES))
        self.assertEqual(first['issuers']['UBER']['counts'], {'pending': 1})
        self.assertEqual(first['issuers']['LYFT']['counts'], {'pending': 1})
        self.assertEqual(first['issuers']['AMD']['counts'], {'new': 1})
        self.assertEqual(len(self.calls), len(COMPANIES)+8)
        self.calls.clear()
        second = run(self.folder, self.fetch)
        self.assertEqual(second['changes'], [])
        self.assertEqual(len(self.calls), len(COMPANIES))
        self.assertTrue(all('submissions' in url for url in self.calls))
        self.assertEqual([r['added'] for r in second['issuers'].values()], [0]*len(COMPANIES))
        self.assertEqual(json.loads((self.folder/'daily.json').read_text()), second)

    def test_retry_after_timeout(self):
        def timeout(url):
            if url.endswith('report.htm'):
                raise TimeoutError('sensitive contact')
            return self.fetch(url)
        audit = run(self.folder, timeout)
        self.assertTrue(audit['errors'])
        self.assertNotIn('LYFT', audit['issuers'])
        for path in self.folder.iterdir():
            self.assertNotIn(b'sensitive contact', path.read_bytes())
        self.assertEqual(audit['issuers']['UBER']['counts'], {'retry': 1})
        recovered = run(self.folder, self.fetch)
        self.assertFalse(recovered['errors'])
        self.assertTrue(any('retry → pending' in c for c in recovered['changes']))

    def test_feed_error_preserves_history(self):
        run(self.folder, self.fetch)
        audit = run(self.folder, lambda url: b'{}')
        self.assertEqual(len(audit['errors']), len(COMPANIES))
        self.assertEqual(audit['issuers']['UBER']['counts'], {'pending': 1})
        self.assertFalse(audit['issuers']['LYFT']['checked'])

    def test_review_report(self):
        audit = run(self.folder, lambda url: b'bad' if url.endswith('release.htm') else self.fetch(url))
        self.assertIn('review', audit['errors'][0])
        self.assertTrue(audit['issuers']['LYFT']['checked'])

    def summary(self, audit):
        with patch.dict('os.environ', {'SEC_USER_AGENT': 'Test test@example.org'}, clear=True), \
                patch('daily.run', return_value=audit), patch('sys.stdout', new_callable=io.StringIO) as output:
            self.assertEqual(main(), 2 if audit['errors'] else 0)
            return output.getvalue()

    def test_failed_workspace_write(self):
        (self.folder / 'UBER.json.tmp').mkdir()
        audit = run(self.folder, self.fetch)
        self.assertEqual(json.loads((self.folder/'daily.json').read_text()), audit)
        summary = self.summary(audit)
        self.assertIn('Workspace failure (IsADirectoryError)', summary)
        self.assertIn('1 pending', summary)
        self.assertIn('Deferred — LYFT', summary)

    def test_db_and_audit_write_failure(self):
        with patch('daily.report', side_effect=sqlite3.OperationalError('private')), \
                patch('daily.save', side_effect=PermissionError('private')):
            audit = run(self.folder, self.fetch)
        summary = self.summary(audit)
        self.assertIn('Workspace failure (OperationalError)', summary)
        self.assertIn('Could not save daily.json (PermissionError)', summary)
        self.assertIn('counts unavailable', summary)
        self.assertNotIn('private', summary)

    def test_partial_discovery(self):
        def fail_second(url):
            if '1759509' in url:
                raise TimeoutError()
            return self.fetch(url)
        audit = run(self.folder, fail_second)
        self.assertEqual(audit['coverage'], dict(total=len(COMPANIES), checked=1,
                                                failed=['LYFT'], deferred=list(COMPANIES)[2:]))
        summary = self.summary(audit)
        self.assertIn(f'checked 1/{len(COMPANIES)} issuers', summary)
        self.assertIn('Failed checks — LYFT', summary)
        self.assertIn('Deferred — ' + ', '.join(list(COMPANIES)[2:]), summary)

    def test_complete_discovery(self):
        summary = self.summary(run(self.folder, self.fetch))
        self.assertIn(f'checked {len(COMPANIES)}/{len(COMPANIES)} issuers', summary)
        self.assertIn('Deferred — none', summary)
