# Earnings release workflow

Use Python 3.10+ and the standard library. Run from the repository root.
Set SEC_USER_AGENT to a genuine identifying name and contact address in your shell.
Do not commit contact details. See [SEC fair access](https://www.sec.gov/os/accessing-edgar-data)
and [submissions API](https://www.sec.gov/search-filings/edgar-application-programming-interfaces).

```sh
export SEC_USER_AGENT='Your organisation your-real-contact@example.org'
python pipeline.py UBER --since 2025-11-01
python pipeline.py LYFT --since 2026-01-01 --discover-only
python -m unittest -v
```

Replace the example contact before requesting data. The command runs on demand.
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
4. Inspect .local/UBER.json and .local/study.sqlite. The JSON includes evidence,
   exhibit URL and SHA-256 digest. The local database is ignored by Git.
   No candidate automatically affects a score.

| Status | Meaning |
|---|---|
| new | Discovered, waiting for extraction |
| matched | All four facts agreed with the reviewed ledger |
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
No automatic promotion, scheduled job, historical backfill or Lyft scoring is included.

## Reproduction check

Five Uber filings from 4 November 2025 through 4 November 2026 yielded 20 facts.
Eighteen matched reviewed ledger fields, including all six 2026 outcomes and
their six forecast ranges. Two were guidance for Q4 2026. A second offline
replay added zero filings. See [the audit list](data/sec-checks.csv).
The digest covers raw Exhibit 99.1 bytes and may change if a server reformats HTML.
