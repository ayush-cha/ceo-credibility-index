# Resume at v2.1

v2.0 includes 10 companies, 61 observations and 40 four-quarter comparison rows. The original dashboard lives at index.html. Open compare.html#UBER-LYFT for the peer view.

1. Check main and the Validate study run. Run python build.py and python -m unittest. Browser coverage is in check_dashboard.py and GitHub Actions.
2. For v2.1, expand toward 20 verified issuers. Prioritise companies in the target list with comparable original next-quarter ranges. Source five consecutive releases for four outcomes. Avoid point estimates, annual guidance and consensus proxies.
3. Add reviewed CSVs under data and register the issuer, CIK, fiscal years, metric and source domain in data/companies.json. Keep adapter null until tested. The first metric is the ranking metric. Review peers.GROUPS before combining any new definition. Adjust coverage tests and UI labels with the sample.
4. Edit peers.html.in or template.html and regenerate both HTML files via python build.py. Keep the source URLs and decimal precision. Confirm comparisons across all screen widths before release.
5. Daily extraction remains Uber only. Lyft is discovery only. No new adapter, daily publishing of unreviewed data, or investment performance claim is part of v2.0.

The project roadmap continues with sector filters, CEO tenure, confidence intervals and wider automation. No work beyond v2.0 is required for this checkpoint.
