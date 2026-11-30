import pandas as pd

from settings import ASSETS, REPORTS, RESULTS, ROOT

print("[1/3] Reading actual analysis outputs...")


def table(filename):
    path = RESULTS / filename
    if not path.exists():
        raise FileNotFoundError(f"Missing {path.name}. Run all earlier numbered scripts.")
    return pd.read_csv(path)


def number(value, digits=2):
    return "not available" if pd.isna(value) else f"{value:,.{digits}f}"


def count(value):
    return number(value, 0)


prep = table("03_preparation_summary.csv").iloc[0]
quality = table("02_quality_summary.csv")
coverage = table("05_coverage_summary.csv").iloc[0]
hourly = table("05_hourly_demand.csv")
weekday = table("05_weekday_demand.csv")
overall = table("06_duration_overall.csv").iloc[0]
sensitivity = table("07_duration_sensitivity.csv")
thresholds = table("07_outlier_thresholds.csv").iloc[0]
corr = table("08_correlations.csv")
distance = table("08_distance_summary.csv").iloc[0]
passengers = table("08_passenger_groups.csv")

assert int(prep["retained_rows"]) == int(overall["trip_count"]) == int(coverage["retained_trips"])
assert int(prep["raw_rows"]) == int(prep["retained_rows"]) + int(prep["excluded_rows"])

iqr_case = sensitivity.loc[sensitivity["scenario"].eq("quality_retained_without_iqr_outliers")].iloc[0]
distance_corr = corr.loc[
    corr["population"].eq("all_quality_retained")
    & corr["variable_x"].eq("straight_line_km")
    & corr["variable_y"].eq("duration_min")
].iloc[0]
nyc_corr = corr.loc[
    corr["population"].eq("inside_approximate_nyc_box")
    & corr["variable_x"].eq("straight_line_km")
    & corr["variable_y"].eq("duration_min")
].iloc[0]

metric = "mean_trips_per_interior_calendar_date"
if hourly[metric].notna().any():
    peak_hour = hourly.loc[hourly[metric].idxmax()]
    peak_text = (
        f"The highest hourly average is at {int(peak_hour['hour']):02d}:00, "
        f"with {number(peak_hour[metric], 1)} observed trips per interior calendar date."
    )
else:
    peak_hour = hourly.loc[hourly["observed_trip_count"].idxmax()]
    peak_text = (
        f"No interior dates are available for normalization. "
        f"The largest raw hourly count is at {int(peak_hour['hour']):02d}:00 "
        f"({count(peak_hour['observed_trip_count'])} observed trips)."
    )

if weekday[metric].notna().any():
    peak_weekday = weekday.loc[weekday[metric].idxmax()]
    weekday_text = (
        f"{peak_weekday['weekday']} has the highest average observed count per "
        f"interior calendar date ({number(peak_weekday[metric], 1)} trips)."
    )
else:
    weekday_text = "Weekday averages cannot be estimated without interior calendar dates."

hard = quality.loc[(quality["severity"] == "exclude") & quality["flagged_rows"].gt(0)]
quality_lines = "\n".join(
    f"- `{row.check}`: {count(row.flagged_rows)} flagged rows."
    for row in hard.sort_values("flagged_rows", ascending=False).itertuples(index=False)
) or "- No hard-quality flags were detected."

scenario_lines = "\n".join(
    f"| {row.scenario.replace('_', ' ')} | {count(row.trip_count)} | "
    f"{number(row.excluded_pct)}% | {number(row.mean_min)} | {number(row.median_min)} |"
    for row in sensitivity.itertuples(index=False)
)
passenger_lines = "\n".join(
    f"| {row.passenger_group} | {count(row.trip_count)} | {number(row.median_duration_min)} | "
    f"{number(row.median_straight_line_km)} |"
    for row in passengers.itertuples(index=False)
)

chart_names = [
    "09_daily_observed_trips.png", "09_hourly_activity.png", "09_weekday_hour_heatmap.png",
    "09_duration_distribution.png", "09_duration_by_weekday.png", "09_outlier_sensitivity.png",
    "09_distance_vs_duration.png", "09_passenger_groups.png"
]
missing_charts = [name for name in chart_names if not (ASSETS / name).exists()]
if missing_charts:
    raise FileNotFoundError(f"Run step 09 before the final report. Missing: {missing_charts}")

print("[2/3] Writing the operations report...")
report = f"""# NYC Taxi Trip Analysis — Operations Report

## Executive summary

This report examines recorded trips in the Kaggle NYC Taxi Trip Duration **training sample**.
Of {count(prep['raw_rows'])} input rows, {count(prep['retained_rows'])}
({number(prep['retained_pct'])}%) pass the stated core quality rules. All
subsequent main analyses describe this retained population unless noted otherwise.

- {peak_text}
- {weekday_text}
- The median trip lasts {number(overall['median_min'])} minutes;
  the mean is {number(overall['mean_min'])} minutes.
- Straight-line distance and duration have a Pearson correlation of
  {number(distance_corr['pearson_r'], 3)} across {count(distance_corr['paired_trip_count'])} paired trips.

## 1. Data quality and preparation

| Measure | Result |
|---|---:|
| Raw training rows | {count(prep['raw_rows'])} |
| Quality-retained rows | {count(prep['retained_rows'])} |
| Excluded rows | {count(prep['excluded_rows'])} |
| Excluded share | {number(prep['excluded_pct'])}% |
| Retained trips outside approximate NYC box | {count(prep['retained_outside_nyc_box'])} |
| Retained trips with invalid passenger data | {count(prep['retained_invalid_passengers'])} |

Hard-quality findings (overlapping counts):

{quality_lines}

Missing and malformed timestamps are separate flags. Core exclusions cover
missing or duplicated IDs, missing/malformed timestamps or durations, nonpositive
durations, discrepancy between reported and timestamp-derived duration beyond the
configured tolerance, and missing/malformed or geographically impossible
coordinates. Passenger problems and approximate NYC-area bounds are warnings only.
Every exclusion is traceable to a source row and reason; no statistical duration
outlier was deleted from the main population.

## 2. Observed demand and calendar coverage

Pickup dates range from **{coverage['first_date']}** to **{coverage['last_date']}**.
The calendar includes {count(coverage['calendar_dates'])} dates,
{count(coverage['zero_record_dates'])} zero-record dates and
{count(coverage['zero_record_date_hours'])} zero-record date/hour slots.
Normalization uses {count(coverage['interior_calendar_dates'])} interior calendar dates
(excluding the first and last dates), including interior dates with zero records.
There are {count(coverage['interior_active_dates'])} interior dates with observed records.

{peak_text} {weekday_text}

![Daily observed trips](../assets/09_daily_observed_trips.png)

![Normalized weekday and hour activity](../assets/09_weekday_hour_heatmap.png)

**Operational implication:** use high-volume hours as candidates for a pilot staffing
or dispatch review, after checking these patterns against complete operational records.

## 3. Duration and typical trip behavior

| Statistic | Minutes |
|---|---:|
| Mean | {number(overall['mean_min'])} |
| Median | {number(overall['median_min'])} |
| Sample standard deviation | {number(overall['std_min'])} |
| Minimum | {number(overall['min_min'])} |
| 25th percentile | {number(overall['p25_min'])} |
| 75th percentile | {number(overall['p75_min'])} |
| Interquartile range | {number(overall['iqr_min'])} |
| 90th percentile | {number(overall['p90_min'])} |
| 95th percentile | {number(overall['p95_min'])} |
| 99th percentile | {number(overall['p99_min'])} |
| Maximum | {number(overall['max_min'])} |

![Duration distribution](../assets/09_duration_distribution.png)

Report median and percentiles alongside means when investigating service-time
variability. The distribution chart hides the upper tail for readability only.

## 4. Outlier sensitivity

The 1.5×IQR rule flags {count(thresholds['iqr_outlier_count'])} retained trips.
Its lower and upper bounds are {number(thresholds['iqr_lower_min'])} and
{number(thresholds['iqr_upper_min'])} minutes respectively.

| Population / sensitivity rule | Trips | Excluded from reference | Mean (min) | Median (min) |
|---|---:|---:|---:|---:|
{scenario_lines}

The raw-positive scenario includes every original row with a finite positive
reported duration (reference: all raw rows); it can include failed quality checks.
Every other scenario uses the quality-retained population as its reference.
Removing IQR-flagged trips changes the mean by
{number(iqr_case['mean_change_vs_quality_retained_min'])} minutes and the median by
{number(iqr_case['median_change_vs_quality_retained_min'])} minutes relative to
the untrimmed retained population. The 1–180 minute interval is an illustrative
sensitivity assumption, not a business-defined validity rule.

![Sensitivity comparison](../assets/09_outlier_sensitivity.png)

**Operational implication:** review flagged trips against meter, dispatch and route
records before treating them as errors or adopting a permanent filter.

## 5. Trip relationships

The median great-circle distance between reported pickup and dropoff coordinates
is {number(distance['median_straight_line_km'])} km. There are
{count(distance['zero_straight_line_distance_trips'])} trips with zero straight-line
distance. That does not necessarily mean the vehicle did not move.

| Distance versus duration population | Paired trips | Pearson r | Spearman rho |
|---|---:|---:|---:|
| All retained | {count(distance_corr['paired_trip_count'])} | {number(distance_corr['pearson_r'], 3)} | {number(distance_corr['spearman_r'], 3)} |
| Inside approximate NYC box | {count(nyc_corr['paired_trip_count'])} | {number(nyc_corr['pearson_r'], 3)} | {number(nyc_corr['spearman_r'], 3)} |

![Distance versus duration](../assets/09_distance_vs_duration.png)

| Reported passengers | Trips | Median duration (min) | Median straight-line km |
|---|---:|---:|---:|
{passenger_lines}

Passenger statistics exclude {count(distance['invalid_passenger_trips'])} retained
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
"""
report_path = REPORTS / "final_report.md"
report_path.write_text(report, encoding="utf-8")

print("[3/3] Updating README results section...")
start = "<!-- ANALYSIS_RESULTS_START -->"
end = "<!-- ANALYSIS_RESULTS_END -->"
results_block = f"""{start}
## Key findings

Generated from the actual numbered analysis outputs.

| Metric | Result |
|---|---:|
| Training rows | {count(prep['raw_rows'])} |
| Quality-retained trips | {count(prep['retained_rows'])} ({number(prep['retained_pct'])}%) |
| Excluded rows | {count(prep['excluded_rows'])} |
| Median duration | {number(overall['median_min'])} min |
| P95 duration | {number(overall['p95_min'])} min |
| IQR-flagged trips | {count(thresholds['iqr_outlier_count'])} |
| Median straight-line distance | {number(distance['median_straight_line_km'])} km |

{peak_text} {weekday_text}

> These are observed patterns in the quality-retained historical training sample,
> not estimates of total NYC taxi demand.

![Observed weekday-hour activity](assets/09_weekday_hour_heatmap.png)

![Duration sensitivity](assets/09_outlier_sensitivity.png)

[Read the complete operations report](reports/final_report.md).
{end}"""

readme_path = ROOT / "README.md"
existing = readme_path.read_text(encoding="utf-8") if readme_path.exists() else "# NYC Taxi Trip Analysis\n"
if start in existing and end in existing and existing.index(start) < existing.index(end):
    prefix, rest = existing.split(start, 1)
    _, suffix = rest.split(end, 1)
    updated = prefix + results_block + suffix
else:
    updated = existing.rstrip() + "\n\n" + results_block + "\n"
readme_path.write_text(updated, encoding="utf-8")
print(f"Report: {report_path}")
print(f"Updated: {readme_path}")
