from pathlib import Path

import pandas as pd


ROOT = Path(__file__).resolve().parents[1]
DATA_FILE = ROOT / "data" / "raw" / "train.csv"
OUTPUT_DIR = ROOT / "reports" / "tables"

print("Previous step: repository setup and dataset selection.")
print("Current step: inspect the raw file without changing any records.")

if not DATA_FILE.exists():
    raise SystemExit("Place the extracted train.csv in data/raw/ and run again.")

trips = pd.read_csv(DATA_FILE)
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

expected_columns = [
    "id", "vendor_id", "pickup_datetime", "dropoff_datetime",
    "passenger_count", "pickup_longitude", "pickup_latitude",
    "dropoff_longitude", "dropoff_latitude", "store_and_fwd_flag",
    "trip_duration",
]

schema = pd.DataFrame({
    "column": expected_columns,
    "present": [column in trips.columns for column in expected_columns],
})
schema.to_csv(OUTPUT_DIR / "01_schema_check.csv", index=False)

profile = pd.DataFrame({
    "dtype": trips.dtypes.astype(str),
    "missing_count": trips.isna().sum(),
    "missing_percent": trips.isna().mean().mul(100).round(2),
    "unique_count": trips.nunique(),
})
profile.index.name = "column"
profile.to_csv(OUTPUT_DIR / "01_column_profile.csv")

summary = pd.DataFrame({
    "metric": ["rows", "columns", "exact_duplicate_rows", "duplicate_non_null_ids", "missing_ids"],
    "value": [
        len(trips),
        len(trips.columns),
        int(trips.duplicated().sum()),
        int(trips["id"].dropna().duplicated().sum()) if "id" in trips else pd.NA,
        int(trips["id"].isna().sum()) if "id" in trips else pd.NA,
    ],
})
summary.to_csv(OUTPUT_DIR / "01_dataset_summary.csv", index=False)
trips.head(10).to_csv(OUTPUT_DIR / "01_preview.csv", index=False)

numeric = trips.select_dtypes(include="number")
if not numeric.empty:
    stats = numeric.describe(percentiles=[0.01, 0.25, 0.5, 0.75, 0.95, 0.99]).T
    stats.index.name = "column"
    stats.to_csv(OUTPUT_DIR / "01_numeric_summary.csv")

print("\nDataset summary")
print(summary.to_string(index=False))
print("\nColumn profile")
print(profile.to_string())
missing_columns = [column for column in expected_columns if column not in trips.columns]
extra_columns = [column for column in trips.columns if column not in expected_columns]
print("\nMissing expected columns:", missing_columns)
print("Extra columns:", extra_columns)
print("\nReports saved to:", OUTPUT_DIR)
print("Next step: review these reports, then check timestamps and record validity.")
