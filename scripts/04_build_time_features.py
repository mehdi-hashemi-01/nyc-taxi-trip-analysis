import pandas as pd

from settings import CLEAN_FILE, FEATURES_FILE, RESULTS, WEEKDAYS

print("[1/3] Loading quality-retained trips...")
trips = pd.read_csv(CLEAN_FILE, parse_dates=["pickup_datetime", "dropoff_datetime"])
if trips.empty:
    raise ValueError("No retained trips. Run and review step 03.")

print("[2/3] Building time features...")
pickup = trips["pickup_datetime"]
trips["year"] = pickup.dt.year
trips["month"] = pickup.dt.month
trips["year_month"] = pickup.dt.to_period("M").astype(str)
trips["pickup_date"] = pickup.dt.normalize()
trips["weekday_number"] = pickup.dt.dayofweek
trips["weekday"] = pd.Categorical(pickup.dt.day_name(), categories=WEEKDAYS, ordered=True)
trips["hour"] = pickup.dt.hour
trips["is_weekend"] = trips["weekday_number"].ge(5)
trips["duration_min"] = trips["trip_duration"] / 60

trips.to_csv(FEATURES_FILE, index=False, compression={"method": "gzip", "compresslevel": 3})

summary = pd.DataFrame([{
    "retained_rows": len(trips),
    "first_pickup": pickup.min(),
    "last_pickup": pickup.max(),
    "observed_dates": trips["pickup_date"].nunique(),
    "observed_hours_of_day": trips["hour"].nunique()
}])
summary.to_csv(RESULTS / "04_time_feature_summary.csv", index=False)

print("[3/3] Time features")
print(trips[["pickup_datetime", "year", "month", "pickup_date", "weekday",
             "hour", "is_weekend", "duration_min"]].head(10).to_string(index=False))
print(summary.to_string(index=False))
print(f"Saved: {FEATURES_FILE}")
