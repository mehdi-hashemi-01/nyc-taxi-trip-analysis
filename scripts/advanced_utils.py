"""Small shared functions for the additional analysis scripts (11–15)."""
import matplotlib
matplotlib.use("Agg")

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns

from settings import ASSETS, FEATURES_FILE

DISTANCE_EDGES = [0, 1, 2, 5, 10, 20, np.inf]
DISTANCE_LABELS = ["0–<1", "1–<2", "2–<5", "5–<10", "10–<20", "20+"]

BLUE = "#2563EB"
TEAL = "#0891B2"
ORANGE = "#EA580C"


def read_trip_metrics():
    """Read only the fields needed for advanced analysis and compute distance."""
    if not FEATURES_FILE.exists():
        raise FileNotFoundError(f"Run step 04 first: {FEATURES_FILE}")

    columns = [
        "id", "source_row", "vendor_id", "store_and_fwd_flag",
        "pickup_datetime", "pickup_longitude", "pickup_latitude",
        "dropoff_longitude", "dropoff_latitude", "duration_min", "hour",
        "weekday", "passenger_count", "passenger_quality_ok", "outside_nyc_box"
    ]
    trips = pd.read_csv(
        FEATURES_FILE, usecols=columns,
        dtype={"id": str}, parse_dates=["pickup_datetime"]
    )
    if trips.empty:
        raise ValueError("No trips available. Review steps 02–04.")

    # Haversine distance in kilometres, consistent with step 08.
    lat1 = np.radians(trips["pickup_latitude"].to_numpy())
    lat2 = np.radians(trips["dropoff_latitude"].to_numpy())
    dlat = lat2 - lat1
    dlon = np.radians(
        trips["dropoff_longitude"].to_numpy() - trips["pickup_longitude"].to_numpy()
    )
    a = np.sin(dlat / 2) ** 2 + np.cos(lat1) * np.cos(lat2) * np.sin(dlon / 2) ** 2
    trips["straight_line_km"] = 2 * 6371.0088 * np.arcsin(np.sqrt(np.clip(a, 0, 1)))

    # This is a distance-to-time proxy, not measured vehicle speed.
    trips["proxy_kmh"] = (
        trips["straight_line_km"] * 60 / trips["duration_min"].where(trips["duration_min"] > 0)
    )
    return trips


def add_distance_bands(trips):
    return pd.cut(
        trips["straight_line_km"], bins=DISTANCE_EDGES,
        labels=DISTANCE_LABELS, right=False, include_lowest=True
    )


def set_plot_style():
    sns.set_theme(style="whitegrid", context="notebook", palette="colorblind")
    plt.rcParams.update({
        "figure.facecolor": "white",
        "axes.facecolor": "white",
        "axes.spines.top": False,
        "axes.spines.right": False,
        "axes.titleweight": "bold",
        "axes.labelcolor": "#334155",
        "axes.titlesize": 15,
        "font.size": 11,
        "grid.alpha": 0.25
    })


def save_plot(fig, filename, note, tight=True):
    fig.text(0.02, 0.02, note, color="#475569", fontsize=9, wrap=True)
    if tight:
        fig.tight_layout(rect=[0, 0.09, 1, 1])
    path = ASSETS / filename
    fig.savefig(path, dpi=180, facecolor="white", bbox_inches="tight")
    plt.close(fig)
    print(f"Saved: {path.name}")
