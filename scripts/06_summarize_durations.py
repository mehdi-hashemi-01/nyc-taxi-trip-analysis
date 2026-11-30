import pandas as pd

from settings import FEATURES_FILE, RESULTS, WEEKDAYS
from utils import duration_stats, read_features

print("[1/3] Loading retained trips...")
trips = read_features(FEATURES_FILE)

print("[2/3] Calculating summary statistics (minutes)...")
overall = pd.DataFrame([duration_stats(trips["duration_min"])])
overall.to_csv(RESULTS / "06_duration_overall.csv", index=False)

# Use the same statistics for every group.
for column, order in [
    ("weekday", WEEKDAYS),
    ("hour", range(24)),
    ("year_month", None),
    ("vendor_id", None)
]:
    rows = []
    for group, subset in trips.groupby(column, observed=True, dropna=False):
        rows.append({column: group, **duration_stats(subset["duration_min"])})
    summary = pd.DataFrame(rows)
    if order is not None:
        summary = summary.set_index(column).reindex(order).rename_axis(column).reset_index()
        summary["trip_count"] = summary["trip_count"].fillna(0).astype(int)
    summary.to_csv(RESULTS / f"06_duration_by_{column}.csv", index=False)
    print(f"Exported: {column} ({len(summary)} groups)")

print("[3/3] Overall duration")
print(overall.round(3).to_string(index=False))
print("Standard deviation uses the sample definition (ddof=1).")
print("IQR = P75 - P25. Long valid trips are included.")
