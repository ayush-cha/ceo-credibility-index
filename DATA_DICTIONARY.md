# Observation fields

## Local pipeline tables

- issuers: ticker and unique zero-padded SEC CIK from data/companies.json.
- observations: reviewed (ticker, quarter, metric) with unit and original source fields.
- filings: (ticker, accession), filing date, form, primary URL, status, note, exhibit link and SHA-256 digest.
- candidates: (ticker, accession, quarter, metric, kind). Guidance rows store low and high, actual rows store actual. All amounts are USD millions. Basis identifies the disclosure type and evidence records the matched text.
- data/sec-checks.csv: verification snapshot for the five tested filings. See [status definitions](PIPELINE.md).

## Derived outlook basis

The dashboard and CSV export mark 2026 Adjusted EBITDA observations as `outlook translation`. The underlying source CSV remains unchanged in schema.

One row per target quarter and metric. The dashboard CSV includes the original columns plus calculated values.

| Field | Definition |
|---|---|
| quarter | Target fiscal period, YYYYQn |
| metric | Gross Bookings or Adjusted EBITDA (non-GAAP) |
| low, high | Original guidance bounds in USD millions |
| actual | Reported quarterly value in USD millions |
| issued, reported | Outlook and results release dates (ISO calendar dates) |
| guidance_url, results_url | Uber Investor Relations release links |
| mid | Arithmetic midpoint, USD millions |
| result | Below, Inside (inclusive) or Above |
| error | Signed deviation from midpoint, percentage of midpoint |
| width | Full range as percentage of midpoint, not a fraction |

The dashboard export shows outside, shortfall and beat as percentage points of midpoint, plus per-row delivery_credit. The earlier symmetric loss field is retired. Selection scores and components repeat across the selection. A blank score or consistency indicates fewer than two quarters. The comparison export includes the four components, number of results clearing the floor, number above the range and count of distinct large-beat quarters.

The comparison export covers the selected measure and sector. peer_count excludes the company. peer_median and gap are blank without a comparable peer. CEO fields distinguish the dates of guidance and results. transition flags a change in term between those dates. guided_in_current_term compares the term at issue with the current appointment, including reinstatements as new terms. Sources for appointments appear in the company cards and data/leadership.json.
