import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns
from matplotlib.colors import LogNorm

from advanced_utils import read_trip_metrics, set_plot_style, save_plot, BLUE
from operations_utils import (
    comparison_trips, assign_grid_cells, cell_centers, duration_summary,
    add_reliability, GRID_SIZE, MIN_PLOT_TRIPS, empty_plot
)
from settings import DATA, REPORTS, NYC_LONGITUDE, NYC_LATITUDE

TOP_ROUTES = 20
TOP_CELLS = 12
MIN_ROUTE_TRIPS = 50
# Optional official TLC zone polygons; see docs/operational_analysis.md.
ZONE_FILE = DATA / "taxi_zones.zip"
AIRPORT_NAMES = ["JFK Airport", "LaGuardia Airport"]

print("[1/5] Loading trips and assigning grid cells...")
trips = read_trip_metrics()
eligible = assign_grid_cells(comparison_trips(trips, "17"))
keys = ["origin_cell", "destination_cell"]

print("[2/5] Analyzing directional origin–destination pairs...")
counts = eligible.groupby(keys).size().rename("trip_count").reset_index()
supported = counts.loc[counts["trip_count"].ge(MIN_ROUTE_TRIPS), keys]
selected = eligible.merge(supported, on=keys, how="inner")
routes = add_reliability(duration_summary(selected, keys))
routes = routes.sort_values("trip_count", ascending=False).reset_index(drop=True)
routes.insert(0, "rank", np.arange(1, len(routes) + 1))
routes["share_of_comparison_pct"] = routes["trip_count"] / max(1, len(eligible)) * 100
for side in ["origin", "destination"]:
    lon, lat = cell_centers(routes[f"{side}_cell"])
    routes[f"{side}_center_longitude"] = lon
    routes[f"{side}_center_latitude"] = lat

# The reverse-direction count includes all comparable trips, not just supported routes.
reverse = counts.rename(columns={"origin_cell": "destination_cell",
                                 "destination_cell": "origin_cell", "trip_count": "reverse_trip_count"})
routes = routes.merge(reverse, on=keys, how="left")
routes["reverse_trip_count"] = routes["reverse_trip_count"].fillna(0).astype(int)
same_cell = routes["origin_cell"].eq(routes["destination_cell"])
routes["directional_share_pct"] = (
    100 * routes["trip_count"] / (routes["trip_count"] + routes["reverse_trip_count"])
).where(~same_cell)
routes["same_cell"] = same_cell
routes["route"] = routes["origin_cell"].astype(str) + " → " + routes["destination_cell"].astype(str)
routes.to_csv(REPORTS / "17_supported_od_routes.csv", index=False)

top = routes.head(TOP_ROUTES)
top.to_csv(REPORTS / "17_top_od_routes.csv", index=False)
# Each unordered cell pair appears once. Self-pairs have no reverse direction.
pairs = counts.loc[counts["origin_cell"].ne(counts["destination_cell"])].copy()
pairs["cell_a"] = pairs[keys].min(axis=1)
pairs["cell_b"] = pairs[keys].max(axis=1)
pairs["a_to_b"] = pairs["trip_count"].where(pairs["origin_cell"].eq(pairs["cell_a"]), 0)
pairs["b_to_a"] = pairs["trip_count"].where(pairs["origin_cell"].eq(pairs["cell_b"]), 0)
pairs = pairs.groupby(["cell_a", "cell_b"])[["a_to_b", "b_to_a"]].sum().reset_index()
pairs["total_trips"] = pairs["a_to_b"] + pairs["b_to_a"]
pairs["net_a_to_b"] = pairs["a_to_b"] - pairs["b_to_a"]
pairs["absolute_imbalance_pct"] = 100 * pairs["net_a_to_b"].abs() / pairs["total_trips"]
pairs = pairs.loc[pairs["total_trips"].ge(MIN_ROUTE_TRIPS)].sort_values("total_trips", ascending=False)
pairs.to_csv(REPORTS / "17_directional_balance.csv", index=False)

print("[3/5] Comparing hourly patterns on the busiest routes...")
top_trips = eligible.merge(top[keys + ["route"]], on=keys, how="inner")
hourly = duration_summary(top_trips, ["route", "hour"])
index = pd.MultiIndex.from_product([top["route"], range(24)], names=["route", "hour"])
hourly = hourly.set_index(["route", "hour"]).reindex(index).reset_index()
hourly["trip_count"] = hourly["trip_count"].fillna(0).astype(int)
hourly = add_reliability(hourly)
hourly.to_csv(REPORTS / "17_top_routes_by_hour.csv", index=False)
summary = pd.DataFrame([{
    "comparison_trips": len(eligible),
    "grid_size_degrees": GRID_SIZE,
    "observed_directional_pairs": len(counts),
    "supported_directional_pairs": len(routes),
    "trips_on_supported_pairs": int(routes["trip_count"].sum()),
    "trips_on_pairs_below_support": len(eligible) - int(routes["trip_count"].sum()),
    "same_cell_trips": int(eligible["origin_cell"].eq(eligible["destination_cell"]).sum()),
    "top_routes_trips": int(top["trip_count"].sum()),
    "minimum_route_trips": MIN_ROUTE_TRIPS
}])
summary.to_csv(REPORTS / "17_od_summary.csv", index=False)
assert counts["trip_count"].sum() == len(eligible)
assert hourly["trip_count"].sum() == top["trip_count"].sum()

print("[4/5] Creating origin–destination charts...")
set_plot_style()
fig, ax = plt.subplots(figsize=(11, 7))
if not top.empty:
    plot = top.iloc[::-1]
    bars = ax.barh(plot["route"], plot["trip_count"], color=BLUE)
    ax.bar_label(bars, labels=[f"{n:,}" for n in plot["trip_count"]], padding=3, fontsize=9)
    ax.set_xlim(0, plot["trip_count"].max() * 1.18)
else:
    empty_plot(ax, "No routes meet the minimum trip count.")
ax.set(title="Busiest directional grid-cell connections", xlabel="Recorded trips", ylabel="Origin → destination cell")
save_plot(fig, "17_top_od_routes.png",
          f"Comparison: {len(eligible):,} trips. Grid IDs match step 14. Connections do not identify actual road paths.")

fig, ax = plt.subplots(figsize=(14, 8))
if not top.empty:
    matrix = hourly.pivot(index="route", columns="hour", values="trip_count").reindex(top["route"])
    sns.heatmap(matrix, cmap="YlGnBu", annot=False, ax=ax, cbar_kws={"label": "Recorded trips"})
    ax.tick_params(axis="y", rotation=0)
else:
    empty_plot(ax, "No supported routes to compare.")
ax.set(title="Hourly activity on the busiest directional connections", xlabel="Pickup hour", ylabel="Origin → destination cell")
save_plot(fig, "17_od_hourly_heatmap.png",
          "Counts include zero observations. They are not estimates of unsatisfied demand.")

# Select the most active origin and destination cells separately.
origins = eligible["origin_cell"].value_counts().head(TOP_CELLS).index
destinations = eligible["destination_cell"].value_counts().head(TOP_CELLS).index
fig, ax = plt.subplots(figsize=(11, 8))
if len(origins) and len(destinations):
    matrix = counts.loc[counts["origin_cell"].isin(origins) & counts["destination_cell"].isin(destinations)].pivot(
        index="origin_cell", columns="destination_cell", values="trip_count").reindex(
        index=origins, columns=destinations).fillna(0).astype(int)
    matrix.to_csv(REPORTS / "17_od_matrix.csv", index_label="origin_cell")
    if matrix.gt(0).any().any():
        sns.heatmap(matrix, mask=matrix.eq(0), cmap="YlGnBu",
                    norm=LogNorm(vmin=1, vmax=max(2, matrix.to_numpy().max())),
                    annot=True, fmt=",d", annot_kws={"fontsize": 8},
                    cbar_kws={"label": "Recorded trips (log scale)"}, ax=ax)
        ax.tick_params(axis="y", rotation=0)
    else:
        empty_plot(ax, "No recorded trips between the selected cells.")
else:
    pd.DataFrame().to_csv(REPORTS / "17_od_matrix.csv")
    empty_plot(ax, "No eligible trips.")
ax.set(title="Origin–destination matrix for high-activity cells", xlabel="Destination cell", ylabel="Origin cell")
save_plot(fig, "17_od_matrix.png", "Blank cells have zero recorded trips. Only the leading pickup and dropoff cells are shown.")

fig, ax = plt.subplots(figsize=(9, 8))
if not top.empty:
    # Lines connect cell centers only; they are not GPS trajectories.
    for _, row in top.iterrows():
        if row["same_cell"]:
            ax.scatter(row["origin_center_longitude"], row["origin_center_latitude"],
                       color=BLUE, s=30, alpha=.7)
        else:
            width = 0.6 + 3 * row["trip_count"] / top["trip_count"].max()
            ax.annotate("", xy=(row["destination_center_longitude"], row["destination_center_latitude"]),
                        xytext=(row["origin_center_longitude"], row["origin_center_latitude"]),
                        arrowprops={"arrowstyle": "->", "color": BLUE, "alpha": .55, "lw": width,
                                    "connectionstyle": "arc3,rad=.08"})
    ax.set_xlim(*NYC_LONGITUDE)
    ax.set_ylim(*NYC_LATITUDE)
else:
    empty_plot(ax, "No supported routes.")
ax.set(title="Spatial connections between the busiest grid cells", xlabel="Longitude", ylabel="Latitude")
save_plot(fig, "17_od_flow_map.png", "Arrow width reflects recorded trip count. No street network, GPS trajectory or official neighborhood boundaries.")

print("[5/5] Optional analysis using official airport taxi-zone polygons...")
# Always write a status file so missing optional geography is explicit.
airport_status = {"status": "skipped_missing_zone_file", "zone_file": ZONE_FILE.name,
                  "comparison_trips": len(eligible)}
airport_columns = ["airport", "direction", "trip_count", "share_of_comparison_pct",
                   "median_duration_min", "p90_duration_min", "median_distance_km"]
airport_summary = pd.DataFrame(columns=airport_columns)
airport_hourly = pd.DataFrame(columns=["airport", "direction", "hour", "trip_count", "median_duration_min"])
if ZONE_FILE.exists():
    try:
        import geopandas as gpd
    except ImportError:
        airport_status["status"] = "skipped_geopandas_not_installed"
        print("Install geopandas to run the optional airport analysis.")
    else:
        zones = gpd.read_file(ZONE_FILE)
        zones.columns = [str(c).lower() for c in zones.columns]
        if "zone" not in zones.columns or zones.crs is None:
            raise ValueError("Taxi-zone file must contain the zone field and a defined coordinate reference system.")
        airports = zones.loc[zones["zone"].isin(AIRPORT_NAMES), ["zone", "geometry"]].to_crs("EPSG:4326")
        if set(airports["zone"]) != set(AIRPORT_NAMES):
            raise ValueError("Both expected official airport-zone names must be present in the shapefile.")
        airports = airports.dissolve(by="zone").reset_index()
        if not airports.geometry.is_valid.all():
            raise ValueError("Airport geometry is invalid; obtain a valid official zone file.")
        for side in ["pickup", "dropoff"]:
            points = gpd.GeoDataFrame(index=eligible.index,
                                      geometry=gpd.points_from_xy(eligible[f"{side}_longitude"],
                                                                  eligible[f"{side}_latitude"]),
                                      crs="EPSG:4326")
            matches = gpd.sjoin(points, airports, how="left", predicate="within")
            if matches.index.has_duplicates:
                raise ValueError("Overlapping airport polygons produced ambiguous assignments.")
            eligible[f"{side}_airport"] = matches["zone"].reindex(eligible.index)
        airport_tables = []
        airport_hours = []
        for airport in AIRPORT_NAMES:
            pickup = eligible["pickup_airport"].eq(airport)
            dropoff = eligible["dropoff_airport"].eq(airport)
            for direction, mask in [("From airport only", pickup & ~dropoff),
                                    ("To airport only", dropoff & ~pickup),
                                    ("Both endpoints in airport", pickup & dropoff)]:
                subset = eligible.loc[mask]
                airport_tables.append({
                    "airport": airport, "direction": direction, "trip_count": len(subset),
                    "share_of_comparison_pct": 100 * len(subset) / max(1, len(eligible)),
                    "median_duration_min": subset["duration_min"].median(),
                    "p90_duration_min": subset["duration_min"].quantile(.90),
                    "median_distance_km": subset["straight_line_km"].median()
                })
                hours = subset.groupby("hour").agg(trip_count=("duration_min", "size"),
                                                   median_duration_min=("duration_min", "median")).reindex(range(24))
                hours["trip_count"] = hours["trip_count"].fillna(0).astype(int)
                airport_hours.append(hours.rename_axis("hour").reset_index().assign(airport=airport, direction=direction))
        airport_summary = pd.DataFrame(airport_tables)
        airport_hourly = pd.concat(airport_hours, ignore_index=True)
        airport_status["status"] = "completed_official_zone_polygons"
        airport_status["boundary_rule"] = "point strictly within polygon; boundary excluded"
        airport_status["trips_with_airport_endpoint"] = int(
            (eligible["pickup_airport"].notna() | eligible["dropoff_airport"].notna()).sum())
        fig, ax = plt.subplots(figsize=(10, 5))
        sns.barplot(data=airport_summary, x="airport", y="trip_count", hue="direction", ax=ax)
        ax.set(title="Recorded taxi trips involving official airport zones", xlabel="", ylabel="Recorded trips")
        save_plot(fig, "17_airport_flows.png",
                  "Only trips passing the step 15 filters. Airport-to-airport trips can appear for both airports.")
else:
    print("Optional airport analysis skipped. Place official taxi_zones.zip in data/ to enable it.")
airport_summary.to_csv(REPORTS / "17_airport_flows.csv", index=False)
airport_hourly.to_csv(REPORTS / "17_airport_flows_by_hour.csv", index=False)
pd.DataFrame([airport_status]).to_csv(REPORTS / "17_airport_analysis_status.csv", index=False)

print(summary.to_string(index=False))
print(top[["route", "trip_count", "median_duration_min", "reverse_trip_count"]].round(2).to_string(index=False))
print("Complete. Directional counts do not measure vehicle supply or unmet demand.")
