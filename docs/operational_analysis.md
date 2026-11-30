# Operational and statistical analysis (Stages 16–20)

These scripts extend the existing NYC Taxi Trip Analysis project. Copy the
contents of this archive into the existing repository root. No earlier
script, README, configuration or processed dataset needs to be overwritten.

## Requirements

Keep the existing `requirements.txt` (pandas, NumPy, Matplotlib, Seaborn and
SciPy). The new scripts do not need classes, command-line arguments, model
training, or a new Python environment.

Each script uses `scripts/settings.py` from stages 02–10,
`scripts/advanced_utils.py` from stages 11–15, and the new
`scripts/operations_utils.py`. Run stage 04 first if
`data/processed/04_time_features.csv.gz` does not exist.

Run the scripts one at a time in PyCharm or from the repository root:

```bash
python scripts/16_analyze_trip_reliability.py
python scripts/17_analyze_origin_destination.py
python scripts/18_analyze_controlled_traffic_patterns.py
python scripts/19_test_statistical_hypotheses.py
python scripts/20_analyze_vendor_data_quality.py
```

All CSVs go straight into `reports/` and all figures into `assets/` as PNG
files. No new output subdirectories or row-level exports are created. The
existing processed dataset remains unchanged. Each stage can run independently
of the other four new scripts.

## Stage 16 — Trip duration reliability

Compare the full quality-retained population against the stage-15 comparison
population. The latter requires both endpoints inside the approximate NYC box,
recorded duration between 1 and 180 minutes (inclusive), a positive Haversine
distance, and a finite distance/time proxy no greater than 120 km/h. The proxy
is not measured speed. Use the same comparison population in stages 17–18
and the duration-related tests in stage 19.

Report P50, P90, P95, P90–P50 and P95–P50, as well as P95/P50 and the
buffer as a percentage of the median. These buffers describe the additional
recorded trip time between the historical median and upper percentiles.
They are not passenger waiting times, guaranteed arrival times or model
prediction intervals. Cells below 50 trips are retained in tables but omitted
from reliability plots.

Reports:
- `16_population.csv`
- `16_reliability_overall.csv`
- `16_reliability_by_hour.csv`
- `16_reliability_by_weekday.csv`
- `16_reliability_by_distance.csv`
- `16_reliability_by_hour_distance.csv`
- `16_reliability_by_weekday_hour.csv`
- `16_largest_reliability_buffers.csv`

Figures:
- `16_hourly_duration_reliability.png`
- `16_buffer_by_distance.png`
- `16_reliability_buffer_heatmap.png`

## Stage 17 — Origin and destination

Reuse the stage-14 grid and its cell ID numbering (0.01-degree grid for the
existing NYC box). Directional connections are defined by the origin and
destination cell, not a traced road route or official neighborhood.
The comparison population differs from stage 14 because stage 17
also applies the duration, distance and speed-proxy filters.
Rank routes with at least 50 trips, compare reverse directions, summarize
their duration percentiles and hourly activity, and visualize the most active
grid-cell connections. Same-cell trips are reported separately and are not
treated as a directional imbalance. Reverse counts include all comparable
trips even when the reverse route has fewer than 50 records.

Reports:
- `17_population.csv`
- `17_od_summary.csv`
- `17_supported_od_routes.csv`
- `17_top_od_routes.csv`
- `17_directional_balance.csv`
- `17_top_routes_by_hour.csv`
- `17_od_matrix.csv`
- `17_airport_analysis_status.csv`
- `17_airport_flows.csv`
- `17_airport_flows_by_hour.csv`

Figures:
- `17_top_od_routes.png`
- `17_od_hourly_heatmap.png`
- `17_od_matrix.png`
- `17_od_flow_map.png`
- `17_airport_flows.png` (optional)

### Optional airport flows based on TLC taxi zones

The core grid analysis runs without an external dataset. For the additional
JFK and LaGuardia analysis, obtain the official NYC TLC taxi zone shapefile
and save the ZIP file as `data/taxi_zones.zip` (do not extract it).

- Official data documentation: https://www.nyc.gov/site/tlc/about/tlc-trip-record-data.page
- Official shapefile download referenced by the TLC user guide:
  https://s3.amazonaws.com/nyc-tlc/misc/taxi_zones.zip
- Open Data geography: https://data.cityofnewyork.us/Transportation/NYC-Taxi-Zones/d3c5-ddgc

Install the optional geographic dependency only if running this section:

```bash
pip install geopandas
```

The airport code finds the named official airport taxi-zone polygons, converts
their declared CRS to WGS84, and performs a point-in-polygon join. Points exactly
on a polygon boundary are not classified as strictly within. The same
airport-to-airport trip can be counted once for each airport; the three
directions for a particular airport are mutually exclusive. Current zone
geometry may not perfectly reflect historical 2016 boundaries.
If the file or GeoPandas is absent, the stage still creates its core reports
and plots and writes an explicit skipped status plus empty airport tables.
A malformed shapefile raises an error rather than silently inventing airport
boundaries. The optional geographic analysis requires the actual shapefile
and is not part of the synthetic-data execution test.

## Stage 18 — Controlled traffic patterns

Compare trips starting in hours 04, 05 and 06 with those starting in hours
16, 17 and 18. Keep only the known vendor IDs 1 and 2. A stratum is a directed
origin–destination grid-cell pair, a distance band, the same weekday
(Monday through Sunday), and vendor ID. Keep strata with at least five trips
in each period. A stratum's shared weight is the smaller of its two counts.
Calculate the weighted average of each period's stratum medians using the same
weights. Also report raw pooled medians, overlap coverage, within-stratum
median distance, weighted percentage difference, and sensitivity to minimum
support of five, ten and twenty trips per period.

The raw pooled median and weighted stratum medians are different estimands;
the adjusted result applies to strata with overlap, not every trip. Small
overlap may limit generalizability. This procedure reduces measured trip-mix
differences but does not control exact road routes, weather, unmeasured
confounders or individual vehicles. It does not estimate a causal congestion
effect.

Reports:
- `18_population.csv`
- `18_controlled_comparison.csv`
- `18_matched_strata.csv`
- `18_controlled_by_distance_band_km.csv`
- `18_controlled_by_weekday.csv`
- `18_controlled_by_vendor_id.csv`
- `18_matching_sensitivity.csv`

Figures:
- `18_raw_vs_adjusted_duration.png`
- `18_controlled_difference_by_distance.png`

## Stage 19 — Statistical hypotheses

Four prespecified exploratory tests:

| Hypothesis | Test | Effect |
| --- | --- | --- |
| Early morning and afternoon duration distributions differ | Mann–Whitney U | Rank-biserial correlation (positive means afternoon tends to be longer) |
| Durations differ among seven weekdays | Kruskal–Wallis | Rank-based epsilon squared, H/(n−1) |
| Valid passenger counts 1–6 are associated with duration | Spearman rank correlation | Spearman rho |
| Any stage-11 flag is associated with vendor ID 1 vs 2 | Pearson chi-square, Fisher exact for sparse 2×2 tables | Cramer's V, plus vendor rate difference |

The fourth test uses all quality-retained trips from the known vendors.
The other tests use the stage-15 comparison population and applicable group
restrictions. Tests require at least five observations per group. Unavailable
or constant-input results are marked rather than interpreted as no effect.
Holm-adjusted p-values cover the four planned tests; the trip-level p-values
are nominal because repeated routes, dates and vehicles may create dependence.

For a separate stability check, compute each effect within complete observed
Monday–Sunday weeks. Bootstrap 2,000 resamples of the **weekly effect
summaries** with the existing random seed, with at least eight valid weeks.
Report a 95% percentile interval for the mean of equally weighted weekly
effects, not for the pooled trip-level effect. This preserves within-week
grouping but assumes weeks are approximately exchangeable and independent;
it is not a correction for every possible dependency.

Also compare the two periods' medians within each supported date and estimate
a mean daily median gap using complete supported weeks. The corresponding
weekly bootstrap interval is for this mean daily gap in minutes, not for
the difference of the two pooled medians. Weeks with missing support are
excluded from this estimate; date coverage alone does not establish full
hourly coverage. Neither this test nor the other four tests establish that
traffic, passengers or vendors cause the differences.

Reports:
- `19_hypothesis_tests.csv`
- `19_weekly_effects.csv`
- `19_weekly_effect_bootstrap.csv`
- `19_daily_paired_medians.csv`
- `19_weekly_paired_median_gaps.csv`
- `19_paired_median_gap_bootstrap.csv`

Figures:
- `19_effect_sizes_and_intervals.png`
- `19_daily_median_gap.png`

## Stage 20 — Vendor data quality

Use the same overlapping anomaly definitions as stage 11. Compare raw counts,
vendor-specific percentages, rates per 10,000 retained records, nominal
Wilson binomial intervals, rate differences in percentage points, vendor
2-to-1 rate ratios, and the distribution of long/short flags by month.
A ratio with a zero reference rate is unavailable, rather than zero.
Compare vendor/forwarding-flag combinations and related KPI sensitivity in
three populations: all retained records, the stage-15 comparison population,
and records with no stage-11 warning. The Wilson intervals are descriptive,
not cluster-robust; anomaly rates are not certified error rates.

If both the original `data/train.csv` (or `data/raw/train.csv`) and
`data/processed/03_excluded_trips.csv.gz` exist, link structural exclusions
back to raw vendors via source row. Validate retained IDs and vendor labels,
and check that the retained and excluded source rows form a non-overlapping
partition of the raw input. Export structural exclusion counts and duration
mismatch rates against each raw vendor denominator. If the files are absent
or inconsistent, write a status file and skip this optional part. Structural
reasons may overlap. The comparison concerns data providers, not individual
drivers, and differences in flagged records do not prove poor service.

Reports:
- `20_vendor_flag_rates.csv`
- `20_vendor_rate_comparison.csv`
- `20_vendor_forwarding_quality.csv`
- `20_vendor_quality_by_month.csv`
- `20_vendor_kpi_sensitivity.csv`
- `20_vendor_structural_exclusions.csv`
- `20_vendor_structural_reasons.csv`
- `20_structural_quality_status.csv`

Figures:
- `20_vendor_anomaly_rates.png`
- `20_vendor_long_trip_trends.png`
- `20_vendor_kpi_sensitivity.png`

## Verification

Successful end-to-end runs on synthetic data with approximately 18,000 and
85,000 trips, including repeated directional flows, anomalous durations,
a missing vendor and structural exclusions. No raw 1.46-million-trip dataset
was available for a new full execution. The figures and examples generated
during testing are not shipped or represented as actual NYC findings.
