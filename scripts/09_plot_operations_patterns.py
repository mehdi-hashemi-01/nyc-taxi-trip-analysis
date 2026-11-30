import matplotlib
matplotlib.use("Agg")  # Save figures without opening GUI windows.

import matplotlib.pyplot as plt
import matplotlib.ticker as ticker
import numpy as np
import pandas as pd
import seaborn as sns

from settings import ASSETS, FEATURES_FILE, RESULTS, PROCESSED, WEEKDAYS
from utils import read_features

sns.set_theme(style="whitegrid", context="notebook", palette="colorblind")
plt.rcParams.update({
    "figure.facecolor": "white", "axes.facecolor": "white",
    "axes.spines.top": False, "axes.spines.right": False,
    "axes.titleweight": "bold", "axes.labelcolor": "#334155",
    "axes.titlesize": 15, "font.size": 11, "grid.alpha": 0.25
})
BLUE = "#2563EB"
TEAL = "#0891B2"
ORANGE = "#EA580C"
INK = "#0F172A"


def save(fig, filename, note):
    # Leave space for a short methodological note beneath the axes.
    fig.text(0.02, 0.02, note, color="#475569", fontsize=9, wrap=True)
    fig.tight_layout(rect=[0, 0.075, 1, 1])
    path = ASSETS / filename
    fig.savefig(path, dpi=180, facecolor="white", bbox_inches="tight")
    plt.close(fig)
    print(f"Saved: {path.name}")


print("[1/7] Loading analysis tables...")
trips = read_features(FEATURES_FILE)
daily = pd.read_csv(RESULTS / "05_daily_demand.csv", parse_dates=["pickup_date"])
hourly = pd.read_csv(RESULTS / "05_hourly_demand.csv")
weekday_hour = pd.read_csv(RESULTS / "05_weekday_hour_demand.csv")
weekday_duration = pd.read_csv(RESULTS / "06_duration_by_weekday.csv")
sensitivity = pd.read_csv(RESULTS / "07_duration_sensitivity.csv")
groups = pd.read_csv(RESULTS / "08_passenger_groups.csv")
sample = pd.read_csv(PROCESSED / "08_relationship_plot_sample.csv")
n_trips = len(trips)
normal_column = "mean_trips_per_interior_calendar_date"

print("[2/7] Plotting daily and hourly observed volume...")
fig, ax = plt.subplots(figsize=(12, 5))
ax.plot(daily["pickup_date"], daily["observed_trip_count"], color=BLUE, linewidth=1.6, label="Observed trips")
boundary = daily.loc[daily["boundary_date"]]
ax.scatter(boundary["pickup_date"], boundary["observed_trip_count"], color=ORANGE, zorder=3, label="Boundary dates")
ax.set(title="Daily observed taxi trips", xlabel="Pickup date", ylabel="Observed trips")
ax.yaxis.set_major_formatter(ticker.StrMethodFormatter("{x:,.0f}"))
ax.legend(loc="best")
fig.autofmt_xdate()
save(fig, "09_daily_observed_trips.png", f"Population: {n_trips:,} quality-retained trips. Zero records do not establish zero demand.")

has_interior = hourly[normal_column].notna().any()
hour_column = normal_column if has_interior else "observed_trip_count"
hour_label = "Mean observed trips per interior calendar date" if has_interior else "Observed trips (all dates)"
hour_note = (
    f"Denominator: {int(hourly['interior_calendar_dates'].iloc[0]):,} interior calendar dates; first and last dates excluded."
    if has_interior else "No interior dates are available; raw observed counts are shown."
)
fig, ax = plt.subplots(figsize=(12, 5))
values = hourly[hour_column]
colors = [ORANGE if value == values.max() else BLUE for value in values]
ax.bar(hourly["hour"], values, color=colors, width=0.82)
ax.set(title="Observed taxi activity by pickup hour", xlabel="Pickup hour (local clock)", ylabel=hour_label, xticks=range(24))
ax.yaxis.set_major_formatter(ticker.StrMethodFormatter("{x:,.0f}"))
save(fig, "09_hourly_activity.png", hour_note)

print("[3/7] Plotting weekday-hour heatmap...")
heatmap_column = normal_column if has_interior else "observed_trip_count"
heatmap = weekday_hour.pivot(index="weekday", columns="hour", values=heatmap_column).reindex(WEEKDAYS)
fig, ax = plt.subplots(figsize=(13, 5.0))
sns.heatmap(heatmap, cmap="YlGnBu", ax=ax, linewidths=0.15,
            mask=heatmap.isna(), cbar_kws={"label": hour_label})
ax.set(title="Taxi activity by weekday and hour", xlabel="Pickup hour", ylabel="Pickup weekday")
ax.tick_params(axis="y", rotation=0)
heatmap_note = (
    "Denominator: number of interior calendar dates for each weekday; first and last dates excluded. Blank cells: no corresponding dates."
    if has_interior else "No interior dates are available; raw observed counts are shown."
)
save(fig, "09_weekday_hour_heatmap.png", heatmap_note)

print("[4/7] Plotting duration distribution and grouped duration...")
duration = trips["duration_min"]
p99 = duration.quantile(0.99)
visible = duration.loc[duration.le(p99)]
fig, ax = plt.subplots(figsize=(11, 5))
ax.hist(visible, bins=50, color=TEAL, edgecolor="white", linewidth=0.25)
ax.axvline(duration.median(), color=ORANGE, linestyle="--", linewidth=2,
           label=f"Full-population median: {duration.median():.2f} min")
ax.set(title="Trip duration distribution up to the 99th percentile",
       xlabel="Trip duration (minutes)", ylabel="Observed trips")
ax.yaxis.set_major_formatter(ticker.StrMethodFormatter("{x:,.0f}"))
ax.legend()
save(fig, "09_duration_distribution.png",
     f"Displayed: {len(visible):,} of {n_trips:,} trips. {n_trips-len(visible):,} above P99 ({p99:.2f} min) hidden for readability, not removed.")

valid_days = weekday_duration.loc[weekday_duration["trip_count"].gt(0)].copy()
fig, ax = plt.subplots(figsize=(10, 5.5))
y = np.arange(len(valid_days))
med = valid_days["median_min"].to_numpy()
ax.hlines(y, valid_days["p25_min"], valid_days["p75_min"], linewidth=6, color="#93C5FD", label="P25–P75")
ax.scatter(med, y, color=BLUE, s=55, zorder=3, label="Median")
ax.set_yticks(y, labels=[f"{day}  (n={count:,})" for day, count in zip(valid_days["weekday"], valid_days["trip_count"])])
ax.invert_yaxis()
ax.set(title="Typical trip duration by weekday", xlabel="Trip duration (minutes)", ylabel="")
ax.legend(loc="best")
save(fig, "09_duration_by_weekday.png", "All quality-retained trips; intervals show the middle 50% of durations, not confidence intervals.")

print("[5/7] Plotting outlier sensitivity...")
plot_rows = sensitivity.loc[sensitivity["scenario"].ne("raw_positive_duration")].copy()
scenario_labels = {
    "quality_retained_all": "All retained",
    "quality_retained_without_iqr_outliers": "Without IQR flags",
    "quality_retained_p01_to_p99": "P01–P99",
    "quality_retained_1_to_180_min": "1–180 minutes"
}
labels = [scenario_labels.get(name, name) for name in plot_rows["scenario"]]
x = np.arange(len(plot_rows))
fig, ax = plt.subplots(figsize=(11, 5.7))
ax.bar(x - 0.18, plot_rows["mean_min"], 0.36, label="Mean", color=BLUE)
ax.bar(x + 0.18, plot_rows["median_min"], 0.36, label="Median", color=TEAL)
ax.set_xticks(x, labels=[f"{label}\n(n={count:,})" for label, count in zip(labels, plot_rows["trip_count"])])
ax.set(title="How duration statistics change under outlier filters", ylabel="Trip duration (minutes)")
ax.legend()
save(fig, "09_outlier_sensitivity.png", "Alternative filters are exploratory; the main retained dataset is not changed.")

print("[6/7] Plotting relationships and passenger groups...")
# Crop only the visible sample at its joint 99th percentile for readable axes.
distance_limit = sample["straight_line_km"].quantile(0.99)
duration_limit = sample["duration_min"].quantile(0.99)
plot_sample = sample.loc[sample["straight_line_km"].le(distance_limit) & sample["duration_min"].le(duration_limit)]
fig, ax = plt.subplots(figsize=(10, 6))
ax.scatter(plot_sample["straight_line_km"], plot_sample["duration_min"], s=9, alpha=0.15, color=BLUE, edgecolors="none")
ax.set(title="Straight-line distance versus trip duration",
       xlabel="Straight-line distance (km)", ylabel="Trip duration (minutes)")
save(fig, "09_distance_vs_duration.png",
     f"Shown: {len(plot_sample):,} of {len(sample):,} sampled trips (both ≤ sample P99); straight-line distance is not road distance.")

fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12, 5), sharex=True)
group_labels = groups["passenger_group"].astype(str)
ax1.bar(group_labels, groups["trip_count"], color=BLUE)
ax1.set(title="Trips by reported passenger group", xlabel="Passenger group", ylabel="Observed trips")
ax1.yaxis.set_major_formatter(ticker.StrMethodFormatter("{x:,.0f}"))
ax2.bar(group_labels, groups["median_duration_min"], color=TEAL)
ax2.set(title="Median duration by passenger group", xlabel="Passenger group", ylabel="Trip duration (minutes)")
save(fig, "09_passenger_groups.png",
     f"Population: {int(groups['trip_count'].sum()):,} trips with valid positive integer passenger counts. 7+ includes all larger reported counts.")

print("[7/7] Complete")
print(f"8 PNG charts saved in: {ASSETS}")
