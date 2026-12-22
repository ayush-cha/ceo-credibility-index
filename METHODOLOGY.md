# Reading hit rate and range width

## 2026 coverage

2026 covers Q1–Q3 only. Adjusted EBITDA ranges are Uber-published outlook translations, paired with the separately reported Adjusted EBITDA result, not EPS or operating income. The comparison table uses Q1–Q3 in every year, with a small-sample caveat.

Each row compares one original Uber quarterly forecast with the next reported result. The [source ledger](data/uber.csv) pairs the outlook and results releases. The [study notes](README.md) describe inclusions, exclusions and midpoint errors.

- Hit: low ≤ actual ≤ high. Hit rate = 100 × hits / selected observations.
- Width (%): 100 × (high − low) / ((low + high) / 2). This is the full span, not the half-span shown on each side of zero in the chart. Only strictly positive lower bounds and increasing ranges qualify here.
- Aggregate: arithmetic mean of unrounded widths, one vote per selected row. A quarter with both metrics contributes twice. The two observations need not be independent.

Q4 2025 Gross Bookings: 100 × (53,750 − 52,250) / 53,000 = 2.83%. The actual of $54,140m exceeded guidance. A different actual could change the hit without changing width.

Holding the midpoint fixed, a wider band can admit more hits without improving midpoint accuracy. Compare within a metric first: different business risks can justify different widths. These are not confidence intervals, a volatility adjustment or a rating of personal integrity.

## Guidance score and forecast pattern · v2.3.1

The composite measures delivery against company guidance and forecast quality. It does not measure CEO honesty or the attractiveness of an investment. Use the component scores alongside the total. The previous symmetric range score is retired. All historical windows use the new formula.

Let e be the signed percentage deviation from midpoint and h be half the relative range width. Both use the midpoint as denominator. Convert a non-negative distance d to credit C(d) = 100 × 5 / (5 + d). Zero distance earns 100, five percentage points earns 50. Use unrounded values in all calculations.

| Component | Weight | Calculation |
|---|---:|---|
| Delivery | 40% | Mean of C(max(0, −e − h)). Each result meeting or exceeding the low end earns 100. Larger shortfalls receive progressively less credit. |
| Accuracy | 25% | C(mean absolute midpoint error). Both upside and downside surprises count. |
| Consistency | 20% | C(population standard deviation of signed errors). Stable bias can be consistent while still being inaccurate. |
| Precision | 15% | C(mean half-width). A narrow range earns more credit. |

The total is the weighted arithmetic mean. At least two distinct quarters are required. The score is omitted for shorter samples, including a single quarter with multiple metrics. The in-range hit rate remains a separate statistic. The repeated large beat flag requires at least two distinct quarters with a result above the upper bound by at least 5% of midpoint. The flag does not reduce the score or establish deliberate underguidance.

The weights, scale and threshold are judgement calls. Delivery can cluster at 100 and easy targets can flatter it. For the December 2026 comparison sample, 19 of 20 issuers cleared every floor. Four quarters cannot establish long-run reliability. No backtest has validated this score.

At least four distinct quarters are required for a directional classification. A mean signed error of at least +1% with at least two thirds of observations strictly above midpoint is classified as conservative guidance. A mean of −1% or lower with at least two thirds below is optimistic guidance. An absolute signed mean under 1% is low net bias, which can hide offsetting misses. Other patterns are mixed. Dispersion is the population standard deviation of selected signed errors in percentage points. These rules describe the company's forecasts during the selection. They cannot isolate the CEO's contribution or explain intent.

Each rolling observation combines four consecutive quarters ending at its label. Adjacent windows overlap by three quarters. The displayed change is the latest score less the previous score. The chart uses whole points for labels and unrounded scores for changes.

## Peer comparisons · 16 December 2026

Select the last four consecutive fiscal quarters in the reviewed ledger for each issuer's primary metric. The initial forecast and first reported result must link to consecutive releases. Dates in the cards refer to results publication. NVIDIA, CrowdStrike, Salesforce and Snowflake end this sample at fiscal Q3 2027, reported in calendar 2026. No forecast for an unreported quarter enters a rank.

Calculate scores using unrounded inputs. Higher composite scores, delivery scores and hit rates rank first. Lower mean absolute error or lower absolute signed bias rank first when selected. Equal underlying values share the same rank. Rounding can hide differences. The bars compare the magnitude of quarterly midpoint errors using a common scale within the selected pair. The labels retain the sign.

Bookings include Uber's Delivery activity. This is a forecast comparison, not a ride market-share measure. Amazon net sales enter the consolidated revenue group. Snowflake product revenue is narrower and remains unranked. Revenue peers span different sectors, fiscal calendars, currency exposures and levels of business volatility. No sector or acquisition adjustment has been applied.

The AMD range equals its published midpoint plus or minus USD 300 million. NVIDIA's four ranges use the contemporaneous midpoint plus or minus 2%. All figures use USD millions, including decimal conversions from USD thousands. Each company's CSV links both releases per observation. Short samples are sensitive to one miss. No attribution to an individual CEO is implied.

## Coverage extension · v2.1

The sample uses four consecutive reported outcomes per issuer with a 16 December 2026 research cutoff. The windows vary by issuer. Micron ends with its August 2026 fiscal year, for example. No calendar-quarter alignment is assumed.

The semiconductor sample adds Texas Instruments, NXP, Analog Devices, Marvell, Micron and Qualcomm. Marvell uses the midpoint plus or minus 5%, Analog Devices uses plus or minus $100 million, and Micron uses the reported tolerances of $300m, $400m, $750m and $1bn respectively. Qualcomm uses consolidated GAAP revenue, including $10,322m in fiscal Q4 2026, rather than adjusted revenue. NXP uses the reported low and high endpoints.

Cloudflare uses the release summary rounded to $0.1 million. Datadog, Pinterest and Reddit use consolidated revenue from the quarterly tables converted from thousands to USD millions. All additional ledgers are manually reviewed. Daily SEC processing is unchanged.

## Sector benchmarks and CEO terms · v2.2–2.3

Each peer gap equals the issuer's four-quarter composite score less the median score of other companies in the same sector and measure. This excludes the issuer. The comparison stays the same when sorting or filtering. One peer gives a direct comparison. With no peer there is no benchmark. Sector labels are research groupings, not formal GICS assignments. Amazon and Snowflake do not have comparable sector peers in this sample.

Leadership coverage is a manually reviewed snapshot through 16 December 2026. The dates and supporting documents are in [leadership.json](data/leadership.json). Dates retain year, month or day precision. The application rejects events inside an ambiguous start period. Each appointment applies from its effective date until the next recorded start. Terms cover the observation window and do not constitute complete company histories. Co-CEO service counts as CEO service and the table tracks the named executive. An interim appointment followed by a return starts a new term.

Each forecast records the CEO at issuance and at publication of the actual result. The count on a card uses the current term at issuance. All four observations still enter the company score. A management release does not establish individual authorship or personal responsibility. Recheck leadership evidence before extending the cutoff.

## Comparison histories

Each window uses four consecutive reviewed fiscal quarters of the primary metric. Change is the latest score minus the first available score. Adjacent windows overlap by three quarters. Company histories can span CEO changes. One window cannot show a trend.

For k results at or above the guidance floor in the latest four quarters, we show the 95% Wilson score interval on k/4. This assumes independent observations with a constant success probability. Serial correlation or regime changes can undermine coverage. Even 4/4 gives a lower bound of about 51%. These bounds apply only to the floor rate, never the composite or a pooled set of metrics.
