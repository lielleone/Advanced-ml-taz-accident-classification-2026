### CODE BY CLAUDE ###
"""Target construction: smoothed share of severe injuries and the binary "severe zone" label.

The prior (national rate p0 and strength m) and the label threshold are learned from data, so in
modelling they must be fitted on the training folds only and then applied to the test fold:

    prior = fit_prior(severe_train, injured_train)
    threshold = fit_threshold(smoothed_share(severe_train, injured_train, prior), cfg.TARGET_TOP_SHARE)
    y_test = severe_label(smoothed_share(severe_test, injured_test, prior), threshold)
"""
from dataclasses import dataclass

import numpy as np


@dataclass(frozen=True)
class Prior:
    p0: float   # pooled share of severe injuries (killed + severely injured) among all injured
    m: float    # prior strength, in "pseudo-injured" added to every zone


def _check_counts(severe, injured):
    severe = np.asarray(severe, dtype=float)
    injured = np.asarray(injured, dtype=float)
    if severe.shape != injured.shape or severe.size == 0:
        raise ValueError("severe and injured must be non-empty arrays of the same length")
    if np.isnan(severe).any() or np.isnan(injured).any():
        raise ValueError("severe and injured must not contain missing values")
    if (injured <= 0).any():
        raise ValueError("every zone needs at least one injured")
    if (severe < 0).any() or (severe > injured).any():
        raise ValueError("severe must lie between 0 and injured")
    return severe, injured


# Method suggested by the AI assistant (Claude): Empirical Bayes smoothing (beta-binomial,
# method of moments). Not taught in the course; chosen to reduce noise in zones with few injured.
def fit_prior(severe, injured):
    """Empirical Bayes (beta-binomial) prior by the method of moments.

    With weights n_i (injured per zone), the weighted spread of zone shares around p0 is
        observed = k p0 (1 - p0) / N  +  tau2 (N - k) / N
    where k is the number of zones and N the total injured: binomial noise plus the real
    between-zone variance tau2. Solving for tau2 gives the prior strength m = p0 (1 - p0) / tau2 - 1.
    """
    severe, injured = _check_counts(severe, injured)
    k, total = len(injured), injured.sum()
    p0 = severe.sum() / total
    share = severe / injured
    observed_var = np.average((share - p0) ** 2, weights=injured)
    binomial_var = p0 * (1 - p0) * k / total
    tau2 = (observed_var - binomial_var) * total / (total - k)
    if tau2 <= 0:
        raise ValueError("no between-zone variance beyond binomial noise: the smoothed share would be "
                         "the same for every zone, so a top-share label cannot be built")
    return Prior(p0=p0, m=p0 * (1 - p0) / tau2 - 1)


def smoothed_share(severe, injured, prior):
    """Posterior mean share: (severe + m p0) / (injured + m)."""
    severe, injured = _check_counts(severe, injured)
    return (severe + prior.m * prior.p0) / (injured + prior.m)


def fit_threshold(smoothed, top_share):
    """Smallest observed smoothed share that is still in the top `top_share` of zones.

    The threshold is a value that exists in the data (no interpolation). Zones tied with it are all
    labelled severe, so the realised share can be slightly above `top_share` when ties occur.
    """
    return float(np.quantile(np.asarray(smoothed, dtype=float), 1 - top_share, method="higher"))


def severe_label(smoothed, threshold):
    """1 = severe zone, 0 = other."""
    return (np.asarray(smoothed) >= threshold).astype(int)
####
