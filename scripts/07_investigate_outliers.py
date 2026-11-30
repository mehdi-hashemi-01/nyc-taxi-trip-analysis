import numpy as np
import pandas as pd

from settings import FEATURES_FILE, RAW_FILE, RESULTS, PROCESSED
from utils import duration_stats, parse_number, read_features

print("[1/3] Loading the original and quality-retained duration populations...")
trips = read_features(FEATURES_FILE)
raw = pd.read_csv(RAW_FILE, usecols=["trip_duration"], dtype="string", keep_default_na=False)
raw_duration, _, _ = parse_number(raw["trip_duration"])
raw_positive = raw_duration.loc[raw_duration.gt(0)] / 60
duration = trips["duration_min"]

print("[2/3] Flagging statistical outliers...")
q01, q25, q75, q99 = duration.quantile([0.01, 0.25, 0.75, 0.99])
iqr = q75 - q25
lower = q25 - 1.5 * iqr
upper = q75 + 1.5 * iqr

flags = trips[["id", "source_row", "duration_min"]].copy()
flags["iqr_low"] = duration.lt(lower)
flags["iqr_high"] = duration.gt(upper)
flags["below_p01"] = duration.lt(q01)
flags["above_p99"] = duration.gt(q99)
flags["iqr_outlier"] = flags["iqr_low"] | flags["iqr_high"]
flags["outside_p01_p99"] = flags["below_p01"] | flags["above_p99"]
any_flag = flags["iqr_outlier"] | flags["outside_p01_p99"]
flags.loc[any_flag].to_csv(PROCESSED / "07_outlier_trips.csv.gz", index=False)

thresholds = pd.DataFrame([{
    "quality_retained_trips": len(trips),
    "p01_min": q01,
    "q1_min": q25,
    "q3_min": q75,
    "p99_min": q99,
    "iqr_min": iqr,
    "iqr_lower_min": lower,
    "iqr_upper_min": upper,
    "iqr_low_count": int(flags["iqr_low"].sum()),
    "iqr_high_count": int(flags["iqr_high"].sum()),
    "iqr_outlier_count": int(flags["iqr_outlier"].sum()),
    "outside_p01_p99_count": int(flags["outside_p01_p99"].sum())
}])
thresholds.to_csv(RESULTS / "07_outlier_thresholds.csv", index=False)

# Sensitivity scenarios are exploratory, not permanent cleaning rules.
# Raw-positive durations can contain failed IDs, coordinates and timestamps.
scenarios = [
    ("raw_positive_duration", raw_positive, len(raw)),
    ("quality_retained_all", duration, len(duration)),
    ("quality_retained_without_iqr_outliers", duration.loc[~flags["iqr_outlier"]], len(duration)),
    ("quality_retained_p01_to_p99", duration.loc[~flags["outside_p01_p99"]], len(duration)),
    ("quality_retained_1_to_180_min", duration.loc[duration.between(1, 180)], len(duration))
]
rows = []
base_mean = duration.mean()
base_median = duration.median()
for name, subset, reference_count in scenarios:
    stats = duration_stats(subset)
    rows.append({
        "scenario": name,
        "reference_count": reference_count,
        "excluded_count": reference_count - len(subset),
        "excluded_pct": (reference_count - len(subset)) / reference_count * 100 if reference_count else np.nan,
        **stats,
        "mean_change_vs_quality_retained_min": stats["mean_min"] - base_mean,
        "median_change_vs_quality_retained_min": stats["median_min"] - base_median
    })
comparison = pd.DataFrame(rows)
comparison.to_csv(RESULTS / "07_duration_sensitivity.csv", index=False)
assert comparison.loc[1, "trip_count"] == len(trips)

print("[3/3] Sensitivity comparison")
print(thresholds.round(3).to_string(index=False))
print(comparison[["scenario", "trip_count", "excluded_count", "excluded_pct",
                  "mean_min", "median_min", "std_min"]].round(3).to_string(index=False))
print("Statistical outliers may be legitimate trips. The main dataset is unchanged.")
