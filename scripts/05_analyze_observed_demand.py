import numpy as np
import pandas as pd

from settings import FEATURES_FILE, RESULTS, WEEKDAYS
from utils import read_features

print("[1/3] Loading retained trips...")
trips = read_features(FEATURES_FILE)

print("[2/3] Building calendar, daily and hourly counts...")
dates = pd.date_range(trips["pickup_date"].min(), trips["pickup_date"].max(), freq="D")
hours = range(24)

# Include days and hours with zero observed records; this is not proof of zero demand.
calendar = pd.MultiIndex.from_product([dates, hours], names=["pickup_date", "hour"])
date_hour = trips.groupby(["pickup_date", "hour"]).size().reindex(calendar, fill_value=0)
date_hour = date_hour.rename("observed_trip_count").reset_index()
date_hour["weekday"] = date_hour["pickup_date"].dt.day_name()
date_hour["boundary_date"] = date_hour["pickup_date"].isin([dates[0], dates[-1]])
date_hour["zero_observed_records"] = date_hour["observed_trip_count"].eq(0)
date_hour.to_csv(RESULTS / "05_date_hour_coverage.csv", index=False)

daily = date_hour.groupby("pickup_date", as_index=False).agg(
    observed_trip_count=("observed_trip_count", "sum"),
    zero_record_hours=("zero_observed_records", "sum"),
    boundary_date=("boundary_date", "first")
)
daily["weekday"] = daily["pickup_date"].dt.day_name()
daily["zero_records"] = daily["observed_trip_count"].eq(0)
daily.to_csv(RESULTS / "05_daily_demand.csv", index=False)

# First and last calendar dates may represent partially covered days.
# Include zero-record interior dates in the calendar denominator.
interior = date_hour.loc[~date_hour["boundary_date"]].copy()
active_dates = daily.loc[~daily["boundary_date"] & ~daily["zero_records"], "pickup_date"]
active = interior.loc[interior["pickup_date"].isin(active_dates)]
n_dates = interior["pickup_date"].nunique()
n_active_dates = len(active_dates)

hourly = date_hour.groupby("hour")["observed_trip_count"].sum().reindex(hours).to_frame()
hourly.columns = ["observed_trip_count"]
hourly["interior_trip_count"] = interior.groupby("hour")["observed_trip_count"].sum().reindex(hours, fill_value=0)
hourly["interior_calendar_dates"] = n_dates
hourly["interior_active_dates"] = n_active_dates
hourly["mean_trips_per_interior_calendar_date"] = hourly["interior_trip_count"] / n_dates if n_dates else np.nan
hourly["mean_trips_per_interior_active_date"] = (
    active.groupby("hour")["observed_trip_count"].sum().reindex(hours, fill_value=0) / n_active_dates
    if n_active_dates else np.nan
)
hourly["interior_zero_record_hours"] = interior.groupby("hour")["zero_observed_records"].sum().reindex(hours, fill_value=0)
hourly.reset_index().to_csv(RESULTS / "05_hourly_demand.csv", index=False)

# Normalize weekday comparisons by how often each weekday occurs in the calendar.
weekday_counts = daily.groupby("weekday")["observed_trip_count"].sum().reindex(WEEKDAYS, fill_value=0)
weekday = weekday_counts.rename("observed_trip_count").to_frame()
weekday.index.name = "weekday"
interior_daily = daily.loc[~daily["boundary_date"]]
weekday["interior_calendar_dates"] = interior_daily.groupby("weekday").size().reindex(WEEKDAYS, fill_value=0)
weekday["interior_active_dates"] = interior_daily.loc[~interior_daily["zero_records"]].groupby("weekday").size().reindex(WEEKDAYS, fill_value=0)
weekday["interior_trip_count"] = interior_daily.groupby("weekday")["observed_trip_count"].sum().reindex(WEEKDAYS, fill_value=0)
weekday["mean_trips_per_interior_calendar_date"] = weekday["interior_trip_count"] / weekday["interior_calendar_dates"].replace(0, np.nan)
weekday["mean_trips_per_interior_active_date"] = weekday["interior_trip_count"] / weekday["interior_active_dates"].replace(0, np.nan)
weekday.reset_index().to_csv(RESULTS / "05_weekday_demand.csv", index=False)

weekday_hour_index = pd.MultiIndex.from_product([WEEKDAYS, hours], names=["weekday", "hour"])
weekday_hour = interior.groupby(["weekday", "hour"])["observed_trip_count"].sum()
weekday_hour = weekday_hour.reindex(weekday_hour_index, fill_value=0).rename("interior_trip_count").reset_index()
weekday_hour["interior_calendar_dates"] = weekday_hour["weekday"].map(weekday["interior_calendar_dates"])
weekday_hour["mean_trips_per_interior_calendar_date"] = weekday_hour["interior_trip_count"] / weekday_hour["interior_calendar_dates"].replace(0, np.nan)
weekday_hour["observed_trip_count"] = date_hour.groupby(["weekday", "hour"])["observed_trip_count"].sum().reindex(weekday_hour_index, fill_value=0).to_numpy()
weekday_hour.to_csv(RESULTS / "05_weekday_hour_demand.csv", index=False)

coverage = pd.DataFrame([{
    "retained_trips": len(trips),
    "first_date": dates[0].date(),
    "last_date": dates[-1].date(),
    "calendar_dates": len(dates),
    "zero_record_dates": int(daily["zero_records"].sum()),
    "zero_record_date_hours": int(date_hour["zero_observed_records"].sum()),
    "interior_calendar_dates": n_dates,
    "interior_active_dates": n_active_dates,
    "interior_zero_record_dates": n_dates - n_active_dates,
    "interior_zero_record_date_hours": int(interior["zero_observed_records"].sum())
}])
coverage.to_csv(RESULTS / "05_coverage_summary.csv", index=False)

assert daily["observed_trip_count"].sum() == len(trips)
assert hourly["observed_trip_count"].sum() == len(trips)
assert weekday_hour["observed_trip_count"].sum() == len(trips)

print("[3/3] Coverage and observed demand")
print(coverage.to_string(index=False))
print(hourly[["observed_trip_count", "mean_trips_per_interior_calendar_date"]].to_string())
print("Zero record slots may reflect sampling or coverage, not necessarily zero demand.")
print(f"Saved to: {RESULTS}")
