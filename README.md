# CEO Credibility Index

How closely do quarterly results track the ranges companies originally gave investors?

[Company leaderboard](https://ayush-cha.github.io/ceo-credibility-index/compare.html) · [Uber vs Lyft](https://ayush-cha.github.io/ceo-credibility-index/compare.html#UBER-LYFT) · [Company research](https://ayush-cha.github.io/ceo-credibility-index/) · [Uber dashboard](https://ayush-cha.github.io/ceo-credibility-index/uber.html) · [Methodology](METHODOLOGY.md) · [Roadmap](ROADMAP.md)
[Commitment tracker and language pilot](https://ayush-cha.github.io/ceo-credibility-index/language.html) · [Method and limitations](LANGUAGE.md)


The five-year history applies to Meta only. Lyft has 12 quarters. The Language lab also covers Microsoft separately from the 31 scored issuers. New financial issuers use the original quarterly revenue range in USD millions. Each SEC link leads to the issuer’s earnings exhibit. MongoDB’s September leadership change falls between guidance and reporting.

Version 3.3.1 covers 176 reviewed observations for 31 companies as of 16 December 2026. The comparison page uses four consecutive reported quarters per issuer and a single metric per company. Each record links the original outlook and its reported result. Use the group CSV for independent checks. Filter by sector or select a pair to see the current CEO term, dated sources and leadership changes between guidance and results.

| Comparison | Companies | Scope |
|---|---|---|
| Gross bookings | Uber, Lyft | Company-wide bookings with different business mixes |
| Total revenue | AMD, Amazon, Analog Devices, Cloudflare, CrowdStrike, Datadog, Intel, Marvell, Meta, Micron, NVIDIA, NXP, Pinterest, Qualcomm, Reddit, Salesforce, Texas Instruments, AppLovin, Docusign, Elastic, HubSpot, MongoDB, Okta, Palantir, Palo Alto Networks, Twilio, Zoom, Zscaler | Amazon reports net sales. The group spans different industries. |
| Product revenue | Snowflake | Standalone profile until another comparable issuer is available |

The default Uber study includes both Gross Bookings and Adjusted EBITDA over eleven quarters. Its score and period differ from the bookings-only leaderboard. The score combines delivery (40%), midpoint accuracy (25%), consistency (20%) and range precision (15%). It cannot establish management honesty or predict security returns.

## SEC pipeline

[Set up daily checks or run locally](PIPELINE.md) · [Verification snapshot](data/sec-checks.csv)

Daily SEC checks screen all 31 companies for Item 2.02 filings. Uber, Lyft, Zoom and Okta have automatic extraction. The other 27 require manual extraction. Every score change requires review. Select **Latest · Q3 2026** to see how Gross Bookings fell inside guidance while adjusted EBITDA exceeded the translated upper bound by $3 million.

## 2026 update

Through Q3 2026, five of six results exceeded their range and one fell inside. For Adjusted EBITDA, the 2026 ranges are Uber’s translations of its outlook, paired with reported Adjusted EBITDA. Q4 2026 is excluded until results are published. The year comparison aligns Q1–Q3 across all years and keeps sample counts visible.

## 2024–2025 baseline

| Group metric | Inside | Above | Below | Guidance hit rate | Mean range width |
| --- | ---: | ---: | ---: | ---: | ---: |
| Gross Bookings | 7 | 1 | 0 | 87.5% | 3.44% |
| Adjusted EBITDA | 5 | 3 | 0 | 62.5% | 5.24% |
| Combined | 12 | 4 | 0 | 75.0% | 4.34% |

Gross Bookings landed inside guidance more often despite narrower ranges relative to the midpoint. Wider ranges can make hits easier, but the two metrics have different underlying volatility and only eight observations each.

All 16 results cleared the low end, but only 12 fell within the stated interval. Adjusted EBITDA exceeded the upper bound in each of the first three quarters of 2024. In 2025, all four adjusted EBITDA results were inside the range. The sample supports a distinction between consistently clearing a floor and accurately forecasting an interval.

## Run locally

Open [compare.html](compare.html) or [index.html](index.html) directly in a browser. Everything except the external source links works offline. Python 3.10+ is sufficient to regenerate the dashboard. There are no third-party dependencies.

```sh
python build.py
python -m unittest -v
```

To publish the dashboard on GitHub Pages, use the repository root of the main branch as the source. The included workflow checks the data and verifies that the committed HTML matches a fresh build.

## Research design

- **Universe.** Eleven consecutive target quarters from Q1 2024 through Q3 2026. One observation per metric per quarter. Reported USD millions throughout.
- **Evidence.** [Source ledger](data/uber.csv). Each row links to two Uber Investor Relations releases. Use the earlier release's Outlook section and the next release's quarterly financial highlights table. The releases span 7 February 2024 to 4 November 2026. Dollar ranges are converted from billions to millions. Annual totals, constant-currency growth ranges, later updates and analyst estimates are excluded.
- **Guidance hit rate.** The percentage of observations within the forecast interval, with inclusive endpoints and equal weights. Above-range results beat guidance, but do not count as hits. The dashboard shows the inside, above and below counts alongside this rate. The floor rate separately measures the proportion at or above the lower endpoint.
- **Error.** For midpoint M = (low + high) / 2, compute 100 × (actual − M) / M. The chart displays deviations from M for each actual and both endpoints. For the 2024–2025 baseline, the mean absolute deviation was 1.82% and the signed mean was +1.78%. These are averages of percentages, not dollar-weighted figures.
- **Worked example.** In [November 2025](https://investor.uber.com/news-events/news/press-release-details/2025/Uber-Announces-Results-for-Third-Quarter-2025/default.aspx), Uber guided to Q4 bookings of $52,250m–$53,750m. The [February 2026 release](https://investor.uber.com/news-events/news/press-release-details/2026/Uber-Announces-Results-for-Fourth-Quarter-and-Full-Year-2025/default.aspx) reported $54,140m. That is $390m above the upper endpoint and 2.15% above the midpoint. This observation clears the floor and falls outside the range.

## Interpretation and limitations

The project measures company-level guidance during Dara Khosrowshahi's tenure. It cannot isolate his contribution or assess honesty. Currency movements, surprises in demand and forecast width all affect the results. The two measures can be correlated. Eleven quarters are insufficient to infer persistent bias or rank executives. Adjusted EBITDA is company-defined and non-GAAP.

## Repository structure

[Architecture](ARCHITECTURE.md) · [Data dictionary](DATA_DICTIONARY.md) · [Development log](DEVELOPMENT_LOG.md)

- `data/uber.csv` contains the reviewed source observations.
- `build.py` validates the fixed study window, dates, domains and numeric ranges, then calculates row-level outcomes.
- `template.html` holds the responsive interface and JavaScript calculations for the selected rows.
- `index.html` uses the primary metric and last four reviewed quarters for scores. The chart period changes only the chart, table and export. Open `uber.html` for the full dual-metric Uber study.
- `test_build.py` covers boundary cases, error signs, study totals, chart bounds, release continuity and build reproducibility.

For a new company, document comparable metrics and the time window first. Adapt the validation rules, chart bounds, company labels and regression tests before rebuilding. This first version uses hand-checked release figures. It does not automatically extract claims from transcripts.

## Research dashboard

Use the metric filter to examine Gross Bookings and Adjusted EBITDA separately. Select a bar in the rolling chart to inspect the quarter ending that window. The period filter controls the summary, quarterly detail and CSV. The rolling series always shows all complete four-quarter windows.

The guidance score and the forecast pattern are separate measures. Both use the same underlying public forecasts. See [the methodology](METHODOLOGY.md) for assumptions and limitations. [Daily checks](PIPELINE.md) flag new evidence for review. The public site contains only reviewed results.

The study uses standard-library Python. The optional browser suite uses Playwright and Chromium, installed separately in CI.
