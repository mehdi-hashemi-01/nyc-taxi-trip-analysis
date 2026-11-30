import pandas as pd

from settings import RESULTS, PROCESSED
from utils import assess_quality, read_raw, row_reasons

print("[1/3] Reading raw training data...")
raw = read_raw()
print(f"Rows: {len(raw):,} | Columns: {raw.shape[1]}")

print("[2/3] Checking timestamps, durations, IDs, coordinates and passengers...")
trips, flags, hard_columns, warning_columns = assess_quality(raw)

summary = pd.DataFrame({
    "check": hard_columns + warning_columns,
    "severity": ["exclude"] * len(hard_columns) + ["warning"] * len(warning_columns),
    "flagged_rows": [int(flags[column].sum()) for column in hard_columns + warning_columns]
})
summary["flagged_pct"] = summary["flagged_rows"].div(len(raw)).mul(100)
summary.to_csv(RESULTS / "02_quality_summary.csv", index=False)

# Export only rows with at least one flag, to avoid a huge all-row flag table.
selected = flags[hard_columns + warning_columns].any(axis=1)
flagged = flags.loc[selected].copy()
flagged.insert(0, "id", raw.loc[selected, "id"])
flagged.insert(0, "source_row", flagged.index + 1)  # One-based data row, excluding the header.
flagged["reasons"] = row_reasons(flagged, hard_columns + warning_columns)
flagged.to_csv(PROCESSED / "02_flagged_rows.csv.gz", index=False)

overview = pd.DataFrame([{
    "raw_rows": len(raw),
    "rows_with_any_flag": int(selected.sum()),
    "rows_with_hard_flags": int(flags["exclude"].sum()),
    "rows_with_warning_flags": int(flags[warning_columns].any(axis=1).sum()),
    "rows_with_warnings_only": int((~flags["exclude"] & flags[warning_columns].any(axis=1)).sum()),
    "retained_rows": int((~flags["exclude"]).sum())
}])
overview.to_csv(RESULTS / "02_quality_overview.csv", index=False)

print("[3/3] Results")
print(summary.to_string(index=False))
print(overview.to_string(index=False))
print("Individual check counts overlap; do not add them to estimate excluded trips.")
print(f"Saved to: {RESULTS}")
