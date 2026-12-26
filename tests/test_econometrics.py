"""Independent estimators and known-effect designs use synthetic records only."""

import numpy as np
import pandas as pd
import pytest
import statsmodels.api as sm

from src.breakdowns import cell_means
from src.data import OUT
from src.linear import controls, fit, moments, person_hc1, split_frame, wild
from src.nonlinear import binary
from src.simulate import simulate
from src.staggered import staggered


@pytest.fixture(scope="module")
def frame():
    rng = np.random.default_rng(2330)
    n = 12 * 8 * 60
    s = np.repeat(np.arange(12), 8 * 60)
    year = np.tile(np.repeat(np.arange(8), 60), 12) + 2010
    cohort = np.repeat([2014, 2016, 0], n // 3)
    exposure = ((year >= cohort) & (cohort > 0)).astype(float)
    x = pd.DataFrame(
        dict(
            year=year,
            statefip=s,
            cohort=cohort,
            expand=exposure,
            perwt=rng.integers(1, 9, n),
            age=rng.integers(19, 65, n),
            nchild=rng.integers(0, 5, n),
            unemp=np.repeat(rng.integers(2, 10, 96), 60),
        )
    )
    for col in ("female", "black", "asian", "otherrace", "hispanic", "married", "hsgrad"):
        x[col] = rng.binomial(1, 0.3, n)
    x["employed"] = rng.binomial(1, 0.5 + 0.05 * exposure - 0.07 * x.female)
    x["anycov"] = 0.45 + 0.07 * exposure + 0.005 * x.age + rng.normal(0, 0.05, n)
    x["medicaid"] = rng.binomial(1, 0.2 + 0.03 * exposure, n)
    x["hours"] = rng.integers(1, 51, n) * x.employed
    x["past_hours"] = x.hours
    return x


def matrix(frame):
    return np.column_stack(
        [
            frame.expand,
            pd.get_dummies(frame.statefip, dtype=float),
            pd.get_dummies(frame.year, drop_first=True, dtype=float),
            frame.unemp,
            controls(frame)[:, 1:],
        ]
    )


def test_full_vs_moments(frame):
    c = moments(frame)
    r, b = fit(c)
    independent = matrix(frame)
    slopes, other = person_hc1(frame, r, b)
    assert len(r.A) == 12
    for j, key in enumerate(OUT):
        model = sm.WLS(frame[key].to_numpy(), independent, weights=frame.perwt.to_numpy())
        ref = model.fit(cov_type="cluster", cov_kwds={"groups": frame.statefip})
        hc = model.fit(cov_type="HC1")
        np.testing.assert_allclose(r.beta[:, j], ref.params, atol=1e-9)
        assert np.linalg.norm(r.infl[:, j]) == pytest.approx(ref.bse[0], abs=1e-10)
        assert slopes[j]["se"] == pytest.approx(hc.bse[0], abs=1e-10)
        assert slopes[j]["r2"] == pytest.approx(ref.rsquared)
    # arbitrary scaling of survey weights cannot change betas or state inference
    other = fit(moments(frame.assign(perwt=frame.perwt * 10)))[0]
    np.testing.assert_allclose(r.infl, other.infl, atol=1e-10)
    assert wild(r, 0, 499) < 0.02


@pytest.mark.parametrize("link", ["logit", "probit"])
def test_ame(frame, link):
    # Integer case weights give the same score equations as explicit replication.
    expanded = frame.loc[frame.index.repeat(frame.perwt)].reset_index(drop=True)
    model = sm.Logit if link == "logit" else sm.Probit
    ref = model(expanded.employed.to_numpy(), matrix(expanded)).fit(
        disp=False, cov_type="cluster", cov_kwds={"groups": expanded.statefip}
    )
    ame = ref.get_margeff(at="overall").margeff[0]
    own = binary(frame, moments(frame), link)
    assert own[0]["b"] == pytest.approx(ame, abs=1e-8)
    assert own[1]["se"] == pytest.approx(ref.get_margeff().margeff_se[0], rel=0.003)


@pytest.mark.parametrize("effect", [0.0, 0.025, -0.02])
def test_constant(frame, effect):
    fixed = frame.assign(
        anycov=0.01 * frame.statefip + 0.02 * (frame.year - 2010) + effect * frame.expand
    )
    c = moments(fixed)
    assert fit(c)[0].beta[0, 0] == pytest.approx(effect, abs=1e-9)
    s = cell_means(c)
    results = staggered(s, ["anycov"])
    assert all(r["b"] == pytest.approx(effect, abs=1e-12) for r in results["att"])
    assert all(abs(r["b"]) < 1e-12 for r in results["events"] if r["event"] < 0)


def test_heterogeneous(frame):
    panel = cell_means(moments(frame))
    panel["anycov"] = (
        panel.statefip * 0.02
        + (panel.year - 2010) * 0.03
        + panel.expand * np.where(panel.cohort == 2014, 0.03, 0.09)
    )
    x = staggered(panel, ["anycov"])
    for r in x["cohorts"]:
        assert r["b"] == pytest.approx(
            0 if r["event"] < 0 else {2014: 0.03, 2016: 0.09}[r["cohort"]], abs=1e-12
        )
    m = panel[panel.year == 2010].groupby("cohort").weight.sum()
    expected = (4 * m[2014] * 0.03 + 2 * m[2016] * 0.09) / (4 * m[2014] + 2 * m[2016])
    assert x["att"][0]["b"] == pytest.approx(expected)
    with pytest.raises(ValueError, match="Unbalanced"):
        staggered(panel.iloc[1:])
    with pytest.raises(ValueError, match="Sort input"):
        list(split_frame(frame.iloc[::-1]))


def test_coverage_smoke():
    out = simulate(500)["results"]
    assert all(0.88 < r["coverage"] < 0.99 for r in out)
    assert all(abs(r["bias"]) < 0.001 for r in out if r["scenario"] != "heterogeneous")
