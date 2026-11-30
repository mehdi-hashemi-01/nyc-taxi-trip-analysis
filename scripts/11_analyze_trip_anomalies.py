import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.ticker as ticker

from advanced_utils import read_trip_metrics, set_plot_style, save_plot, BLUE, ORANGE
from settings import REPORTS, PROCESSED

# Illustrative operational flags for review, not universal validity rules.
SHORT_MIN = 1
LONG_MIN = 180
VERY_LONG_MIN = 24 * 60
LONG_DISTANCE_KM = 60
HIGH_PROXY_KMH = 120

print("[1/5] Loading quality-retained trips and calculating distance...")
trips = read_trip_metrics()
n = len(trips)
print(f"Trips: {n:,}")

print("[2/5] Flagging unusually short/long trips and questionable locations...")
flags = pd.DataFrame({
    "duration_under_1_min": trips["duration_min"] < SHORT_MIN,
    "duration_over_180_min": trips["duration_min"] > LONG_MIN,
    "duration_over_24_hours": trips["duration_min"] > VERY_LONG_MIN,
    "zero_straight_line_distance": trips["straight_line_km"] == 0,
    "outside_approximate_nyc_box": trips["outside_nyc_box"],
    "distance_over_60_km": trips["straight_line_km"] > LONG_DISTANCE_KM,
    "proxy_speed_over_120_kmh": trips["proxy_kmh"] > HIGH_PROXY_KMH,
    "invalid_passenger_count": ~trips["passenger_quality_ok"],
    "passenger_count_over_6": trips["passenger_quality_ok"] & trips["passenger_count"].gt(6)
})
any_flag = flags.any(axis=1)

descriptions = [
    "Duration < 1 minute", "Duration > 180 minutes",
    "Duration > 24 hours (subset of >180 min)", "Zero straight-line distance",
    "Outside approximate NYC box", "Straight-line distance > 60 km",
    "Distance/time proxy > 120 km/h", "Missing or invalid passenger count",
    "Reported passenger count > 6"
]
summary = pd.DataFrame({
    "flag": flags.columns,
    "definition": descriptions,
    "flagged_trips": flags.sum().to_numpy()
})
summary["flagged_pct"] = summary["flagged_trips"] / n * 100
summary.to_csv(REPORTS / "11_anomaly_summary.csv", index=False)

overview = pd.DataFrame([{
    "quality_retained_trips": n,
    "trips_with_any_flag": int(any_flag.sum()),
    "trips_with_any_flag_pct": any_flag.mean() * 100,
    "trips_with_multiple_flags": int(flags.sum(axis=1).gt(1).sum()),
    "trips_without_flags": int((~any_flag).sum())
}])
overview.to_csv(REPORTS / "11_anomaly_overview.csv", index=False)

# Co-occurrence counts: flags are not mutually exclusive.
flag_int = flags.astype("int64")
overlap = flag_int.T @ flag_int
overlap.to_csv(REPORTS / "11_anomaly_overlap.csv", index_label="flag")
del flag_int

print("[3/5] Comparing anomaly rates by record provider and forwarding flag...")
for column in ["vendor_id", "store_and_fwd_flag"]:
    grouped_flags = flags.assign(group=trips[column].fillna("unknown").astype(str))
    groups = grouped_flags.groupby("group")
    sizes = groups.size()
    counts = groups[flags.columns.tolist()].sum()
    rows = []
    for group, group_count in sizes.items():
        for flag in flags.columns:
            count = int(counts.loc[group, flag])
            rows.append({
                column: group, "group_trip_count": int(group_count), "flag": flag,
                "flagged_trips": count, "flagged_pct_within_group": count / group_count * 100
            })
    pd.DataFrame(rows).to_csv(REPORTS / f"11_anomalies_by_{column}.csv", index=False)

print("[4/5] Exporting flagged records and extreme examples...")
review_columns = [
    "source_row", "id", "vendor_id", "store_and_fwd_flag", "pickup_datetime",
    "duration_min", "straight_line_km", "proxy_kmh", "passenger_count",
    "pickup_longitude", "pickup_latitude", "dropoff_longitude", "dropoff_latitude"
]
flagged = pd.concat([trips.loc[any_flag, review_columns], flags.loc[any_flag]], axis=1)
flagged.to_csv(PROCESSED / "11_flagged_trips.csv.gz", index=False,
               compression={"method": "gzip", "compresslevel": 3})

examples = []
for label, column, largest in [
    ("longest_duration", "duration_min", True),
    ("shortest_duration", "duration_min", False),
    ("longest_distance", "straight_line_km", True),
    ("highest_speed_proxy", "proxy_kmh", True)
]:
    rows = (trips.nlargest(25, column) if largest else trips.nsmallest(25, column))
    example = rows[review_columns].copy()
    example.insert(0, "review_category", label)
    examples.append(example)
pd.concat(examples, ignore_index=True).to_csv(PROCESSED / "11_extreme_examples.csv", index=False)

# Separate, mutually exclusive duration bands for a complete count.
bands = pd.cut(trips["duration_min"], bins=[0, 1, 5, 15, 30, 60, 180, 1440, np.inf],
              labels=["<1", "1–<5", "5–<15", "15–<30", "30–<60",
                      "60–<180", "180–<1440", "1440+"], right=False)
band_counts = bands.value_counts(sort=False).rename_axis("duration_band_min").reset_index(name="trip_count")
band_counts["share_pct"] = band_counts["trip_count"] / n * 100
band_counts.to_csv(REPORTS / "11_duration_bands.csv", index=False)

assert int(band_counts["trip_count"].sum()) == n
assert int(overview["trips_with_any_flag"].iloc[0] + overview["trips_without_flags"].iloc[0]) == n

print("[5/5] Creating anomaly charts...")
set_plot_style()
plot_data = summary.sort_values("flagged_trips")
fig, ax = plt.subplots(figsize=(11, 6))
bars = ax.barh(plot_data["definition"], plot_data["flagged_trips"], color=BLUE)
ax.bar_label(bars, labels=[f"{v:,}" for v in plot_data["flagged_trips"]], padding=4)
ax.set(title="Trip anomaly flags", xlabel="Flagged records", ylabel="")
ax.xaxis.set_major_formatter(ticker.StrMethodFormatter("{x:,.0f}"))
ax.set_xlim(0, max(1, plot_data["flagged_trips"].max()) * 1.20)
save_plot(fig, "11_anomaly_counts.png",
          f"Population: {n:,} retained trips. Flags can overlap; suspicious values are not automatically invalid.")

fig, ax = plt.subplots(figsize=(11, 5))
bars = ax.bar(band_counts["duration_band_min"], band_counts["trip_count"],
              color=[ORANGE if i in [0, 6, 7] else BLUE for i in range(len(band_counts))])
ax.set_yscale("symlog", linthresh=1)
ax.bar_label(bars, labels=[f"{v:,}" for v in band_counts["trip_count"]], padding=3, fontsize=9)
ax.set(title="Trip counts across duration bands", xlabel="Recorded duration (minutes)",
       ylabel="Trip count (symlog scale)")
ax.set_ylim(0, max(1, band_counts["trip_count"].max()) * 3)
save_plot(fig, "11_duration_bands.png", "Non-overlapping duration bands; a symmetric-log scale keeps rare extremes visible.")

print("\n", overview.to_string(index=False))
print(summary[["flag", "flagged_trips", "flagged_pct"]].round(4).to_string(index=False))
print("Complete. No trip was removed from the main dataset.")
