import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from advanced_utils import read_trip_metrics, set_plot_style, save_plot, DISTANCE_LABELS, BLUE, ORANGE
from operations_utils import (
    comparison_trips, assign_grid_cells, assign_period, PERIODS, EARLY_HOURS,
    AFTERNOON_HOURS, empty_plot, GRID_SIZE
)
from settings import REPORTS, WEEKDAYS

# Match trips with the same directed endpoints, distance band, weekday and vendor.
# A supported stratum needs at least this many trips in EACH period.
MIN_PER_PERIOD = 5
# Sensitivity check: repeat with a higher minimum support.
SUPPORT_LEVELS = [5, 10, 20]

print("[1/5] Defining early-morning and afternoon comparison groups...")
trips = read_trip_metrics()
trips["vendor_id"] = pd.to_numeric(trips["vendor_id"], errors="coerce")
eligible = comparison_trips(trips, "18")
eligible["period"] = assign_period(eligible["hour"])
period_trips = eligible.loc[eligible["period"].isin(PERIODS)].copy()
# Missing vendor IDs are not treated as a known common provider.
valid_vendor = period_trips["vendor_id"].notna() & period_trips["vendor_id"].isin([1, 2])
population = assign_grid_cells(period_trips.loc[valid_vendor].copy())
population["distance_band_km"] = population["distance_band_km"].astype(str)

print("[2/5] Building matched strata...")
keys = ["origin_cell", "destination_cell", "distance_band_km", "weekday", "vendor_id"]
summary = population.groupby(keys + ["period"], observed=True).agg(
    trip_count=("duration_min", "size"),
    median_duration_min=("duration_min", "median"),
    median_distance_km=("straight_line_km", "median")
)
wide = summary.unstack("period").reindex(columns=pd.MultiIndex.from_product(
    [["trip_count", "median_duration_min", "median_distance_km"], PERIODS]))
wide.columns = ["early_count", "afternoon_count", "early_median_min", "afternoon_median_min",
                "early_median_distance_km", "afternoon_median_distance_km"]
wide = wide.reset_index()
for column in ["early_count", "afternoon_count"]:
    wide[column] = wide[column].fillna(0).astype(int)
wide["matched_weight"] = wide[["early_count", "afternoon_count"]].min(axis=1)
wide["afternoon_minus_early_min"] = wide["afternoon_median_min"] - wide["early_median_min"]
wide["afternoon_minus_early_pct"] = (
    100 * wide["afternoon_minus_early_min"] / wide["early_median_min"].where(wide["early_median_min"] > 0)
)
matched = wide.loc[wide["matched_weight"].ge(MIN_PER_PERIOD)].copy()
matched.to_csv(REPORTS / "18_matched_strata.csv", index=False)

# Use identical weights for both periods, reducing differences in stratum mix.
# This is a weighted average of stratum medians, NOT the median of pooled trips.
def summarize_match(table):
    weights = table["matched_weight"]
    total_weight = weights.sum()
    result = {
        "matched_strata": len(table),
        "early_supported_trips": int(table["early_count"].sum()),
        "afternoon_supported_trips": int(table["afternoon_count"].sum()),
        "common_weight_per_period": int(total_weight)
    }
    for source, target in [
        ("early_median_min", "weighted_early_median_min"),
        ("afternoon_median_min", "weighted_afternoon_median_min"),
        ("early_median_distance_km", "weighted_early_median_distance_km"),
        ("afternoon_median_distance_km", "weighted_afternoon_median_distance_km")
    ]:
        result[target] = float(np.average(table[source], weights=weights)) if total_weight else np.nan
    early = result["weighted_early_median_min"]
    difference = result["weighted_afternoon_median_min"] - early
    result["adjusted_difference_min"] = difference
    result["adjusted_difference_pct"] = 100 * difference / early if early > 0 else np.nan
    result["afternoon_slower_weight_pct"] = (
        100 * weights.loc[table["afternoon_minus_early_min"] > 0].sum() / total_weight
        if total_weight else np.nan
    )
    return result


print("[3/5] Reporting raw and adjusted comparisons...")
early = population.loc[population["period"].eq(PERIODS[0]), "duration_min"]
afternoon = population.loc[population["period"].eq(PERIODS[1]), "duration_min"]
raw = {
    "early_hours": "04–06", "afternoon_hours": "16–18",
    "grid_size_degrees": GRID_SIZE, "minimum_per_period": MIN_PER_PERIOD,
    "period_trips_before_vendor_check": len(period_trips),
    "excluded_unknown_vendor": len(period_trips) - len(population),
    "early_all_trips": len(early), "afternoon_all_trips": len(afternoon),
    "raw_early_median_min": early.median(),
    "raw_afternoon_median_min": afternoon.median(),
    "raw_median_difference_min": afternoon.median() - early.median(),
    "all_strata": len(wide), "strata_with_both_periods": int(wide["matched_weight"].gt(0).sum())
}
raw.update(summarize_match(matched))
raw["early_supported_share_pct"] = 100 * raw["early_supported_trips"] / len(early) if len(early) else np.nan
raw["afternoon_supported_share_pct"] = 100 * raw["afternoon_supported_trips"] / len(afternoon) if len(afternoon) else np.nan
overall = pd.DataFrame([raw])
overall.to_csv(REPORTS / "18_controlled_comparison.csv", index=False)

tables = {}
for group, labels in [("distance_band_km", DISTANCE_LABELS), ("weekday", WEEKDAYS), ("vendor_id", [1, 2])]:
    rows = []
    for label in labels:
        rows.append({group: label, **summarize_match(matched.loc[matched[group].eq(label)])})
    tables[group] = pd.DataFrame(rows)
    tables[group].to_csv(REPORTS / f"18_controlled_by_{group}.csv", index=False)

sensitivity = pd.DataFrame([
    {"minimum_per_period": minimum, **summarize_match(wide.loc[wide["matched_weight"].ge(minimum)])}
    for minimum in SUPPORT_LEVELS
])
sensitivity.to_csv(REPORTS / "18_matching_sensitivity.csv", index=False)
assert matched["early_count"].sum() <= len(early)
assert matched["afternoon_count"].sum() <= len(afternoon)

print("[4/5] Plotting adjusted results...")
set_plot_style()
fig, ax = plt.subplots(figsize=(10, 5.5))
if len(early) and len(afternoon):
    labels = ["Unadjusted pooled\ntrip medians", "Matched weighted\nstratum medians"]
    x = np.arange(2)
    a = [raw["raw_early_median_min"], raw["weighted_early_median_min"]]
    b = [raw["raw_afternoon_median_min"], raw["weighted_afternoon_median_min"]]
    ax.bar(x - .18, a, .36, color=BLUE, label="04–06")
    ax.bar(x + .18, b, .36, color=ORANGE, label="16–18")
    ax.set_xticks(x, labels)
    ax.legend()
    if matched.empty:
        ax.text(1, .1, "No supported strata", ha="center", transform=ax.get_xaxis_transform())
else:
    empty_plot(ax, "Both comparison periods need recorded trips.")
ax.set(title="Unadjusted and matched duration comparisons", ylabel="Duration (min)")
save_plot(fig, "18_raw_vs_adjusted_duration.png",
          f"Matched strata: {len(matched):,}; common weights: {raw['common_weight_per_period']:,}. "
          "The matched result is a different estimand and population.")

distance = tables["distance_band_km"]
fig, ax = plt.subplots(figsize=(11, 5.5))
valid = distance["matched_strata"].gt(0)
if valid.any():
    values = distance["adjusted_difference_min"].where(valid)
    ax.bar(distance["distance_band_km"], values, color=[ORANGE if v > 0 else BLUE for v in values])
    for i, row in distance.iterrows():
        if row["matched_strata"] > 0:
            value = row["adjusted_difference_min"]
            ax.annotate(f"{value:+.1f}", (i, value), xytext=(0, 5 if value >= 0 else -5),
                        textcoords="offset points", ha="center", va="bottom" if value >= 0 else "top")
    ax.axhline(0, color="#64748B", linewidth=1)
else:
    empty_plot(ax, "No supported distance groups.")
ax.set(title="Adjusted afternoon minus early-morning duration", xlabel="Straight-line distance band (km)",
       ylabel="Difference in weighted stratum medians (min)")
save_plot(fig, "18_controlled_difference_by_distance.png",
          f"At least {MIN_PER_PERIOD} trips per period and stratum. Missing bars: no overlap, not zero effect.")

print("[5/5] Controlled comparison summary")
print(overall.round(3).to_string(index=False))
print(sensitivity.round(3).to_string(index=False))
print("Complete. This controls measured trip mix, not exact road paths, weather, or causal traffic effects.")
