"""Descriptive population estimates and fully interacted subgroup comparisons."""

from __future__ import annotations

import logging

import numpy as np
import pandas as pd
from scipy.stats import f as f_dist
from statsmodels.stats.multitest import multipletests

from .data import OUT, REGION, require
from .linear import Cells, K, fit, interval, moments


def sample_summary(f: pd.DataFrame) -> list[dict]:
    records = []
    for name in "employed hours anycov medicaid expand unemp age female black asian otherrace hispanic married nchild hsgrad".split():
        v = f[name].to_numpy(dtype=float)
        records.append(
            dict(
                variable=name,
                n=len(v),
                mean=v.mean(),
                sd=v.std(ddof=1),
                min=v.min(),
                median=np.median(v),
                max=v.max(),
            )
        )
    return records


def cell_means(c: Cells) -> pd.DataFrame:
    x = c.panel.copy()
    x["n"] = c.count
    x["weight"] = c.m[:, 0, 0]
    for i, key in enumerate(OUT):
        x[key] = c.m[:, 0, K + i] / x.weight
    x["uninsured"] = 1 - x.anycov
    x["workers"] = c.m[:, 0, K + 2]
    x["workedhours"] = c.m[:, 0, K + 3] / x.workers
    return x


def state_table(c: Cells, panel: pd.DataFrame, f: pd.DataFrame) -> pd.DataFrame:
    x = cell_means(c)
    x["anycov_unweighted"] = f.groupby(["statefip", "year"], sort=True).anycov.mean().to_numpy()
    result = panel.merge(
        x.drop(columns=["cohort", "expand", "unemp"]),
        on=["statefip", "year"],
        how="left",
        validate="one_to_one",
    )
    require(
        result.n.isna().equals(result.excluded) and result.n.min() >= 100,
        "Suppressed or mismatched state cells",
    )
    return result


def describe(c: Cells, dimension: str, group: str) -> list:
    x = cell_means(c)
    rows = []
    for (year, treated), s in x.groupby(["year", x.cohort > 0]):
        n = int(s.n.sum())
        if n < 100:
            continue
        row = dict(
            dimension=dimension,
            group=group,
            year=int(year),
            cohort="Adopters" if treated else "Comparison",
            n=n,
            weight=s.weight.sum(),
            workers=s.workers.sum(),
            states=len(s),
        )
        for key in OUT + ["uninsured", "workedhours"]:
            w = s.workers if key == "workedhours" else s.weight
            m = np.average(s[key], weights=w)
            row[key] = m
            # Descriptive state variability. No CI with fewer than three contributing states.
            if len(s) >= 3:
                se = np.linalg.norm((s[key] - m) * w / w.sum()) * np.sqrt(len(s) / (len(s) - 1))
                z = interval(m, se, len(s) - 1)
                row[key + "_lo"] = z["lo"]
                row[key + "_hi"] = z["hi"]
        rows.append(row)
    return rows


def dimensions(f: pd.DataFrame, c: Cells):
    s = cell_means(c)
    base = s[s.year == 2010]
    high = base.statefip[base.anycov >= base.anycov.median()]
    yield "Age", {"19–44": f.age < 45, "45–64": f.age >= 45}
    yield "Sex", {"Female": f.female, "Male": ~f.female}
    yield (
        "Education",
        {
            "Below diploma": ~(f.hsgrad | f.somecollege),
            "Diploma or GED": f.hsgrad,
            "Some college, under 1 year": f.somecollege,
        },
    )
    yield (
        "Race",
        {
            "White": ~(f.black | f.asian | f.otherrace),
            "Black": f.black,
            "Asian / Pacific Islander": f.asian,
            "Other or multiple": f.otherrace,
        },
    )
    yield "Hispanic", {"Hispanic": f.hispanic, "Non-Hispanic": ~f.hispanic}
    yield "Married", {"Married": f.married, "Not married": ~f.married}
    yield "Children", {"Own children present": f.nchild > 0, "No own children present": f.nchild == 0}
    yield "Region", {k: f.statefip.isin(v) for k, v in REGION.items()}
    above = f.statefip.isin(high)
    yield "Baseline", {"Higher 2010 coverage": above, "Lower 2010 coverage": ~above}


def breakdowns(f: pd.DataFrame, c: Cells) -> dict:
    desc = describe(c, "All", "All")
    subs = []
    models = []
    tests = []
    allstates = np.unique(c.panel.statefip)
    for dim, masks in dimensions(f, c):
        logging.info("Subgroup block %s", dim)
        results = {}
        for group, mask in masks.items():
            cells = moments(f[mask])
            result = fit(cells)[0]
            desc.extend(describe(cells, dim, group))
            results[group] = result
            if dim == "Age" or group == "Diploma or GED":
                spec = {"19–44": "younger", "45–64": "older", "Diploma or GED": "hs"}[group]
                models.extend(result.rows(spec)[:4])
        require(sum(r.n for r in results.values()) == len(f), "Incomplete split")
        for j, name in enumerate(OUT):
            effects = []
            scores = []
            local = []
            for label, r in results.items():
                v = np.zeros(len(allstates))
                v[np.searchsorted(allstates, r.states)] = r.infl[:, j]
                scores.append(v)
                effects.append(r.beta[0, j])
                local.append(
                    dict(
                        dimension=dim,
                        group=label,
                        outcome=name,
                        n=r.n,
                        clusters=len(r.states),
                        **interval(r.beta[0, j], np.linalg.norm(v), len(r.states) - 1),
                    )
                )
            # Identical state columns retain cross-group covariance. Each block
            # has its own design, including group-specific state/year effects.
            delta = np.array(effects[1:]) - effects[0]
            diff = np.array(scores[1:]) - scores[0]
            cov = diff @ diff.T
            df = min(len(r.states) for r in results.values()) - 1
            require(np.linalg.matrix_rank(cov) == len(delta), "Singular effect comparison")
            p = float(f_dist.sf(delta @ np.linalg.solve(cov, delta) / len(delta), len(delta), df))
            tests.append((p, local))
    for q, (p, records) in zip(multipletests([r[0] for r in tests], method="fdr_bh")[1], tests):
        subs.extend(dict(**row, diff_p=p, q=float(q)) for row in records)
    return dict(groups=desc, subgroups=subs, models=models)
