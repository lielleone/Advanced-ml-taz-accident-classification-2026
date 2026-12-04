<!-- ### TEXT BY CLAUDE ### -->
# Data sources

All data comes from the Israeli government data portal ([data.gov.il](https://data.gov.il)).
Raw files in this folder are never modified. Every cleaning or join step happens in code.

## Folder layout

```
data/
├── SOURCES.md                       this file
├── accid_taz.csv                    BASE dataset: one row per traffic zone (TAZ)
├── accid_taz.zip                    zone polygons (shapefile), used for the spatial join
├── accid_taz_kmz.zip                same polygons, KMZ format (for viewing only)
├── accid_taz_metadata.csv           column descriptions of the base dataset
└── external/                        enrichment datasets (joined onto the base)
    ├── traffic_light_junction.csv
    ├── traffic_light_junction_metadata.csv
    ├── roundabout.csv
    └── roundabout_metadata.csv
```

## 1. Base dataset: accidents by traffic zone

| | |
|---|---|
| Portal page | https://data.gov.il/he/datasets/ministry_of_transport/accid_taz |
| Publisher | Ministry of Transport and Road Safety |
| Last updated on portal | 2026-10-22 |
| Size | 2,637 zones × 29 columns, single snapshot (YEARMONTH = 202608) |
| Coordinate system (polygons) | Israel TM Grid (ITM) |

This dataset stays the basis of the project. The enrichment datasets only add features to it.

## 2. Enrichment: signalized junctions

| | |
|---|---|
| Portal page | https://data.gov.il/he/datasets/ministry_of_transport/traffic_light_junction |
| Publisher | Ministry of Transport and Road Safety |
| Last updated on portal | 2026-10-22 |
| Size | 3,241 junctions (one row per junction) |
| Location fields | `X`, `Y` in Israel TM Grid (same system as the zone polygons), plus `CITY`, `CITYCODE` |
| Retrieved | 2026-11-09, through the portal's datastore API |

## 3. Enrichment: roundabouts

| | |
|---|---|
| Portal page | https://data.gov.il/he/datasets/ministry_of_transport/roundabout |
| Publisher | Ministry of Transport and Road Safety |
| Last updated on portal | 2026-10-25 |
| Size | 8,642 roundabouts (one row per roundabout) |
| Location fields | `X`, `Y` in Israel TM Grid, plus `CITY`, `CITYCODE` |
| Retrieved | 2026-11-09, through the portal's datastore API |

## Join method

Implemented in `code/01_eda.ipynb`, sections 2–4.

- **Base layer:** `accid_taz.csv` has no coordinates. The shapefile in `accid_taz.zip` holds the same 2,637 zones,
  with the same 28 attribute fields (two names cut to 10 characters) plus each zone's polygon.
  The two files share no key: `OID` in the CSV is -1 in every row. A value-by-value comparison showed that all
  numeric fields are identical row by row, so both files list the same zones in the same order. The only
  differences are 24 city names in which the CSV doubles the quotation mark of Hebrew abbreviations.
  The shapefile is therefore the base table, and each zone receives `ZONE_ID` = its row position (0 to 2,636).
- **Coordinates:** all three layers use Israel TM Grid (EPSG:2039), so no reprojection is needed.
- **Spatial join:** each junction or roundabout point is assigned to the zone polygon that contains it
  (point in polygon). A point that lies outside every polygon is assigned to the nearest zone if it is within
  `SNAP_TOLERANCE_M` (10 m, set in `code/config.py`).
- **Result:**
  - All 3,241 signalized junctions fall inside a zone (1,216 zones have at least one).
  - 8,641 of 8,642 roundabouts fall inside a zone. The remaining one (Akko) lies 4.4 m outside the nearest boundary and is assigned to that zone.
  - No point is assigned to more than one zone.
- **Features per zone:** `N_TRAFFIC_LIGHTS` and `N_ROUNDABOUTS` (counts; a zone with no point gets 0, a real value).
  Densities per km² are derived from these counts during feature engineering.

## Known issue: swapped urban / interurban labels

Both enrichment files have a `DOMAIN` field ("עירוני" = urban, "בין עירוני" = interurban). A cross-check
against two other fields of the same files shows the published labels are swapped:

| File | Published label | Points | Run by Netivei Israel | On a numbered road |
|---|---|---|---|---|
| traffic lights | urban | 727 | 93.0% | 88.9% |
| traffic lights | interurban | 2,514 | 1.8% | 15.7% |
| roundabouts | urban | 699 | 98.3% | 90.0% |
| roundabouts | interurban | 7,943 | 0.0% | 3.3% |

Netivei Israel runs the national (interurban) road network, so points labelled "urban" are in fact
interurban. The traffic-light metadata defines the field as a numeric code (1 = urban), so a code mix-up
at export is the likely cause. The raw files are left unchanged. The labels are read reversed in code,
controlled by `DOMAIN_LABELS_REVERSED` in `code/config.py`; setting it to `False` uses the field as published.
Note that the correction also re-labels the 46 traffic lights run by Netivei Israel that are published as
interurban.

## Leakage check

The enrichment features describe road infrastructure and contain no accident or injury counts, so they do not define the target. The relation may still run in the opposite direction: a traffic light may have been installed because of past accidents. Results will therefore be reported as associations, not causes.
<!-- #### -->
