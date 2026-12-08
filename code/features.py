### CODE BY CLAUDE ###
"""Build the zone table: one row per traffic analysis zone, with every feature used by the models.

Every step here is computed row by row, or from fixed rules in config.py; nothing is learned from the
target. Steps that learn from data (the target, scaling, resampling) belong inside the pipeline, fitted
on the training folds only.

    from features import build_zone_table
    taz = build_zone_table()

The exploratory notebook (01_eda.ipynb) calls the same functions step by step and explains each one.
"""
import warnings

import geopandas as gpd
import numpy as np
import pandas as pd
from shapely.ops import unary_union

import config as cfg

URBAN_LABEL, INTERURBAN_LABEL = "עירוני", "בין עירוני"
NETIVEI_ISRAEL = "נתיבי ישראל"


# ---------------------------------------------------------------------------
# Loading
# ---------------------------------------------------------------------------
def load_zones():
    """Zone polygons from the shapefile, with the CSV column names and a zone ID by row position."""
    # The reader warns that some rings have reversed winding order (it corrects them on load);
    # the warning text contains the local file path.
    with warnings.catch_warnings():
        warnings.filterwarnings("ignore", message=".*invalid winding order.*")
        taz = gpd.read_file(f"zip://{cfg.TAZ_SHAPEFILE_ZIP}")
    taz = taz.rename(columns={"ELECTRIC_I": "ELECTRIC_INJ", "SHAPE_Leng": "SHAPE_Length"})
    taz.insert(0, cfg.ID_COL, np.arange(len(taz)))   # OID in the CSV is -1 in every row
    assert taz.crs.to_epsg() == 2039
    return taz


def load_points(path):
    """Traffic lights or roundabouts as points (X, Y in the zones' coordinate system)."""
    df = pd.read_csv(path)
    return gpd.GeoDataFrame(df, geometry=gpd.points_from_xy(df["X"], df["Y"]), crs=cfg.CRS)


# ---------------------------------------------------------------------------
# Spatial join of the enrichment points
# ---------------------------------------------------------------------------
def join_points(points, zones, tolerance_m=None):
    """Zone of every point: the polygon that contains it, else the nearest zone within tolerance_m.

    Returns the joined points (ID_COL is NaN for points left outside) and the table of points that were
    outside every polygon, with their distance to the nearest zone.
    """
    tolerance_m = cfg.SNAP_TOLERANCE_M if tolerance_m is None else tolerance_m
    zones = zones[[cfg.ID_COL, "geometry"]]
    joined = gpd.sjoin(points, zones, how="left", predicate="within")

    outside = joined[joined[cfg.ID_COL].isna()].drop(columns=["index_right", cfg.ID_COL])
    if outside.empty:
        return joined, outside
    nearest = gpd.sjoin_nearest(outside, zones, distance_col="distance_m")
    nearest = nearest[~nearest.index.duplicated()]          # ties: keep one zone
    ok = nearest["distance_m"] <= tolerance_m
    joined.loc[nearest.index[ok], cfg.ID_COL] = nearest.loc[ok, cfg.ID_COL]
    return joined, nearest


def add_point_counts(taz, lights_j, roundabouts_j):
    """Number of traffic lights and roundabouts per zone (no point = 0, a real value)."""
    taz = taz.drop(columns=["N_TRAFFIC_LIGHTS", "N_ROUNDABOUTS"], errors="ignore")
    for name, joined in [("N_TRAFFIC_LIGHTS", lights_j), ("N_ROUNDABOUTS", roundabouts_j)]:
        counts = joined.groupby(cfg.ID_COL).size().rename(name)
        taz = taz.merge(counts, left_on=cfg.ID_COL, right_index=True, how="left")
    taz[["N_TRAFFIC_LIGHTS", "N_ROUNDABOUTS"]] = taz[["N_TRAFFIC_LIGHTS", "N_ROUNDABOUTS"]].fillna(0).astype(int)
    return taz


def is_interurban(points):
    """Interurban flag per point; the published labels are swapped, so read them reversed if configured."""
    label = URBAN_LABEL if cfg.DOMAIN_LABELS_REVERSED else INTERURBAN_LABEL
    return points["DOMAIN"].eq(label)


def interurban_points(lights_j, roundabouts_j):
    """Zone ID of every interurban traffic light and roundabout (one row per point)."""
    return pd.concat([
        lights_j.loc[is_interurban(lights_j), [cfg.ID_COL]],
        roundabouts_j.loc[is_interurban(roundabouts_j), [cfg.ID_COL]],
    ])


# ---------------------------------------------------------------------------
# Cleaning
# ---------------------------------------------------------------------------
def _polygon_part(geom):
    """make_valid can return a GeometryCollection (polygons + stray lines); keep only the polygon parts."""
    if geom.geom_type in ("Polygon", "MultiPolygon"):
        return geom
    return unary_union([g for g in geom.geoms if g.geom_type in ("Polygon", "MultiPolygon")])


def repair_geometry(taz):
    """Repair invalid polygons, then measure area and perimeter from the repaired polygons."""
    taz = taz.copy()
    with warnings.catch_warnings():   # make_valid warns on the invalid rings it repairs
        warnings.simplefilter("ignore", RuntimeWarning)
        taz["geometry"] = taz.geometry.make_valid().apply(_polygon_part)
    taz["AREA_M2"] = taz.area
    taz["PERIMETER_M"] = taz.length
    return taz


def add_flags(taz):
    """Drop unusable columns and add the zone flags (unpopulated, has a target, broken polygon)."""
    taz = taz.drop(columns=cfg.DROP_COLS)
    taz["IS_UNPOPULATED"] = (taz["POP_2018"] == 0).astype(int)
    taz["HAS_TARGET"] = (taz["INJTOTAL"] >= cfg.MIN_INJURED).astype(int)
    taz["BAD_GEOMETRY"] = (taz["AREA_M2"] < cfg.MIN_ZONE_AREA_M2).astype(int)
    return taz


# ---------------------------------------------------------------------------
# Feature engineering
# ---------------------------------------------------------------------------
def add_structural_features(taz, interurban):
    """Densities, shape, location, city size and interurban points.

    City totals are sums over the zones of the same city. They use no outcome, and the split keeps every
    city in a single fold, so they carry no information across folds.
    """
    taz = taz.copy()
    area_km2 = taz["AREA_M2"] / 1e6
    valid = taz["BAD_GEOMETRY"] == 0

    taz["POP_DENSITY"] = (taz["POP_2018"] / area_km2).where(valid)
    taz["LIGHTS_DENSITY"] = (taz["N_TRAFFIC_LIGHTS"] / area_km2).where(valid)
    taz["ROUNDABOUTS_DENSITY"] = (taz["N_ROUNDABOUTS"] / area_km2).where(valid)
    taz["COMPACTNESS"] = (4 * np.pi * taz["AREA_M2"] / taz["PERIMETER_M"] ** 2).where(valid)

    centroids = taz.geometry.centroid
    taz["CENTROID_X_KM"] = centroids.x / 1e3
    taz["CENTROID_Y_KM"] = centroids.y / 1e3

    city = taz.groupby(cfg.CITY_COL).agg(CITY_N_ZONES=(cfg.ID_COL, "size"), CITY_POP=("POP_2018", "sum"))
    taz = taz.drop(columns=["CITY_N_ZONES", "CITY_POP"], errors="ignore").merge(
        city, left_on=cfg.CITY_COL, right_index=True, how="left")

    n_interurban = interurban.groupby(cfg.ID_COL).size()
    taz["N_INTERURBAN_POINTS"] = taz[cfg.ID_COL].map(n_interurban).fillna(0).astype(int)
    taz["IS_INTERURBAN"] = (taz["N_INTERURBAN_POINTS"] > 0).astype(int)
    return taz


def use_tokens(mainuse):
    """Split the detailed zone characteristic (MAINUSE, "use+use+...") into a list of use tokens per zone."""
    return mainuse.str.split("+").apply(lambda parts: [t.strip() for t in parts if t.strip()])


def token_groups(token):
    """Use groups a single token belongs to (a planned-residential token is not current residential)."""
    planned = cfg.USE_GROUPS["USE_PLANNED_RESIDENTIAL"]
    groups = {g for g, stems in cfg.USE_GROUPS.items() if any(s in token for s in stems)}
    if any(s in token for s in planned):
        groups.discard("USE_RESIDENTIAL")
    return groups


def use_token_map(tokens):
    """Fixed dictionary from config.py applied to every distinct token: token -> set of use groups."""
    return {t: token_groups(t) for t in sorted({t for ts in tokens for t in ts})}


def add_use_groups(taz):
    """One 0/1 column per use group, plus the number of groups in the zone (N_USES)."""
    taz = taz.copy()
    tokens = use_tokens(taz["MAINUSE"])
    token_map = use_token_map(tokens)
    zone_groups = tokens.apply(lambda ts: set().union(*(token_map[t] for t in ts)))
    for g in cfg.USE_GROUPS:
        taz[g] = zone_groups.apply(lambda s: int(g in s))
    taz["N_USES"] = taz[list(cfg.USE_GROUPS)].sum(axis=1)
    return taz


def add_vehicle_shares(taz):
    """Vehicle mix of the accidents, for the descriptive analysis only (not model features: it is known only
    after the accidents). Share of each vehicle type among the vehicles involved, and vehicles per accident.
    Defined only for zones with injured; NaN elsewhere."""
    taz = taz.copy()
    has_target = taz["HAS_TARGET"] == 1
    for vtype, share_col in zip(cfg.VEHICLE_TYPE_COLS, cfg.VEHICLE_SHARE_COLS):
        taz[share_col] = (taz[vtype] / taz["VEHICLE"]).where(has_target)
    taz["VEHICLES_PER_ACCIDENT"] = (taz["VEHICLE"] / taz["SUMACCIDEN"]).where(has_target)
    return taz


# ---------------------------------------------------------------------------
# Whole table
# ---------------------------------------------------------------------------
def build_zone_table():
    """All 2,637 zones with every column: raw outcomes (for the target only), flags and features.

    Order of the steps as in 01_eda.ipynb: points are joined to the polygons as published, and the
    polygons are repaired afterwards (the repair moves no point into or out of a zone).
    """
    taz = load_zones()
    lights_j, _ = join_points(load_points(cfg.TRAFFIC_LIGHTS_CSV), taz)
    roundabouts_j, _ = join_points(load_points(cfg.ROUNDABOUTS_CSV), taz)
    taz = add_point_counts(taz, lights_j, roundabouts_j)
    taz = repair_geometry(taz)
    taz = add_flags(taz)
    taz = add_structural_features(taz, interurban_points(lights_j, roundabouts_j))
    taz = add_use_groups(taz)
    taz = add_vehicle_shares(taz)
    return taz
####
