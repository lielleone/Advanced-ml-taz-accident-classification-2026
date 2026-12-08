<!-- ### TEXT BY CLAUDE ### -->
# Severe Road-Accident Zones in Israel: Classification and Clustering of Traffic Analysis Zones

Advanced Machine Learning course project, Ariel University, 2026–27.

## Research question

Which characteristics distinguish traffic analysis zones where road accidents are especially severe, and can such
zones be identified in advance, including in cities the model has not seen?

The model is intended as a decision-support tool for prioritising zones for inspection and allocating road-safety
resources. It learns associations, not causal effects.

## Data

All data comes from the Israeli government data portal, [data.gov.il](https://data.gov.il).

| Dataset | Rows | Role |
|---|---|---|
| [Accidents by traffic analysis zone](https://data.gov.il/he/datasets/ministry_of_transport/accid_taz) | 2,637 zones | Base dataset: zone characteristics and accident outcomes |
| [Signalized junctions](https://data.gov.il/he/datasets/ministry_of_transport/traffic_light_junction) | 3,241 junctions | Enrichment, joined to zones by location |
| [Roundabouts](https://data.gov.il/he/datasets/ministry_of_transport/roundabout) | 8,642 roundabouts | Enrichment, joined to zones by location |

Sources, the spatial join and a known issue in the enrichment files are documented in
[`data/SOURCES.md`](data/SOURCES.md). Raw files are never modified; every cleaning step is in code.

## Target

For each zone with at least one injured person: the share of killed and severely injured among all injured,
smoothed toward the national rate (Empirical Bayes, beta-binomial). Small zones produce extreme raw shares by
chance, and the smoothing reduces that noise. A zone is labelled **severe** if its smoothed share is in the
top 20% (25% as a stability check).

The national rate, the smoothing strength and the threshold are learned from data, so in modelling they are
fitted on the training folds only ([`code/target.py`](code/target.py)).

## Method

- **Features:** zone characteristics only, such as population, area, density, land use, location, city size,
  traffic lights, roundabouts and interurban roads, so a zone can be scored before its accidents happen. The
  mix of vehicle types involved in accidents is known only afterwards, so it appears in the exploratory
  analysis and not in the model.
- **Evaluation:** 5-fold cross-validation grouped by city, so a zone is never tested by a model that saw
  its city. A random split is reported for comparison only.
- **Classification:** at least five classifiers (logistic regression, k-nearest neighbours, decision tree,
  random forest, neural network) against a baseline, with class-imbalance handling inside the training folds
  and metrics suited to imbalance (F1, PR-AUC, ROC-AUC).
- **Clustering:** K-Means, hierarchical clustering and DBSCAN, compared on the same zones.

### Classification pipeline

Every step that learns from data is fitted on the training set of each fold only; the test set only receives
what was learned.

```mermaid
flowchart TD
    A["Zone table"] --> B["5-fold CV, stratified split by city"]
    B --> F
    subgraph F["Repeated in each of the 5 folds"]
        direction LR
        subgraph TR["Training set (80%)"]
            direction TB
            T1["Labels: smoothing, top 20%"] --> T2["Preprocessing: log, scaling"]
            T2 --> T3["Imbalanced data: SMOTE, class_weight"]
            T3 --> T4["5 classifiers + baseline, tuned on inner folds"]
        end
        subgraph TE["Test set (20%)"]
            direction TB
            E1["Labels: training parameters"] --> E2["Prediction"]
            E2 --> E3["F1, PR-AUC, ROC-AUC, Precision@K"]
        end
        T1 -. parameters .-> E1
        T4 -. trained model .-> E2
    end
    F --> R["Mean and spread over the 5 folds"]
    classDef train fill:#E1F5EE,stroke:#0F6E56,color:#085041
    classDef test fill:#FAECE7,stroke:#993C1D,color:#712B13
    class T1,T2,T3,T4 train
    class E1,E2,E3 test
```

## Repository layout

```
data/       raw datasets and their documentation (SOURCES.md)
code/       notebooks and Python modules
  config.py                 every tunable parameter, in one place
  features.py               builds the zone table: spatial join, cleaning, feature engineering
  target.py                 smoothed target and severe-zone label
  01_eda.ipynb              loading, spatial join, cleaning, exploratory analysis, feature engineering
  02_classification.ipynb   classification pipeline: folds, target, preprocessing, classifiers, evaluation
figures/    plots saved by the notebooks
outputs/    tables and reports saved by the notebooks
```

## Installation

Python 3.11. With conda:

```bash
conda create -n machine_learning_env python=3.11.18
conda activate machine_learning_env
pip install -r requirements.txt
```

With plain Python, create and activate a virtual environment first, then run the same `pip install` command.

## Running

```bash
cd code
jupyter lab
```

Open a notebook, select the *Python 3* kernel of the environment above, and run all cells.
Each notebook builds the zone table itself through `features.py`, so it runs on its own:

1. `01_eda.ipynb`: exploratory analysis and feature engineering
2. `02_classification.ipynb`: classification pipeline

All paths are relative to the repository, and every random step uses the seed in `code/config.py`,
so the notebooks reproduce the saved figures and tables exactly.

To change a parameter (for example the target threshold, the snapping tolerance or the significance level),
edit `code/config.py` and run the notebook again.

## Status

| Stage | Status |
|---|---|
| Data loading, spatial join and cleaning | Done |
| Exploratory analysis and feature engineering | Done |
| Classification pipeline | In progress |
| Clustering | Planned |
| Final report | Planned |

## Use of AI assistance

Parts of the code and text were written or edited with an AI assistant (Claude, by Anthropic). Every such code
block is marked `### CODE BY CLAUDE ###` … `####`.
<!-- #### -->
