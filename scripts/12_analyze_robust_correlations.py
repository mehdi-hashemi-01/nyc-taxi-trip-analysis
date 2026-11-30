import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from advanced_utils import (
    read_trip_metrics, add_distance_bands, set_plot_style, save_plot,
    BLUE, TEAL, ORANGE, DISTANCE_LABELS
)
from settings import REPORTS

print("[1/4] Loading trip durations and straight-line distances...")
trips = read_trip_metrics()
n = len(trips)
duration = trips["duration_min"]
distance = trips["straight_line_km"]

p01, q1, q3, p99 = duration.quantile([0.01, 0.25, 0.75, 0.99])
iqr = q3 - q1
iqr_low, iqr_high = q1 - 1.5 * iqr, q3 + 1.5 * iqr
distance_p99 = distance.quantile(0.99)

inside_nyc = ~trips["outside_nyc_box"]
normal_duration = duration.between(1, 180)
normal_distance = (distance > 0) & (distance <= distance_p99)
combined = inside_nyc & normal_duration & normal_distance

thresholds = pd.DataFrame([{
    "quality_retained_trips": n,
    "duration_p01_min": p01,
    "duration_p99_min": p99,
    "duration_iqr_lower_min": iqr_low,
    "duration_iqr_upper_min": iqr_high,
    "distance_p99_km": distance_p99,
    "combined_min_duration": 1,
    "combined_max_duration": 180
}])
thresholds.to_csv(REPORTS / "12_correlation_thresholds.csv", index=False)

# Change one condition at a time, then combine the illustrative restrictions.
scenarios = [
    ("all_retained", "All retained", pd.Series(True, index=trips.index)),
    ("inside_nyc_box", "Inside NYC box", inside_nyc),
    ("duration_1_to_180_min", "1–180 min", normal_duration),
    ("duration_p01_to_p99", "Duration P01–P99", duration.between(p01, p99)),
    ("duration_within_iqr_fences", "Within IQR fences", duration.between(iqr_low, iqr_high)),
    ("positive_distance_to_p99", "Distance >0 to P99", normal_distance),
    ("combined", "Combined filters", combined)
]

print("[2/4] Comparing correlations across populations...")
rows = []
for scenario, label, mask in scenarios:
    pair = trips.loc[mask, ["straight_line_km", "duration_min"]].dropna()
    x = pair["straight_line_km"]
    y = pair["duration_min"]
    if len(pair) >= 2 and x.nunique() > 1 and y.nunique() > 1:
        pearson = x.corr(y, method="pearson")
        spearman = x.corr(y, method="spearman")
        log_pearson = np.log1p(x).corr(np.log1p(y), method="pearson")
    else:
        pearson = spearman = log_pearson = np.nan
    rows.append({
        "scenario": scenario,
        "label": label,
        "reference_trips": n,
        "paired_trips": len(pair),
        "excluded_trips": n-len(pair),
        "excluded_pct": (n-len(pair))/n*100,
        "pearson_r": pearson,
        "spearman_rho": spearman,
        "log1p_pearson_r": log_pearson
    })
    print(f"{label:24s} | n={len(pair):,} | Pearson={pearson:.4f} | Spearman={spearman:.4f}")

results = pd.DataFrame(rows)
results["pearson_change_vs_all"] = results["pearson_r"] - results.loc[0, "pearson_r"]
results["spearman_change_vs_all"] = results["spearman_rho"] - results.loc[0, "spearman_rho"]
results.to_csv(REPORTS / "12_robust_correlations.csv", index=False)

print("[3/4] Summarizing duration within distance bands...")
# Use the same combined population as the last scenario.
subset = trips.loc[combined, ["straight_line_km", "duration_min"]].copy()
subset["distance_band_km"] = add_distance_bands(subset)
bands = subset.groupby("distance_band_km", observed=False).agg(
    trip_count=("duration_min", "size"),
    median_distance_km=("straight_line_km", "median"),
    median_duration_min=("duration_min", "median"),
    p25_duration_min=("duration_min", lambda x: x.quantile(.25)),
    p75_duration_min=("duration_min", lambda x: x.quantile(.75)),
    p90_duration_min=("duration_min", lambda x: x.quantile(.90))
).reindex(DISTANCE_LABELS).rename_axis("distance_band_km").reset_index()
bands["trip_count"] = bands["trip_count"].fillna(0).astype(int)
bands.to_csv(REPORTS / "12_duration_by_distance_band.csv", index=False)
assert bands["trip_count"].sum() == int(combined.sum())

print("[4/4] Creating comparison charts...")
set_plot_style()
fig, ax = plt.subplots(figsize=(12, 6))
x = np.arange(len(results))
width = .25
ax.bar(x-width, results["pearson_r"], width, label="Pearson", color=BLUE)
ax.bar(x, results["spearman_rho"], width, label="Spearman", color=TEAL)
ax.bar(x+width, results["log1p_pearson_r"], width, label="Pearson (log1p)", color=ORANGE)
ax.axhline(0, color="#64748B", linewidth=.8)
ax.set(title="Distance–duration correlations under alternative filters",
       ylabel="Correlation coefficient", ylim=(-1, 1.08))
ax.set_xticks(x, labels=[f"{label}\n(n={count:,})" for label, count in zip(results["label"], results["paired_trips"])],
              rotation=17, ha="right")
ax.legend(loc="lower right")
save_plot(fig, "12_robust_correlation_comparison.png",
          "Each scenario is compared with the full retained population. Log1p Pearson uses ln(1 + distance) and ln(1 + duration).")

fig, ax = plt.subplots(figsize=(10, 5))
valid = bands.loc[bands["trip_count"] > 0]
x = np.arange(len(valid))
ax.vlines(x, valid["p25_duration_min"], valid["p75_duration_min"],
          color="#93C5FD", linewidth=8, label="P25–P75")
ax.scatter(x, valid["median_duration_min"], color=BLUE, s=60, zorder=3, label="Median")
ax.set_xticks(x, labels=[f"{band}\n(n={count:,})" for band, count in zip(valid["distance_band_km"], valid["trip_count"])])
ax.set(title="Duration within straight-line distance bands", xlabel="Distance band (km)", ylabel="Trip duration (min)")
if not valid.empty:
    ax.legend()
else:
    ax.text(.5, .5, "No eligible trips in combined population", transform=ax.transAxes, ha="center")
save_plot(fig, "12_duration_by_distance_band.png",
          f"Combined population: {len(subset):,} trips; intervals show the middle 50%, not confidence intervals.")

print("Complete. Differences between scenarios are descriptive, not causal.")
