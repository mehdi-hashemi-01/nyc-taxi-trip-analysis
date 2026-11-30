import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns
from scipy import stats

from advanced_utils import read_trip_metrics, set_plot_style, save_plot, BLUE, ORANGE
from operations_utils import comparison_mask, anomaly_flags, empty_plot, vendor_labels
from settings import REPORTS, RAW_FILE, PROCESSED

print("[1/5] Loading all quality-retained records...")
trips = read_trip_metrics()
flags = anomaly_flags(trips)
trips["any_anomaly"] = flags.any(axis=1)
trips["multiple_anomalies"] = flags.sum(axis=1).gt(1)
trips["eligible"] = comparison_mask(trips)
trips["vendor"] = vendor_labels(trips["vendor_id"])
trips["forwarding_flag"] = trips["store_and_fwd_flag"].fillna("Unknown").astype(str)
trips["year_month"] = trips["pickup_datetime"].dt.to_period("M").astype(str)
trips["pickup_date"] = trips["pickup_datetime"].dt.normalize()


def wilson_interval(count, n):
    # Descriptive binomial interval; it does not account for clustered trips.
    if not n:
        return np.nan, np.nan
    proportion = count / n
    z = stats.norm.ppf(.975)
    denominator = 1 + z*z/n
    center = (proportion + z*z/(2*n)) / denominator
    margin = z * np.sqrt(proportion*(1-proportion)/n + z*z/(4*n*n)) / denominator
    return max(0., center-margin), min(1., center+margin)


print("[2/5] Comparing anomaly rates by vendor, forwarding flag and month...")
rows = []
all_flags = flags.assign(any_anomaly=trips["any_anomaly"], multiple_anomalies=trips["multiple_anomalies"])
for vendor, indexes in trips.groupby("vendor").groups.items():
    n = len(indexes)
    counts = all_flags.loc[indexes].sum()
    for flag, count in counts.items():
        low, high = wilson_interval(int(count), n)
        rows.append({"vendor": vendor, "flag": flag, "vendor_trip_count": n,
                     "flagged_trips": int(count), "flagged_pct": 100*count/n,
                     "rate_per_10000": 10000*count/n,
                     "nominal_wilson_95_lower_pct": 100*low, "nominal_wilson_95_upper_pct": 100*high})
rates = pd.DataFrame(rows)
rates.to_csv(REPORTS / "20_vendor_flag_rates.csv", index=False)

# Compare the two known IDs with explicit denominators and rate differences.
# A zero reference count makes the relative risk undefined, not zero.
comparisons = []
for flag in all_flags.columns:
    a = trips["vendor"].eq("1")
    b = trips["vendor"].eq("2")
    n1, n2 = int(a.sum()), int(b.sum())
    c1, c2 = int(all_flags.loc[a, flag].sum()), int(all_flags.loc[b, flag].sum())
    r1 = c1/n1 if n1 else np.nan
    r2 = c2/n2 if n2 else np.nan
    comparisons.append({
        "flag": flag, "vendor_1_trips": n1, "vendor_2_trips": n2,
        "vendor_1_flagged": c1, "vendor_2_flagged": c2,
        "vendor_1_rate_pct": 100*r1, "vendor_2_rate_pct": 100*r2,
        "vendor_2_minus_1_rate_pp": 100*(r2-r1),
        "vendor_2_to_1_rate_ratio": r2/r1 if r1 > 0 else np.nan,
        "vendor_2_share_of_flagged_known_vendors_pct": 100*c2/(c1+c2) if c1+c2 else np.nan
    })
comparisons = pd.DataFrame(comparisons)
comparisons.to_csv(REPORTS / "20_vendor_rate_comparison.csv", index=False)

grouped = trips.groupby(["vendor", "forwarding_flag"], dropna=False).agg(
    trip_count=("any_anomaly", "size"), any_flag_count=("any_anomaly", "sum"),
    multiple_flag_count=("multiple_anomalies", "sum"),
    comparison_trip_count=("eligible", "sum")
).reset_index()
grouped["any_flag_pct"] = grouped["any_flag_count"] / grouped["trip_count"] * 100
grouped["share_within_vendor_pct"] = grouped["trip_count"] / grouped.groupby("vendor")["trip_count"].transform("sum") * 100
grouped.to_csv(REPORTS / "20_vendor_forwarding_quality.csv", index=False)

monthly = trips.assign(long_trip=flags["duration_over_180_min"], short_trip=flags["duration_under_1_min"]).groupby(
    ["vendor", "year_month"]).agg(
    trip_count=("any_anomaly", "size"), any_flag_count=("any_anomaly", "sum"),
    long_trip_count=("long_trip", "sum"), short_trip_count=("short_trip", "sum")
).reset_index()
for column in ["any_flag", "long_trip", "short_trip"]:
    monthly[f"{column}_pct"] = monthly[f"{column}_count"] / monthly["trip_count"] * 100
monthly.to_csv(REPORTS / "20_vendor_quality_by_month.csv", index=False)

print("[3/5] Measuring sensitivity of vendor KPIs to record exclusions...")
sensitivity = []
for vendor, group in trips.groupby("vendor"):
    for name, part in [("all_retained", group),
                       ("step_15_comparison", group.loc[group["eligible"]]),
                       ("no_step_11_flags", group.loc[~group["any_anomaly"]])]:
        sensitivity.append({
            "vendor": vendor, "population": name, "trip_count": len(part),
            "excluded_from_vendor_population": len(group)-len(part),
            "mean_duration_min": part["duration_min"].mean(),
            "median_duration_min": part["duration_min"].median(),
            "p95_duration_min": part["duration_min"].quantile(.95),
            "median_distance_km": part["straight_line_km"].median(),
            "median_proxy_kmh": part.loc[np.isfinite(part["proxy_kmh"]), "proxy_kmh"].median()
        })
sensitivity = pd.DataFrame(sensitivity)
sensitivity.to_csv(REPORTS / "20_vendor_kpi_sensitivity.csv", index=False)

# Use the step-03 exclusion file with raw source row numbers, if available.
# This recovers structural exclusions and duration mismatches without repeating
# the earlier full timestamp and quality validation.
print("[4/5] Linking structural exclusions to raw vendor IDs, if available...")
excluded_path = PROCESSED / "03_excluded_trips.csv.gz"
structural = pd.DataFrame(columns=["vendor", "raw_rows", "retained_rows", "excluded_rows",
                                  "excluded_pct", "duration_mismatch_rows", "duration_mismatch_pct"])
reasons = pd.DataFrame(columns=["vendor", "reason", "flagged_rows", "raw_vendor_rows", "flagged_pct"])
status = "skipped_missing_raw_or_step_03_exclusions"
if RAW_FILE.exists() and excluded_path.exists():
    raw = pd.read_csv(RAW_FILE, usecols=["vendor_id", "id"], dtype="string", keep_default_na=False)
    raw["vendor"] = vendor_labels(raw["vendor_id"])
    # Same row numbering as step 03: first data record is source_row 1.
    raw.index = pd.RangeIndex(1, len(raw)+1, name="source_row")
    excluded = pd.read_csv(excluded_path)
    source_rows = pd.Index(trips["source_row"])
    excluded_rows = pd.Index(excluded["source_row"])
    consistent = (
        source_rows.is_unique and excluded_rows.is_unique
        and len(source_rows.intersection(excluded_rows)) == 0
        and len(trips)+len(excluded) == len(raw)
        and source_rows.isin(raw.index).all() and excluded_rows.isin(raw.index).all()
    )
    if not consistent:
        status = "skipped_inconsistent_raw_and_processed_rows"
        print("Raw and processed row identities do not reconcile. Re-run stages 02–04.")
    else:
        # Validate that the retained vendor values agree with the raw file.
        raw_vendor = raw.loc[source_rows, "vendor"].to_numpy()
        retained_vendor = trips["vendor"].to_numpy()
        raw_ids = raw.loc[source_rows, "id"].str.strip().to_numpy()
        if not np.array_equal(raw_vendor, retained_vendor) or not np.array_equal(raw_ids, trips["id"].to_numpy()):
            status = "skipped_raw_identity_mismatch"
            print("Raw IDs or vendor assignments differ from stage-04 records.")
        else:
            excluded["vendor"] = raw.loc[excluded_rows, "vendor"].to_numpy()
            reason_columns = [c for c in excluded.columns if c not in ["source_row", "id", "exclusion_reasons", "vendor"]]
            raw_counts = raw["vendor"].value_counts()
            excluded_counts = excluded["vendor"].value_counts()
            records, reasons_rows = [], []
            for vendor, total in raw_counts.items():
                group = excluded.loc[excluded["vendor"].eq(vendor)]
                count = int(excluded_counts.get(vendor, 0))
                mismatch = int(group["duration_mismatch"].sum()) if "duration_mismatch" in group else np.nan
                records.append({"vendor": vendor, "raw_rows": int(total), "retained_rows": int(total)-count,
                                "excluded_rows": count, "excluded_pct": 100*count/total,
                                "duration_mismatch_rows": mismatch, "duration_mismatch_pct": 100*mismatch/total})
                for reason in reason_columns:
                    flagged = int(group[reason].fillna(False).sum())
                    reasons_rows.append({"vendor": vendor, "reason": reason, "flagged_rows": flagged,
                                         "raw_vendor_rows": int(total), "flagged_pct": 100*flagged/total})
            structural = pd.DataFrame(records)
            reasons = pd.DataFrame(reasons_rows, columns=reasons.columns)
            assert structural["excluded_rows"].sum() == len(excluded)
            status = "completed_from_step_03_exclusions"
structural.to_csv(REPORTS / "20_vendor_structural_exclusions.csv", index=False)
reasons.to_csv(REPORTS / "20_vendor_structural_reasons.csv", index=False)
pd.DataFrame([{"status": status, "raw_file": RAW_FILE.name,
               "retained_trips": len(trips)}]).to_csv(REPORTS / "20_structural_quality_status.csv", index=False)

print("[5/5] Creating vendor quality charts...")
set_plot_style()
known_rates = rates.loc[rates["vendor"].isin(["1", "2"])]
plot_flags = ["any_anomaly", "duration_under_1_min", "duration_over_180_min", "zero_straight_line_distance",
              "outside_approximate_nyc_box", "proxy_speed_over_120_kmh", "invalid_passenger_count"]
pretty = ["Any flag", "Duration < 1 min", "Duration > 180 min", "Zero distance", "Outside NYC box",
          "Proxy > 120 km/h", "Invalid passenger count"]
plot_data = known_rates.loc[known_rates["flag"].isin(plot_flags)].copy()
plot_data["Flag"] = plot_data["flag"].map(dict(zip(plot_flags, pretty)))
fig, ax = plt.subplots(figsize=(11, 6))
if not plot_data.empty:
    sns.barplot(data=plot_data, y="Flag", x="rate_per_10000", hue="vendor", order=pretty,
                palette=[BLUE, ORANGE][:plot_data["vendor"].nunique()], ax=ax)
    ax.set_xscale("symlog", linthresh=1)
    ax.legend(title="Vendor")
else:
    empty_plot(ax, "No known vendor IDs.")
ax.set(title="Anomaly flags by record provider", xlabel="Flagged trips per 10,000 retained records (symlog)", ylabel="")
save_plot(fig, "20_vendor_anomaly_rates.png",
          "Rates use vendor-specific denominators. Flags can overlap; they do not prove invalid records or poor service.")

fig, ax = plt.subplots(figsize=(11, 5.5))
for vendor, group in monthly.groupby("vendor"):
    ax.plot(pd.to_datetime(group["year_month"]), group["long_trip_pct"], marker="o", label=f"Vendor {vendor}")
if not monthly.empty:
    ax.legend()
else:
    empty_plot(ax, "No monthly records.")
ax.set(title="Monthly rate of recorded trips longer than 180 minutes", xlabel="Pickup month", ylabel="Share within vendor (%)")
fig.autofmt_xdate(rotation=0)
save_plot(fig, "20_vendor_long_trip_trends.png", "Descriptive retained-record rates, not actual trip-validation error rates.")

fig, ax = plt.subplots(figsize=(11, 5.5))
if not sensitivity.empty:
    sns.barplot(data=sensitivity, x="vendor", y="mean_duration_min", hue="population",
                hue_order=["all_retained", "step_15_comparison", "no_step_11_flags"], ax=ax)
    ax.legend(title="Population")
else:
    empty_plot(ax, "No retained trips.")
ax.set(title="Sensitivity of mean trip duration to filtering by vendor", xlabel="Vendor ID", ylabel="Mean duration (min)")
save_plot(fig, "20_vendor_kpi_sensitivity.png", "Populations differ; changes show sensitivity to filtering, not service performance.")

assert int(grouped["trip_count"].sum()) == len(trips)
assert int(rates.loc[rates["flag"].eq("any_anomaly"), "flagged_trips"].sum()) == int(trips["any_anomaly"].sum())
print(comparisons.round(4).to_string(index=False))
print(sensitivity.round(3).to_string(index=False))
print(f"Structural quality: {status}")
print("Complete. Vendor IDs represent data providers, not individual taxi drivers.")
