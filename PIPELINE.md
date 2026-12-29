# Earnings release workflow

Use Python 3.10+ and the standard library. Run from the repository root.
Set SEC_USER_AGENT to a genuine identifying name and contact address in your shell.
Do not commit contact details. See [SEC fair access](https://www.sec.gov/os/accessing-edgar-data)
and [submissions API](https://www.sec.gov/search-filings/edgar-application-programming-interfaces).

```sh
export SEC_USER_AGENT='Your organisation your-real-contact@example.org'
python pipeline.py UBER --since 2025-11-01
python pipeline.py LYFT --since 2025-11-01
python pipeline.py AMD --since 2026-01-01 --discover-only
python -m unittest -v
```

Replace the example contact before requesting data. The local command runs on demand.
It uses filings.recent only, so the start date is a lower bound, not a guarantee of
historical coverage. It fetches one request at a time with a delay. A network
error stops the current download batch. Resolve the cause before retrying.

## Review workflow

1. Read the issuer registry in data/companies.json. The reviewed CSV is authoritative.
   Every invocation refreshes the local observations table without removing filing history.
   On refresh and before processing downloads, saved facts are checked again locally.
   A new quarter can resolve pending guidance. A mismatch moves the filing to review
   and keeps the evidence for a later correction. Only new or retry filings fetch exhibits.
   The dashboard continues to read the reviewed CSV directly.
2. Discover 8-K and 8-K/A filings with Item 2.02. Store metadata by ticker and
   accession. Already-known accessions do not create new rows. --discover-only
   stops here. A full run also processes existing new/retry entries for that issuer.
3. For Uber, locate the 99.1 link in the filing, extract the following quarter's
   USD billion outlook and the current quarter's reported USD million values.
   The parser checks issuer, periods, units, prior-year column order, range endpoints
   and uniqueness. It keeps translated EBITDA separate from direct guidance.
   Lyft uses gross bookings only. It checks the next quarter outlook against the first quarterly column, including the year-end layout, and retains fractional USD millions.
4. Inspect .local/UBER.json and .local/study.sqlite. The JSON includes evidence,
   exhibit URL and SHA-256 digest. The local database is ignored by Git.
   No candidate automatically affects a score.

| Status | Meaning |
|---|---|
| new | Discovered, waiting for extraction |
| matched | All extracted facts agreed with the reviewed ledger |
| pending | At least one fact is outside the reviewed window |
| review | Amendment, overlap, mismatch, unsupported issuer or document format |
| retry | Network failure, retried on the next full run |

A review or retry entry gives exit code 2. A pending forecast without results is expected.
Review flagged items against both original filings. If the parser changes, preserve
the old local workspace for audit and rerun in a clean workspace. Do not treat
an amendment as a new independent forecast. Before adding a completed quarter,
verify both releases, definitions and dates, append both observations to the CSV,
extend registry coverage, check the dashboard's fixed period labels, outlook card,
year comparisons and chart bounds, regenerate with python build.py and run tests.
Daily checks flag filings for review. They scan the registry and extract Uber, Lyft, Zoom and Okta results.
The workflow does not publish scores or backfill historical filings. All companies’
published scores use the reviewed CSVs.

## Reproduction check

Five Uber filings from 4 November 2025 through 4 November 2026 yielded 20 facts.
Eighteen matched reviewed ledger fields, including all six 2026 outcomes and
their six forecast ranges. Two were guidance for Q4 2026. A second offline
replay added zero filings. See [the audit list](data/sec-checks.csv).
The digest covers raw Exhibit 99.1 bytes and may change if a server reformats HTML.

## Daily checks

1. In [Actions secrets](https://github.com/ayush-cha/ceo-credibility-index/settings/secrets/actions/new), add a repository secret named `SEC_USER_AGENT`. Use a project or organisation name followed by a real contact email. Use plain ASCII on one line. The SEC receives this header with each request. Never commit it.
2. Open [Daily SEC review](https://github.com/ayush-cha/ceo-credibility-index/actions/workflows/daily.yml) and select **Run workflow** on main, or wait for the daily schedule at 00:37 UTC (06:07 India time). A missing secret pauses the scan and writes a warning in the run summary.
3. Read the summary and download the `sec-audit` artifact for details. Treat artifacts as public. They contain the SQLite workspace and JSON reports, never the contact configuration. Each upload lasts up to 30 days. The next run restores the latest retained workspace, including failed scans with retry entries. If no artifact survives, discovery restarts from the SEC recent feed with a 1 November 2025 lower bound. Archive separately for permanent history.

The other 27 companies stay at discovery. Use the added count for arrivals and review .local/<ticker>.json for source links. A parser review or retry, feed error or workspace failure returns a nonzero exit. Network failures defer remaining requests. Pending guidance is expected. Review the original sources before editing the CSV. The job cannot change dashboard scores.

For a local pass, set the same environment variable and run `python daily.py`. Local state stays in `.local/` independently of Actions.

## Notifications

Daily SEC review posts GitHub Actions notices for new filings and changed statuses. It compares the retained database before refreshing the reviewed ledger. The first scan or an expired workspace can show all discovered filings. Unchanged pending records generate no repeated notices. Unresolved exceptions keep the run red until resolved.

Errors appear as Actions annotations and in the run summary. Failed steps also trigger a workflow error, including failures before the scan. To receive failure notifications outside the run page, enable GitHub Actions notifications in your own GitHub preferences. Delivery depends on your GitHub settings. No external messaging integration is configured.

## Reading coverage

The daily summary and daily.json count successful SEC feed checks. Failed checks name issuers whose discovery did not finish. Deferred issuers were never attempted. An issuer can pass discovery and still have an extraction or report write error. Check the errors section even when coverage is complete. If daily.json cannot be written, use the run log for the current attempt.

### January fiscal year ends

Zoom and Okta report Q1 through April and Q4 through January. The fiscal year takes its label from January. The parser checks the title, quarter-end date, column order and next-quarter outlook. It converts Zoom's statement from thousands and guidance from billions to USD millions. Okta reports both in millions. An unrecognised layout requires review.

To replay from a fresh workspace, run `python pipeline.py ZM --since 2025-11-01` and repeat for OKTA. Through 29 December 2026, each issuer had four matched filings and one pending filing. The two pending Q4 FY2027 outlooks have no reviewed outcomes yet.
