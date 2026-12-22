# Resume at v2.6

v2.5.0 covers 20 issuers, 101 observations and 80 comparison rows as of 16 December 2026. The dashboard is index.html and the leaderboard is compare.html. Open compare.html#NXPI-NVDA~sector~score to inspect two leadership changes.

- Check the latest main commit and Validate study run. Run python build.py and python -m unittest. GitHub Actions runs check_dashboard.py across five viewport widths.
- Daily SEC discovery covers all 20 issuers. Inspect the latest sec-audit before extending extraction beyond Uber and Lyft. All score changes require reviewed data. Next milestone is v2.6 transcript collection.
- Source records are in data/*.csv. Sector assignments are in data/companies.json. Review data/leadership.json and leadership.AS_OF before extending the period. Dates inside ambiguous start periods fail closed.
- Edit peers.html.in and template.html, then regenerate compare.html and index.html. Keep original links, calendar dates, fiscal labels, and distinct metrics. Run the full suite before publishing.
