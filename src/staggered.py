"""Group-time DID on a panel of state means from independent cross-sections.

Conditional on the 2010 state masses, the state influence is a weighted,
centered difference. All supported contrasts retain the same 44 columns so
aggregates account for shared controls and serial dependence within state.
"""

from __future__ import annotations

import numpy as np
import pandas as pd
from scipy import stats

from .breakdowns import cell_means
from .data import OUT, require
from .linear import Cells, K, interval


def trends(c: Cells) -> list[dict]:
    m = c.m.sum(axis=0)
    beta = np.linalg.solve(m[:K, :K], m[:K, K : K + 4])
    raw = cell_means(c)
    adj = (
        raw[OUT].to_numpy()
        - (c.m[:, 0, :K] @ beta) / raw.weight.to_numpy()[:, None]
        + m[0, K : K + 4] / m[0, 0]
    )
    rows = []
    for (y, treated), s in raw.groupby(["year", raw.cohort > 0]):
        for j, key in enumerate(OUT):
            rows.append(
                dict(
                    outcome=key,
                    year=int(y),
                    cohort="Adopters" if treated else "Comparison",
                    raw=np.average(s[key], weights=s.weight),
                    adjusted=np.average(adj[s.index, j], weights=s.weight),
                )
            )
    return rows


def wald(b: np.ndarray, s: np.ndarray, df: int) -> float:
    v = s @ s.T
    if np.linalg.matrix_rank(v) < len(b):
        return float("nan")
    return float(stats.f.sf((b @ np.linalg.solve(v, b)) / len(b), len(b), df))


def staggered(panel: pd.DataFrame, outcomes=OUT) -> dict:
    """ATT(g,t) in first positive exposure year g relative to g−1.

    The two conditional means of state changes use fixed baseline shares.
    No regression adjustment. Small-cohort inference is exploratory.
    """
    s = panel.sort_values(["statefip", "year"])
    years = np.sort(s.year.unique())
    require(
        not s.duplicated(["statefip", "year"]).any()
        and s.groupby("statefip").year.size().eq(len(years)).all(),
        "Unbalanced state panel",
    )
    require(s.groupby("statefip").cohort.nunique().eq(1).all(), "Cohort changes within state")
    first = s[s.year == years[0]]
    mass = first.weight.to_numpy(dtype=float)
    g = first.cohort.to_numpy()
    G = len(g)
    require(
        (mass > 0).all() and (g == 0).sum() > 1, "Need untreated controls and positive baseline mass"
    )
    groups = sorted(int(i) for i in set(g) if i > 0)
    require(all(i - 1 in years and i in years for i in groups), "No preperiod")
    y = s[list(outcomes)].to_numpy().reshape(G, len(years), -1)
    require(np.isfinite(y).all(), "Missing state means")
    cohorts = []
    events = []
    overall = []
    contrasts = []
    for method in ["Never", "Not yet"]:
        cells = []
        for cohort in groups:
            tr = g == cohort
            w = mass * tr
            treated_mass = w.sum()
            w = w / treated_mass
            base = y[:, list(years).index(cohort - 1)]
            for t, year in enumerate(years):
                ctrl = g == 0
                if method == "Not yet":
                    ctrl = ctrl | (g > max(cohort, year))
                v = mass * ctrl
                v /= v.sum()
                change = y[:, t] - base
                b = (w - v) @ change
                inf = w[:, None] * (change - w @ change) - v[:, None] * (change - v @ change)
                inf *= np.sqrt(G / (G - 1))
                event = int(year - cohort)
                cells.append((cohort, event, treated_mass, b, inf))
                for j, key in enumerate(outcomes):
                    cohorts.append(
                        dict(
                            outcome=key,
                            comparison=method,
                            cohort=cohort,
                            year=int(year),
                            event=event,
                            states=int(tr.sum()),
                            controls=int(ctrl.sum()),
                            **interval(b[j], np.linalg.norm(inf[:, j]), G - 1),
                        )
                    )

        def aggregate(cells):
            w = np.array([u[2] for u in cells])
            w /= w.sum()
            effect = np.average([u[3] for u in cells], axis=0, weights=w)
            influence = np.average([u[4] for u in cells], axis=0, weights=w)
            n = int(np.isin(g, list({u[0] for u in cells})).sum())
            drift = np.average([u[1] + 1 for u in cells], weights=w)
            return effect, influence, n, drift

        horizons = sorted(set(i[1] for i in cells))
        by_e = {e: aggregate([i for i in cells if i[1] == e]) for e in horizons}
        for e, (effects, scores, n, _) in by_e.items():
            for j, key in enumerate(outcomes):
                events.append(
                    dict(
                        outcome=key,
                        event=e,
                        comparison=method,
                        states=n,
                        **interval(effects[j], np.linalg.norm(scores[:, j]), G - 1),
                    )
                )
        post, inf, n, duration = aggregate([i for i in cells if i[1] >= 0])
        # Compare the first exposure year across cohorts to avoid conflating horizons.
        starts = [i for i in cells if i[1] == 0]
        for j, key in enumerate(outcomes):
            pre = [by_e[e] for e in (-4, -3, -2) if e in by_e]
            p = (
                wald(np.array([i[0][j] for i in pre]), np.array([i[1][:, j] for i in pre]), G - 1)
                if pre
                else None
            )
            row = interval(post[j], np.linalg.norm(inf[:, j]), G - 1)
            shift = 0.1 if key == "hours" else 0.0025
            overall.append(
                dict(
                    outcome=key,
                    comparison=method,
                    pre_p=p,
                    states=n,
                    **row,
                    average_duration=duration,
                    annual_drift=shift,
                    drift_low=post[j] - duration * shift,
                    drift_high=post[j] + duration * shift,
                    break_even_drift=post[j] / duration,
                )
            )
            if len(starts) > 1:
                diff = np.array([i[3][j] - starts[0][3][j] for i in starts[1:]])
                vec = np.array([i[4][:, j] - starts[0][4][:, j] for i in starts[1:]])
                contrasts.append(dict(outcome=key, comparison=method, p=wald(diff, vec, G - 1)))
    return dict(cohorts=cohorts, events=events, att=overall, cohort_tests=contrasts)
