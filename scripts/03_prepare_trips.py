import pandas as pd

from settings import CLEAN_FILE, RESULTS, PROCESSED
from utils import assess_quality, read_raw, row_reasons

print("[1/3] Reading and validating raw data...")
raw = read_raw()
trips, flags, hard_columns, warning_columns = assess_quality(raw)

print("[2/3] Preparing retained trips...")
keep = ~flags["exclude"]
clean = trips.loc[keep].copy()
clean.insert(0, "source_row", clean.index + 1)
for column in warning_columns:
    clean[column] = flags.loc[keep, column]
clean["passenger_quality_ok"] = ~flags.loc[keep, [
    "missing_passenger_count", "malformed_passenger_count", "invalid_passenger_count"
]].any(axis=1)

# Retain the original numerical passenger value for transparency.
# Later passenger analyses use passenger_quality_ok to select valid values.
clean.to_csv(CLEAN_FILE, index=False, compression={"method": "gzip", "compresslevel": 3})

excluded = flags.loc[~keep, hard_columns].copy()
excluded.insert(0, "id", raw.loc[~keep, "id"])
excluded.insert(0, "source_row", excluded.index + 1)
excluded["exclusion_reasons"] = row_reasons(excluded, hard_columns)
excluded.to_csv(PROCESSED / "03_excluded_trips.csv.gz", index=False)

# A trip can have several reasons. Primary reason is deterministic and exclusive.
primary = excluded[hard_columns].idxmax(axis=1)
reason_summary = pd.DataFrame({
    "reason": hard_columns,
    "flagged_rows": [int(flags[column].sum()) for column in hard_columns],
    "primary_reason_rows": primary.value_counts().reindex(hard_columns, fill_value=0).to_numpy()
})
reason_summary.to_csv(RESULTS / "03_exclusion_reasons.csv", index=False)

summary = pd.DataFrame([{
    "raw_rows": len(raw),
    "retained_rows": len(clean),
    "excluded_rows": len(excluded),
    "retained_pct": len(clean) / len(raw) * 100 if len(raw) else 0,
    "excluded_pct": len(excluded) / len(raw) * 100 if len(raw) else 0,
    "retained_outside_nyc_box": int(clean["outside_nyc_box"].sum()),
    "retained_invalid_passengers": int((~clean["passenger_quality_ok"]).sum())
}])
summary.to_csv(RESULTS / "03_preparation_summary.csv", index=False)
assert len(clean) + len(excluded) == len(raw)
assert reason_summary["primary_reason_rows"].sum() == len(excluded)

print("[3/3] Preparation summary")
print(summary.to_string(index=False))
print(reason_summary.to_string(index=False))
print(f"Clean data: {CLEAN_FILE}")
if clean.empty:
    raise ValueError("No retained trips. Review the exported quality results.")
