# Resume at v3.3.2

v3.3.0 covers 31 issuers, 176 observations and 124 comparison rows as of 16 December 2026. The dashboard is index.html and the leaderboard is compare.html. Open compare.html#NXPI-NVDA~sector~score to inspect two leadership changes.

- Check the latest main commit and Validate study run. Run python build.py and python -m unittest. GitHub Actions runs check_dashboard.py across six viewport widths.
- Daily SEC discovery covers all 31 issuers. Inspect the latest sec-audit before extending extraction beyond Uber, Lyft, Zoom and Okta. All score changes require reviewed data. Verify the two pending FY2027 Q4 outlooks when results arrive. Recheck the two year-end Uber targets after disclosure and advance commitments.AS_OF only after review. Review LANGUAGE.md and independently label unseen calls before expanding the pilot.
- Source records are in data/*.csv. Sector assignments are in data/companies.json. Review data/leadership.json and leadership.AS_OF before extending the period. Dates inside ambiguous start periods fail closed.
- Edit peers.html.in and template.html, then regenerate compare.html and index.html. Keep original links, calendar dates, fiscal labels, and distinct metrics. Run the full suite before publishing.
