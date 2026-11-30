import numpy as np
import pandas as pd

from settings import FEATURES_FILE, RESULTS, PROCESSED, RANDOM_SEED, PLOT_SAMPLE_SIZE
from utils import read_features

print("[1/4] Loading retained trips...")
trips = read_features(FEATURES_FILE)

print("[2/4] Calculating Haversine great-circle distance...")
# Approximate spherical Earth radius in kilometres.
earth_radius_km = 6371.0088
lat1 = np.radians(trips["pickup_latitude"].to_numpy())
lat2 = np.radians(trips["dropoff_latitude"].to_numpy())
delta_lat = lat2 - lat1
delta_lon = np.radians(trips["dropoff_longitude"].to_numpy() - trips["pickup_longitude"].to_numpy())
a = np.sin(delta_lat / 2) ** 2 + np.cos(lat1) * np.cos(lat2) * np.sin(delta_lon / 2) ** 2
a = np.clip(a, 0, 1)
trips["straight_line_km"] = 2 * earth_radius_km * np.arcsin(np.sqrt(a))

# Passenger counts with missing, malformed or nonpositive/noninteger values
# remain in the core population, but are excluded from passenger analyses.
trips["valid_passenger_count"] = trips["passenger_count"].where(trips["passenger_quality_ok"])

print("[3/4] Calculating correlations and passenger group summaries...")
variables = ["straight_line_km", "duration_min", "valid_passenger_count"]
populations = [
    ("all_quality_retained", trips),
    ("inside_approximate_nyc_box", trips.loc[~trips["outside_nyc_box"]])
]
rows = []
for population, subset in populations:
    for i, x in enumerate(variables):
        for y in variables[i + 1:]:
            paired = subset[[x, y]].dropna()
            if len(paired) >= 2 and paired[x].nunique() > 1 and paired[y].nunique() > 1:
                pearson = paired[x].corr(paired[y], method="pearson")
                spearman = paired[x].corr(paired[y], method="spearman")
            else:
                pearson = spearman = np.nan
            rows.append({
                "population": population, "variable_x": x, "variable_y": y,
                "paired_trip_count": len(paired), "pearson_r": pearson, "spearman_r": spearman
            })
correlations = pd.DataFrame(rows)
correlations.to_csv(RESULTS / "08_correlations.csv", index=False)

passengers = trips.loc[trips["passenger_quality_ok"]].copy()
# Keep rare large groups visible without constructing a sparse table.
passengers["passenger_group"] = passengers["passenger_count"].map({i: str(i) for i in range(1, 7)}).fillna("7+")
group_order = ["1", "2", "3", "4", "5", "6", "7+"]
groups = passengers.groupby("passenger_group").agg(
    trip_count=("duration_min", "size"),
    mean_duration_min=("duration_min", "mean"),
    median_duration_min=("duration_min", "median"),
    mean_straight_line_km=("straight_line_km", "mean"),
    median_straight_line_km=("straight_line_km", "median")
).reindex(group_order).rename_axis("passenger_group").reset_index()
groups["trip_count"] = groups["trip_count"].fillna(0).astype(int)
groups["share_of_valid_passenger_trips_pct"] = groups["trip_count"] / len(passengers) * 100 if len(passengers) else np.nan
groups.to_csv(RESULTS / "08_passenger_groups.csv", index=False)

distance_summary = pd.DataFrame([{
    "quality_retained_trips": len(trips),
    "inside_approximate_nyc_box_trips": int((~trips["outside_nyc_box"]).sum()),
    "outside_approximate_nyc_box_trips": int(trips["outside_nyc_box"].sum()),
    "valid_passenger_trips": len(passengers),
    "invalid_passenger_trips": len(trips) - len(passengers),
    "zero_straight_line_distance_trips": int(trips["straight_line_km"].eq(0).sum()),
    "mean_straight_line_km": trips["straight_line_km"].mean(),
    "median_straight_line_km": trips["straight_line_km"].median(),
    "p99_straight_line_km": trips["straight_line_km"].quantile(0.99),
    "max_straight_line_km": trips["straight_line_km"].max()
}])
distance_summary.to_csv(RESULTS / "08_distance_summary.csv", index=False)

# Fixed-size reproducible sample only for the relationship chart.
# All summary statistics and correlations above use the full stated population.
plot_columns = ["id", "straight_line_km", "duration_min", "valid_passenger_count", "outside_nyc_box"]
sample = trips[plot_columns].sample(n=min(PLOT_SAMPLE_SIZE, len(trips)), random_state=RANDOM_SEED)
sample.to_csv(PROCESSED / "08_relationship_plot_sample.csv", index=False)

print("[4/4] Relationship results")
print(distance_summary.round(3).to_string(index=False))
print(correlations.round(3).to_string(index=False))
print(groups.round(3).to_string(index=False))
print("Straight-line distance is not road distance. Correlation does not imply causation.")
