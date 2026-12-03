### CODE BY CLAUDE ###
"""Central configuration for the TAZ accident-severity project.

Every tunable value lives here, once. Notebooks import it with
`from config import *` (or `import config as cfg`), so a parameter changed
here changes every result after a re-run.
"""
from pathlib import Path

# ---------------------------------------------------------------------------
# Reproducibility
# ---------------------------------------------------------------------------
RANDOM_STATE = 42                     # single seed for every random step
STABILITY_SEEDS = [0, 1, 7, 42, 123]  # extra seeds for stability checks (clustering)

# ---------------------------------------------------------------------------
# Paths (relative to the project root, so the code runs on any machine)
# ---------------------------------------------------------------------------
ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
EXTERNAL_DIR = DATA_DIR / "external"
FIGURES_DIR = ROOT / "figures"
OUTPUTS_DIR = ROOT / "outputs"

TAZ_CSV = DATA_DIR / "accid_taz.csv"
TAZ_SHAPEFILE_ZIP = DATA_DIR / "accid_taz.zip"
TRAFFIC_LIGHTS_CSV = EXTERNAL_DIR / "traffic_light_junction.csv"
ROUNDABOUTS_CSV = EXTERNAL_DIR / "roundabout.csv"
CRS = "EPSG:2039"                     # Israel TM Grid (zones, junctions, roundabouts)
SNAP_TOLERANCE_M = 10                 # a point up to 10 m outside every zone goes to the nearest zone
MIN_ZONE_AREA_M2 = 1_000               # smaller polygons are broken (zone 1228: 3 m², 8,509 residents); next smallest is ~104,000 m²

# ---------------------------------------------------------------------------
# Column groups (leakage control)
# ---------------------------------------------------------------------------
ID_COL = "ZONE_ID"                    # row position; OID in the CSV is -1 in every row
CITY_COL = "city"                     # grouping key for the split (CITYCODE is 0 in 814 zones)

# Define the target -> NEVER used as features.
OUTCOME_COLS = ["DEAD", "SEVER_INJ", "SLIGH_INJ", "INJTOTAL"]

# Accident composition counts -> full (diagnostic) model only, and only as rates.
COMPOSITION_COLS = [
    "SUMACCIDEN", "PEDESTRINJ", "ELECTRIC_INJ",
    "INJ0_19", "INJ20_64", "INJ65_",
    "TOTDRIVERS", "MOTORCYCLE", "TRUCK", "BICYCLE", "SCOOTERS", "PRIVATE", "VEHICLE",
]

# Zone structure -> structural (early-detection) model.
STRUCTURAL_COLS = ["POP_2018", "USETYPE", "MAINUSE", "AREA_M2", "PERIMETER_M",
                   "IS_UNPOPULATED", "N_TRAFFIC_LIGHTS", "N_ROUNDABOUTS"]

# Dropped in cleaning: ACC_INDEX = SUMACCIDEN / area (built from an outcome: leakage), YEARMONTH is constant,
# CITYCODE is unreliable, USETYPECOD duplicates USETYPE, and the three stored area columns are
# replaced by AREA_M2 / PERIMETER_M computed from the polygon.
DROP_COLS = ["ACC_INDEX", "YEARMONTH", "CITYCODE", "USETYPECOD", "TAZAREA", "SHAPE_Area", "SHAPE_Length"]

# ---------------------------------------------------------------------------
# Target: share of killed + severely injured among all injured, smoothed
# toward the training-fold national rate (Empirical Bayes)
# ---------------------------------------------------------------------------
TARGET_TOP_SHARE = 0.20               # "severe zone" = top 20% (stability check: 0.25)
TARGET_TOP_SHARE_ALT = 0.25
MIN_INJURED = 1                       # zones with INJTOTAL = 0 have no target (367 zones)
SENSITIVITY_MIN_ACCIDENTS = [3, 5, 10]  # hard cut-offs for the sensitivity analysis

# ---------------------------------------------------------------------------
# Train / test split
# ---------------------------------------------------------------------------
SPLIT_MODE = "group"                  # "group" = by city (main), "random" = comparison only
N_SPLITS = 5                          # outer cross-validation folds
N_INNER_SPLITS = 5                    # inner folds for hyper-parameter tuning

# ---------------------------------------------------------------------------
# Clustering (unsupervised part)
# ---------------------------------------------------------------------------
PCA_VARIANCE = 0.80                   # keep components that explain >= 80% of the variance
K_RANGE = range(2, 11)                # number of clusters tried (elbow + silhouette)

# Classifier grids, balancing methods and DBSCAN settings are added with the modelling notebooks.
####
