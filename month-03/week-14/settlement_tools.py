"""Reusable functions for the Month 3 settlements pipeline."""
import geopandas as gpd
import numpy as np
import pandas as pd
import rasterio
from rasterio.mask import mask


def load_layer(path, layer=None):
    """Read a vector layer, refusing one that is empty or has no CRS."""
    data = gpd.read_file(path, layer=layer)
    if data.empty:
        raise ValueError(f"{path} has no features")
    if data.crs is None:
        raise ValueError(f"{path} has no CRS; set it before running")
    return data


def load_points_from_csv(path, lon_col="longitude", lat_col="latitude"):
    """Turn a CSV with coordinate columns into a point layer in EPSG:4326."""
    table = pd.read_csv(path, encoding="utf-8-sig")
    missing = {lon_col, lat_col} - set(table.columns)
    if missing:
        raise ValueError(f"{path} is missing columns: {sorted(missing)}")
    return gpd.GeoDataFrame(
        table,
        geometry=gpd.points_from_xy(table[lon_col], table[lat_col]),
        crs="EPSG:4326",
    )


def prepare(layer, crs):
    """Reproject a layer and repair any invalid geometry."""
    layer = layer.to_crs(crs)
    layer["geometry"] = layer.make_valid()
    return layer


def clean_name(name):
    """Make a key comparable: no outer spaces, capitals, no hyphens."""
    return str(name).strip().upper().replace("-", " ")


def nearest_distance_km(polygons, targets, out_col):
    """Add the distance in km from each polygon's centre to the nearest target feature."""
    centres = polygons[["geometry"]].copy()
    centres["geometry"] = polygons.centroid
    nearest = gpd.sjoin_nearest(
        centres, targets[["geometry"]], how="left", distance_col="d"
    )
    nearest = nearest[~nearest.index.duplicated(keep="first")]
    polygons[out_col] = (nearest["d"] / 1000).round(2)
    return polygons


def percent_beyond(polygons, targets, distance_m, out_col):
    """Add the percentage of each polygon farther than distance_m from any target."""
    reach = targets[["geometry"]].copy()
    reach["geometry"] = reach.buffer(distance_m)
    reach = reach.dissolve()
    outside = polygons.geometry.difference(reach.geometry.iloc[0])
    areas = polygons.area.where(polygons.area > 0)
    polygons[out_col] = (outside.area / areas * 100).round(1)
    return polygons


def flag_remote(polygons, distance_col, threshold_km, out_col):
    """Add a True/False column: is the nearest feature farther than threshold_km?"""
    polygons[out_col] = polygons[distance_col] > threshold_km
    return polygons


def zonal_mean(polygons, raster_path, out_col, decimals=2, all_touched=True):
    """Add the mean raster value inside each polygon, ignoring nodata.

    all_touched=True counts every cell the polygon touches, so small polygons
    still get a value. Polygons with no valid cells get NaN.
    """
    with rasterio.open(raster_path) as src:
        shapes = polygons.to_crs(src.crs).geometry
        means = []
        for geom in shapes:
            try:
                cells, _ = mask(src, [geom], crop=True, filled=False, all_touched=all_touched)
                means.append(float(cells.mean()) if cells.count() > 0 else np.nan)
            except ValueError:
                means.append(np.nan)
    polygons[out_col] = np.round(means, decimals)
    return polygons


def count_points(polygons, points, id_col, out_col):
    """Add a column counting the points inside each polygon, zeros included."""
    joined = gpd.sjoin(
        points, polygons[[id_col, "geometry"]], how="inner", predicate="within"
    )
    counts = joined.groupby(id_col).size().rename(out_col).reset_index()
    result = polygons.merge(counts, on=id_col, how="left")
    result[out_col] = result[out_col].fillna(0).astype(int)
    return result


def join_table(polygons, table, layer_key, table_key, columns):
    """Join selected table columns to the polygons on a cleaned key (columns get a csv_ prefix)."""
    table = table[[table_key] + columns].copy()
    table = table.rename(columns={c: f"csv_{c}" for c in columns})
    table["join_key"] = table[table_key].apply(clean_name)
    table = table.drop(columns=table_key).drop_duplicates(subset="join_key")
    polygons = polygons.copy()
    polygons["join_key"] = polygons[layer_key].apply(clean_name)
    joined = polygons.merge(table, on="join_key", how="left")
    return joined.drop(columns="join_key")