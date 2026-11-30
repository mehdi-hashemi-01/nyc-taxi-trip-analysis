# Advanced NYC Taxi Trip Analysis (Stages 11–15)

Copy the archive contents directly into the existing repository root. Keep
`scripts/settings.py`, `scripts/utils.py`, and stages 01–10 unchanged.
The new scripts have no classes or command-line parameters. Dependencies
are the same as for stages 01–10 (pandas, NumPy, Matplotlib, Seaborn and SciPy).

## Run

The scripts depend on the existing `data/processed/04_time_features.csv.gz`
and, for stage 13, `reports/05_daily_demand.csv`. Run stages 04 and 05 first
if those files are missing. Each new stage runs independently once its
prerequisites are available.

```bash
python scripts/11_analyze_trip_anomalies.py
python scripts/12_analyze_robust_correlations.py
python scripts/13_analyze_demand_anomalies.py
python scripts/14_analyze_spatial_patterns.py
python scripts/15_analyze_operational_efficiency.py
```

## Outputs

All aggregate tables go to the existing `reports/` directory, and the ten
new PNG charts go directly to `assets/`. Row-level review data from stage 11
goes to `data/processed/`; do not commit these trip-level records.

| Stage | Main CSV reports | Figures |
| --- | --- | --- |
| 11 | anomaly_summary, anomaly_overview, anomaly_overlap, anomalies_by_vendor_id, anomalies_by_store_and_fwd_flag, duration_bands | anomaly_counts, duration_bands |
| 12 | robust_correlations, correlation_thresholds, duration_by_distance_band | robust_correlation_comparison, duration_by_distance_band |
| 13 | daily_anomaly_scores, flagged_dates, event_context, anomaly_overview, zero_record_hours (if step 05 coverage exists) | daily_demand_anomalies, demand_anomaly_scores |
| 14 | spatial_summary, grid_cells, top_cells, top_origin_destination_pairs | pickup_dropoff_density, pickup_dropoff_balance |
| 15 | efficiency_filter_counts, efficiency_population, efficiency_sensitivity, efficiency_by_hour, efficiency_by_weekday, efficiency_by_distance, efficiency_by_hour_distance | proxy_speed_by_hour, duration_by_hour_distance |

All filenames are prefixed by stage number.

## Interpretation

- **11:** Explicit operational review flags (shorter than 1 minute, longer
  than 180 minutes, longer than 24 hours, zero distance, outside the existing
  approximate NYC box, distance over 60 km, distance/time proxy over 120 km/h,
  passenger-count warnings). They overlap; they are not automatic errors.
- **12:** Compare Pearson, Spearman and log-transformed Pearson using the full
  retained population and alternative duration, distance and location filters.
  Compare each scenario with the same unfiltered reference. The combined
  population uses 1–180 minutes, positive distance through the full-population
  P99, and both endpoints inside the approximate box.
- **13:** Each day is compared against other interior dates with the same weekday.
  The target day itself is excluded from its reference. Robust scores use
  the median and median absolute deviation (MAD), with a threshold of 3.5.
  Fewer than five peers or MAD = 0 leaves the score unavailable. The event
  calendar includes the documented January 2016 blizzard and first-half 2016
  federal holidays; this is context, not causal attribution.
- **14:** Count pickup and dropoff grid cells and origin–destination pairs
  inside the existing approximate NYC box. Grid cells are 0.01° × 0.01°
  for the current settings. They are not official neighborhoods and do not
  represent actual road routes.
- **15:** Distance/time is a Haversine straight-line proxy, not actual vehicle
  speed or driver performance. The comparison population retains trips inside
  the approximate box, 1–180 minutes, positive distance, and a finite proxy at
  most 120 km/h. Filter counts and full-versus-restricted statistics are
  exported. Hour-distance comparisons reduce, but do not eliminate, trip-mix
  confounding. Cells with fewer than 50 trips are blank in the chart but
  retained in the CSV.

Stages 11–15 do not overwrite the main quality-retained dataset or the
existing README and final report. The thresholds are deliberately transparent,
illustrative analysis choices rather than established validity standards.
