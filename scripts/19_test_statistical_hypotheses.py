import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy import stats

from advanced_utils import read_trip_metrics, set_plot_style, save_plot, BLUE, ORANGE, TEAL
from operations_utils import comparison_mask, anomaly_flags, assign_period, PERIODS, empty_plot
from settings import REPORTS, WEEKDAYS, RANDOM_SEED

MIN_GROUP_TRIPS = 5
N_BOOTSTRAP = 2000
MIN_COMPLETE_WEEKS = 8
ALPHA = .05

print("[1/5] Loading records and analysis variables...")
trips = read_trip_metrics()
trips["vendor_id"] = pd.to_numeric(trips["vendor_id"], errors="coerce")
trips["eligible"] = comparison_mask(trips)
trips["any_anomaly"] = anomaly_flags(trips).any(axis=1)
trips["period"] = assign_period(trips["hour"])
trips["pickup_date"] = trips["pickup_datetime"].dt.normalize()
trips["week_start"] = trips["pickup_date"] - pd.to_timedelta(trips["pickup_date"].dt.dayofweek, unit="D")
trips["valid_passenger_1_to_6"] = (
    trips["passenger_quality_ok"] & trips["passenger_count"].between(1, 6)
)

# Row-level tests are exploratory: shared dates, routes and vehicles can
# violate independence. Weekly effects and block-resampling check stability.
def calculate_effects(data):
    eligible = data.loc[data["eligible"]]
    results = []

    # H1: Afternoon and early-morning duration distributions differ.
    early = eligible.loc[eligible["period"].eq(PERIODS[0]), "duration_min"].to_numpy()
    afternoon = eligible.loc[eligible["period"].eq(PERIODS[1]), "duration_min"].to_numpy()
    row = {
        "hypothesis": "H1_hour_period", "test": "Mann–Whitney U",
        "population": "comparison trips: 16–18 vs 04–06",
        "n": len(early) + len(afternoon), "n_group_a": len(afternoon), "n_group_b": len(early),
        "statistic": np.nan, "p_value": np.nan,
        "effect_name": "rank-biserial (afternoon minus early)", "effect": np.nan,
        "group_a_median_min": np.median(afternoon) if len(afternoon) else np.nan,
        "group_b_median_min": np.median(early) if len(early) else np.nan,
        "status": "insufficient_support"
    }
    if min(len(early), len(afternoon)) >= MIN_GROUP_TRIPS:
        if np.min(early) == np.max(early) == np.min(afternoon) == np.max(afternoon):
            row.update(status="constant_duration")
        else:
            u, p = stats.mannwhitneyu(afternoon, early, alternative="two-sided", method="asymptotic")
            row.update(statistic=u, p_value=p,
                       effect=2 * u / (float(len(afternoon)) * len(early)) - 1, status="ok")
    results.append(row)

    # H2: The seven weekday duration distributions differ.
    groups = [eligible.loc[eligible["weekday"].eq(day), "duration_min"].to_numpy() for day in WEEKDAYS]
    n = sum(map(len, groups))
    row = {"hypothesis": "H2_weekday", "test": "Kruskal–Wallis",
           "population": "comparison trips: seven weekdays", "n": n,
           "statistic": np.nan, "p_value": np.nan, "effect_name": "epsilon squared (rank-based)",
           "effect": np.nan, "status": "insufficient_support"}
    if min(map(len, groups)) >= MIN_GROUP_TRIPS:
        if min(g.min() for g in groups) == max(g.max() for g in groups):
            row["status"] = "constant_duration"
        else:
            h, p = stats.kruskal(*groups)
            row.update(statistic=h, p_value=p, effect=max(0., h / (n - 1)), status="ok")
    results.append(row)

    # H3: Passenger count and trip duration have a monotonic association.
    valid = eligible.loc[eligible["valid_passenger_1_to_6"]]
    row = {"hypothesis": "H3_passenger_count", "test": "Spearman rank correlation",
           "population": "comparison trips: valid passenger count 1–6", "n": len(valid),
           "statistic": np.nan, "p_value": np.nan, "effect_name": "Spearman rho",
           "effect": np.nan, "status": "insufficient_support"}
    if len(valid) >= MIN_GROUP_TRIPS:
        if valid["passenger_count"].nunique() > 1 and valid["duration_min"].nunique() > 1:
            rho, p = stats.spearmanr(valid["passenger_count"], valid["duration_min"])
            row.update(statistic=rho, p_value=p, effect=rho, status="ok")
        else:
            row["status"] = "constant_input"
    results.append(row)

    # H4: Any step-11 anomaly flag is associated with vendor ID.
    # This test uses ALL quality-retained records, not the filtered subset.
    vendor = data.loc[data["vendor_id"].isin([1, 2])]
    table = pd.crosstab(vendor["vendor_id"], vendor["any_anomaly"]).reindex(
        index=[1, 2], columns=[False, True], fill_value=0)
    counts = table.to_numpy()
    n = int(counts.sum())
    row = {"hypothesis": "H4_vendor_anomalies", "test": "Pearson chi-square",
           "population": "all retained trips from vendor 1 or 2", "n": n,
           "n_group_a": int(counts[1].sum()), "n_group_b": int(counts[0].sum()),
           "statistic": np.nan, "p_value": np.nan, "effect_name": "Cramer's V",
           "effect": np.nan, "status": "insufficient_support"}
    if min(counts.sum(axis=1)) >= MIN_GROUP_TRIPS:
        row["vendor_2_flag_rate_pct"] = counts[1, 1] / counts[1].sum() * 100
        row["vendor_1_flag_rate_pct"] = counts[0, 1] / counts[0].sum() * 100
        row["vendor_2_minus_1_rate_pp"] = row["vendor_2_flag_rate_pct"] - row["vendor_1_flag_rate_pct"]
        if counts.sum(axis=0).min() == 0:
            row["status"] = "constant_anomaly_flag"
        else:
            chi2, p, _, expected = stats.chi2_contingency(counts, correction=False)
            row["minimum_expected_count"] = expected.min()
            row["effect"] = np.sqrt(chi2 / n)
            if expected.min() < 5:
                odds, p = stats.fisher_exact(counts)
                row.update(test="Fisher exact (sparse table)", statistic=odds, p_value=p, status="ok")
            else:
                row.update(statistic=chi2, p_value=p, status="ok")
    results.append(row)
    return pd.DataFrame(results)


print("[2/5] Running four prespecified exploratory tests...")
tests = calculate_effects(trips)
# Holm adjustment for the four planned hypotheses, including unavailable tests
# as p=1 for the correction; unavailable results stay missing.
ordered = tests["p_value"].fillna(1).sort_values()
adjusted = np.maximum.accumulate(ordered.to_numpy() * np.arange(len(ordered), 0, -1)).clip(0, 1)
tests["holm_adjusted_p"] = pd.Series(adjusted, index=ordered.index).reindex(tests.index).where(tests["p_value"].notna())
tests["nominal_significant_after_holm"] = tests["holm_adjusted_p"].lt(ALPHA).where(tests["p_value"].notna())
tests.to_csv(REPORTS / "19_hypothesis_tests.csv", index=False)

print("[3/5] Calculating effects separately within complete observed weeks...")
weekly = []
for week, block in trips.groupby("week_start"):
    # All seven dates must have records. This does not prove complete coverage.
    if block["pickup_date"].nunique() != 7:
        continue
    result = calculate_effects(block)
    result.insert(0, "week_start", week)
    weekly.append(result)
    print(f"  Week {week.date()}: {len(block):,} retained trips")
weekly = pd.concat(weekly, ignore_index=True) if weekly else pd.DataFrame(columns=["week_start", *tests.columns])
weekly.to_csv(REPORTS / "19_weekly_effects.csv", index=False)

# Resample whole weekly EFFECT summaries, not individual trip rows.
# The estimand is the mean of equally weighted weekly effects. It differs
# from the pooled-row effect and does not assume millions of independent trips.
rng = np.random.default_rng(RANDOM_SEED)
intervals = []
for _, test in tests.iterrows():
    values = weekly.loc[weekly["hypothesis"].eq(test["hypothesis"]), "effect"].dropna().to_numpy(dtype=float)
    row = {"hypothesis": test["hypothesis"], "effect_name": test["effect_name"],
           "pooled_effect": test["effect"], "weeks_with_valid_effect": len(values),
           "mean_weekly_effect": values.mean() if len(values) else np.nan,
           "ci95_lower": np.nan, "ci95_upper": np.nan, "bootstrap_repetitions": N_BOOTSTRAP,
           "status": "insufficient_weeks"}
    if len(values) >= MIN_COMPLETE_WEEKS:
        sampled = rng.choice(values, size=(N_BOOTSTRAP, len(values)), replace=True)
        lower, upper = np.quantile(sampled.mean(axis=1), [.025, .975])
        row.update(ci95_lower=lower, ci95_upper=upper, status="ok")
    intervals.append(row)
intervals = pd.DataFrame(intervals)
intervals.to_csv(REPORTS / "19_weekly_effect_bootstrap.csv", index=False)

print("[4/5] Estimating uncertainty in the within-date median duration gap...")
eligible = trips.loc[trips["eligible"] & trips["period"].isin(PERIODS)]
daily = eligible.groupby(["week_start", "pickup_date", "period"]).agg(
    trip_count=("duration_min", "size"), median_min=("duration_min", "median")
).unstack("period").reindex(columns=pd.MultiIndex.from_product([["trip_count", "median_min"], PERIODS]))
daily.columns = ["early_count", "afternoon_count", "early_median_min", "afternoon_median_min"]
daily = daily.reset_index()
daily["supported_day"] = daily["early_count"].ge(MIN_GROUP_TRIPS) & daily["afternoon_count"].ge(MIN_GROUP_TRIPS)
daily["afternoon_minus_early_min"] = (daily["afternoon_median_min"] - daily["early_median_min"]).where(daily["supported_day"])
daily.to_csv(REPORTS / "19_daily_paired_medians.csv", index=False)
# Use complete observed weeks that also have both periods supported on all seven days.
complete = trips.groupby("week_start")["pickup_date"].nunique()
complete = complete.index[complete.eq(7)]
week_gaps = daily.loc[daily["supported_day"] & daily["week_start"].isin(complete)].groupby("week_start")[
    "afternoon_minus_early_min"].agg(["mean", "count"])
week_gaps = week_gaps.loc[week_gaps["count"].eq(7)]
week_gaps.to_csv(REPORTS / "19_weekly_paired_median_gaps.csv", index_label="week_start")
values = week_gaps["mean"].to_numpy()
gap = {
    "supported_dates_all_weeks": int(daily["supported_day"].sum()),
    "complete_supported_weeks": len(values),
    "dates_in_complete_supported_weeks": int(week_gaps["count"].sum()),
    "mean_daily_median_gap_min": values.mean() if len(values) else np.nan,
    "ci95_lower_min": np.nan, "ci95_upper_min": np.nan,
    "bootstrap_repetitions": N_BOOTSTRAP, "status": "insufficient_weeks"
}
if len(values) >= MIN_COMPLETE_WEEKS:
    draws = rng.choice(values, size=(N_BOOTSTRAP, len(values)), replace=True)
    lo, hi = np.quantile(draws.mean(axis=1), [.025, .975])
    gap.update(ci95_lower_min=lo, ci95_upper_min=hi, status="ok")
pd.DataFrame([gap]).to_csv(REPORTS / "19_paired_median_gap_bootstrap.csv", index=False)

print("[5/5] Creating statistical effect and stability charts...")
set_plot_style()
fig, ax = plt.subplots(figsize=(11, 5.5))
valid = intervals["status"].eq("ok")
if valid.any():
    plot = intervals.loc[valid].reset_index(drop=True)
    y = np.arange(len(plot))
    ax.hlines(y, plot["ci95_lower"], plot["ci95_upper"], color=BLUE, linewidth=2)
    ax.scatter(plot["mean_weekly_effect"], y, color=BLUE, label="Mean weekly effect", zorder=3)
    ax.scatter(plot["pooled_effect"], y, marker="D", color=ORANGE, label="Pooled effect", zorder=3)
    ax.set_yticks(y, plot["effect_name"])
    ax.axvline(0, color="#64748B", linestyle="--")
    ax.invert_yaxis()
    ax.legend(loc="best")
else:
    empty_plot(ax, "Not enough complete weeks for a bootstrap interval.")
ax.set(title="Exploratory effects and weekly bootstrap uncertainty", xlabel="Dimensionless effect (different definitions)")
save_plot(fig, "19_effect_sizes_and_intervals.png",
          "95% intervals are for mean weekly effects, not pooled effects; effect measures have different interpretations.")

fig, ax = plt.subplots(figsize=(12, 5.5))
valid = daily["supported_day"]
if valid.any():
    ax.plot(daily["pickup_date"], daily["afternoon_minus_early_min"], color=BLUE, linewidth=1.3, label="Daily median gap")
    ax.axhline(0, color="#64748B", linewidth=1)
    if len(values):
        ax.axhline(gap["mean_daily_median_gap_min"], color=ORANGE, linestyle="--", label="Mean gap (complete weeks)")
    if gap["status"] == "ok":
        ax.axhspan(gap["ci95_lower_min"], gap["ci95_upper_min"], color="#FDBA74", alpha=.30,
                   label="95% weekly bootstrap interval for mean")
    ax.legend()
else:
    empty_plot(ax, "No dates have enough trips in both periods.")
ax.set(title="Within-date difference in afternoon and early-morning median duration",
       xlabel="Pickup date", ylabel="Afternoon minus early morning (min)")
save_plot(fig, "19_daily_median_gap.png",
          "Equal-day comparison without route matching. Weekly bootstrap assumes comparable, approximately independent weeks.")

print(tests[["hypothesis", "n", "effect", "p_value", "holm_adjusted_p", "status"]].to_string(index=False))
print(intervals.round(4).to_string(index=False))
print(pd.DataFrame([gap]).round(3).to_string(index=False))
print("Complete. Trip-level p-values are nominal, not causal evidence or cluster-robust inference.")
