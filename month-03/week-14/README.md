# Week 14: Analysis pipeline

One command turns the raw inputs for Ibadan South West into an analysis-ready settlement dataset, a table, a map and a log.

## Files

- `settlement_tools.py`: the toolbox. Functions only, each with a docstring. Nothing runs when it is imported.
- `pipeline.py`: the recipe. Settings in capitals at the top, then five stages (`load`, `prepare`, `analyse`, `check`, `export`) run in order by `main()`.
- `outputs/`: written by the pipeline (see below).

## How to run

From the root of the repository:

    uv run month-03/week-14/pipeline.py

It takes about 10 seconds. To prove it is reproducible, delete `month-03/week-14/outputs` and run it again. The same four files come back.

## Inputs

The paths are in the settings block at the top of `pipeline.py`. Edit only that block to run it on other data.

- Settlements layer: [`processed/settlements_ibadan_southwest.gpkg`, settlements_ibadan_southwest]
- Roads layer: [`processed/major_roads_ibadan_southwest.gpkg`, major_roads_ibadan_southwest]
- Settlements table: `data/raw/settlements_ibadan_southwest.csv`
- NDVI raster: `data/processed/my_ndvi.tif`, from Week 12 (not committed; run `month-03/week-12/my_index.py` to create it)

Sources and the Landsat scene details are in `data-notes.md`.

## Settings

- `WORKING_CRS = "EPSG:32631"` (UTM zone 31N), so every area and distance is in metres.
- `REACH_M = 2000`: the distance used for the remote flag and the percentage beyond reach.

## Indicators per settlement

| Column | Meaning |
|---|---|
| area_km2 | Polygon area in square kilometres |
| nearest_road_km | Straight-line distance from the settlement centre to the nearest road |
| pct_beyond_2km | Percentage of the settlement more than 2 km from any road |
| remote | True if nearest_road_km is above 2 |
| mean_ndvi | Mean NDVI inside the settlement |
| csv_block_area_sqm, csv_block_perimeter | Columns joined from the table by a cleaned key |

## Checks

The pipeline logs a warning if:

1. any road distance is missing or negative,
2. any percentage is outside 0 to 100,
3. any NDVI value is missing or outside -1 to 1,
4. the table matched fewer settlements than there are polygons.

A passing run shows three "Check passed" lines in `outputs/pipeline.log`.

## Outputs

- `outputs/settlement_indicators.gpkg`: settlements with all indicators
- `outputs/settlement_indicators.csv`: the same table without geometry
- `outputs/settlement_road_access_map.png`: map coloured by distance to the nearest road, with a legend
- `outputs/pipeline.log`: record of the latest run (it is replaced each run)

## Notes

- The first run used a roads layer that held every small street, so the checks passed but the distances were far too short (median 0.03 km, nothing over 2 km). The checks test that numbers are valid, not that the right file was loaded. I fixed it by pointing `ROADS` at the same roads layer used in Week 11, and the results then matched (median 0.44 km, maximum 2.78 km).
- No point layer or DEM is used.