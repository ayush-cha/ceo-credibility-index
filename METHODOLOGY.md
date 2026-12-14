# Reading hit rate and range width

Each row compares one original Uber quarterly forecast with the next reported result. The [source ledger](data/uber.csv) pairs the outlook and results releases. The [study notes](README.md) describe inclusions, exclusions and midpoint errors.

- Hit: low ≤ actual ≤ high. Hit rate = 100 × hits / selected observations.
- Width (%): 100 × (high − low) / ((low + high) / 2). This is the full span, not the half-span shown on each side of zero in the chart. Only strictly positive lower bounds and increasing ranges qualify here.
- Aggregate: arithmetic mean of unrounded widths, one vote per selected row. A quarter with both metrics contributes twice. The two observations need not be independent.

Q4 2025 Gross Bookings: 100 × (53,750 − 52,250) / 53,000 = 2.83%. The actual of $54,140m exceeded guidance. A different actual could change the hit without changing width.

Holding the midpoint fixed, a wider band can admit more hits without improving midpoint accuracy. Compare within a metric first: different business risks can justify different widths. These are not confidence intervals, a volatility adjustment or a rating of personal integrity.
