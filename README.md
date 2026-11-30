<div align="center">

# NYC Taxi Trip Analysis

**Observed demand, travel times, and trip quality in New York City**

![Python](https://img.shields.io/badge/Python-3.11-3776AB?logo=python&logoColor=white)
![pandas](https://img.shields.io/badge/pandas-Data_Analysis-150458?logo=pandas&logoColor=white)
[![Dataset](https://img.shields.io/badge/Dataset-NYC_Taxi-F7C948)](https://www.kaggle.com/competitions/nyc-taxi-trip-duration/data)
![Records](https://img.shields.io/badge/Trips-1.46M-25665B)
![Status](https://img.shields.io/badge/Status-Analysis_complete-25665B)

[Overview](#overview) · [Dataset](#dataset) · [Key findings](#key-findings) · [Results](#results) · [Methodology](#methodology) · [Run locally](#run-locally)

</div>

## Overview

New York City's taxi activity changes throughout the day, across the week, and over the course of the year. This project examines those patterns using 1,458,644 recorded yellow taxi trips from January to June 2016.

The analysis starts with data quality checks and follows the trips through time-feature engineering, demand analysis, duration statistics, outlier investigation, and geospatial distance calculations. The aim is to understand when taxi activity is highest, how long trips typically take, and which recorded values deserve further scrutiny.

The repository uses numbered Python scripts, with the analysis tables and figures available for independent review. It focuses on descriptive analysis rather than the original Kaggle competition's prediction task.

> The results describe recorded trips in a historical sample, not total citywide demand, unserved requests, or fleet utilization.

## Business questions

| Question | Analysis |
|:--|:--|
| When are taxi trips most frequent? | Daily, hourly, monthly, and weekday activity |
| How long does a typical trip take? | Median duration, quartiles, and upper percentiles |
| When are trips longer or more variable? | Duration distributions by hour, weekday, and month |
| Which records need further investigation? | Data quality flags and outlier sensitivity |
| How closely are distance and duration related? | Haversine distance and Pearson/Spearman correlations |
| Does passenger count help explain trip characteristics? | Passenger-group summaries and pairwise correlations |

## Dataset

Source: [New York City Taxi Trip Duration — Kaggle](https://www.kaggle.com/competitions/nyc-taxi-trip-duration/data).

The dataset is a sampled, cleaned subset of 2016 NYC yellow taxi records originally published by the NYC Taxi and Limousine Commission. This project uses the competition's training file, `train.csv`, and does not use the test set.

| Dataset characteristic | Value |
|:--|--:|
| Training records | 1,458,644 |
| Original columns | 11 |
| First pickup | 2016-01-01 00:00:17 |
| Last pickup | 2016-06-30 23:59:39 |
| Calendar coverage | 182 days |
| Vendors | 2 |

| Field | Meaning |
|:--|:--|
| `id` | Unique trip identifier |
| `vendor_id` | Record provider code |
| `pickup_datetime`, `dropoff_datetime` | Recorded start and end timestamps |
| `passenger_count` | Driver-entered number of passengers |
| `pickup_longitude`, `pickup_latitude` | Starting coordinates |
| `dropoff_longitude`, `dropoff_latitude` | Ending coordinates |
| `store_and_fwd_flag` | Whether the record was stored before being forwarded |
| `trip_duration` | Recorded trip duration in seconds |

The raw dataset does not contain fares, road-network distances, traffic conditions, available vehicles, or rejected trip requests.

<!-- ANALYSIS_RESULTS_START -->
## Key findings

| Metric | Result |
|:--|--:|
| Quality-retained trips | 1,458,644 (100.00%) |
| Excluded by core quality checks | 0 |
| Average observed trips per calendar day | 8,014.5 |
| Busiest pickup hour | 18:00 (499.1 trips per interior day) |
| Busiest weekday | Friday (8,654.8 trips per interior day) |
| Median trip duration | 11.03 min |
| 95th-percentile trip duration | 35.07 min |
| IQR-flagged trips | 74,220 (5.09%) |
| Median straight-line distance | 2.09 km |
| Distance–duration Spearman correlation | 0.794 |

![Observed weekday-hour activity](assets/09_weekday_hour_heatmap.png)

![Duration sensitivity](assets/09_outlier_sensitivity.png)

[Read the complete operations report](reports/final_report.md).
<!-- ANALYSIS_RESULTS_END -->

## Results

### 1. Data quality

The initial inspection found no missing values, duplicate trip IDs, or exact duplicate rows. Every record passed the core checks for valid timestamps, positive duration, timestamp consistency, and geographic coordinate ranges.

| Quality check | Flagged records |
|:--|--:|
| Missing or duplicate IDs | 0 |
| Missing or malformed timestamps | 0 |
| Nonpositive reported or calculated duration | 0 |
| Reported duration inconsistent with elapsed time | 0 |
| Missing, malformed, or out-of-range coordinates | 0 |
| Outside the approximate NYC study-area box | 892 |
| Invalid passenger count | 60 |

All 1,458,644 trips were retained. The 952 records with warnings remain in the main analysis; passenger-specific analyses exclude records without a valid positive integer passenger count.

Passing a structural check is not the same as passing an operational plausibility check. Some positive durations are extraordinarily long, and some coordinates are geographically valid but implausible for ordinary NYC taxi trips. These observations are investigated separately rather than silently discarded.

Tables: [quality checks](reports/02_quality_summary.csv) · [preparation summary](reports/03_preparation_summary.csv)

### 2. Daily and monthly activity

![Daily observed taxi trips](assets/09_daily_observed_trips.png)

The sample contains trips on every day of the six-month period. Daily activity averages 8,015 trips, with a clear weekly cycle visible in the daily series.

| Month | Recorded trips | Mean trips per day | Median duration (min) | P95 duration (min) |
|:--|--:|--:|--:|--:|
| January | 229,707 | 7,410 | 10.50 | 32.72 |
| February | 238,300 | 8,217 | 10.59 | 32.32 |
| March | 256,189 | 8,264 | 10.88 | 33.82 |
| April | 251,645 | 8,388 | 11.25 | 35.28 |
| May | 248,487 | 8,016 | 11.48 | 37.98 |
| June | 234,316 | 7,811 | 11.58 | 38.38 |

March has the largest monthly total, but April has the highest daily average. Comparing only monthly totals would obscure that distinction.

#### The January drop

Two days stand out in the daily series: January 23, with just 1,648 trips, and January 24, with 3,383. All nine date-hour slots with no recorded trips occur on these two days.

The dates coincide with the January 2016 blizzard. NYC's [Emergency Executive Order No. 90](https://www.nyc.gov/assets/home/downloads/pdf/executive-orders/2016/eeo_90.pdf) closed streets and highways to most vehicle traffic from 2:30 p.m. on January 23. The restrictions were lifted at 7 a.m. the following morning under [Emergency Executive Order No. 91](https://www.nyc.gov/assets/home/downloads/pdf/executive-orders/2016/eeo_91.pdf).

The timing provides a credible explanation for the sharp decline in recorded activity. It also illustrates why an unusual observation should be investigated before being treated as a data error. The trip records alone cannot establish how much of the decline was caused by the storm or the travel restrictions.

Tables: [daily activity](reports/05_daily_demand.csv) · [coverage summary](reports/05_coverage_summary.csv) · [date-hour coverage](reports/05_date_hour_coverage.csv)

### 3. Hourly and weekday patterns

![Observed taxi activity by pickup hour](assets/09_hourly_activity.png)

Average hourly activity reaches 499.1 trips at 18:00 and 497.2 at 19:00, compared with only 82.1 at 05:00. The evening peak is about six times the early-morning low. Across the complete sample, 34.7% of trips begin between 17:00 and 22:59.

The weekday-hour heatmap above shows that the busiest hours change throughout the week.

| Weekday | Mean trips per interior day | Peak pickup hour |
|:--|--:|--:|
| Monday | 7,208 | 18:00 |
| Tuesday | 7,798 | 18:00 |
| Wednesday | 8,082 | 19:00 |
| Thursday | 8,439 | 21:00 |
| Friday | 8,655 | 19:00 |
| Saturday | 8,495 | 23:00 |
| Sunday | 7,514 | 00:00 |

Friday has roughly 20% more recorded trips per day than Monday. Activity also extends later into the night toward the weekend: Saturday's busiest pickup hour is 23:00, while Sunday's is midnight.

These patterns suggest that weekday-specific staffing schedules are worth evaluating. The recorded counts are a useful starting point, though actual fleet allocation would also require information on vehicle supply and unmet requests.

Tables: [hourly activity](reports/05_hourly_demand.csv) · [weekday activity](reports/05_weekday_demand.csv) · [weekday-hour activity](reports/05_weekday_hour_demand.csv)

### 4. Trip duration

![Trip duration distribution](assets/09_duration_distribution.png)

The duration distribution is strongly right-skewed. The median is 11.03 minutes, whereas the mean is almost 16 minutes. The histogram displays durations up to P99 for readability; the statistics below include the full quality-retained population.

| Statistic | Duration (minutes) |
|:--|--:|
| Mean | 15.99 |
| Median | 11.03 |
| Standard deviation | 87.29 |
| 25th percentile (P25) | 6.62 |
| 75th percentile (P75) | 17.92 |
| Interquartile range (IQR) | 11.30 |
| 90th percentile (P90) | 27.23 |
| 95th percentile (P95) | 35.07 |
| 99th percentile (P99) | 57.33 |
| Maximum | 58,771.37 |

Half of the recorded trips last between 6.62 and 17.92 minutes, and approximately 95% last no more than 35.07 minutes. The longest recorded duration is roughly 40.8 days, which is not plausible as an ordinary taxi journey.

The mean and standard deviation are sensitive to extreme observations. The median and upper percentiles provide a clearer account of typical trips and the long-duration tail.

![Typical duration by weekday](assets/09_duration_by_weekday.png)

Thursday has the longest median trip duration (11.82 minutes), compared with 10.03 minutes on Sunday. The 95th percentile is also higher on weekdays, reaching 38.02 minutes on Thursday.

The monthly results show a gradual increase in typical duration: the median rises from 10.50 minutes in January to 11.58 in June, an increase of 10.3%. Over the same period, P95 increases by 17.3%. Longer trips therefore show a more pronounced change than the median. The pattern may reflect changes in trip distances, routes, traffic, weather, or the composition of recorded trips; the available data do not isolate those effects.

Peak activity and peak duration do not occur at exactly the same time. The busiest pickup hour is 18:00, while the 95th percentile of duration is highest for trips beginning at 16:00 (48.07 minutes).

Tables: [overall duration](reports/06_duration_overall.csv) · [hourly duration](reports/06_duration_by_hour.csv) · [weekday duration](reports/06_duration_by_weekday.csv) · [monthly duration](reports/06_duration_by_year_month.csv)

### 5. Outlier sensitivity

The 1.5 × IQR rule identifies 74,220 trips (5.09% of the sample) above its upper threshold of 34.87 minutes. No trips fall below its lower threshold. That is a statistical classification, not evidence that every journey lasting more than 34.87 minutes is incorrect.

| Population | Excluded trips | Excluded share | Mean (min) | Median (min) | Std. dev. (min) |
|:--|--:|--:|--:|--:|--:|
| All retained trips | 0 | 0.00% | 15.99 | 11.03 | 87.29 |
| Without IQR flags | 74,220 | 5.09% | 12.20 | 10.53 | 7.47 |
| Between P01 and P99 | 29,106 | 2.00% | 13.59 | 11.03 | 9.55 |
| Between 1 and 180 minutes | 10,707 | 0.73% | 14.03 | 11.08 | 10.96 |

Excluding the IQR-flagged trips reduces the mean by 23.7%, but changes the median by only half a minute. Restricting duration to the illustrative 1–180 minute interval removes less than 1% of the data and reduces the standard deviation from 87.29 to 10.96 minutes.

The disproportionate change in the mean and standard deviation is a strong reason to report robust duration statistics. The original population remains unchanged, and the filtered scenarios are used only to test the sensitivity of the results.

Tables: [IQR and percentile thresholds](reports/07_outlier_thresholds.csv) · [sensitivity comparisons](reports/07_duration_sensitivity.csv)

### 6. Distance and duration

![Straight-line distance versus trip duration](assets/09_distance_vs_duration.png)

Distances are calculated from the pickup and dropoff coordinates using the Haversine formula. They measure the great-circle separation between the two points, not the distance traveled along roads.

| Distance statistic | Value |
|:--|--:|
| Mean straight-line distance | 3.44 km |
| Median straight-line distance | 2.09 km |
| 99th percentile | 20.79 km |
| Maximum | 1,240.91 km |
| Trips with zero straight-line distance | 5,897 |

The maximum distance warrants investigation. A zero straight-line distance also deserves attention, although a trip can return to its starting coordinates or have imprecise recorded locations.

The relationship between distance and duration is especially interesting:

| Variable pair | Pearson | Spearman |
|:--|--:|--:|
| Distance and duration | 0.0948 | 0.7941 |
| Distance and passenger count | 0.0103 | 0.0177 |
| Duration and passenger count | 0.0085 | 0.0262 |

Pearson suggests a weak linear association between distance and duration, while Spearman shows a strong positive rank association. The large difference is consistent with the influence of unusual values and possible nonlinearity: longer distances generally correspond to longer durations, but extreme observations can distort the Pearson coefficient.

Restricting both endpoints to the approximate NYC bounding box changes Pearson from 0.0948 to 0.1028, with little change in Spearman (0.7938). Geographic restriction alone does not resolve the discrepancy. Duration-filtered correlations would be needed to quantify the influence of extreme trip times.

The scatter plot uses a fixed random sample of 30,000 records, with 29,475 points shown after visual clipping at the sample's 99th percentiles. Correlations are calculated on the full stated populations, not the plotted subset.

Tables: [distance summary](reports/08_distance_summary.csv) · [correlations](reports/08_correlations.csv)

### 7. Passenger groups

![Passenger groups and median duration](assets/09_passenger_groups.png)

| Reported passengers | Trips | Share of valid passenger records | Median duration (min) |
|:--|--:|--:|--:|
| 1 | 1,033,540 | 70.86% | 10.90 |
| 2 | 210,318 | 14.42% | 11.48 |
| 3 | 59,896 | 4.11% | 11.47 |
| 4 | 28,404 | 1.95% | 11.63 |
| 5 | 78,088 | 5.35% | 11.17 |
| 6 | 48,333 | 3.31% | 11.03 |
| 7+ | 5 | <0.01% | 0.42 |

Solo passengers account for 70.9% of trips with valid passenger information, and one- or two-passenger trips together account for 85.3%.

Median durations for groups of one to six passengers are close to one another, which agrees with the near-zero passenger-count correlations. The seven-or-more group contains only five records, so its very short median duration should not be interpreted as a general pattern.

Table: [passenger group statistics](reports/08_passenger_groups.csv)

## Operational conclusions

- **Activity varies by time of day and weekday.** Evening pickup hours, particularly toward the end of the working week, are the strongest candidates for a capacity review. Weekend peaks occur later at night.
- **A typical trip lasts about eleven minutes.** Median duration and P90/P95 are more informative for service monitoring than the mean alone, especially when extremely long records remain in the data.
- **Unusual activity can reflect real events.** The January blizzard provides a documented example of an external disruption coinciding with a sharp decline in recorded taxi activity.
- **Outliers and suspect records require separate treatment.** The effect of filtering on mean duration is substantial, but statistical outliers should not automatically be treated as invalid transactions.
- **Distance matters more than passenger count.** Distance has a strong rank association with duration, while passenger count shows almost no linear or rank association with distance or duration.

## Methodology

The analysis uses the following conventions:

- Core quality rules check unique IDs, timestamp parsing, positive durations, agreement between recorded and calculated duration within one second, and geographic coordinate ranges.
- The approximate NYC-area bounding box and passenger-count validity are warning flags rather than hard exclusion rules. Passenger-specific analysis uses valid positive integer counts only.
- Pickup timestamps are treated as local clock values without an explicit timezone offset. Date-hour coverage includes 24 clock-hour bins per calendar day.
- The first and last dates are excluded from normalized hourly and weekday averages as a precaution against partial boundary periods. Interior dates with zero records remain in the calendar denominator.
- Duration is converted from seconds to minutes. IQR, percentile-based and illustrative time-range filters are sensitivity analyses, not permanent cleaning rules.
- Straight-line distance is calculated with the Haversine formula. Pearson and Spearman correlations use complete variable pairs in each stated population.
- Large intermediate datasets are stored as compressed CSV files, and figures are exported as PNG files.

Neither high trip counts nor long recorded durations directly establish unmet demand, congestion, driver productivity, or fleet utilization. Such conclusions would require additional operational data, including vehicle availability, actual route distances, traffic conditions, and service requests that did not become recorded trips.

## Analysis workflow

All stages have been implemented and executed on the training dataset.

| Stage | Script | Purpose |
|:--|:--|:--|
| 01 | [`01_inspect_data.py`](scripts/01_inspect_data.py) | Schema, missing values, duplicates, and numeric ranges |
| 02 | [`02_check_data_quality.py`](scripts/02_check_data_quality.py) | Timestamp, duration, ID, and coordinate checks |
| 03 | [`03_prepare_trips.py`](scripts/03_prepare_trips.py) | Retained records, exclusions, and quality flags |
| 04 | [`04_build_time_features.py`](scripts/04_build_time_features.py) | Date, hour, weekday, and duration features |
| 05 | [`05_analyze_observed_demand.py`](scripts/05_analyze_observed_demand.py) | Observed activity and calendar coverage |
| 06 | [`06_summarize_durations.py`](scripts/06_summarize_durations.py) | Overall and grouped duration statistics |
| 07 | [`07_investigate_outliers.py`](scripts/07_investigate_outliers.py) | Quantile and IQR flags, sensitivity comparisons |
| 08 | [`08_explore_trip_relationships.py`](scripts/08_explore_trip_relationships.py) | Haversine distance, correlations, passenger groups |
| 09 | [`09_plot_operations_patterns.py`](scripts/09_plot_operations_patterns.py) | Eight analytical figures |
| 10 | [`10_generate_report.py`](scripts/10_generate_report.py) | Operations report and summary metrics |

## Run locally

Download the competition training data and extract `train.csv` into `data/raw/`. The numbered analysis scripts also support `data/train.csv`. Kaggle may require sign-in and acceptance of its competition rules.

Install the dependencies using Python 3.11:

```bash
python -m pip install -r requirements.txt
```

Run the scripts in order from the repository root:

```bash
python scripts/01_inspect_data.py
python scripts/02_check_data_quality.py
python scripts/03_prepare_trips.py
python scripts/04_build_time_features.py
python scripts/05_analyze_observed_demand.py
python scripts/06_summarize_durations.py
python scripts/07_investigate_outliers.py
python scripts/08_explore_trip_relationships.py
python scripts/09_plot_operations_patterns.py
python scripts/10_generate_report.py
```

Each script can also be run directly from an IDE. Paths are resolved relative to the repository, so the working directory does not need to be set manually.

Source data and large row-level intermediate files are excluded from Git. The small analysis tables, figures, and report remain available for review.

## Repository structure

```text
nyc-taxi-trip-analysis/
├── assets/                   # Generated analysis figures (PNG)
├── data/
│   ├── raw/                  # Downloaded training data
│   └── processed/            # Compressed intermediate data
├── docs/                     # Project documentation and learning notes
├── reports/
│   ├── tables/               # Initial data inspection tables
│   ├── 02_*.csv ... 08_*.csv  # Aggregate analysis outputs
│   └── final_report.md
├── scripts/                  # Numbered analysis scripts and helpers
├── requirements.txt
├── .gitignore
└── README.md
```

The complete narrative report is available in [reports/final_report.md](reports/final_report.md).
