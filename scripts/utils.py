import numpy as np
import pandas as pd

from settings import (
    RAW_FILE, REQUIRED_COLUMNS, COORDINATES, NYC_LONGITUDE, NYC_LATITUDE,
    DURATION_TOLERANCE_SECONDS, WEEKDAYS
)


def read_raw():
    if not RAW_FILE.exists():
        raise FileNotFoundError(f"Download and extract Kaggle train.csv to {RAW_FILE} (data/raw/train.csv is also supported).")
    # Preserve original timestamp, ID and numeric text during validation.
    trips = pd.read_csv(RAW_FILE, dtype="string", keep_default_na=False)
    missing = set(REQUIRED_COLUMNS) - set(trips.columns)
    if missing:
        raise ValueError(f"Missing required columns: {sorted(missing)}. Use train.csv, not test.csv.")
    return trips


def missing_text(series):
    # Treat empty strings and conventional missing tokens as missing.
    return series.isna() | series.str.strip().str.lower().isin(
        ["", "na", "n/a", "nan", "null", "none", "<na>"]
    )


def parse_number(series):
    missing = missing_text(series)
    number = pd.to_numeric(series.mask(missing), errors="coerce").astype("float64")
    finite = np.isfinite(number)
    return number.where(finite), missing, ~missing & ~finite


def assess_quality(raw):
    """Return typed data and independent quality flags (one row per raw row)."""
    trips = raw.copy()
    flags = pd.DataFrame(index=raw.index)

    trips["id"] = raw["id"].str.strip()
    flags["missing_id"] = missing_text(raw["id"])
    # Exclude all copies of duplicated nonmissing IDs: identity is ambiguous.
    flags["duplicate_id"] = trips["id"].duplicated(keep=False) & ~flags["missing_id"]

    for column in ["pickup_datetime", "dropoff_datetime"]:
        missing = missing_text(raw[column])
        parsed = pd.to_datetime(
            raw[column].str.strip().mask(missing),
            format="%Y-%m-%d %H:%M:%S", errors="coerce"
        )
        trips[column] = parsed
        flags[f"missing_{column}"] = missing
        flags[f"malformed_{column}"] = ~missing & parsed.isna()

    for column in ["trip_duration", "passenger_count", *COORDINATES]:
        parsed, missing, malformed = parse_number(raw[column])
        trips[column] = parsed
        flags[f"missing_{column}"] = missing
        flags[f"malformed_{column}"] = malformed

    duration = trips["trip_duration"]
    calculated = (trips["dropoff_datetime"] - trips["pickup_datetime"]).dt.total_seconds()
    trips["calculated_duration_seconds"] = calculated
    flags["nonpositive_duration"] = duration.notna() & duration.le(0)
    flags["nonpositive_timestamp_duration"] = calculated.notna() & calculated.le(0)
    flags["duration_mismatch"] = (
        calculated.notna() & duration.notna()
        & calculated.sub(duration).abs().gt(DURATION_TOLERANCE_SECONDS)
    )

    for column in COORDINATES:
        limit = 180 if "longitude" in column else 90
        flags[f"out_of_range_{column}"] = (
            trips[column].notna() & ~trips[column].between(-limit, limit)
        )

    coordinate_complete = trips[COORDINATES].notna().all(axis=1)
    flags["outside_nyc_box"] = coordinate_complete & ~(
        trips["pickup_longitude"].between(*NYC_LONGITUDE)
        & trips["dropoff_longitude"].between(*NYC_LONGITUDE)
        & trips["pickup_latitude"].between(*NYC_LATITUDE)
        & trips["dropoff_latitude"].between(*NYC_LATITUDE)
    )

    passengers = trips["passenger_count"]
    flags["invalid_passenger_count"] = passengers.notna() & (
        passengers.le(0) | passengers.mod(1).ne(0)
    )

    # Passenger problems and approximate NYC bounds are warnings, not reasons
    # to discard a trip from demand or duration analysis.
    warning_columns = ["outside_nyc_box", "missing_passenger_count",
                       "malformed_passenger_count", "invalid_passenger_count"]
    hard_columns = [col for col in flags if col not in warning_columns]
    flags = flags.fillna(False).astype(bool)
    flags["exclude"] = flags[hard_columns].any(axis=1)
    return trips, flags, hard_columns, warning_columns


def row_reasons(flagged, columns):
    # Build a compact semicolon-separated reason string for selected rows only.
    return flagged[columns].apply(
        lambda row: ";".join(row.index[row.to_numpy(dtype=bool)]), axis=1
    )


def read_features(path):
    if not path.exists():
        raise FileNotFoundError(f"{path.name} is missing. Run the earlier numbered scripts.")
    trips = pd.read_csv(path, parse_dates=["pickup_datetime", "dropoff_datetime", "pickup_date"])
    trips["weekday"] = pd.Categorical(trips["weekday"], categories=WEEKDAYS, ordered=True)
    if trips.empty:
        raise ValueError("No retained trips to analyze. Check steps 02–04.")
    return trips


def duration_stats(series):
    series = pd.to_numeric(series, errors="coerce").dropna()
    quantiles = series.quantile([0.01, 0.05, 0.25, 0.50, 0.75, 0.90, 0.95, 0.99])
    return {
        "trip_count": len(series),
        "mean_min": series.mean(),
        "median_min": series.median(),
        "std_min": series.std(),
        "min_min": series.min(),
        "p01_min": quantiles[0.01],
        "p05_min": quantiles[0.05],
        "p25_min": quantiles[0.25],
        "p75_min": quantiles[0.75],
        "p90_min": quantiles[0.90],
        "p95_min": quantiles[0.95],
        "p99_min": quantiles[0.99],
        "max_min": series.max(),
        "iqr_min": quantiles[0.75] - quantiles[0.25]
    }
