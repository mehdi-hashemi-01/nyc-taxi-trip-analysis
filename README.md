<div align="center">

# NYC Taxi Trip Analysis

**Observed demand, travel times, and trip quality in New York City**

![Python](https://img.shields.io/badge/Python-3.11-3776AB?logo=python&logoColor=white)
![pandas](https://img.shields.io/badge/pandas-Data_Analysis-150458?logo=pandas&logoColor=white)
[![Dataset](https://img.shields.io/badge/Dataset-NYC_Taxi-F7C948)](https://www.kaggle.com/competitions/nyc-taxi-trip-duration/data)
![Records](https://img.shields.io/badge/Trips-1.46M-25665B)
![Stages](https://img.shields.io/badge/Analysis-20_stages-25665B)
![Figures](https://img.shields.io/badge/Figures-32-25665B)

[Overview](#overview) · [Dataset](#dataset) · [Key findings](#key-findings) · [Results](#results) · [Methodology](#methodology) · [Run locally](#run-locally)

</div>

## Overview

New York City's taxi activity changes throughout the day, across the week, and over the course of the year. This project examines those patterns using 1,458,644 recorded yellow taxi trips from January to June 2016.

The analysis starts with data quality checks, time features, observed demand, and duration distributions. It then examines unusual records, correlation sensitivity, spatial trip patterns, travel-time reliability, and comparisons between similar journeys. Statistical tests and a provider-level quality review help distinguish recurring patterns from results that are sensitive to the choice of population or summary statistic.

The repository uses numbered Python scripts, with the analysis tables and figures available for independent review. Its focus is exploratory and operational analysis rather than the original Kaggle competition's prediction task.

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
| Do extreme durations distort the observed relationship between distance and time? | Correlation sensitivity across alternative populations |
| Where is recorded activity concentrated? | Pickup and dropoff grids, origin–destination patterns |
| How does travel time vary for trips of similar length? | Hourly comparisons within distance bands |
| How variable is travel time within a comparable group? | P50, P90, P95 and travel-time buffers |
| Which directional connections carry the most recorded trips? | Supported origin–destination pairs and hourly profiles |
| Does the afternoon duration gap remain after controlling measured trip characteristics? | Matched strata and overlap sensitivity |
| Which differences matter beyond statistical significance? | Effect sizes, Holm adjustment and weekly bootstrap |
| How does record quality affect comparisons between vendors? | Flag rates, forwarding patterns and KPI sensitivity |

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
| Trips with operational review flags | 15,671 (1.07%) |
| Pearson after restricting duration to 1–180 min | 0.705 (original: 0.095) |
| Unusual scored days | 8 of 180 |
| Top 10 pickup cells | 43.49% of spatial trips |
| Comparable trips for operational analysis | 1,442,989 (98.93%) |
| Highest hourly duration P95 (comparison population) | 47.50 min at 16:00 |
| Trips on the 2,721 supported OD connections | 89.27% of comparable trips |
| Matched afternoon–morning duration gap | +5.82 min (+90.48%) |
| Dates with higher afternoon median duration | 171 of 182 |
| Reduction in vendor mean-duration gap after removing flagged trips | 95.61% |

![Observed weekday-hour activity](assets/09_weekday_hour_heatmap.png)

![Duration sensitivity](assets/09_outlier_sensitivity.png)

[Baseline operations report (stages 01–10)](reports/final_report.md).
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

Restricting both endpoints to the approximate NYC bounding box changes Pearson from 0.0948 to 0.1028, with little change in Spearman (0.7938). Geographic restriction alone does not resolve the discrepancy. [Section 9](#9-robust-correlations) examines this further using alternative duration and distance filters.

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

### 8. Trip anomalies

![Trip anomaly flags](assets/11_anomaly_counts.png)

The initial quality checks retained every trip, but the additional review flags identify 15,671 records (1.07%) with at least one unusual characteristic. Of these, 1,997 carry multiple flags.

| Review flag | Trips | Share of all trips |
|:--|--:|--:|
| Duration under 1 minute | 8,595 | 0.589% |
| Zero straight-line distance | 5,897 | 0.404% |
| Duration over 180 minutes | 2,112 | 0.145% |
| Outside the approximate NYC box | 892 | 0.061% |
| Distance/time proxy over 120 km/h | 136 | 0.0093% |
| Straight-line distance over 60 km | 62 | 0.0043% |
| Invalid passenger count | 60 | 0.0041% |
| Reported passenger count over 6 | 5 | 0.00034% |
| Duration over 24 hours | 4 | 0.00027% |

The flags overlap. For example, 1,675 trips have both a duration under one minute and zero straight-line distance. Of the 136 trips with a distance/time proxy above 120 km/h, 96 also last less than one minute. These combinations deserve closer inspection, but the flags do not establish that the trips are invalid.

Most journeys fall into a much narrower duration range: 77.1% last at least five but fewer than 30 minutes, and 91.6% last at least one but fewer than 30 minutes.

<details>
<summary>Duration bands, including the extreme tail</summary>

![Trip counts by duration band](assets/11_duration_bands.png)

</details>

#### Differences between record providers

| Metric | Vendor 1 | Vendor 2 |
|:--|--:|--:|
| Total trips | 678,342 | 780,302 |
| Trips under 1 minute | 5,095 | 3,500 |
| Trips over 180 minutes | 21 | 2,091 |
| Share over 180 minutes | 0.0031% | 0.2680% |
| Trips over 24 hours | 4 | 0 |

Vendor 2 accounts for 53.5% of the dataset but records 99.0% of trips lasting more than three hours. Its rate of such trips is about 86.6 times that of Vendor 1. Conversely, all four trips lasting more than 24 hours belong to Vendor 1.

The pattern suggests that the duration extremes deserve a provider-specific review rather than a single explanation for the entire dataset. It does not establish a difference in overall provider quality.

The store-and-forward flag shows another difference: 1.69% of records marked `Y` have durations under one minute, compared with 0.58% of those marked `N`. The `Y` group contains only 8,045 records, and the association does not show that delayed forwarding causes the anomalies.

Tables: [anomaly summary](reports/11_anomaly_summary.csv) · [flag overlap](reports/11_anomaly_overlap.csv) · [provider comparison](reports/11_anomalies_by_vendor_id.csv) · [store-and-forward comparison](reports/11_anomalies_by_store_and_fwd_flag.csv) · [duration bands](reports/11_duration_bands.csv)

### 9. Robust correlations

![Distance–duration correlations under alternative filters](assets/12_robust_correlation_comparison.png)

The discrepancy between Pearson and Spearman in the original analysis becomes much clearer when the duration and distance filters are applied separately.

| Population | Trips | Excluded | Pearson | Spearman | Log Pearson |
|:--|--:|--:|--:|--:|--:|
| All retained trips | 1,458,644 | 0.00% | 0.095 | 0.794 | 0.764 |
| Inside NYC box | 1,457,752 | 0.06% | 0.103 | 0.794 | 0.764 |
| Duration 1–180 min | 1,447,937 | 0.73% | 0.705 | 0.793 | 0.786 |
| Duration P01–P99 | 1,429,538 | 2.00% | 0.680 | 0.786 | 0.775 |
| Within IQR fences | 1,384,424 | 5.09% | 0.601 | 0.772 | 0.748 |
| Positive distance through P99 | 1,438,160 | 1.40% | 0.095 | 0.791 | 0.757 |
| Combined filters | 1,429,028 | 2.03% | 0.752 | 0.790 | 0.781 |

Restricting duration to 1–180 minutes excludes just 10,707 records and raises Pearson from 0.095 to 0.705. Spearman changes by less than 0.002. By comparison, the distance-only filter has almost no effect on Pearson. Both findings point to extreme recorded durations as the main influence on the weak original linear association. The duration filter removes both very short and very long trips, so it does not isolate their individual contributions.

The IQR filter removes more observations and produces a lower Pearson coefficient than the 1–180 minute interval. More aggressive filtering is therefore not necessarily more informative. Correlation with log-transformed variables is also much less affected by the original extremes.

![Duration within distance bands](assets/12_duration_by_distance_band.png)

Within the combined population, median duration increases consistently with straight-line distance.

| Distance band (km) | Trips | Median duration (min) | P90 duration (min) |
|:--|--:|--:|--:|
| 0–<1 | 232,792 | 4.55 | 9.63 |
| 1–<2 | 450,624 | 7.93 | 14.65 |
| 2–<5 | 498,114 | 13.58 | 23.35 |
| 5–<10 | 173,223 | 22.13 | 35.80 |
| 10–<20 | 65,034 | 31.90 | 52.77 |
| 20+ | 9,241 | 44.12 | 69.82 |

The combined filters retain 97.97% of the original population and restrict straight-line distance to its original 99th percentile (20.79 km). These results describe that comparison population; they do not justify optimizing cleaning rules simply to increase a correlation coefficient.

Tables: [correlation sensitivity](reports/12_robust_correlations.csv) · [thresholds](reports/12_correlation_thresholds.csv) · [distance bands](reports/12_duration_by_distance_band.csv)

### 10. Unusual daily activity

![Unusual daily taxi activity](assets/13_daily_demand_anomalies.png)

A daily count is evaluated relative to the median of the other interior dates with the same weekday. This accounts for recurring weekly activity patterns. The robust z-score uses the median absolute deviation (MAD):

`robust z = (observed count − same-weekday median) / (1.4826 × MAD)`

Of 180 scored dates, eight have an absolute score above 3.5: six unusually low and two unusually high. The first and last dates are excluded from scoring.

| Date | Observed trips | Reference median | Difference | Robust z |
|:--|--:|--:|--:|--:|
| Jan 23 | 1,648 | 8,922 | −81.53% | −13.52 |
| May 30 | 5,570 | 7,276 | −23.45% | −8.85 |
| Jan 24 | 3,383 | 7,745 | −56.32% | −8.68 |
| Jan 25 | 6,084 | 7,276 | −16.38% | −6.18 |
| Jan 2 | 6,512 | 8,922 | −27.01% | −4.48 |
| Mar 14 | 8,091 | 7,248 | +11.63% | +3.87 |
| May 16 | 8,077 | 7,248 | +11.44% | +3.80 |
| May 28 | 7,004 | 8,922 | −21.50% | −3.56 |

January 23 is the most extreme departure from its usual weekday pattern. It coincides with the documented blizzard and travel restrictions described in Section 2; January 24 is also unusually quiet. The May 30 decline coincides with [Memorial Day, a federal holiday in 2016](https://www.opm.gov/policy-data-oversight/pay-leave/federal-holidays/).

Not every holiday produces an anomalous count: January 18 and February 15 fall inside their weekday reference ranges. The other flagged dates remain unexplained by the available reference calendar. These event matches are context rather than proof of a causal effect.

<details>
<summary>Daily robust z-scores and detection thresholds</summary>

![Robust daily anomaly scores](assets/13_demand_anomaly_scores.png)

</details>

This is a retrospective detector using the six-month sample, not a real-time forecasting model. In a live monitoring system, reference statistics would need to be calculated from earlier observations only.

Tables: [daily anomaly scores](reports/13_daily_anomaly_scores.csv) · [flagged dates](reports/13_flagged_dates.csv) · [documented events](reports/13_event_context.csv) · [zero-record hours](reports/13_zero_record_hours.csv)

### 11. Spatial patterns

![Pickup and dropoff density](assets/14_pickup_dropoff_density.png)

The spatial analysis uses a grid of 0.01° of longitude by 0.01° of latitude within the approximate NYC study area. Both endpoints must lie inside the box. The maps use the same logarithmic color scale so that their concentration patterns can be compared.

| Metric | Result |
|:--|--:|
| Trips in the spatial population | 1,457,752 |
| Total grid cells | 3,250 |
| Active pickup cells | 878 |
| Active dropoff cells | 1,454 |
| Trips within the same cell | 72,105 |
| Share of pickups from the top 10 cells | 43.49% |
| Share of dropoffs in the top 10 cells | 38.61% |

Pickup activity is more concentrated than dropoff activity, particularly along the central Manhattan corridor. The ten busiest pickup cells account for almost 44% of the spatial population. Dropoffs occur in 65.6% more active cells than pickups, reflecting a wider distribution of recorded destinations.

About 4.95% of spatial trips start and end within the same grid cell. This is different from having identical coordinates: a trip can travel some distance without crossing a cell boundary.

![Pickup–dropoff balance by grid cell](assets/14_pickup_dropoff_balance.png)

The balance map subtracts recorded dropoffs from pickups. The five largest positive balances are:

| Cell | Center latitude | Center longitude | Pickups | Dropoffs | Net balance |
|:--|--:|--:|--:|--:|--:|
| 1286 | 40.645 | −73.785 | 20,599 | 7,692 | +12,907 |
| 2046 | 40.765 | −73.985 | 68,894 | 56,757 | +12,137 |
| 1916 | 40.745 | −73.985 | 70,652 | 60,562 | +10,090 |
| 1980 | 40.755 | −73.995 | 60,232 | 50,400 | +9,832 |
| 2122 | 40.775 | −73.875 | 19,330 | 9,621 | +9,709 |

The most frequent cell-to-cell connection is from cell 1916 to cell 1982, with 7,112 trips and a median duration of 6.97 minutes. The reverse connection has 6,619 trips and a median duration of 7.57 minutes. The 30 busiest origin–destination pairs collectively account for 9.63% of the spatial population.

These patterns help locate areas of recorded activity and directional imbalance. They do not measure available taxis or their movements between paid trips. Grid cells are analytical approximations, not official taxi zones or neighborhoods.

Tables: [spatial summary](reports/14_spatial_summary.csv) · [grid cells](reports/14_grid_cells.csv) · [top cells](reports/14_top_cells.csv) · [origin–destination pairs](reports/14_top_origin_destination_pairs.csv)

### 12. Operational travel-time comparison

The operational comparison retains 1,442,989 trips (98.93%). Its filters require both endpoints inside the approximate NYC box, durations from one to 180 minutes, positive straight-line distance, and a finite distance/time proxy no greater than 120 km/h.

| Metric | All trips | Comparison population |
|:--|--:|--:|
| Trips | 1,458,644 | 1,442,989 |
| Median duration | 11.03 min | 11.08 min |
| Median straight-line distance | 2.094 km | 2.112 km |
| Median distance/time proxy | 12.79 km/h | 12.84 km/h |

The small changes in the medians are reassuring: the restricted population removes extreme cases without substantially changing typical trip characteristics.

![Straight-line distance/time proxy by hour](assets/15_proxy_speed_by_hour.png)

The median distance/time proxy is highest at 05:00 (22.78 km/h) and lowest at 12:00 (10.79 km/h), a reduction of 52.6%. The proxy remains around 11 km/h through much of the working day before rising again in the evening.

Trip lengths differ by hour as well: the median straight-line distance is 3.03 km at 05:00 and 1.87 km at noon. Comparing the aggregate proxy alone would therefore mix differences in journey length with differences in travel conditions.

#### Comparing journeys of similar length

![Median duration by hour and distance band](assets/15_duration_by_hour_distance.png)

The distance-band analysis provides a more useful comparison.

| Distance (km) | Lowest hourly median | Highest hourly median | Increase |
|:--|--:|--:|--:|
| 0–<1 | 3.03 min (05:00) | 5.13 min (12:00) | 69.2% |
| 1–<2 | 4.83 min (05:00) | 9.20 min (12:00) | 90.3% |
| 2–<5 | 8.57 min (05:00) | 15.78 min (15:00) | 84.2% |
| 5–<10 | 16.17 min (05:00) | 28.20 min (16:00) | 74.4% |
| 10–<20 | 23.53 min (04:00) | 44.47 min (16:00) | 89.0% |
| 20+ | 28.63 min (04:00) | 60.90 min (16:00) | 112.8% |

Short journeys tend to have their longest median durations around noon. Longer journeys reach their highest median durations around 15:00–16:00. In the 10–20 km band, a typical trip at 16:00 lasts almost 21 minutes longer than one starting at 04:00.

This is consistent with time-of-day differences in travel conditions, although the groups still contain different routes and trip mixes. The distance/time ratio is based on straight-line separation, not measured driving speed, and the analysis does not isolate a causal traffic effect. Unlike the combined correlation population in Section 9, this comparison does not cap distance at P99.

Tables: [filter counts](reports/15_efficiency_filter_counts.csv) · [population sensitivity](reports/15_efficiency_sensitivity.csv) · [hourly comparison](reports/15_efficiency_by_hour.csv) · [hour and distance comparison](reports/15_efficiency_by_hour_distance.csv) · [weekday comparison](reports/15_efficiency_by_weekday.csv)

### 13. Trip duration reliability

![Recorded duration percentiles by pickup hour](assets/16_hourly_duration_reliability.png)

A typical trip and a trip near the upper end of the duration distribution can require very different amounts of time. To make that distinction visible, this section compares the median (P50) with P90 and P95, rather than relying on a single average. The difference between P95 and P50 is used as a descriptive travel-time buffer.

| Population | Trips | P50 (min) | P90 (min) | P95 (min) | P95 − P50 (min) |
|:--|--:|--:|--:|--:|--:|
| All retained trips | 1,458,644 | 11.03 | 27.23 | 35.07 | 24.03 |
| Comparison population | 1,442,989 | 11.08 | 27.13 | 34.77 | 23.68 |

The upper percentiles change very little after applying the comparison filters. In the restricted population, the median is 11.08 minutes, but approximately 95% of observed trips last 34.77 minutes or less. That is a substantial spread, even after removing the most extreme observations.

The busiest pickup hour and the least predictable travel-time period are not the same. At 16:00, the median is 11.65 minutes and P95 reaches 47.50 minutes, giving a buffer of 35.85 minutes. Thursday at 16:00 has an even wider spread: P50 is 12.75 minutes and P95 is 55.10 minutes across 8,645 trips. Saturday has the smallest overall weekday buffer (20.45 minutes), compared with 25.82 minutes on Thursday.

![Median duration and P95 buffer by distance](assets/16_buffer_by_distance.png)

| Straight-line distance (km) | Trips | P50 (min) | P90 (min) | P95 (min) | P95 − P50 (min) |
|:--|--:|--:|--:|--:|--:|
| 0–<1 | 232,792 | 4.55 | 9.63 | 12.30 | 7.75 |
| 1–<2 | 450,624 | 7.93 | 14.65 | 17.48 | 9.55 |
| 2–<5 | 498,112 | 13.58 | 23.35 | 27.15 | 13.57 |
| 5–<10 | 173,218 | 22.13 | 35.81 | 41.33 | 19.20 |
| 10–<20 | 65,023 | 31.90 | 52.77 | 60.85 | 28.95 |
| 20+ | 23,220 | 45.53 | 71.62 | 80.33 | 34.80 |

The absolute buffer grows with distance, but its relative size is greater for short trips. P95 is 2.70 times the median for journeys under one kilometer and 1.76 times the median for those of 20 km or more. The latter group includes all comparable trips at or above 20 km; it is not truncated at the distance P99 used in Section 9.

![P95 minus P50 by hour and distance](assets/16_reliability_buffer_heatmap.png)

Longer journeys have some particularly variable early-morning periods. Among 965 trips of at least 20 km starting in the 07:00 hour, the median duration is 50.07 minutes and P95 is 99.85 minutes. That nearly 50-minute buffer is the largest of the 144 hour-distance groups.

Historical percentiles are useful for understanding travel-time variability and setting more realistic expectations for time-sensitive journeys. They are not predictions for individual trips, arrival guarantees, or measurements of passenger waiting time.

Tables: [population](reports/16_population.csv) · [overall reliability](reports/16_reliability_overall.csv) · [hourly reliability](reports/16_reliability_by_hour.csv) · [weekday reliability](reports/16_reliability_by_weekday.csv) · [distance bands](reports/16_reliability_by_distance.csv) · [hour and distance](reports/16_reliability_by_hour_distance.csv) · [weekday and hour](reports/16_reliability_by_weekday_hour.csv) · [largest buffers](reports/16_largest_reliability_buffers.csv)

### 14. Origin–destination patterns

The pickup and dropoff maps in Section 11 show where trips begin and end. The origin–destination analysis connects those two locations using the same 0.01-degree grid, this time within the 1,442,989-trip comparison population.

| Metric | Result |
|:--|--:|
| Observed directional cell pairs | 32,886 |
| Pairs with at least 50 trips | 2,721 |
| Trips on those supported pairs | 1,288,194 (89.27%) |
| Trips below the support threshold | 154,795 (10.73%) |
| Trips within the same cell | 60,534 (4.20%) |
| Trips on the 20 busiest directional connections | 100,570 (6.97%) |

Only 8.27% of the observed directional pairs account for 89.27% of comparable trips. This concentration makes it practical to study recurring connections without treating every rarely observed cell pair as equally informative.

![Busiest directional grid-cell connections](assets/17_top_od_routes.png)

| Origin → destination | Trips | Median duration (min) | P95 (min) |
|:--|--:|--:|--:|
| 1916 → 1982 | 7,100 | 6.97 | 16.03 |
| 1982 → 1916 | 6,611 | 7.57 | 16.39 |
| 2048 → 2114 | 6,031 | 4.98 | 10.58 |
| 1980 → 1982 | 5,781 | 10.28 | 22.12 |
| 2048 → 1982 | 5,511 | 7.30 | 16.44 |

The busiest connection remains consistent with the earlier spatial analysis. The slightly lower count than in Section 11 reflects the additional comparison filters, not a change in the source dataset.

![Recorded trips between high-activity origin and destination cells](assets/17_od_matrix.png)

Some connections are nearly balanced in volume, while others are strongly directional. Cells 1916 and 1982 have 13,711 trips in both directions combined and an absolute directional imbalance of only 3.57%. For cells 1980 and 1982, the corresponding imbalance is 12.80%. Duration can differ even when the locations are similar: trips from cell 2048 to 2114 have a median of 4.98 minutes, against 7.27 minutes in the reverse direction, a difference of roughly 46%. Their median straight-line distances are similar (1.41 and 1.43 km).

![Hourly activity on the busiest directional connections](assets/17_od_hourly_heatmap.png)

The hourly profiles also differ by direction and location. The connection from cell 1980 to 1982 reaches its highest observed count in the 07:00 hour (789 trips across the study period). The reverse connection peaks in the 19:00 hour (322 trips). Across the 20 busiest connections, the highest combined count occurs at noon rather than 18:00, the overall peak hour.

<details>
<summary>Spatial connections between the busiest grid cells</summary>

![Directional connections between grid-cell centers](assets/17_od_flow_map.png)

</details>

The leading connections cluster in a relatively small area, consistent with the pickup-density map. Arrows join grid-cell centers; they do not represent the streets traveled. The optional airport analysis was not executed because the official taxi-zone shapefile was absent. Airport-related statistics have therefore not been estimated from approximate coordinates.

Tables: [population](reports/17_population.csv) · [OD summary](reports/17_od_summary.csv) · [supported routes](reports/17_supported_od_routes.csv) · [leading routes](reports/17_top_od_routes.csv) · [directional balance](reports/17_directional_balance.csv) · [hourly routes](reports/17_top_routes_by_hour.csv) · [OD matrix](reports/17_od_matrix.csv) · [airport analysis status](reports/17_airport_analysis_status.csv)

### 15. Travel times under comparable conditions

The hourly patterns could partly reflect different kinds of journeys at different times of day. A comparison of the early-morning hours (04:00–06:59) and afternoon hours (16:00–18:59) addresses this by grouping trips with the same directed origin and destination cells, distance band, weekday, and vendor.

Each group needs at least five trips in both periods. Its common weight is the smaller of the two trip counts, so the two periods are compared using the same group weights.

![Unadjusted and matched duration comparisons](assets/18_raw_vs_adjusted_duration.png)

| Metric | Unadjusted comparison | Matched comparison |
|:--|--:|--:|
| Early morning (min) | 8.60 | 6.43 |
| Afternoon (min) | 11.60 | 12.25 |
| Difference (min) | +3.00 | +5.82 |
| Relative difference | +34.88% | +90.48% |

The unadjusted values are pooled trip medians; the matched values are weighted averages of group medians. These are different estimands and describe different populations, so the increase in the gap should not be read as a direct estimate of the size of confounding.

The matched groups have nearly identical weighted median straight-line distances (2.142 km in the morning and 2.124 km in the afternoon). The afternoon median exceeds the morning median in 1,987 of the 2,019 supported strata, representing 98.66% of the common weight. A substantial time-of-day difference therefore remains among journeys with comparable measured characteristics.

![Matched afternoon minus early-morning duration by distance](assets/18_controlled_difference_by_distance.png)

| Distance band (km) | Matched strata | Common weight | Morning (min) | Afternoon (min) | Difference (min) |
|:--|--:|--:|--:|--:|--:|
| 0–<1 | 447 | 3,687 | 3.27 | 5.57 | +2.31 |
| 1–<2 | 850 | 7,365 | 5.23 | 9.95 | +4.72 |
| 2–<5 | 613 | 4,436 | 8.48 | 16.93 | +8.45 |
| 5–<10 | 74 | 534 | 17.80 | 31.88 | +14.08 |
| 10–<20 | 6 | 32 | 24.90 | 57.00 | +32.11 |
| 20+ | 29 | 177 | 33.36 | 62.58 | +29.23 |

Afternoon durations are higher in every distance band. The strongest evidence is for short journeys: approximately 95.4% of the common weight is below 5 km. The large estimated differences in the two longest bands should be interpreted cautiously because the overlap is limited.

The adjusted gap is also positive on every weekday, ranging from 3.40 minutes on Sunday to 7.34 on Thursday. The provider-specific results are remarkably close: 5.82 minutes for Vendor 1 and 5.81 for Vendor 2.

#### Sensitivity to minimum group support

| Minimum trips in each period | Matched strata | Common weight | Weighted duration difference (min) | Relative difference |
|:--|--:|--:|--:|--:|
| 5 | 2,019 | 16,231 | +5.82 | +90.48% |
| 10 | 447 | 6,399 | +5.41 | +97.75% |
| 20 | 58 | 1,523 | +5.55 | +101.24% |

The duration difference remains between 5.41 and 5.82 minutes as the support threshold increases, although the stricter rules retain fewer groups. This makes the observed pattern more convincing than an uncontrolled comparison of hourly averages alone.

Coverage is the main limitation. The two periods contain 63,061 early-morning and 228,926 afternoon trips. Only 17,621 and 38,723 of them, respectively, fall in supported strata (27.94% and 16.92% of their original groups). Together, they account for about 19.30% of the two-period population. The result applies to journeys with sufficient overlap, not every taxi trip.

The analysis controls recorded characteristics, not the exact road route, weather, unobserved traffic conditions, or individual vehicles. It supports a time-of-day association that is consistent with congestion, but does not estimate a causal congestion effect.

Tables: [population](reports/18_population.csv) · [controlled comparison](reports/18_controlled_comparison.csv) · [matched strata](reports/18_matched_strata.csv) · [distance bands](reports/18_controlled_by_distance_band_km.csv) · [weekday contrasts](reports/18_controlled_by_weekday.csv) · [vendor contrasts](reports/18_controlled_by_vendor_id.csv) · [matching sensitivity](reports/18_matching_sensitivity.csv)

### 16. Statistical evidence and temporal stability

Four planned exploratory tests investigate whether the observed differences are accompanied by practically meaningful associations. The first three use the comparison population with the relevant group restrictions; the vendor test uses all quality-retained trips.

| Question | Test | Records | Effect measure | Effect |
|:--|:--|--:|:--|--:|
| Do early-morning and afternoon duration distributions differ? | Mann–Whitney U | 291,987 | Rank-biserial correlation | 0.20074 |
| Do duration distributions differ by weekday? | Kruskal–Wallis | 1,442,989 | Rank-based epsilon squared | 0.00517 |
| Is the reported passenger count (1–6) associated with duration? | Spearman correlation | 1,442,973 | Spearman rho | 0.02405 |
| Is any operational anomaly flag associated with vendor? | Pearson chi-square | 1,458,644 | Cramer's V | 0.01116 |

All four nominal p-values remain below 0.05 after Holm adjustment. The hour-period and weekday p-values underflow to zero in the numerical output; this is a computational limit, not a literal probability of zero. The adjusted p-values for the passenger and vendor tests are approximately 2.90 × 10⁻¹⁸³ and 2.21 × 10⁻⁴¹, respectively.

The small p-values are unsurprising in a sample of this size. The passenger-count association is close to zero, and the overall vendor-anomaly association is also very weak. The weekday effect is small despite visible daily patterns. The clearest practical difference is the separation between morning and afternoon duration distributions. The rank-biserial coefficient of 0.201 corresponds to an approximately 60% probability of an afternoon observation exceeding an early-morning observation, counting ties at half weight. The four effect measures describe different statistical properties and are not directly interchangeable.

![Pooled effects and weekly bootstrap intervals](assets/19_effect_sizes_and_intervals.png)

To check whether the results depend on a small part of the calendar, each effect is recalculated in 25 complete observed weeks. A 2,000-repetition bootstrap of the weekly summaries gives the following 95% intervals for mean weekly effects:

| Effect measure | Mean weekly effect | 95% bootstrap interval |
|:--|--:|:--|
| Rank-biserial correlation | 0.2052 | 0.1910–0.2179 |
| Rank-based epsilon squared | 0.0070 | 0.0056–0.0084 |
| Spearman rho | 0.0241 | 0.0221–0.0262 |
| Cramer's V | 0.0108 | 0.0092–0.0126 |

The intervals describe equally weighted weekly effects rather than uncertainty around the pooled record-level estimates. They suggest a stable time-of-day pattern alongside consistently small passenger and vendor associations.

![Afternoon minus morning median duration by pickup date](assets/19_daily_median_gap.png)

Afternoon trips have a higher daily median on 171 of the 182 dates (93.96%). All 25 complete weeks have a positive mean daily difference. Over the 175 dates in those weeks, the mean within-date median gap is 3.07 minutes (95% weekly-bootstrap interval: 2.81–3.33 minutes).

This daily estimate is separate from the matched 5.82-minute contrast in Section 15. It compares medians within dates without matching routes or distances. It demonstrates that the overall pattern is recurrent, rather than driven solely by a few unusual dates. The weekly bootstrap assumes approximate exchangeability and independence between weeks; neither it nor the nominal record-level tests establishes causality or accounts for every possible source of dependence.

Tables: [hypothesis tests](reports/19_hypothesis_tests.csv) · [weekly effects](reports/19_weekly_effects.csv) · [weekly bootstrap intervals](reports/19_weekly_effect_bootstrap.csv) · [daily paired medians](reports/19_daily_paired_medians.csv) · [weekly median gaps](reports/19_weekly_paired_median_gaps.csv) · [daily-gap bootstrap](reports/19_paired_median_gap_bootstrap.csv)

### 17. Vendor data quality and KPI sensitivity

![Vendor-specific anomaly rates](assets/20_vendor_anomaly_rates.png)

The provider-level review in Section 8 showed that unusually long trips are distributed unevenly between the two vendors. Comparing rates rather than counts accounts for the fact that Vendor 2 supplies more records.

| Flag | Vendor 1 (count) | Vendor 1 (rate) | Vendor 2 (count) | Vendor 2 (rate) |
|:--|--:|--:|--:|--:|
| Any operational flag | 6,451 | 0.951% | 9,220 | 1.182% |
| Multiple flags | 1,374 | 0.203% | 623 | 0.080% |
| Duration under 1 minute | 5,095 | 0.751% | 3,500 | 0.449% |
| Duration over 180 minutes | 21 | 0.0031% | 2,091 | 0.2680% |
| Zero straight-line distance | 2,239 | 0.330% | 3,658 | 0.469% |
| Outside approximate NYC box | 449 | 0.066% | 443 | 0.057% |
| Distance/time proxy over 120 km/h | 23 | 0.0034% | 113 | 0.0145% |

The overall flag rate of Vendor 2 is 1.24 times that of Vendor 1, a difference of just 0.231 percentage points. Specific flag types tell a more informative story: the rate of trips longer than three hours is 86.56 times higher in Vendor 2, while Vendor 1 has more short trips and a higher rate of overlapping flags.

![Monthly rate of unusually long trips by vendor](assets/20_vendor_long_trip_trends.png)

This long-duration pattern appears in every month of the sample. Vendor 2's monthly rate stays between 0.244% and 0.285%, rather than being concentrated in a single month. Vendor 1 contributes all four trips exceeding 24 hours, despite its much lower rate above three hours. These differences are worth investigating at the record-provider level before applying a common explanation to unusual durations.

#### Impact on reported duration

![Sensitivity of mean trip duration to filtering by vendor](assets/20_vendor_kpi_sensitivity.png)

| Population | Vendor 1 mean (min) | Vendor 2 mean (min) | Difference (min) |
|:--|--:|--:|--:|
| All retained trips | 14.09 | 17.64 | +3.55 |
| Stage 15 comparison population | 13.94 | 14.09 | +0.16 |
| Trips with no stage 11 anomaly flags | 13.94 | 14.09 | +0.16 |

The unfiltered mean suggests that Vendor 2 trips take 25.2% longer on average. After excluding records with operational flags, the difference falls to 1.12%. The absolute mean-duration gap is reduced by 95.61%, while the resulting medians are almost identical (11.05 versus 11.12 minutes).

This is a useful example of why raw averages can lead to misleading comparisons. The flagged-record population has a large influence on the apparent provider difference, even though only a small fraction of trips are flagged. The sensitivity comparison does not, by itself, prove that all flagged records are errors or isolate the contribution of any individual flag.

#### Forwarding and structural checks

| Vendor | Forwarding flag | Trips | Trips with any operational flag | Flag rate |
|:--|:--|--:|--:|--:|
| 1 | N | 670,297 | 6,273 | 0.936% |
| 1 | Y | 8,045 | 178 | 2.213% |
| 2 | N | 780,302 | 9,220 | 1.182% |

Within Vendor 1, a store-and-forward record is about 2.36 times as likely to carry an operational flag. All Vendor 2 records are marked `N`, so the forwarding comparison cannot be repeated within that provider or attributed to forwarding alone.

The link back to raw source rows reconciles the complete dataset: both vendors retain all their original rows, with zero structural exclusions and zero duration mismatches. Thus, the records in question are structurally consistent with the available checks but operationally unusual. Vendor codes identify record providers, not individual drivers, and these statistics should not be used as a service-quality ranking.

Tables: [flag rates and nominal Wilson intervals](reports/20_vendor_flag_rates.csv) · [rate comparisons](reports/20_vendor_rate_comparison.csv) · [monthly quality](reports/20_vendor_quality_by_month.csv) · [KPI sensitivity](reports/20_vendor_kpi_sensitivity.csv) · [forwarding comparison](reports/20_vendor_forwarding_quality.csv) · [structural exclusions](reports/20_vendor_structural_exclusions.csv) · [structural reasons](reports/20_vendor_structural_reasons.csv) · [structural quality status](reports/20_structural_quality_status.csv)

## Operational conclusions

- **Activity and reliability need separate indicators.** Recorded trips peak at 18:00, while the comparison population's upper duration tail peaks at 16:00. Staffing analysis can use the observed hourly counts, but travel-time estimates should account for distance, hour, and percentile-based buffers.
- **The afternoon duration gap persists across comparisons.** The raw period median difference is 3.00 minutes, the matched contrast is 5.82 minutes, and the mean within-date gap across complete weeks is 3.07 minutes. They measure different populations or quantities, but all point to a recurrent time-of-day association. The matched result has limited support for longer journeys and is not a causal traffic estimate.
- **Directional connections are concentrated.** Just 2,721 of 32,886 observed directed cell pairs account for 89.27% of comparable trips. Recurring connections and their hourly profiles offer a more specific view of recorded movement than citywide totals. They do not measure vehicle supply or unserved demand.
- **Extreme durations can distort otherwise stable relationships.** Restricting duration to 1–180 minutes removes less than 1% of the data and raises distance–duration Pearson correlation from 0.095 to 0.705. The median and upper percentiles change much less than the mean and standard deviation.
- **Record-provider comparisons depend on data quality.** Vendor 2's rate of trips longer than three hours is 86.56 times that of Vendor 1, yet the difference in mean duration falls from 3.55 minutes to 0.16 after excluding records with operational flags. Provider-level review and robust duration indicators are preferable to an unqualified ranking based on raw means.
- **Statistical significance is not operational significance.** Passenger count has a Spearman correlation of only 0.024 with duration. The small overall vendor association and weekday effect also need to be interpreted in the context of their effect sizes, not their nominal p-values alone.
- **Unusual daily activity may reflect real events.** The January blizzard and Memorial Day coincide with substantial departures from normal weekday patterns. Unexplained dates and flagged records remain candidates for investigation rather than automatic exclusions.

## Methodology

The analysis uses the following conventions:

- Core quality rules check unique IDs, timestamp parsing, positive durations, agreement between recorded and calculated duration within one second, and geographic coordinate ranges.
- The approximate NYC-area bounding box and passenger-count validity are warning flags rather than hard exclusion rules. Passenger-specific analysis uses valid positive integer counts only.
- Pickup timestamps are treated as local clock values without an explicit timezone offset. Date-hour coverage includes 24 clock-hour bins per calendar day.
- The first and last dates are excluded from normalized hourly and weekday averages as a precaution against partial boundary periods. Interior dates with zero records remain in the calendar denominator.
- Duration is converted from seconds to minutes. IQR, percentile-based and illustrative time-range filters are sensitivity analyses, not permanent cleaning rules.
- Straight-line distance is calculated with the Haversine formula. Pearson and Spearman correlations use complete variable pairs in each stated population.
- Operational review flags are independent and may overlap. The thresholds are illustrative; neither duration nor location warnings automatically remove records from the main dataset.
- Correlation sensitivity compares each filter with a common reference. Log Pearson is calculated after applying `log1p` to both distance and duration.
- Daily anomalies use a leave-one-out same-weekday median and MAD, excluding the boundary dates. A score requires at least five reference dates and nonzero MAD; absolute robust z-scores greater than 3.5 are flagged.
- Spatial comparisons require both endpoints within the approximate NYC box and group them into 0.01° grid cells rather than official taxi zones.
- Travel-time comparisons use an explicitly filtered population with positive straight-line distance, 1–180 minute durations and a finite proxy at most 120 km/h. Charts omit hour-distance cells with fewer than 50 trips, but these groups remain in the CSV tables.
- Reliability buffers are historical P90–P50 and P95–P50 duration differences. The origin–destination analysis uses the same grid as stage 14 but the stage-15 comparison population; a supported directed pair has at least 50 trips.
- The controlled-period comparison matches directed origin and destination cells, distance band, weekday and vendor. Each stratum must have at least five trips in both periods and is weighted by the smaller count. The adjusted and unadjusted summaries have different estimands.
- Four exploratory hypothesis tests report effect sizes with Holm-adjusted nominal p-values. The bootstrap resamples complete-week effect summaries (2,000 repetitions) rather than individual records; its intervals describe mean weekly effects and assume approximate independence between weeks.
- Vendor rates use provider-specific denominators. Structural flags are reconciled to raw source rows, and KPI sensitivity is evaluated using both the comparison filters and the absence of stage 11 flags. Nominal Wilson binomial intervals do not account for clustering.
- Large intermediate datasets are stored as compressed CSV files, and aggregate reports and PNG figures are exported to the existing `reports/` and `assets/` directories.

Neither high trip counts nor long recorded durations directly establish unmet demand, congestion, driver productivity, or fleet utilization. Such conclusions would require additional operational data, including vehicle availability, actual route distances, traffic conditions, and service requests that did not become recorded trips.

## Analysis workflow

All 20 main analysis stages have been implemented and executed on the training dataset. The optional airport-zone analysis was skipped because its geographic input was unavailable.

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
| 10 | [`10_generate_report.py`](scripts/10_generate_report.py) | Baseline operations report and summary metrics |
| 11 | [`11_analyze_trip_anomalies.py`](scripts/11_analyze_trip_anomalies.py) | Operational flags, overlaps, and provider-level comparison |
| 12 | [`12_analyze_robust_correlations.py`](scripts/12_analyze_robust_correlations.py) | Correlation sensitivity and distance-band duration |
| 13 | [`13_analyze_demand_anomalies.py`](scripts/13_analyze_demand_anomalies.py) | Weekday-adjusted anomaly detection and event context |
| 14 | [`14_analyze_spatial_patterns.py`](scripts/14_analyze_spatial_patterns.py) | Pickup/dropoff grids and origin–destination pairs |
| 15 | [`15_analyze_operational_efficiency.py`](scripts/15_analyze_operational_efficiency.py) | Hourly distance/time proxy and comparable-distance travel times |
| 16 | [`16_analyze_trip_reliability.py`](scripts/16_analyze_trip_reliability.py) | Duration percentiles and reliability buffers |
| 17 | [`17_analyze_origin_destination.py`](scripts/17_analyze_origin_destination.py) | Directional routes, hourly activity and supported OD pairs |
| 18 | [`18_analyze_controlled_traffic_patterns.py`](scripts/18_analyze_controlled_traffic_patterns.py) | Matched duration comparisons and support sensitivity |
| 19 | [`19_analyze_statistical_hypotheses.py`](scripts/19_analyze_statistical_hypotheses.py) | Hypothesis tests, effect sizes and weekly bootstrap |
| 20 | [`20_analyze_vendor_data_quality.py`](scripts/20_analyze_vendor_data_quality.py) | Vendor anomaly rates, structural exclusions and KPI sensitivity |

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
python scripts/11_analyze_trip_anomalies.py
python scripts/12_analyze_robust_correlations.py
python scripts/13_analyze_demand_anomalies.py
python scripts/14_analyze_spatial_patterns.py
python scripts/15_analyze_operational_efficiency.py
python scripts/16_analyze_trip_reliability.py
python scripts/17_analyze_origin_destination.py
python scripts/18_analyze_controlled_traffic_patterns.py
python scripts/19_analyze_statistical_hypotheses.py
python scripts/20_analyze_vendor_data_quality.py
```

Stages 11–20 use the processed data from stage 04; stage 13 additionally uses the daily activity output from stage 05. Stage 20 links the stage-03 exclusion file back to the original training data when both are available. These scripts leave the baseline dataset and report unchanged. Output definitions are documented in [advanced_analysis.md](docs/advanced_analysis.md) and [operational_analysis.md](docs/operational_analysis.md).

Stage 19 is a normal Python analysis script, not a pytest test. If using the original filename, run `python scripts/19_test_statistical_hypotheses.py` from the terminal instead. The optional airport-zone portion of stage 17 requires GeoPandas and the official TLC taxi-zone shapefile at `data/taxi_zones.zip`; the core analysis runs without it. See [the operational analysis notes](docs/operational_analysis.md) for the geographic input instructions.

Each script can also be run directly from an IDE. Paths are resolved relative to the repository, so the working directory does not need to be set manually.

Source data and large row-level intermediate files are excluded from Git. The small analysis tables, figures, and report remain available for review.

## Repository structure

```text
nyc-taxi-trip-analysis/
├── assets/                   # 32 generated analysis figures (PNG)
├── data/
│   ├── raw/                  # Downloaded training data
│   └── processed/            # Compressed intermediate data
├── docs/                     # Project documentation and learning notes
│   ├── advanced_analysis.md  # Stages 11–15 and output definitions
│   └── operational_analysis.md # Stages 16–20 and output definitions
├── reports/
│   ├── tables/               # Initial data inspection tables
│   ├── 02_*.csv ... 20_*.csv  # Aggregate analysis outputs
│   └── final_report.md
├── scripts/                  # Numbered analysis scripts and helpers
├── requirements.txt
├── .gitignore
└── README.md
```

The baseline operations analysis is documented in [reports/final_report.md](reports/final_report.md). The additional results from stages 11–20 are presented above and in the linked CSV tables. Stage 10 regenerates the marked summary block for the baseline analysis; the detailed results sections remain separate.
