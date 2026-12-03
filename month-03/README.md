# Month 3: Geospatial Python and automation

## The question

Which settlements in Ibadan South West are furthest from a road, and how does vegetation differ between remote and well-connected settlements?

## What the pipeline does

`pipeline.py` runs five stages from one command:

1. **load**: reads the settlements layer, the roads layer and the settlements table, and logs how many rows each has.
2. **prepare**: reprojects everything to EPSG:32631 (UTM 31N) and repairs invalid geometry.
3. **analyse**: computes area, distance from each settlement centre to the nearest road, the percentage of each settlement beyond 2 km of a road, a remote flag (over 2 km), mean NDVI, and joins the table by a cleaned key.
4. **check**: warns if a road distance is missing or negative, if a percentage is outside 0 to 100, or if an NDVI value is missing or outside -1 to 1.
5. **export**: writes a GeoPackage, a CSV, a map with a legend and a log.

The functions live in `settlement_tools.py`, so they can be reused.

## How to run it

1. Clone the repository and run `uv sync` to install the environment.
2. Put the input files in place (see `data-notes.md` for sources).
3. From the repository root: `uv run month-03/week-14/pipeline.py`

Delete `month-03/week-14/outputs` and run again to get the same files back.

## Inputs

| File | Source | Notes |
|---|---|---|
| `processed/settlements_ibadan_southwest.gpkg`, settlements_ibadan_southwest | GRID3 | 1,536 settlement polygons |
| `processed/major_roads_ibadan_southwest.gpkg`, major_roads_ibadan_southwest | OSM | [which road classes it contains] |
| data/raw/settlements_ibadan_southwest.csv | GRID3 | 1,536 rows; block area and perimeter |
| data/processed/my_ndvi.tif | Landsat 9 scene, 5% | NDVI from bands 4 and 5; not committed |

## Outputs

| File | What it holds |
|---|---|
| settlement_indicators.gpkg | Settlement polygons with all indicators |
| settlement_indicators.csv | The same table without geometry |
| settlement_road_access_map.png | Settlements coloured by distance to the nearest road |
| pipeline.log | Record of the latest run and the three checks |

## Findings

109 of 1,536 settlements (7.1%) are more than 2 km from the nearest road. The median settlement is 0.44 km from a road and the furthest is 2.78 km away. Mean NDVI is 0.091 for remote settlements and 0.162 for the rest, so remote settlements have less vegetation in this scene.

## Limitations

- Distance is straight-line from each settlement's centre point to the nearest road, not travel distance, so real access may be worse.
- The roads layer contains [road classes], so "nearest road" means nearest of those. A different layer would change the result.
- NDVI comes from one dry-season Landsat scene with no cloud masking, so cloud or shadow lowers NDVI in places. The difference between remote and other settlements is an association, not a cause.
- The pipeline has no point layer and no elevation data, since I did not download a DEM tile.
- [The settlements layer is not clipped to Ibadan South West, so a few settlements near the boundary fall in neighbouring LGAs. Delete this line if you clipped.]

## Weekly work

- [Week 10](week-10/) GeoPandas
- [Week 11](week-11/) CRS and spatial operations
- [Week 12](week-12/) Rasters
- [Week 13](week-13/) Batch processing
- [Week 14](week-14/) Pipeline 