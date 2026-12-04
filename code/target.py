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


def fit_prior(severe, injured):
    """Empirical Bayes (beta-binomial) prior by the method of moments.

    The observed spread of zone shares around p0 is split into binomial noise, which shrinks with the
    number of injured, and real between-zone variance tau2. Then m = p0 (1 - p0) / tau2 - 1.
    """
    severe = np.asarray(severe, dtype=float)
    injured = np.asarray(injured, dtype=float)
    if np.any(injured <= 0):
        raise ValueError("fit_prior needs zones with at least one injured")
    p0 = severe.sum() / injured.sum()
    share = severe / injured
    observed_var = np.average((share - p0) ** 2, weights=injured)
    binomial_var = p0 * (1 - p0) * len(injured) / injured.sum()
    tau2 = observed_var - binomial_var
    if tau2 <= 0:   # no real between-zone variance: every zone collapses to p0
        return Prior(p0=p0, m=np.inf)
    return Prior(p0=p0, m=p0 * (1 - p0) / tau2 - 1)


def smoothed_share(severe, injured, prior):
    """Posterior mean share: (severe + m p0) / (injured + m)."""
    severe = np.asarray(severe, dtype=float)
    injured = np.asarray(injured, dtype=float)
    if np.isinf(prior.m):
        return np.full_like(severe, prior.p0)
    return (severe + prior.m * prior.p0) / (injured + prior.m)


def fit_threshold(smoothed, top_share):
    """Value above which a zone is in the top `top_share` of smoothed shares."""
    return float(np.quantile(smoothed, 1 - top_share))


def severe_label(smoothed, threshold):
    """1 = severe zone, 0 = other."""
    return (np.asarray(smoothed) >= threshold).astype(int)
####
