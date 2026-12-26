"""Exact micro WLS using additive cross-products, with state as the score unit."""

from __future__ import annotations

import logging
from dataclasses import dataclass

import numpy as np
import pandas as pd
from scipy import stats
from statsmodels.stats.multitest import multipletests

from .data import CTRL, OUT, require

ALL_Y = OUT + ["past_hours"]
K = len(CTRL) + 1
BANDS = {
    "original": "Original HC1",
    "clustered": "State clustered",
    "adjusted": "Without unemployment",
    "unweighted": "Equal person weights",
    "binary": "Any exposure in year",
    "full": "First full year",
    "no_partial": "Omit transition years",
    "younger": "Age 19–44",
    "older": "Age 45–64",
    "hs": "Diploma or GED only",
    "strict": "Exclude any college",
    "no_controls": "State and year effects only",
    "trends": "State linear trends",
    "placebo": "2012 placebo, 2010–13",
    "window": "2012–18 window",
    "employed_hours": "Hours among employed",
    "past_hours": "Usual hours, prior 12 months",
}


def controls(f: pd.DataFrame) -> np.ndarray:
    x = np.empty((len(f), K))
    x[:, 0] = 1
    x[:, 1] = (f.age.to_numpy(dtype=float) - 40) / 10
    x[:, 2] = x[:, 1] ** 2
    for i, name in enumerate(CTRL[2:], 3):
        x[:, i] = f[name]
    return x


def interval(b: float, se: float, df: float = np.inf) -> dict:
    q = stats.t.ppf(0.975, df)
    p = 2 * stats.t.sf(abs(b / se), df) if se > 0 else float(b == 0)
    return dict(b=float(b), se=float(se), lo=float(b - se * q), hi=float(b + se * q), p=float(p))


@dataclass
class Cells:
    panel: pd.DataFrame
    m: np.ndarray
    count: np.ndarray

    def keep(self, mask: np.ndarray) -> Cells:
        return Cells(self.panel.loc[mask].reset_index(drop=True), self.m[mask], self.count[mask])


def split_frame(f: pd.DataFrame):
    """Yield a contiguous block per state-year. No individual fixed-effect dummy matrix."""
    codes = f.statefip.to_numpy(dtype=np.int64) * 10000 + f.year.to_numpy()
    require((np.diff(codes) >= 0).all(), "Sort input by state and year")
    boundaries = np.r_[0, np.flatnonzero(np.diff(codes)) + 1, len(codes)]
    for a, b in zip(boundaries, boundaries[1:]):
        yield slice(a, b)


def moments(f: pd.DataFrame, weights: bool = True) -> Cells:
    blocks = list(split_frame(f))
    m = np.empty((len(blocks), K + len(ALL_Y), K + len(ALL_Y)))
    panel = f.iloc[[sl.start for sl in blocks]][
        ["statefip", "year", "expand", "unemp", "cohort"]
    ].reset_index(drop=True)
    for j, sl in enumerate(blocks):
        h = f.iloc[sl]
        z = np.column_stack([controls(h), h[ALL_Y].to_numpy(dtype=float)])
        m[j] = z.T @ (z * h.perwt.to_numpy()[:, None]) if weights else z.T @ z
    return Cells(panel, m, np.array([s.stop - s.start for s in blocks]))


def design(c: Cells, spec: str) -> tuple[np.ndarray, list[str]]:
    """Map the local intercept and controls into global regressors."""
    p = c.panel
    dose = p.expand.to_numpy().astype("float32").astype(float)
    if spec == "binary":
        dose = dose > 0
    if spec == "full":
        dose = dose == 1
    if spec == "placebo":
        dose = (p.cohort > 0) & (p.year >= 2012)
    states = pd.get_dummies(p.statefip, prefix="s", dtype=float)
    years = pd.get_dummies(p.year, prefix="y", drop_first=True, dtype=float)
    v = pd.concat([pd.Series(np.asarray(dose, dtype=float), name="expand"), states, years], axis=1)
    if spec not in ("adjusted", "no_controls"):
        v["unemp"] = p.unemp.astype("float32").astype(float)
    if spec == "trends":
        for col in states.columns[1:]:
            v["trend_" + col] = states[col] * (p.year - 2014)
    ind = [] if spec == "no_controls" else list(range(1, K))
    b = np.zeros((len(p), K, len(v.columns) + len(ind)))
    b[:, 0, : len(v.columns)] = v.to_numpy(dtype=float)
    if ind:
        b[:, ind, np.arange(len(v.columns), b.shape[2])] = 1
    return b, list(v.columns) + [CTRL[i - 1] for i in ind]


def grouped(m: np.ndarray, index: np.ndarray) -> np.ndarray:
    require((np.diff(index) >= 0).all(), "Expected sorted clusters")
    return np.add.reduceat(m, np.r_[0, np.flatnonzero(np.diff(index)) + 1], axis=0)


@dataclass
class Fit:
    A: np.ndarray
    D: np.ndarray
    beta: np.ndarray
    bread: np.ndarray
    infl: np.ndarray
    df: int
    n: int
    names: list[str]
    states: np.ndarray
    r2: np.ndarray

    def rows(self, spec: str) -> list[dict]:
        return [
            dict(
                spec=spec,
                label=BANDS.get(spec, spec),
                outcome=name,
                n=self.n,
                clusters=len(self.A),
                wild=None,
                r2=float(self.r2[j]),
                **interval(self.beta[0, j], np.linalg.norm(self.infl[:, j]), len(self.A) - 1),
            )
            for j, name in enumerate(ALL_Y)
        ]


def solve(
    a: np.ndarray, d: np.ndarray, n: int, names: list[str], states: np.ndarray, tss: np.ndarray
) -> Fit:
    # A subgroup may have a constant sex or a redundant race indicator.
    total = a.sum(0)
    bread, rank = (
        np.linalg.pinv(total, hermitian=True, rcond=1e-12),
        np.linalg.matrix_rank(total, rtol=1e-12),
    )
    require(
        abs((bread @ total)[0, 0] - 1) < 1e-6 and n > rank and len(states) > 1, "Exposure not identified"
    )
    beta = bread @ d.sum(0)
    s = d - a @ beta
    g = len(states)
    scale = g / (g - 1) * (n - 1) / (n - rank)
    infl = np.einsum("p,gpj->gj", bread[0], s) * np.sqrt(scale)
    tss0, sy, sy2 = tss
    den = sy2 - sy**2 / tss0
    r2 = 1 - np.divide(sy2 - (d.sum(0) * beta).sum(0), den, out=np.ones_like(den), where=den > 0)
    return Fit(a, d, beta, bread, infl, int(rank), int(n), names, states, r2)


def totals(c: Cells):
    m = c.m.sum(0)
    return np.stack([np.full(len(ALL_Y), m[0, 0]), m[0, K:], m.diagonal()[K:]])


def fit(c: Cells, spec: str = "clustered") -> tuple[Fit, np.ndarray]:
    b, names = design(c, spec)
    fip = c.panel.statefip.to_numpy()
    a = grouped(b.transpose(0, 2, 1) @ (c.m[:, :K, :K] @ b), fip)
    d = grouped(b.transpose(0, 2, 1) @ c.m[:, :K, K:], fip)
    return solve(a, d, c.count.sum(), names, np.unique(fip), totals(c)), b


def wild(res: Fit, j: int, reps: int = 9999, seed: int = 330) -> float:
    """Restricted wild cluster bootstrap-t. Refit via state-level scores and fixed bread."""
    a = res.A
    b = res.bread
    g = len(a)
    restricted = res.beta[:, j] - b[:, 0] * res.beta[0, j] / b[0, 0]
    q = res.D[:, :, j] - a @ restricted
    signs = np.random.default_rng(seed).choice([-1.0, 1.0], size=(reps, g))
    step = (signs @ q) @ b
    projected = signs * (q @ b[0]) - step @ (a @ b[0]).T
    scale = g / (g - 1) * (res.n - 1) / (res.n - res.df)
    se = np.sqrt(np.square(projected).sum(axis=1) * scale)
    obs = abs(res.beta[0, j]) / np.linalg.norm(res.infl[:, j])
    return (1 + int((np.abs(step[:, 0]) >= obs * se).sum())) / (reps + 1)


def person_hc1(f: pd.DataFrame, res: Fit, b: np.ndarray) -> tuple[list, list]:
    """Compute exact individual score meat in small blocks. Return original units."""
    p = len(res.beta)
    ny = len(OUT)
    var = np.zeros((ny, p))
    # Back-transform age terms to units of a year and a year squared.
    transform = np.eye(p)
    ia = res.names.index("age")
    isq = res.names.index("age2")
    transform[ia, ia] = 0.1
    transform[ia, isq] = -0.8
    transform[isq, isq] = 0.01
    for j, name in enumerate(res.names):
        if name.startswith("s_"):
            transform[j, ia] = -4.0
            transform[j, isq] = 16.0
    beta = transform @ res.beta
    for spec, sl in zip(b, split_frame(f)):
        h = f.iloc[sl]
        x = controls(h)
        e = h[OUT].to_numpy(dtype=float) - x @ (spec @ res.beta[:, :ny])
        score2 = (e * h.perwt.to_numpy()[:, None]) ** 2
        # Only K x K per outcome, irrespective of the FE count
        projection = spec @ res.bread @ transform.T
        for j in range(ny):
            meat = x.T @ (x * score2[:, j, None])
            var[j] += (projection * (meat @ projection)).sum(axis=0)
    se = np.sqrt(np.maximum(var, 0) * res.n / (res.n - res.df))
    rows = res.rows("original")[:ny]
    coefs = []
    for j, key in enumerate(OUT):
        rows[j].update(interval(beta[0, j], se[j, 0], res.n - res.df))
        for i, name in enumerate(res.names):
            coefs.append(dict(term=name, outcome=key, **interval(beta[i, j], se[j, i], res.n - res.df)))
    return rows, coefs


def run_linear(f: pd.DataFrame, c: Cells, states: dict) -> dict:
    r, b = fit(c)
    models, coefs = person_hc1(f, r, b)
    main = r.rows("clustered")[:4]
    for j, (row, holm) in enumerate(zip(main, multipletests([m["p"] for m in main], method="holm")[1])):
        row.update(wild=wild(r, j), holm=float(holm))
        logging.info("CR1 %s %.9f (%.9f) p=%.5g", row["outcome"], row["b"], row["se"], row["p"])
    models.extend(main)
    past = r.rows("past_hours")[-1]
    past["outcome"] = "hours"
    models.append(past)
    p = c.panel
    for spec in (
        "adjusted",
        "binary",
        "full",
        "no_partial",
        "no_controls",
        "trends",
        "placebo",
        "window",
    ):
        a = c
        if spec == "no_partial":
            a = c.keep(p.expand.isin([0, 1]).to_numpy())
        if spec == "placebo":
            a = c.keep((p.year < 2014).to_numpy())
        if spec == "window":
            a = c.keep(p.year.between(2012, 2018).to_numpy())
        models.extend(fit(a, spec)[0].rows(spec)[:4])
    models.extend(fit(moments(f, False))[0].rows("unweighted")[:4])
    for spec, mask in (("strict", ~f.somecollege), ("employed_hours", f.employed)):
        sub = fit(moments(f[mask]))[0].rows(spec)[:4]
        models.extend(sub if spec == "strict" else [sub[3]])
    loo = []
    for state in r.states:
        part = fit(c.keep((p.statefip != state).to_numpy()))[0].rows("clustered")[:4]
        loo.extend(dict(state=states[state], **s) for s in part)
    return dict(models=models, coefficients=coefs, loo=loo)
