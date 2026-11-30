import matplotlib
matplotlib.use("Agg")
import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns

from advanced_utils import read_trip_metrics, set_plot_style, save_plot, DISTANCE_LABELS, BLUE, ORANGE, TEAL
from operations_utils import comparison_trips, duration_summary, add_reliability, MIN_PLOT_TRIPS, empty_plot
from settings import REPORTS, WEEKDAYS

print("[1/4] Loading trips and defining the comparison population...")
trips = read_trip_metrics()
eligible = comparison_trips(trips, "16")

print("[2/4] Calculating travel-time percentiles and reliability buffers...")
overall = []
for name, data in [("all_retained", trips), ("comparison_population", eligible)]:
    table = duration_summary(data.assign(population=name), ["population"])
    overall.append(table)
overall = add_reliability(pd.concat(overall, ignore_index=True))
overall.to_csv(REPORTS / "16_reliability_overall.csv", index=False)

groups = [
    ("hour", ["hour"], pd.Index(range(24), name="hour")),
    ("weekday", ["weekday"], pd.Index(WEEKDAYS, name="weekday")),
    ("distance", ["distance_band_km"], pd.Index(DISTANCE_LABELS, name="distance_band_km")),
    ("hour_distance", ["hour", "distance_band_km"], pd.MultiIndex.from_product(
        [range(24), DISTANCE_LABELS], names=["hour", "distance_band_km"])),
    ("weekday_hour", ["weekday", "hour"], pd.MultiIndex.from_product(
        [WEEKDAYS, range(24)], names=["weekday", "hour"]))
]
tables = {}
for name, columns, index in groups:
    result = duration_summary(eligible, columns).set_index(columns).reindex(index).reset_index()
    result["trip_count"] = result["trip_count"].fillna(0).astype(int)
    result = add_reliability(result)
    result.to_csv(REPORTS / f"16_reliability_by_{name}.csv", index=False)
    assert result["trip_count"].sum() == len(eligible)
    tables[name] = result

# Rank supported hour-distance groups by additional minutes above the median.
ranking = tables["hour_distance"].loc[tables["hour_distance"]["sufficient_plot_support"]]
ranking = ranking.sort_values("buffer_p95_min", ascending=False)
ranking.to_csv(REPORTS / "16_largest_reliability_buffers.csv", index=False)

print("[3/4] Creating reliability charts...")
set_plot_style()
hourly = tables["hour"]
valid = hourly["sufficient_plot_support"]
fig, ax = plt.subplots(figsize=(12, 5.5))
if valid.any():
    for column, label, color in [
        ("median_duration_min", "P50 (median)", BLUE),
        ("p90_duration_min", "P90", TEAL),
        ("p95_duration_min", "P95", ORANGE)
    ]:
        ax.plot(hourly["hour"], hourly[column].where(valid), marker="o", label=label, color=color)
    ax.fill_between(hourly["hour"], hourly["median_duration_min"].where(valid),
                    hourly["p95_duration_min"].where(valid), color="#FDBA74", alpha=.20)
    ax.legend()
    ax.set_xticks(range(24))
else:
    empty_plot(ax, "No hours meet the minimum trip count.")
ax.set(title="Recorded trip duration percentiles by pickup hour", xlabel="Pickup hour", ylabel="Duration (min)")
save_plot(fig, "16_hourly_duration_reliability.png",
          f"Comparison: {len(eligible):,} trips. Minimum {MIN_PLOT_TRIPS} per group. Trip mix differs across hours.")

distance = tables["distance"]
fig, ax = plt.subplots(figsize=(11, 5.5))
labels = distance["distance_band_km"]
valid = distance["sufficient_plot_support"]
if valid.any():
    ax.bar(labels, distance["median_duration_min"].where(valid), color=BLUE, label="Median")
    ax.bar(labels, distance["buffer_p95_min"].where(valid),
           bottom=distance["median_duration_min"].where(valid), color="#FDBA74", label="Additional time to P95")
    ax.legend()
else:
    empty_plot(ax, "No distance groups meet the minimum trip count.")
ax.set(title="Typical duration and additional time to the 95th percentile",
       xlabel="Straight-line distance band (km)", ylabel="Duration (min)")
save_plot(fig, "16_buffer_by_distance.png",
          f"Comparison: {len(eligible):,} trips. Empirical percentiles, not guaranteed journey times or prediction intervals.")

heat = tables["hour_distance"].pivot(index="distance_band_km", columns="hour", values="buffer_p95_min").reindex(DISTANCE_LABELS)
counts = tables["hour_distance"].pivot(index="distance_band_km", columns="hour", values="trip_count").reindex(DISTANCE_LABELS)
mask = heat.isna() | counts.lt(MIN_PLOT_TRIPS)
fig, ax = plt.subplots(figsize=(15, 5.5))
if (~mask).any().any():
    sns.heatmap(heat, mask=mask, cmap="YlOrRd", annot=True, fmt=".1f", ax=ax,
                annot_kws={"fontsize": 8}, cbar_kws={"label": "P95 minus P50 (min)"})
    ax.tick_params(axis="y", rotation=0)
else:
    empty_plot(ax, "No hour-distance groups meet the minimum trip count.")
ax.set(title="Travel-time reliability buffer by hour and distance", xlabel="Pickup hour", ylabel="Straight-line distance band (km)")
save_plot(fig, "16_reliability_buffer_heatmap.png",
          f"Historical P95–P50 buffer; cells with fewer than {MIN_PLOT_TRIPS} trips are hidden.")

print("[4/4] Reliability summary")
print(overall.round(3).to_string(index=False))
print(ranking.head(10).round(2).to_string(index=False))
print("Complete. These percentiles describe observed trips, not arrival guarantees.")
