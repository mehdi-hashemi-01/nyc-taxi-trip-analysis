import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LogNorm, SymLogNorm

from advanced_utils import read_trip_metrics, set_plot_style, save_plot
from settings import REPORTS, NYC_LONGITUDE, NYC_LATITUDE

# Grid size in degrees, not equal-area administrative zones.
GRID_SIZE = 0.01
TOP_N_CELLS = 15
TOP_N_ROUTES = 30

print("[1/5] Loading trip coordinates...")
trips = read_trip_metrics()
spatial = trips.loc[~trips["outside_nyc_box"], [
    "pickup_longitude", "pickup_latitude", "dropoff_longitude",
    "dropoff_latitude", "duration_min", "straight_line_km"
]].copy()
if spatial.empty:
    raise ValueError("No trips with both endpoints inside the approximate NYC box.")

n = len(spatial)
lon_min, lon_max = NYC_LONGITUDE
lat_min, lat_max = NYC_LATITUDE
n_lon = int(np.ceil(round((lon_max - lon_min) / GRID_SIZE, 8)))
n_lat = int(np.ceil(round((lat_max - lat_min) / GRID_SIZE, 8)))
lon_edges = np.linspace(lon_min, lon_max, n_lon + 1)
lat_edges = np.linspace(lat_min, lat_max, n_lat + 1)
n_cells = n_lon * n_lat

print(f"Spatial population: {n:,} of {len(trips):,} trips")
print(f"Grid: {n_lat} rows × {n_lon} columns")

print("[2/5] Assigning pickups and dropoffs to grid cells...")
# Searchsorted assigns boundary points consistently; clip the upper edge to the last cell.
def cell_ids(longitude, latitude):
    col = np.searchsorted(lon_edges, longitude, side="right") - 1
    row = np.searchsorted(lat_edges, latitude, side="right") - 1
    col = np.clip(col, 0, n_lon - 1)
    row = np.clip(row, 0, n_lat - 1)
    return row * n_lon + col


spatial["origin_cell"] = cell_ids(spatial["pickup_longitude"], spatial["pickup_latitude"])
spatial["destination_cell"] = cell_ids(spatial["dropoff_longitude"], spatial["dropoff_latitude"])

ids = np.arange(n_cells)
rows = ids // n_lon
cols = ids % n_lon
cells = pd.DataFrame({
    "cell_id": ids,
    "longitude_min": lon_edges[cols],
    "longitude_max": lon_edges[cols + 1],
    "latitude_min": lat_edges[rows],
    "latitude_max": lat_edges[rows + 1]
})
cells["center_longitude"] = (cells["longitude_min"] + cells["longitude_max"]) / 2
cells["center_latitude"] = (cells["latitude_min"] + cells["latitude_max"]) / 2
cells["pickup_count"] = np.bincount(spatial["origin_cell"], minlength=n_cells)
cells["dropoff_count"] = np.bincount(spatial["destination_cell"], minlength=n_cells)
cells["net_pickups_minus_dropoffs"] = cells["pickup_count"] - cells["dropoff_count"]
cells["pickup_share_pct"] = cells["pickup_count"] / n * 100
cells["dropoff_share_pct"] = cells["dropoff_count"] / n * 100
cells.to_csv(REPORTS / "14_grid_cells.csv", index=False)

assert cells["pickup_count"].sum() == cells["dropoff_count"].sum() == n
assert cells["net_pickups_minus_dropoffs"].sum() == 0

print("[3/5] Ranking active cells and origin–destination pairs...")
top_cells = []
for column, label in [("pickup_count", "pickup"), ("dropoff_count", "dropoff")]:
    top = cells.loc[cells[column] > 0].nlargest(TOP_N_CELLS, column).copy()
    top.insert(0, "ranking_type", label)
    top.insert(1, "rank", np.arange(1, len(top) + 1))
    top_cells.append(top)
pd.concat(top_cells, ignore_index=True).to_csv(REPORTS / "14_top_cells.csv", index=False)

od = spatial.groupby(["origin_cell", "destination_cell"]).agg(
    trip_count=("duration_min", "size"),
    median_duration_min=("duration_min", "median"),
    median_straight_line_km=("straight_line_km", "median")
).reset_index()
od = od.nlargest(TOP_N_ROUTES, "trip_count").reset_index(drop=True)
od.insert(0, "rank", np.arange(1, len(od) + 1))
indexed_cells = cells.set_index("cell_id")
for side in ["origin", "destination"]:
    od[f"{side}_center_longitude"] = od[f"{side}_cell"].map(indexed_cells["center_longitude"])
    od[f"{side}_center_latitude"] = od[f"{side}_cell"].map(indexed_cells["center_latitude"])
od["same_grid_cell"] = od["origin_cell"].eq(od["destination_cell"])
od["share_of_spatial_trips_pct"] = od["trip_count"] / n * 100
od.to_csv(REPORTS / "14_top_origin_destination_pairs.csv", index=False)

summary = pd.DataFrame([{
    "quality_retained_trips": len(trips),
    "spatial_analysis_trips": n,
    "excluded_outside_box": len(trips) - n,
    "grid_longitude_step_degrees": (lon_max - lon_min) / n_lon,
    "grid_latitude_step_degrees": (lat_max - lat_min) / n_lat,
    "total_grid_cells": n_cells,
    "active_pickup_cells": int(cells["pickup_count"].gt(0).sum()),
    "active_dropoff_cells": int(cells["dropoff_count"].gt(0).sum()),
    "same_cell_trips": int(spatial["origin_cell"].eq(spatial["destination_cell"]).sum()),
    "top_10_pickup_cell_share_pct": cells["pickup_count"].nlargest(10).sum() / n * 100,
    "top_10_dropoff_cell_share_pct": cells["dropoff_count"].nlargest(10).sum() / n * 100
}])
summary.to_csv(REPORTS / "14_spatial_summary.csv", index=False)

print("[4/5] Creating pickup and dropoff density maps...")
set_plot_style()
extent = [lon_min, lon_max, lat_min, lat_max]
pickups = cells["pickup_count"].to_numpy().reshape(n_lat, n_lon)
dropoffs = cells["dropoff_count"].to_numpy().reshape(n_lat, n_lon)
maximum = max(2, int(pickups.max()), int(dropoffs.max()))
norm = LogNorm(vmin=1, vmax=maximum)
cmap = plt.colormaps["YlGnBu"].copy()
cmap.set_bad("#F1F5F9")
fig, axes = plt.subplots(1, 2, figsize=(13, 6))
for ax, counts, title in zip(axes, [pickups, dropoffs], ["Pickup locations", "Dropoff locations"]):
    image = ax.imshow(np.ma.masked_equal(counts, 0), origin="lower", extent=extent,
                      cmap=cmap, norm=norm, interpolation="nearest", aspect="auto")
    ax.set(title=title, xlabel="Longitude", ylabel="Latitude")
    ax.grid(False)
fig.colorbar(image, ax=axes.tolist(), fraction=.035, pad=.035, label="Recorded trips per cell (log scale)")
fig.suptitle("Spatial distribution of recorded taxi activity", fontsize=16, fontweight="bold")
fig.subplots_adjust(left=.08, right=.87, bottom=.17, top=.86, wspace=.32)
save_plot(fig, "14_pickup_dropoff_density.png",
          f"Both endpoints inside the approximate NYC box: {n:,} trips; common logarithmic scale. Grid cells are not official neighborhoods.",
          tight=False)

print("[5/5] Mapping pickup–dropoff imbalance...")
net = pickups - dropoffs
limit = max(1, int(np.abs(net).max()))
fig, ax = plt.subplots(figsize=(10, 7))
image = ax.imshow(net, origin="lower", extent=extent, interpolation="nearest",
                  cmap="RdBu_r", norm=SymLogNorm(linthresh=10, vmin=-limit, vmax=limit),
                  aspect="auto")
fig.colorbar(image, ax=ax, label="Pickups minus dropoffs (symmetric-log scale)")
ax.set(title="Recorded pickup–dropoff imbalance by grid cell", xlabel="Longitude", ylabel="Latitude")
ax.grid(False)
save_plot(fig, "14_pickup_dropoff_balance.png",
          "Positive values indicate more recorded pickups than dropoffs in a cell. This is not a measure of taxi availability.")

print(summary.round(3).to_string(index=False))
print(od.head(10).round(4).to_string(index=False))
print("Complete. Grid-cell connections are not actual driven routes.")
