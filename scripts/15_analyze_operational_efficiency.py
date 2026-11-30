import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import seaborn as sns

from advanced_utils import (
    read_trip_metrics, add_distance_bands, set_plot_style, save_plot,
    DISTANCE_LABELS, BLUE, TEAL
)
from settings import REPORTS, WEEKDAYS

# Illustrative filters for a comparable subset; the full dataset stays unchanged.
MIN_DURATION = 1
MAX_DURATION = 180
MAX_PROXY_KMH = 120
MIN_CELL_TRIPS = 50

print("[1/5] Loading trips and calculating straight-line distance/time...")
trips = read_trip_metrics()
n = len(trips)

# Report each filter independently and sequentially for transparent counts.
conditions = [
    ("inside_approximate_nyc_box", ~trips["outside_nyc_box"]),
    ("duration_1_to_180_minutes", trips["duration_min"].between(MIN_DURATION, MAX_DURATION)),
    ("positive_straight_line_distance", trips["straight_line_km"].gt(0)),
    ("finite_proxy_not_over_120_kmh", np.isfinite(trips["proxy_kmh"]) & trips["proxy_kmh"].le(MAX_PROXY_KMH))
]

print("[2/5] Defining the comparison population...")
keep = pd.Series(True, index=trips.index)
filter_rows = []
for name, condition in conditions:
    before = int(keep.sum())
    keep = keep & condition
    after = int(keep.sum())
    filter_rows.append({
        "condition": name,
        "failed_independent": int((~condition).sum()),
        "entering_step": before,
        "excluded_at_step": before - after,
        "remaining_after_step": after
    })
pd.DataFrame(filter_rows).to_csv(REPORTS / "15_efficiency_filter_counts.csv", index=False)

eligible = trips.loc[keep, ["hour", "weekday", "duration_min", "straight_line_km", "proxy_kmh"]].copy()
population_summary = pd.DataFrame([{
    "quality_retained_trips": n,
    "comparison_trips": len(eligible),
    "excluded_from_comparison": n-len(eligible),
    "comparison_share_pct": len(eligible)/n*100
}])
population_summary.to_csv(REPORTS / "15_efficiency_population.csv", index=False)
assert sum(row["excluded_at_step"] for row in filter_rows) + len(eligible) == n

# Compare the proxy before and after restrictions, rather than hiding excluded trips.
sensitivity = []
for label, population in [("all_quality_retained", trips), ("comparison_population", eligible)]:
    valid_proxy = population.loc[np.isfinite(population["proxy_kmh"]), "proxy_kmh"]
    sensitivity.append({
        "population": label,
        "trip_count": len(population),
        "finite_proxy_count": len(valid_proxy),
        "median_duration_min": population["duration_min"].median(),
        "p90_duration_min": population["duration_min"].quantile(.90),
        "median_straight_line_km": population["straight_line_km"].median(),
        "median_proxy_kmh": valid_proxy.median(),
        "p90_proxy_kmh": valid_proxy.quantile(.90)
    })
pd.DataFrame(sensitivity).to_csv(REPORTS / "15_efficiency_sensitivity.csv", index=False)

print(f"Comparison population: {len(eligible):,} / {n:,} trips")
if eligible.empty:
    print("Warning: no trips pass the illustrative comparison filters.")

print("[3/5] Summarizing by hour, weekday and distance band...")
eligible["distance_band_km"] = add_distance_bands(eligible)

# Compare duration only among similar-distance trips when possible.
def summarize(columns):
    return eligible.groupby(columns, observed=True).agg(
        trip_count=("duration_min", "size"),
        median_distance_km=("straight_line_km", "median"),
        median_duration_min=("duration_min", "median"),
        p90_duration_min=("duration_min", lambda x: x.quantile(.90)),
        median_proxy_kmh=("proxy_kmh", "median"),
        p25_proxy_kmh=("proxy_kmh", lambda x: x.quantile(.25)),
        p75_proxy_kmh=("proxy_kmh", lambda x: x.quantile(.75))
    )


hourly = summarize("hour").reindex(range(24)).rename_axis("hour").reset_index()
weekday = summarize("weekday").reindex(WEEKDAYS).rename_axis("weekday").reset_index()
distance = summarize("distance_band_km").reindex(DISTANCE_LABELS).rename_axis("distance_band_km").reset_index()
full_index = pd.MultiIndex.from_product(
    [range(24), DISTANCE_LABELS], names=["hour", "distance_band_km"]
)
hour_distance = summarize(["hour", "distance_band_km"]).reindex(full_index).reset_index()

for name, table in [
    ("hour", hourly), ("weekday", weekday), ("distance", distance), ("hour_distance", hour_distance)
]:
    table["trip_count"] = table["trip_count"].fillna(0).astype(int)
    table["sufficient_plot_support"] = table["trip_count"] >= MIN_CELL_TRIPS
    table.to_csv(REPORTS / f"15_efficiency_by_{name}.csv", index=False)
    assert table["trip_count"].sum() == len(eligible)

print("[4/5] Plotting hourly distance/time proxy...")
set_plot_style()
fig, ax = plt.subplots(figsize=(11, 5.5))
valid = hourly["trip_count"] >= MIN_CELL_TRIPS
median = hourly["median_proxy_kmh"].where(valid)
lower = hourly["p25_proxy_kmh"].where(valid)
upper = hourly["p75_proxy_kmh"].where(valid)
ax.plot(hourly["hour"], median, marker="o", color=BLUE, linewidth=2, label="Median")
ax.fill_between(hourly["hour"], lower, upper, color="#93C5FD", alpha=.35, label="P25–P75")
ax.set(title="Straight-line distance/time proxy by pickup hour",
       xlabel="Pickup hour", ylabel="Distance/time proxy (km/h)", xticks=range(24))
ax.legend()
if not valid.any():
    ax.text(.5, .52, "No hours meet the minimum trip count", transform=ax.transAxes, ha="center")
save_plot(fig, "15_proxy_speed_by_hour.png",
          f"Comparison population: {len(eligible):,} trips. Hours with < {MIN_CELL_TRIPS} trips omitted. Not measured driving speed.")

print("[5/5] Plotting duration by hour and distance band...")
heatmap = hour_distance.pivot(index="distance_band_km", columns="hour", values="median_duration_min").reindex(DISTANCE_LABELS)
support = hour_distance.pivot(index="distance_band_km", columns="hour", values="trip_count").reindex(DISTANCE_LABELS)
mask = (support < MIN_CELL_TRIPS) | heatmap.isna()

fig, ax = plt.subplots(figsize=(15, 5))
if (~mask).any().any():
    sns.heatmap(heatmap, mask=mask, cmap="YlGnBu", annot=True, fmt=".1f",
                annot_kws={"fontsize": 7}, linewidths=.3, ax=ax,
                cbar_kws={"label": "Median duration (minutes)"})
    ax.tick_params(axis="y", rotation=0)
else:
    ax.text(.5, .5, "No hour-distance cells meet the minimum trip count",
            transform=ax.transAxes, ha="center")
    ax.set_xticks([])
    ax.set_yticks([])
ax.set(title="Median trip duration by pickup hour and distance band",
       xlabel="Pickup hour", ylabel="Straight-line distance band (km)")
save_plot(fig, "15_duration_by_hour_distance.png",
          f"Cells with fewer than {MIN_CELL_TRIPS} comparison trips are blank; compare hours within the same distance band.")

print(population_summary.round(3).to_string(index=False))
print(hourly[["hour", "trip_count", "median_duration_min", "median_proxy_kmh"]].round(2).to_string(index=False))
print("Complete. Speed proxy does not measure driving speed, waiting time, driver productivity, or causation.")
