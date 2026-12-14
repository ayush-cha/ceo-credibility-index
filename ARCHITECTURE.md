# Static dashboard

The build reads data/uber.csv, checks the complete quarter × metric grid, validates dates, URL format and bounds, then embeds scored rows in template.html to produce index.html. Source contents require human review; URL validation does not verify figures.

In the browser, display() filters before computing cards and drawing the chart and ledger. inspect() changes only the highlighted quarter. CSV export uses the filtered rows at full numeric precision. No backend, remote scripts or runtime data calls are needed.

Run python build.py and python -m unittest -v before committing the template and generated page together. For optional desktop and mobile layout tests install Python Playwright, run python -m playwright install chromium, then python check_dashboard.py.
