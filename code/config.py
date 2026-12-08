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

# Accident composition counts. Raw counts never enter a model: they reproduce the zone size, which is linked
# to the label through the smoothing. Injured-person columns (pedestrians, electric two-wheelers, age groups)
# are parts of the injured total that defines the target, so they stay out of the models as well.
# TOTDRIVERS equals VEHICLE in every row (one driver per vehicle involved).
COMPOSITION_COLS = [
    "SUMACCIDEN", "PEDESTRINJ", "ELECTRIC_INJ",
    "INJ0_19", "INJ20_64", "INJ65_",
    "TOTDRIVERS", "MOTORCYCLE", "TRUCK", "BICYCLE", "SCOOTERS", "PRIVATE", "VEHICLE",
]

# Zone structure -> the model features (characteristics of the zone itself, known before any accident).
# PERIMETER_M is not a feature (Spearman 0.97 with AREA_M2); COMPACTNESS carries the shape information.
# MAINUSE is free text ("use+use+..."); it enters through the USE_* group flags and N_USES (below).
USE_GROUPS = {
    # group column            : Hebrew stems matched inside each "+"-separated token of MAINUSE
    "USE_RESIDENTIAL":         ["מגורים"],
    "USE_PLANNED_RESIDENTIAL": ["מיועד למגורים", "מגורים עתידי", "שטח בבניה"],
    "USE_INDUSTRY":            ["תעשי", "מלאכה"],
    "USE_COMMERCE":            ["מסחר", "תעסוקה"],
    "USE_OPEN_SPACE":          ["שטח פתוח", "שמורת טבע"],
    "USE_LEISURE":             ["פנאי", "תיירות", "ספורט", "אצטדיון", "אתר מורשת"],
    "USE_HEALTH":              ["בית חולים"],
    "USE_EDUCATION":           ["מכללה", "אוניברסיטה", "אקדמ", "חינוך"],
    "USE_PUBLIC":              ["מוסדי", "מוסדות", "ציבור", "ממשלה", "בית עלמין", "בית סוהר"],
    "USE_SECURITY":            ["בסיס צבא", "בטחון"],
    "USE_TRANSPORT":           ["נמל", "תעופה", "דרכים", "תחבורה", "תחנה מרכזית"],
    "USE_INFRASTRUCTURE":      ["הנדס", "תשתיות", "כרייה", "מחצבה", "מיחזור", "תחנת כח"],
    "USE_UNKNOWN":             ["לא ידוע"],
}

# Candidate structural features, as built in feature engineering (described and tested in sections 9-12 of 01_eda).
CANDIDATE_STRUCTURAL_COLS = [
    "POP_2018", "USETYPE", "AREA_M2", "IS_UNPOPULATED",
    "N_TRAFFIC_LIGHTS", "N_ROUNDABOUTS",
    "POP_DENSITY", "LIGHTS_DENSITY", "ROUNDABOUTS_DENSITY", "COMPACTNESS",
    "CENTROID_X_KM", "CENTROID_Y_KM", "CITY_N_ZONES", "CITY_POP",
    "N_INTERURBAN_POINTS", "IS_INTERURBAN",
    *USE_GROUPS, "N_USES",
]

# Near-duplicates (|Spearman| >= DUPLICATE_CORR), one of each pair dropped by meaning, not by the target:
# CITY_N_ZONES (0.97 with CITY_POP: population measures city size directly; the zone count depends on zoning)
# N_TRAFFIC_LIGHTS (0.948 with LIGHTS_DENSITY, just below the threshold; dropped by meaning: density is
#   size-neutral, and AREA_M2 is already a feature)
# IS_INTERURBAN (0.99 with N_INTERURBAN_POINTS: the flag is "count > 0", the count carries more information)
DUPLICATE_CORR = 0.95
REDUNDANT_COLS = ["CITY_N_ZONES", "N_TRAFFIC_LIGHTS", "IS_INTERURBAN"]

# Final model features: zone characteristics only, so a zone can be scored before its accidents happen.
STRUCTURAL_COLS = [c for c in CANDIDATE_STRUCTURAL_COLS if c not in REDUNDANT_COLS]

# Vehicle mix of the accidents: share of each vehicle type among the vehicles involved, plus vehicles per
# accident. Descriptive analysis only (section 13 of 01_eda), not a model feature: it is known only after
# the accidents, so it cannot identify severe zones in advance.
VEHICLE_TYPE_COLS = ["MOTORCYCLE", "TRUCK", "BICYCLE", "SCOOTERS", "PRIVATE"]
VEHICLE_SHARE_COLS = [f"SHARE_{c}" for c in VEHICLE_TYPE_COLS]
VEHICLE_MIX_COLS = [*VEHICLE_SHARE_COLS, "VEHICLES_PER_ACCIDENT"]

# The urban / interurban field (DOMAIN) in the traffic-light and roundabout files is published with
# swapped labels: points labelled urban sit on numbered national roads run by Netivei Israel.
# True = read the labels reversed. Set False to use the field as published.
DOMAIN_LABELS_REVERSED = True

# Never features: the zone ID, the split group, and flags derived from outcomes or used for filtering.
# HAS_TARGET is computed from INJTOTAL; BAD_GEOMETRY marks a broken polygon; CITY_COL is the CV group.
EXCLUDE_COLS = [ID_COL, CITY_COL, "HAS_TARGET", "BAD_GEOMETRY", "geometry"]

# Strongly right-skewed counts and sizes: log(1 + x) before scaling (skew of AREA_M2: ~10 -> ~1.2).
# No parameter is learned, so the transform is leakage-free.
LOG_COLS = ["POP_2018", "AREA_M2", "N_TRAFFIC_LIGHTS", "N_ROUNDABOUTS",
            "POP_DENSITY", "LIGHTS_DENSITY", "ROUNDABOUTS_DENSITY",
            "CITY_N_ZONES", "CITY_POP", "N_INTERURBAN_POINTS"]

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
# Association tests (descriptive, section 10 of 01_eda)
# ---------------------------------------------------------------------------
ALPHA = 0.05                          # significance level after the multiple-comparison correction
MIN_EXPECTED_COUNT = 5                # chi-square needs every expected cell >= 5; otherwise Fisher's exact test (2x2)
TEST_BINS = 4                         # numeric features: a zero bin plus this many quantile bins of the positive values
HIGH_CORR = 0.8                       # |Spearman| at or above this marks a pair of features as largely redundant
TRIM_SHARE = 0.10                     # trimmed mean: drop this share of values from each end
N_BIG_CITIES = 5                      # robustness check: repeat the association tests without the largest cities

# ---------------------------------------------------------------------------
# Train / test split
# ---------------------------------------------------------------------------
SPLIT_MODE = "group"                  # "group" = by city (main), "random" = comparison only
N_SPLITS = 5                          # outer cross-validation folds
N_INNER_SPLITS = 5                    # inner folds for hyper-parameter tuning

# Stratified split over cities. The labels are fitted on the training set inside each fold, so they do not
# exist before the split. How the cities are assigned to folds:
#   "provisional_labels" = labels computed once on all zones, used ONLY to assign cities to folds;
#                          inside each fold the labels are rebuilt on the training set
#   "city_size"          = stratify by city-size group (no target information at all)
#   "none"               = split by city only, no stratification
FOLD_STRATIFY = "provisional_labels"
CITY_SIZE_BINS = [0, 1, 5, 20, float("inf")]   # zones per city: 1 / 2-5 / 6-20 / 21+ (used by "city_size")

# ---------------------------------------------------------------------------
# Classifiers: first run with the library's default settings and no imbalance handling.
# Tuning on the inner folds replaces these values later.
# ---------------------------------------------------------------------------
CLASSIFIER_PARAMS = {
    "LogisticRegression":     {"max_iter": 1000},
    "KNeighborsClassifier":   {},
    "DecisionTreeClassifier": {"random_state": RANDOM_STATE},
    "RandomForestClassifier": {"random_state": RANDOM_STATE},
    "MLPClassifier":          {"max_iter": 1000, "random_state": RANDOM_STATE},
}
DUMMY_STRATEGY = "most_frequent"      # baseline: predicts "not severe" for every zone
PRECISION_AT_K = [0.05, 0.10, 0.20]   # Precision@K: share of truly severe zones among the top K% flagged

# Imbalanced data: methods compared inside each fold (resampling runs on the training set only).
# "weights" = class_weight="balanced", only for classifiers that accept it (not KNN, not MLP).
IMBALANCE_METHODS = ["none", "weights", "over", "under", "SMOTE", "SMOTETomek"]
SAMPLING_STRATEGY = "auto"            # "auto" = balance to 50/50; a float = minority / majority ratio after resampling
SMOTE_K_NEIGHBORS = 5                 # minority neighbours used to create each synthetic zone

# Hyper-parameter tuning: GridSearchCV on inner folds by city, inside the training set of each outer fold.
# The imbalance method is tuned together with the classifier's hyper-parameters.
TUNING_SCORING = "average_precision"  # PR-AUC: threshold-free, so the threshold is chosen separately
TUNING_METHODS = ["none", "weights", "under", "SMOTE"]
PARAM_GRIDS = {
    "LogisticRegression": {"C": [0.0003, 0.001, 0.003, 0.01, 0.1, 1, 10]},
    "KNN":                {"n_neighbors": [15, 51, 101, 151, 251, 401], "weights": ["uniform", "distance"]},
    "DecisionTree":       {"max_depth": [3, 5, 8, None], "min_samples_leaf": [1, 10, 30, 60, 100]},
    "RandomForest":       {"max_depth": [3, 5, 10, None], "min_samples_leaf": [1, 5, 20], "max_features": ["sqrt", 0.5]},
    "MLP":                {"hidden_layer_sizes": [(16,), (32,), (32, 16)], "alpha": [1e-4, 1e-2, 1.0, 10.0, 30.0],
                           "early_stopping": [True], "n_iter_no_change": [7]},   # stop after 7 epochs without improvement
}
# Decision threshold: chosen on the inner-fold predictions of the training set, where F1 is highest
# on the precision-recall curve; then applied unchanged to the test set.

# ---------------------------------------------------------------------------
# Clustering (unsupervised part)
# ---------------------------------------------------------------------------
PCA_VARIANCE = 0.80                   # keep components that explain >= 80% of the variance
K_RANGE = range(2, 11)                # number of clusters tried (elbow + silhouette)

# Classifier grids, balancing methods and DBSCAN settings are added in the next steps.
####
