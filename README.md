<div align="center">

# NYC Taxi Trip Analysis

**Observed demand, travel times, and trip quality in New York City**

![Python](https://img.shields.io/badge/Python-3.11-3776AB?logo=python&logoColor=white)
![pandas](https://img.shields.io/badge/pandas-Data_Analysis-150458?logo=pandas&logoColor=white)
[![Dataset](https://img.shields.io/badge/Dataset-NYC_Taxi-F7C948)](https://www.kaggle.com/competitions/nyc-taxi-trip-duration/data)
![Progress](https://img.shields.io/badge/Status-Initial_setup-25665B)

[Overview](#overview) · [Business questions](#business-questions) · [Dataset](#dataset) · [Run locally](#run-locally) · [Analysis roadmap](#analysis-roadmap) · [Results](#results)

</div>

## Overview

An urban transport operations team wants to understand when recorded trips are busiest, how travel times vary, and which records need further investigation. This project works through those questions using simple, numbered Python scripts.

The analysis will combine data quality checks, time features, descriptive statistics, and charts. Each stage produces reviewable outputs before the next stage is implemented. The code uses pandas and NumPy without custom classes or an object-oriented application structure.

> Recorded trips measure observed activity in a sampled dataset. They do not measure all city demand, unmet requests, or fleet utilization.

## Business questions

| Question | Planned evidence | Operational use |
|:--|:--|:--|
| Which hours and weekdays have the most recorded trips? | Counts and average counts per observed calendar day | Identify activity patterns for further capacity planning |
| What is a typical trip duration? | Median, mean, standard deviation, IQR, and percentiles | Describe typical trips and variability |
| How does duration change over time? | Hourly and weekday summaries with group sizes | Investigate slower periods |
| Which records need review? | Missingness, duplicate IDs, timestamp and coordinate checks | Document reliable analysis populations |
| How do distance and duration relate? | Straight-line distance and duration summaries | Explore travel patterns with a clearly labeled distance proxy |

## Dataset

Source: [NYC Taxi Trip Duration on Kaggle](https://www.kaggle.com/competitions/nyc-taxi-trip-duration/data).

The competition uses a sampled, cleaned subset of 2016 NYC yellow taxi records originally published by the NYC Taxi and Limousine Commission. Kaggle lists 1,458,644 training records and 625,134 test records. These are source specifications, not results verified by this repository.

Use **train.csv** for this analysis. The competition test set has no target trip duration and is unnecessary here. The original competition concerns prediction; this project focuses on descriptive operations analysis.

| Field | Meaning |
|:--|:--|
| `id` | Trip identifier |
| `vendor_id` | Record provider code; treat as a category |
| `pickup_datetime` | Start timestamp |
| `dropoff_datetime` | End timestamp |
| `passenger_count` | Driver-entered passenger count |
| `pickup_longitude`, `pickup_latitude` | Starting coordinates |
| `dropoff_longitude`, `dropoff_latitude` | Ending coordinates |
| `store_and_fwd_flag` | Whether the record was stored before being forwarded |
| `trip_duration` | Recorded duration in seconds |

The local file's row count, date coverage, and quality will be verified during analysis. Do not interpret the flag as a cancellation or a trip outcome. No fare, road distance, vehicle availability, or rejected-request data is supplied for this analysis.

## Run locally

Use Python 3.11 and run these commands from the repository root:

```bash
python -m pip install -r requirements.txt
python scripts/01_inspect_data.py
```

Before running, download the files from Kaggle and extract `train.csv` into `data/raw/`. Kaggle may require sign-in and acceptance of its competition rules. Raw data is excluded from Git and is not included in this repository.

The script resolves paths relative to its own location, so it also works from an IDE using the same Python environment.

## Current stage

**Implemented:** repository structure, documentation, and `scripts/01_inspect_data.py`.

**Pending:** execution on the real dataset and review of the inspection outputs. No real-data analysis results have been produced yet.

The inspection script leaves the input untouched and writes these files to `reports/tables/`:

| Output | Purpose |
|:--|:--|
| `01_dataset_summary.csv` | Row and column counts, exact duplicates, repeated non-null IDs, and missing IDs |
| `01_schema_check.csv` | Presence of expected columns |
| `01_column_profile.csv` | Data types, missing counts and percentages, and distinct values |
| `01_numeric_summary.csv` | Numeric summaries and percentiles, when numeric columns exist |
| `01_preview.csv` | First ten records for inspection |

Duplicate counts report occurrences after the first. Missing IDs are counted separately. Numeric summaries include provider codes and coordinates for inspection; their averages should not automatically be treated as business metrics.

## Analysis roadmap

Only stage 01 is implemented. Later script names below are planned and will be added after reviewing the preceding stage.

| Stage | Planned script | Concepts to learn | Review before continuing |
|:--|:--|:--|:--|
| 01 | `01_inspect_data.py` | `read_csv`, `shape`, `dtypes`, `isna`, `duplicated`, `describe` | Schema, missingness, duplicates, numeric ranges |
| 02 | `02_check_data_quality.py` | `to_datetime`, `errors="coerce"`, boolean masks | Missing vs malformed timestamps, nonpositive duration, coordinate ranges, duration consistency |
| 03 | `03_prepare_trips.py` | Filtering, quality flags, export | Retained/excluded counts and explicit reasons |
| 04 | `04_build_time_features.py` | `.dt`, weekday ordering, unit conversion | Year, month, date, weekday, hour, duration in minutes |
| 05 | `05_analyze_observed_demand.py` | `groupby`, `size`, `reindex`, daily normalization | Daily/hourly counts and coverage gaps |
| 06 | `06_summarize_durations.py` | Mean, median, standard deviation, percentiles, IQR | Overall and grouped duration summaries |
| 07 | `07_investigate_outliers.py` | Quantiles, IQR flags, sensitivity comparisons | Raw versus filtered summaries and exclusion impact |
| 08 | `08_explore_trip_relationships.py` | NumPy radians and trigonometry, correlations | Straight-line distance, duration, passenger groups |
| 09 | `09_plot_operations_patterns.py` | Matplotlib, Seaborn, axes, units, export | Charts with populations and readable labels |
| 10 | Final report and README update | Evidence-based writing and limitations | Findings, proposed actions, and remaining questions |

## Analysis decisions

- Preserve raw files. Review flags before deciding which records to exclude.
- Use separate eligibility rules for trip counts and duration/distance statistics. A duration outlier does not automatically invalidate a pickup count.
- Check that elapsed time agrees with `trip_duration`; inspect mismatches before choosing a duration source.
- Keep timestamp timezone assumptions explicit. Do not silently interpret naive source timestamps as UTC; examine any daylight-saving ambiguity before elapsed-time decisions.
- Check coordinate validity separately from a chosen study-area boundary. Trips outside a bounding box are not automatically corrupt.
- Treat extreme positive durations as candidates for review, not automatic errors. Compare results before and after any documented filter.
- Compare weekdays using observed calendar exposure. Distinguish dates with no recorded trips from confirmed complete data coverage, and flag partial boundary periods.
- Haversine distance is a straight-line proxy, not road distance. Distance divided by time is a proxy, not measured driving speed.
- Correlation does not establish causation. Congestion, route, weather, and sample composition can affect duration.

## Results

Pending real-data execution. Add verified findings, tables, and charts here as stages are completed. No peak hour, average duration, or operational improvement is claimed yet.

Charts will be saved under `assets/figures/<script_name>/` and linked here when generated.

## Repository structure

| Path | Contents |
|:--|:--|
| `data/raw/` | Original downloaded data; ignored by Git |
| `data/processed/` | Generated intermediate tables; ignored by Git |
| `scripts/` | Numbered procedural Python scripts |
| `reports/tables/` | Small reviewable analysis outputs |
| `assets/figures/` | Charts grouped by generating script |
| `docs/learning-guide-fa.md` | Persian learning notes and stage checklist |
| `requirements.txt` | Python dependencies |

## Next step

Run stage 01 on `train.csv`, review its five output tables, and then implement timestamp and record-validity checks. Cleaning rules will be chosen from the observed results.

<!-- ANALYSIS_RESULTS_START -->
## Key findings

Generated from the actual numbered analysis outputs.

| Metric | Result |
|---|---:|
| Training rows | 1,458,644 |
| Quality-retained trips | 1,458,644 (100.00%) |
| Excluded rows | 0 |
| Median duration | 11.03 min |
| P95 duration | 35.07 min |
| IQR-flagged trips | 74,220 |
| Median straight-line distance | 2.09 km |

The highest hourly average is at 18:00, with 499.1 observed trips per interior calendar date. Friday has the highest average observed count per interior calendar date (8,654.8 trips).

> These are observed patterns in the quality-retained historical training sample,
> not estimates of total NYC taxi demand.

![Observed weekday-hour activity](assets/09_weekday_hour_heatmap.png)

![Duration sensitivity](assets/09_outlier_sensitivity.png)

[Read the complete operations report](reports/final_report.md).
<!-- ANALYSIS_RESULTS_END -->
