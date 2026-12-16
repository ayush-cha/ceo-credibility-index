# Reading hit rate and range width

## 2026 coverage

2026 covers Q1–Q3 only. Adjusted EBITDA ranges are Uber-published outlook translations, paired with the separately reported Adjusted EBITDA result, not EPS or operating income. The comparison table uses Q1–Q3 in every year, with a small-sample caveat.

Each row compares one original Uber quarterly forecast with the next reported result. The [source ledger](data/uber.csv) pairs the outlook and results releases. The [study notes](README.md) describe inclusions, exclusions and midpoint errors.

- Hit: low ≤ actual ≤ high. Hit rate = 100 × hits / selected observations.
- Width (%): 100 × (high − low) / ((low + high) / 2). This is the full span, not the half-span shown on each side of zero in the chart. Only strictly positive lower bounds and increasing ranges qualify here.
- Aggregate: arithmetic mean of unrounded widths, one vote per selected row. A quarter with both metrics contributes twice. The two observations need not be independent.

Q4 2025 Gross Bookings: 100 × (53,750 − 52,250) / 53,000 = 2.83%. The actual of $54,140m exceeded guidance. A different actual could change the hit without changing width.

Holding the midpoint fixed, a wider band can admit more hits without improving midpoint accuracy. Compare within a metric first: different business risks can justify different widths. These are not confidence intervals, a volatility adjustment or a rating of personal integrity.

## Range quality and forecast pattern

For each forecast let e be signed percentage error relative to the midpoint and h be half the percentage width. The distance outside the range is max(0, |e| − h). The cost is h plus twice that distance. An endpoint therefore carries the same cost as a hit at the midpoint. Beating the high end and missing the low end by the same relative amount have equal cost. The hit rate, floor and direction remain visible separately.

The sample score is 100 / (1 + mean cost / 5). A ±5% range containing the result scores 50. A result 3 percentage points outside that range costs 11 and scores 31.25. The scale of 5 and penalty of 2 are judgement calls. Neither is fitted to stock returns. The score rewards precision and containment and should be compared within a metric. It is neither a probability nor a measure of personal integrity.

At least four distinct quarters are required for a directional classification. A mean signed error of at least +1% with at least two thirds of observations strictly above midpoint is classified as conservative guidance. A mean of −1% or lower with at least two thirds below is optimistic guidance. An absolute signed mean under 1% is low net bias, which can hide offsetting misses. Other patterns are mixed. Dispersion is the population standard deviation of selected signed errors in percentage points. These rules describe the company's forecasts during the selection. They cannot isolate the CEO's contribution or explain intent.

Each rolling observation combines four consecutive quarters ending at its label. Adjacent windows overlap by three quarters. The displayed change is the latest score less the previous score. The chart uses whole points for labels and unrounded scores for changes.

## Peer comparisons · 16 December 2026

Select the last four consecutive fiscal quarters in the reviewed ledger for each issuer's primary metric. The initial forecast and first reported result must link to consecutive releases. Dates in the cards refer to results publication. NVIDIA, CrowdStrike, Salesforce and Snowflake end this sample at fiscal Q3 2027, reported in calendar 2026. No forecast for an unreported quarter enters a rank.

Calculate scores using unrounded inputs. Higher quality and hit rate rank first. Lower mean absolute error or lower absolute signed bias rank first when selected. Equal underlying values share the same rank. Rounding can hide differences. The bars compare the magnitude of quarterly midpoint errors using a common scale within the selected pair. The labels retain the sign.

Bookings include Uber's Delivery activity. This is a forecast comparison, not a ride market-share measure. Amazon net sales enter the consolidated revenue group. Snowflake product revenue is narrower and remains unranked. Revenue peers span different sectors, fiscal calendars, currency exposures and levels of business volatility. No sector or acquisition adjustment has been applied.

The AMD range equals its published midpoint plus or minus USD 300 million. NVIDIA's four ranges use the contemporaneous midpoint plus or minus 2%. All figures use USD millions, including decimal conversions from USD thousands. Each company's CSV links both releases per observation. Short samples are sensitive to one miss. No attribution to an individual CEO is implied.

## Coverage extension · v2.1

The sample uses four consecutive reported outcomes per issuer with a 16 December 2026 research cutoff. The windows vary by issuer. Micron ends with its August 2026 fiscal year, for example. No calendar-quarter alignment is assumed.

The semiconductor sample adds Texas Instruments, NXP, Analog Devices, Marvell, Micron and Qualcomm. Marvell uses the midpoint plus or minus 5%, Analog Devices uses plus or minus $100 million, and Micron uses the reported tolerances of $300m, $400m, $750m and $1bn respectively. Qualcomm uses consolidated GAAP revenue, including $10,322m in fiscal Q4 2026, rather than adjusted revenue. NXP uses the reported low and high endpoints.

Cloudflare uses the release summary rounded to $0.1 million. Datadog, Pinterest and Reddit use consolidated revenue from the quarterly tables converted from thousands to USD millions. All additional ledgers are manually reviewed. Daily SEC processing is unchanged.

## Sector benchmarks and CEO terms · v2.2–2.3

Each peer gap equals the issuer's four-quarter quality score less the median score of other companies in the same sector and measure. This excludes the issuer. The comparison stays the same when sorting or filtering. One peer gives a direct comparison. With no peer there is no benchmark. Sector labels are research groupings, not formal GICS assignments. Amazon and Snowflake do not have comparable sector peers in this sample.

Leadership coverage is a manually reviewed snapshot through 16 December 2026. The dates and supporting documents are in [leadership.json](data/leadership.json). Dates retain year, month or day precision. The application rejects events inside an ambiguous start period. Each appointment applies from its effective date until the next recorded start. Terms cover the observation window and do not constitute complete company histories. Co-CEO service counts as CEO service and the table tracks the named executive. An interim appointment followed by a return starts a new term.

Each forecast records the CEO at issuance and at publication of the actual result. The count on a card uses the current term at issuance. All four observations still enter the company score. A management release does not establish individual authorship or personal responsibility. Recheck leadership evidence before extending the cutoff.
