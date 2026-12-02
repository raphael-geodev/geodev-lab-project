"""Clip every vector layer in a folder to the Ibadan South West boundary.

Run from the root of your repository:
    uv run month-03/week-13/my_batch.py
"""
import logging
import time
from pathlib import Path

import geopandas as gpd
import pandas as pd

INPUT_FOLDER = Path("data/raw/my_layers")
OUTPUT_FOLDER = Path("data/processed/clipped")
BOUNDARY_FILE = "processed/lga_boundaries_utm31.gpkg"
BOUNDARY_LAYER = "lga_boundaries_utm31"
BOUNDARY_COLUMN = "lganame"
BOUNDARY_NAME = "Ibadan South West"
EXTENSIONS = {".gpkg", ".geojson", ".shp"}
WORKING_CRS = "EPSG:32631"
SUMMARY_FILE = Path("month-03/week-13/my_batch_summary.csv")
LOG_FILE = Path("month-03/week-13/my_batch_run.log")
OVERWRITE = False

LOG_FILE.parent.mkdir(parents=True, exist_ok=True)
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s  %(levelname)s  %(message)s",
    handlers=[logging.FileHandler(LOG_FILE), logging.StreamHandler()],
)
logging.getLogger("pyogrio").setLevel(logging.WARNING)


def load_boundary():
    """Read the LGA layer, keep Ibadan South West, reproject to WORKING_CRS."""
    lga = gpd.read_file(BOUNDARY_FILE, layer=BOUNDARY_LAYER)
    boundary = lga[lga[BOUNDARY_COLUMN] == BOUNDARY_NAME]
    if len(boundary) == 0:
        raise ValueError(f"No boundary named {BOUNDARY_NAME!r} in column {BOUNDARY_COLUMN!r}")
    return boundary.to_crs(WORKING_CRS)


def clip_one(path, boundary):
    """Clip one layer to the boundary and save it as a GeoPackage."""
    out_path = OUTPUT_FOLDER / f"{path.stem}.gpkg"
    if out_path.exists() and not OVERWRITE:
        logging.info("Skipping %s: output already exists", path.name)
        return {"file": path.name, "status": "skipped", "features": None}

    layer = gpd.read_file(path)
    if layer.crs is None:
        raise ValueError("layer has no CRS, so it cannot be clipped safely")
    layer = layer.to_crs(WORKING_CRS)

    clipped = gpd.clip(layer, boundary)
    if len(clipped) == 0:
        raise ValueError("no features fall inside the boundary")

    clipped.to_file(out_path, layer=path.stem)
    logging.info("Clipped %s: %d of %d features kept", path.name, len(clipped), len(layer))
    return {"file": path.name, "status": "done", "features": len(clipped)}


def main():
    start = time.perf_counter()
    OUTPUT_FOLDER.mkdir(parents=True, exist_ok=True)
    boundary = load_boundary()
    results = []
    for path in sorted(INPUT_FOLDER.glob("*")):
        if path.suffix.lower() not in EXTENSIONS:
            continue
        try:
            results.append(clip_one(path, boundary))
        except Exception as error:
            logging.error("Failed on %s: %s", path.name, error)
            results.append({"file": path.name, "status": "failed", "features": None})

    summary = pd.DataFrame(results)
    summary["features"] = summary["features"].astype("Int64")
    summary.to_csv(SUMMARY_FILE, index=False)
    elapsed = time.perf_counter() - start
    logging.info("Finished %d files in %.1f seconds", len(results), elapsed)
    print(summary)

if __name__ == "__main__":
    main()