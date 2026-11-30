"""Shared functions for steps 16–20. No custom classes or CLI arguments."""
import numpy as np
import pandas as pd

from advanced_utils import read_trip_metrics, add_distance_bands
from settings import NYC_LONGITUDE, NYC_LATITUDE, REPORTS

GRID_SIZE = 0.01
MIN_PLOT_TRIPS = 50
EARLY_HOURS = [4, 5, 6]
AFTERNOON_HOURS = [16, 17, 18]
PERIODS = ["Early morning", "Afternoon"]


def comparison_mask(trips):
    # Same population as step 15; no upper percentile distance cut.
    return (
        ~trips["outside_nyc_box"]
        & trips["duration_min"].between(1, 180)
        & trips["straight_line_km"].gt(0)
        & np.isfinite(trips["proxy_kmh"])
        & trips["proxy_kmh"].le(120)
    )


def comparison_trips(trips, stage):
    keep = comparison_mask(trips)
    result = trips.loc[keep].copy()
    result["distance_band_km"] = add_distance_bands(result)
    pd.DataFrame([{
        "quality_retained_trips": len(trips),
        "comparison_trips": len(result),
        "excluded_trips": len(trips) - len(result),
        "comparison_share_pct": 100 * keep.mean(),
        "selection_rule": "Step 15: NYC box; 1–180 min; positive distance; finite proxy <=120 km/h"
    }]).to_csv(REPORTS / f"{stage}_population.csv", index=False)
    print(f"Comparison trips: {len(result):,} / {len(trips):,}")
    return result


def anomaly_flags(trips):
    # Identical definitions to step 11. Flags can overlap.
    return pd.DataFrame({
        "duration_under_1_min": trips["duration_min"].lt(1),
        "duration_over_180_min": trips["duration_min"].gt(180),
        "duration_over_24_hours": trips["duration_min"].gt(1440),
        "zero_straight_line_distance": trips["straight_line_km"].eq(0),
        "outside_approximate_nyc_box": trips["outside_nyc_box"],
        "distance_over_60_km": trips["straight_line_km"].gt(60),
        "proxy_speed_over_120_kmh": trips["proxy_kmh"].gt(120),
        "invalid_passenger_count": ~trips["passenger_quality_ok"],
        "passenger_count_over_6": trips["passenger_quality_ok"] & trips["passenger_count"].gt(6)
    })


def vendor_labels(series):
    # Keep known IDs consistent even when CSV inference turns 1 into 1.0.
    labels = series.astype("string").str.strip()
    missing = labels.isna() | labels.str.lower().isin(["", "na", "n/a", "nan", "null", "none", "<na>"])
    labels = labels.mask(missing, "Unknown")
    numeric = pd.to_numeric(labels, errors="coerce")
    return labels.mask(numeric.eq(1).fillna(False), "1").mask(numeric.eq(2).fillna(False), "2")


def assign_period(hour):
    return np.select(
        [hour.isin(EARLY_HOURS), hour.isin(AFTERNOON_HOURS)],
        PERIODS, default="Other"
    )


def grid_edges(grid_size=GRID_SIZE):
    lon_min, lon_max = NYC_LONGITUDE
    lat_min, lat_max = NYC_LATITUDE
    n_lon = int(np.ceil(round((lon_max - lon_min) / grid_size, 8)))
    n_lat = int(np.ceil(round((lat_max - lat_min) / grid_size, 8)))
    return np.linspace(lon_min, lon_max, n_lon + 1), np.linspace(lat_min, lat_max, n_lat + 1)


def assign_grid_cells(trips, grid_size=GRID_SIZE):
    # Same indexing and boundary treatment as step 14.
    lon_edges, lat_edges = grid_edges(grid_size)
    n_lon = len(lon_edges) - 1
    n_lat = len(lat_edges) - 1
    for side, prefix in [("origin", "pickup"), ("destination", "dropoff")]:
        col = np.searchsorted(lon_edges, trips[f"{prefix}_longitude"], side="right") - 1
        row = np.searchsorted(lat_edges, trips[f"{prefix}_latitude"], side="right") - 1
        trips[f"{side}_cell"] = (
            np.clip(row, 0, n_lat - 1) * n_lon + np.clip(col, 0, n_lon - 1)
        )
    return trips


def cell_centers(cell_ids, grid_size=GRID_SIZE):
    lon_edges, lat_edges = grid_edges(grid_size)
    n_lon = len(lon_edges) - 1
    cells = np.asarray(cell_ids, dtype=int)
    col, row = cells % n_lon, cells // n_lon
    return ((lon_edges[col] + lon_edges[col + 1]) / 2,
            (lat_edges[row] + lat_edges[row + 1]) / 2)


def duration_summary(trips, columns):
    return trips.groupby(columns, observed=True, dropna=False).agg(
        trip_count=("duration_min", "size"),
        mean_duration_min=("duration_min", "mean"),
        median_duration_min=("duration_min", "median"),
        p90_duration_min=("duration_min", lambda x: x.quantile(.90)),
        p95_duration_min=("duration_min", lambda x: x.quantile(.95)),
        median_distance_km=("straight_line_km", "median")
    ).reset_index()


def add_reliability(table):
    p50 = table["median_duration_min"]
    table["buffer_p90_min"] = table["p90_duration_min"] - p50
    table["buffer_p95_min"] = table["p95_duration_min"] - p50
    table["buffer_p95_pct_of_median"] = 100 * table["buffer_p95_min"] / p50.where(p50 > 0)
    table["p95_to_p50_ratio"] = table["p95_duration_min"] / p50.where(p50 > 0)
    table["sufficient_plot_support"] = table["trip_count"].ge(MIN_PLOT_TRIPS)
    return table


def empty_plot(ax, message):
    ax.text(.5, .5, message, ha="center", va="center", transform=ax.transAxes, wrap=True)
    ax.set_xticks([])
    ax.set_yticks([])
