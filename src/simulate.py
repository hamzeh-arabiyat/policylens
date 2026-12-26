"""Synthetic experiments only. Never included in the empirical results."""

from __future__ import annotations

import json

import numpy as np
from scipy.stats import t


def simulate(draws: int = 2000, seed: int = 330) -> dict:
    """Monte Carlo on 44 independent states with persistent within-state shocks.

    Balanced synthetic state panel. All weights are one. In this special case,
    double demeaning is the exact Frisch-Waugh-Lovell projection. The cohort
    estimator matches staggered.py for constant state masses.
    """
    ages = np.arange(10)
    G = 44
    adoption = np.repeat([4, 5, 6, 9, 99], [20, 3, 2, 2, 17])
    d = (ages >= adoption[:, None]).astype(float)
    x = d - d.mean(0) - d.mean(1, keepdims=True) + d.mean()
    scale = G / (G - 1) * (d.size - 1) / (d.size - G - 10)
    rng = np.random.default_rng(seed)
    shock = rng.normal(size=(draws, G, 10))
    for t1 in range(1, 10):
        shock[:, :, t1] += 0.65 * shock[:, :, t1 - 1]
    untreated = shock * 0.018 + rng.normal(0, 0.1, (draws, G, 1)) + 0.02 * ages
    results = []
    for scenario, effect in (
        ("null", 0 * d),
        ("constant", 0.03 * d),
        (
            "heterogeneous",
            d
            * (
                0.015 + 0.008 * np.maximum(ages - adoption[:, None], 0) + 0.02 * (adoption[:, None] == 9)
            ),
        ),
    ):
        y = untreated + effect
        tw = (y * x).sum((1, 2)) / (x * x).sum()
        u = (
            y
            - y.mean(1, keepdims=True)
            - y.mean(2, keepdims=True)
            + y.mean((1, 2), keepdims=True)
            - x * tw[:, None, None]
        )
        se = np.linalg.norm((u * x).sum(2), axis=1) * np.sqrt(scale) / (x * x).sum()
        b = np.zeros(draws)
        scores = np.zeros((draws, G))
        for a in [4, 5, 6, 9]:
            tr = adoption == a
            co = adoption == 99
            for period in range(a, 10):
                delta = y[:, :, period] - y[:, :, a - 1]
                m = tr.sum() / d.sum()
                for mask, sign in [(tr, 1), (co, -1)]:
                    mu = delta[:, mask].mean(1)
                    b += m * sign * mu
                    scores[:, mask] += m * sign * (delta[:, mask] - mu[:, None]) / mask.sum()
        gse = np.linalg.norm(scores, axis=1) * np.sqrt(G / (G - 1))
        for name, point, error in [("TWFE", tw, se), ("Group-time", b, gse)]:
            target = effect.sum() / d.sum()
            results.append(
                dict(
                    scenario=scenario,
                    estimator=name,
                    target=target,
                    mean=point.mean(),
                    bias=point.mean() - target,
                    sd=point.std(ddof=1),
                    mean_se=error.mean(),
                    coverage=(abs(point - target) <= t.ppf(0.975, G - 1) * error).mean(),
                )
            )
    return dict(draws=draws, seed=seed, states=G, rho=0.65, results=results)


if __name__ == "__main__":
    print(json.dumps(simulate(), indent=2))
