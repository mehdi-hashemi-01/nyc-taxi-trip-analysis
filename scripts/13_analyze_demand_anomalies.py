import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.ticker as ticker

from advanced_utils import set_plot_style, save_plot, BLUE, TEAL, ORANGE
from settings import REPORTS

# Robust z-score threshold and minimum number of reference weekdays.
Z_THRESHOLD = 3.5
MIN_PEER_DAYS = 5

print("[1/4] Loading daily observed counts from step 05...")
daily_path = REPORTS / "05_daily_demand.csv"
if not daily_path.exists():
    raise FileNotFoundError(f"Run step 05 first: {daily_path}")
daily = pd.read_csv(daily_path, parse_dates=["pickup_date"]).sort_values("pickup_date").reset_index(drop=True)
if daily.empty:
    raise ValueError("No daily counts available.")

# Same weekday comparison avoids treating regular weekly cycles as anomalies.
# Exclude potentially partial boundary dates and the target date itself.
daily["weekday_reference_days"] = 0
daily["weekday_reference_median"] = np.nan
daily["weekday_reference_mad"] = np.nan
daily["difference_from_reference"] = np.nan
daily["difference_pct"] = np.nan
daily["robust_z"] = np.nan
daily["anomaly_status"] = "insufficient_reference"

print("[2/4] Calculating weekday-adjusted robust anomaly scores...")
for i, row in daily.iterrows():
    if row["boundary_date"]:
        daily.loc[i, "anomaly_status"] = "boundary_date"
        continue

    peers = daily.loc[
        (~daily["boundary_date"])
        & daily["weekday"].eq(row["weekday"])
        & daily["pickup_date"].ne(row["pickup_date"]),
        "observed_trip_count"
    ]
    daily.loc[i, "weekday_reference_days"] = len(peers)
    if len(peers) < MIN_PEER_DAYS:
        continue

    median = peers.median()
    mad = (peers - median).abs().median()
    delta = row["observed_trip_count"] - median
    daily.loc[i, "weekday_reference_median"] = median
    daily.loc[i, "weekday_reference_mad"] = mad
    daily.loc[i, "difference_from_reference"] = delta
    if median > 0:
        daily.loc[i, "difference_pct"] = delta / median * 100

    if mad == 0:
        # Do not divide by zero or pretend a score exists.
        daily.loc[i, "anomaly_status"] = "zero_reference_mad"
        continue

    z = delta / (1.4826 * mad)
    daily.loc[i, "robust_z"] = z
    if z < -Z_THRESHOLD:
        daily.loc[i, "anomaly_status"] = "unusually_low"
    elif z > Z_THRESHOLD:
        daily.loc[i, "anomaly_status"] = "unusually_high"
    else:
        daily.loc[i, "anomaly_status"] = "within_reference"

print("[3/4] Adding documented external event context...")
# These dates are a small, documented reference calendar, not an exhaustive event list.
# A date match is contextual evidence, not proof of causation.
holiday_source = "https://www.opm.gov/policy-data-oversight/pay-leave/federal-holidays/"
events = [
    ("2016-01-01", "New Year's Day", holiday_source),
    ("2016-01-18", "Martin Luther King Jr. Day", holiday_source),
    ("2016-01-23", "Blizzard; traffic restrictions started at 14:30",
     "https://www.nyc.gov/assets/home/downloads/pdf/executive-orders/2016/eeo_90.pdf"),
    ("2016-01-24", "Blizzard; traffic restrictions lifted at 07:00",
     "https://www.nyc.gov/assets/home/downloads/pdf/executive-orders/2016/eeo_91.pdf"),
    ("2016-02-15", "Washington's Birthday (Federal holiday)", holiday_source),
    ("2016-05-30", "Memorial Day", holiday_source)
]
event_table = pd.DataFrame(events, columns=["pickup_date", "event_context", "event_source"])
event_table["pickup_date"] = pd.to_datetime(event_table["pickup_date"])

daily = daily.merge(event_table, on="pickup_date", how="left")
daily["event_context"] = daily["event_context"].fillna("")
daily["event_source"] = daily["event_source"].fillna("")

flagged = daily.loc[daily["anomaly_status"].isin(["unusually_low", "unusually_high"])].copy()
flagged = flagged.sort_values("robust_z", key=lambda s: s.abs(), ascending=False)
daily.to_csv(REPORTS / "13_daily_anomaly_scores.csv", index=False)
flagged.to_csv(REPORTS / "13_flagged_dates.csv", index=False)
daily.loc[daily["event_context"].ne("")].to_csv(REPORTS / "13_event_context.csv", index=False)

scores = daily["robust_z"].notna()
overview = pd.DataFrame([{
    "calendar_days": len(daily),
    "scored_days": int(scores.sum()),
    "unscored_days": int((~scores).sum()),
    "unusually_low_days": int(daily["anomaly_status"].eq("unusually_low").sum()),
    "unusually_high_days": int(daily["anomaly_status"].eq("unusually_high").sum()),
    "zero_record_dates": int(daily["observed_trip_count"].eq(0).sum()),
    "zero_record_date_hours": int(daily["zero_record_hours"].sum()),
    "robust_z_threshold": Z_THRESHOLD,
    "minimum_peer_days": MIN_PEER_DAYS
}])
overview.to_csv(REPORTS / "13_anomaly_overview.csv", index=False)

coverage_path = REPORTS / "05_date_hour_coverage.csv"
if coverage_path.exists():
    coverage = pd.read_csv(coverage_path)
    coverage.loc[coverage["observed_trip_count"].eq(0)].to_csv(
        REPORTS / "13_zero_record_hours.csv", index=False)

print("[4/4] Plotting the anomalies...")
set_plot_style()
fig, ax = plt.subplots(figsize=(13, 6))
ax.plot(daily["pickup_date"], daily["observed_trip_count"], color=BLUE, linewidth=1.4, label="Observed trips")
ax.plot(daily["pickup_date"], daily["weekday_reference_median"], color=TEAL,
        linewidth=1.3, linestyle="--", label="Leave-one-out weekday median")
ax.scatter(flagged["pickup_date"], flagged["observed_trip_count"], s=50,
           color=ORANGE, zorder=3, label="Flagged day")
for _, row in flagged.head(4).iterrows():
    ax.annotate(row["pickup_date"].strftime("%d %b"),
                (row["pickup_date"], row["observed_trip_count"]),
                xytext=(5, 9), textcoords="offset points", fontsize=9)
ax.set(title="Unusual daily taxi activity relative to the same weekday",
       xlabel="Pickup date", ylabel="Observed trips")
ax.yaxis.set_major_formatter(ticker.StrMethodFormatter("{x:,.0f}"))
ax.legend(loc="best")
fig.autofmt_xdate()
save_plot(fig, "13_daily_demand_anomalies.png",
          f"Flag: |robust z| > {Z_THRESHOLD}. Boundary dates excluded from scoring; zero records do not establish zero demand.")

fig, ax = plt.subplots(figsize=(12, 5))
ax.plot(daily["pickup_date"], daily["robust_z"], color=BLUE, linewidth=1.2)
ax.axhline(Z_THRESHOLD, color=ORANGE, linestyle="--", label="Anomaly threshold")
ax.axhline(-Z_THRESHOLD, color=ORANGE, linestyle="--")
ax.axhline(0, color="#64748B", linewidth=.8)
ax.scatter(flagged["pickup_date"], flagged["robust_z"], color=ORANGE, s=35, zorder=3)
ax.set(title="Robust daily anomaly score", xlabel="Pickup date", ylabel="Robust z-score")
ax.legend()
fig.autofmt_xdate()
save_plot(fig, "13_demand_anomaly_scores.png",
          "Score = (observed count − same-weekday median) / (1.4826 × MAD). Unscorable dates are left blank.")

print(overview.to_string(index=False))
print(flagged[["pickup_date", "observed_trip_count", "weekday_reference_median",
               "difference_pct", "robust_z", "event_context"]].head(15).round(2).to_string(index=False))
print("Complete. External events provide context, not proof of causality.")
