# NYC Taxi Trip Analysis — Operations Report

## Executive summary

This report examines recorded trips in the Kaggle NYC Taxi Trip Duration **training sample**.
Of 1,458,644 input rows, 1,458,644
(100.00%) pass the stated core quality rules. All
subsequent main analyses describe this retained population unless noted otherwise.

- The highest hourly average is at 18:00, with 499.1 observed trips per interior calendar date.
- Friday has the highest average observed count per interior calendar date (8,654.8 trips).
- The median trip lasts 11.03 minutes;
  the mean is 15.99 minutes.
- Straight-line distance and duration have a Pearson correlation of
  0.095 across 1,458,644 paired trips.

## 1. Data quality and preparation

| Measure | Result |
|---|---:|
| Raw training rows | 1,458,644 |
| Quality-retained rows | 1,458,644 |
| Excluded rows | 0 |
| Excluded share | 0.00% |
| Retained trips outside approximate NYC box | 892 |
| Retained trips with invalid passenger data | 60 |

Hard-quality findings (overlapping counts):

- No hard-quality flags were detected.

Missing and malformed timestamps are separate flags. Core exclusions cover
missing or duplicated IDs, missing/malformed timestamps or durations, nonpositive
durations, discrepancy between reported and timestamp-derived duration beyond the
configured tolerance, and missing/malformed or geographically impossible
coordinates. Passenger problems and approximate NYC-area bounds are warnings only.
Every exclusion is traceable to a source row and reason; no statistical duration
outlier was deleted from the main population.

## 2. Observed demand and calendar coverage

Pickup dates range from **2016-01-01** to **2016-06-30**.
The calendar includes 182 dates,
0 zero-record dates and
9 zero-record date/hour slots.
Normalization uses 180 interior calendar dates
(excluding the first and last dates), including interior dates with zero records.
There are 180 interior dates with observed records.

The highest hourly average is at 18:00, with 499.1 observed trips per interior calendar date. Friday has the highest average observed count per interior calendar date (8,654.8 trips).

![Daily observed trips](../assets/09_daily_observed_trips.png)

![Normalized weekday and hour activity](../assets/09_weekday_hour_heatmap.png)

**Operational implication:** use high-volume hours as candidates for a pilot staffing
or dispatch review, after checking these patterns against complete operational records.

## 3. Duration and typical trip behavior

| Statistic | Minutes |
|---|---:|
| Mean | 15.99 |
| Median | 11.03 |
| Sample standard deviation | 87.29 |
| Minimum | 0.02 |
| 25th percentile | 6.62 |
| 75th percentile | 17.92 |
| Interquartile range | 11.30 |
| 90th percentile | 27.23 |
| 95th percentile | 35.07 |
| 99th percentile | 57.33 |
| Maximum | 58,771.37 |

![Duration distribution](../assets/09_duration_distribution.png)

Report median and percentiles alongside means when investigating service-time
variability. The distribution chart hides the upper tail for readability only.

## 4. Outlier sensitivity

The 1.5×IQR rule flags 74,220 retained trips.
Its lower and upper bounds are -10.33 and
34.87 minutes respectively.

| Population / sensitivity rule | Trips | Excluded from reference | Mean (min) | Median (min) |
|---|---:|---:|---:|---:|
| raw positive duration | 1,458,644 | 0.00% | 15.99 | 11.03 |
| quality retained all | 1,458,644 | 0.00% | 15.99 | 11.03 |
| quality retained without iqr outliers | 1,384,424 | 5.09% | 12.20 | 10.53 |
| quality retained p01 to p99 | 1,429,538 | 2.00% | 13.59 | 11.03 |
| quality retained 1 to 180 min | 1,447,937 | 0.73% | 14.03 | 11.08 |

The raw-positive scenario includes every original row with a finite positive
reported duration (reference: all raw rows); it can include failed quality checks.
Every other scenario uses the quality-retained population as its reference.
Removing IQR-flagged trips changes the mean by
-3.80 minutes and the median by
-0.50 minutes relative to
the untrimmed retained population. The 1–180 minute interval is an illustrative
sensitivity assumption, not a business-defined validity rule.

![Sensitivity comparison](../assets/09_outlier_sensitivity.png)

**Operational implication:** review flagged trips against meter, dispatch and route
records before treating them as errors or adopting a permanent filter.

## 5. Trip relationships

The median great-circle distance between reported pickup and dropoff coordinates
is 2.09 km. There are
5,897 trips with zero straight-line
distance. That does not necessarily mean the vehicle did not move.

| Distance versus duration population | Paired trips | Pearson r | Spearman rho |
|---|---:|---:|---:|
| All retained | 1,458,644 | 0.095 | 0.794 |
| Inside approximate NYC box | 1,457,752 | 0.103 | 0.794 |

![Distance versus duration](../assets/09_distance_vs_duration.png)

| Reported passengers | Trips | Median duration (min) | Median straight-line km |
|---|---:|---:|---:|
| 1 | 1,033,540 | 10.90 | 2.07 |
| 2 | 210,318 | 11.48 | 2.17 |
| 3 | 59,896 | 11.47 | 2.14 |
| 4 | 28,404 | 11.63 | 2.15 |
| 5 | 78,088 | 11.17 | 2.11 |
| 6 | 48,333 | 11.03 | 2.06 |
| 7+ | 5 | 0.42 | 0.00 |

Passenger statistics exclude 60 retained
trips without positive integer passenger counts. Correlations are pairwise,
not causal effects. The approximate NYC bounding box is not an official boundary.

## 6. Recommended operational next steps

1. Validate hourly and weekday activity against complete taxi records, fleet availability
   and unserved requests before changing driver schedules.
2. Monitor median, P90 and P95 trip times rather than relying solely on the mean.
3. Investigate duration inconsistencies, outlier trips and questionable coordinates
   using source-system records. Preserve both full and sensitivity populations.
4. Add road-network distance, traffic, weather, service zones and trip purpose data
   before attempting to explain duration differences or recommend routes.

## 7. Limitations and remaining questions

- Kaggle provides a sampled, historical training dataset, not a complete measure
  of citywide taxi demand, fleet supply or unmet demand.
- Counts depend on sampling, recording coverage and quality exclusions; zero
  recorded trips do not establish zero actual demand.
- Timestamps are local clock values without explicit timezone offsets. Each date
  is represented as 24 clock-hour bins; daylight-saving transitions may affect coverage.
- Pickup-to-dropoff great-circle distance is not actual driven distance.
  Passenger counts are reported values and are not independently validated.
- The dataset does not establish causal traffic effects, waiting times,
  driver availability, fares or revenue. Recommendations need external validation.

Source: [Kaggle NYC Taxi Trip Duration — Data](https://www.kaggle.com/competitions/nyc-taxi-trip-duration/data).
