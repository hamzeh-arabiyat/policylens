"""Weighted binary response MLE, observed Hessian and delta-method AME."""

from __future__ import annotations

import logging

import numpy as np
import pandas as pd
from scipy.special import expit, ndtr

from .data import require
from .linear import Cells, controls, design, grouped, interval, split_frame


def link_values(z: np.ndarray, link: str):
    if link == "logit":
        mu = expit(z)
        deriv = mu * (1 - mu)
        second = deriv * (1 - 2 * mu)
    elif link == "probit":
        mu = ndtr(z)
        deriv = np.exp(-0.5 * z * z) / np.sqrt(2 * np.pi)
        second = -z * deriv
    else:
        raise ValueError("Invalid link")
    return np.clip(mu, 1e-13, 1 - 1e-13), deriv, second


def binary(f: pd.DataFrame, c: Cells, link: str) -> list[dict]:
    mapping, names = design(c, "clustered")
    slices = list(split_frame(f))
    n = len(f)
    k = len(names)
    x = controls(f)
    w = f.perwt.to_numpy(dtype=float)
    y = f.employed.to_numpy(dtype=float)
    beta = np.zeros(k)

    # Save compact individual columns. The design maps each cell to its FE.
    def evaluate(theta, final=False):
        bread = np.zeros((k, k))
        scores = []
        deriv = np.zeros(k)
        total = ame = 0.0
        for h, s in zip(mapping, slices):
            u = x[s]
            wi = w[s]
            yi = y[s]
            mu, d, d2 = link_values(u @ (h @ theta), link)
            ratio = d / (mu * (1 - mu))
            q = wi * (yi - mu) * ratio
            scores.append((q @ u) @ h)
            # Derivative of log score includes curvature for the probit link.
            a = wi * (yi * (d**2 / mu**2 - d2 / mu) + (1 - yi) * (d**2 / (1 - mu) ** 2 + d2 / (1 - mu)))
            bread += h.T @ (u.T @ (u * a[:, None])) @ h
            if final:
                ame += wi @ d
                deriv += ((wi * d2) @ u) @ h
                total += wi @ (yi * np.log(mu) + (1 - yi) * np.log1p(-mu))
        return np.linalg.inv(bread), np.array(scores), ame, deriv, total

    for i in range(20):
        inv, sc, *_ = evaluate(beta)
        delta = inv @ sc.sum(0)
        beta += delta
        if np.max(np.abs(delta)) < 1e-9:
            break
    else:
        raise ArithmeticError(f"{link} failed to converge")
    inv, sc, ame, deriv, ll = evaluate(beta, True)
    mean = w @ y / w.sum()
    null = w.sum() * (mean * np.log(mean) + (1 - mean) * np.log1p(-mean))
    gradient = beta[0] * deriv
    gradient[0] += ame
    direction = inv @ (gradient / w.sum())
    b = beta[0] * ame / w.sum()
    gscore = grouped(sc, c.panel.statefip.to_numpy())
    g = len(gscore)
    person = 0.0
    for h, s in zip(mapping, slices):
        mu, d, _ = link_values(x[s] @ (h @ beta), link)
        v = w[s] * (y[s] - mu) * d / (mu * (1 - mu)) * (x[s] @ (h @ direction))
        person += v @ v
    se = np.sqrt(person * n / (n - 1))
    cluster = np.linalg.norm(gscore @ direction) * np.sqrt(g / (g - 1) * (n - 1) / (n - k))
    require(np.isfinite([b, se, cluster]).all(), "Non-finite marginal effect")
    logging.info("%s converged in %d updates, AME %.9f HC %.9f CR %.9f", link, i + 1, b, se, cluster)
    common = dict(
        n=n, outcome="employed", wild=None, clusters=g, r2=1 - ll / null, slope=beta[0], iterations=i + 1
    )
    return [
        dict(spec=link, label=link.title() + " AME", **common, **interval(b, se)),
        dict(
            spec=link + "_clustered",
            label=link.title() + " AME, clustered",
            **common,
            **interval(b, cluster, g - 1),
        ),
    ]
