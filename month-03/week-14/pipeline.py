"""Month 3 pipeline: from raw data to an analysis-ready settlement dataset.

Run from the root of your repository:
    uv run month-03/week-14/pipeline.py
"""
import logging
import time
from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd

import settlement_tools as st


SETTLEMENTS = Path("processed/settlements_ibadan_southwest.gpkg")
SETTLEMENTS_LAYER = "settlements_ibadan_southwest"   
LAYER_KEY = "block_id"
ROADS = Path("processed/major_roads_ibadan_southwest.gpkg")
ROADS_LAYER = "major_roads_ibadan_southwest"               
TABLE_CSV = Path("processed/settlements_ibadan_southwest.csv")
DEM = Path("data/raw/output_hh.tif")
TABLE_KEY = "block_id"
JOIN_COLUMNS = ["block_area_sqm", "block_perimeter"]
POINTS_CSV = None   
NDVI = Path("data/processed/my_ndvi.tif")
WORKING_CRS = "EPSG:32631"
REACH_M = 2000
OUT_DIR = Path("month-03/week-14/outputs")


OUT_DIR.mkdir(parents=True, exist_ok=True)
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s  %(levelname)s  %(message)s",
    handlers=[
        logging.FileHandler(OUT_DIR / "pipeline.log", mode="w"),
        logging.StreamHandler(),
    ],
)
logging.getLogger("pyogrio").setLevel(logging.WARNING)
log = logging.getLogger("pipeline")


def load():
    """Read every input and report how many rows each one has."""
    settlements = st.load_layer(SETTLEMENTS, SETTLEMENTS_LAYER)
    roads = st.load_layer(ROADS, ROADS_LAYER)
    table = pd.read_csv(TABLE_CSV, encoding="utf-8-sig")
    points = st.load_points_from_csv(POINTS_CSV) if POINTS_CSV else None
    log.info("Loaded %d settlements, %d road features, %d table rows",
             len(settlements), len(roads), len(table))
    return settlements, roads, table, points


def prepare(settlements, roads, points):
    """Put every vector layer in the working CRS with valid geometry."""
    settlements = st.prepare(settlements, WORKING_CRS)
    roads = st.prepare(roads, WORKING_CRS)
    if points is not None:
        points = st.prepare(points, WORKING_CRS)
    log.info("Reprojected everything to %s", WORKING_CRS)
    return settlements, roads, points


def analyse(settlements, roads, table, points):
    """Add one indicator column at a time, then join the table."""
    settlements["area_km2"] = (settlements.area / 1_000_000).round(3)
    settlements = st.nearest_distance_km(settlements, roads, "nearest_road_km")
    settlements = st.percent_beyond(settlements, roads, REACH_M, "pct_beyond_2km")
    settlements = st.flag_remote(settlements, "nearest_road_km", REACH_M / 1000, "remote")
    settlements = st.zonal_mean(settlements, NDVI, "mean_ndvi", decimals=3)
    settlements = st.zonal_mean(settlements, DEM, "mean_elev_m", decimals=1)
    if points is not None:
        settlements = st.count_points(settlements, points, LAYER_KEY, "points_count")

    settlements = st.join_table(settlements, table, LAYER_KEY, TABLE_KEY, JOIN_COLUMNS)
    matched = settlements[f"csv_{JOIN_COLUMNS[0]}"].notna().sum()
    if matched < len(settlements):
        log.warning("Table matched only %d of %d settlements", matched, len(settlements))
    log.info("Analysis complete")
    return settlements


def check(settlements, points):
    """Test results against things that must be true, and warn if not."""
    dist = settlements["nearest_road_km"]
    if dist.isna().any() or (dist < 0).any():
        log.warning("%d settlements have a missing or negative road distance",
                    int(dist.isna().sum() + (dist < 0).sum()))
    else:
        log.info("Check passed: every settlement has a valid road distance")

    pct = settlements["pct_beyond_2km"]
    if ((pct < 0) | (pct > 100)).any():
        log.warning("Some percentages are outside 0 to 100")
    else:
        log.info("Check passed: every percentage is between 0 and 100")

    ndvi = settlements["mean_ndvi"]
    if ndvi.isna().any() or ((ndvi < -1) | (ndvi > 1)).any():
        log.warning("%d settlements have a missing or impossible NDVI value",
                    int(ndvi.isna().sum() + ((ndvi < -1) | (ndvi > 1)).sum()))
    else:
        log.info("Check passed: every NDVI value is between -1 and 1")

    if points is not None and settlements["points_count"].sum() != len(points):
        log.warning("Counted %d of %d points", settlements["points_count"].sum(), len(points))


def export(settlements, roads):
    """Write the dataset, a table and a map into the outputs folder."""
    settlements.to_file(OUT_DIR / "settlement_indicators.gpkg", layer="settlement_indicators")
    settlements.drop(columns="geometry").to_csv(OUT_DIR / "settlement_indicators.csv", index=False)

    fig, ax = plt.subplots(figsize=(8, 8))
    roads.plot(ax=ax, color="#9CA3AF", linewidth=0.6)
    settlements.plot(ax=ax, column="nearest_road_km", cmap="YlOrRd", legend=True,
                     linewidth=0.1, legend_kwds={"label": "Distance to nearest road (km)"})
    ax.set_title("Road access of settlements, Ibadan South-West")
    ax.set_axis_off()
    fig.savefig(OUT_DIR / "settlement_road_access_map.png", dpi=150, bbox_inches="tight")
    plt.close(fig)
    log.info("Wrote outputs to %s", OUT_DIR)


def main():
    """Run the five stages in order: this is the table of contents."""
    start = time.perf_counter()
    settlements, roads, table, points = load()
    settlements, roads, points = prepare(settlements, roads, points)
    settlements = analyse(settlements, roads, table, points)
    check(settlements, points)
    export(settlements, roads)
    log.info("Pipeline finished in %.1f seconds", time.perf_counter() - start)


if __name__ == "__main__":
    main()