import json

import numpy as np
import pandas as pd
import pytest

from scripts.authorized import recover_inputs
from src.data import PUBLIC, RAW, REP, derive, ingest, policy, selected, verify
from src.pipeline import check_controls, check_summary, reference, release


def payload():
    return json.loads((PUBLIC / "results.json").read_text(encoding="utf8"))


def record():
    return pd.DataFrame(
        [
            dict(
                year=2013,
                statefip=1,
                age=19,
                educ=6,
                educd=65,
                perwt=134,
                gq=1,
                sex=1,
                race=2,
                hispan=0,
                empstat=3,
                uhrswork=27,
                marst=2,
                hcovany=2,
                hinscaid=1,
                nchild=2,
            )
        ]
    )


def test_boundaries_and_hours():
    raw = record()
    assert selected(raw).all() and selected(raw.assign(age=64, gq=5)).all()
    for params in [dict(age=65), dict(age=18), dict(educ=7), dict(gq=3), dict(gq=4)]:
        assert not selected(raw.assign(**params)).any()
    result = derive(raw).iloc[0]
    assert (
        result.hours == 0
        and result.past_hours == 27
        and result.married
        and result.somecollege
        and not result.hsgrad
    )
    assert result.anycov and not result.medicaid and result.black and not result.hispanic
    assert derive(raw.assign(educd=64, empstat=1)).iloc[0].hours == 27
    assert derive(raw.assign(educd=63)).hsgrad.all()


@pytest.mark.parametrize(
    "field,value",
    [
        ("perwt", 0),
        ("perwt", -1),
        ("educd", 999),
        ("empstat", 9),
        ("hinscaid", 0),
        ("age", np.nan),
        ("uhrswork", 100),
    ],
)
def test_missing(field, value):
    with pytest.raises(ValueError):
        derive(record().assign(**{field: value}))


def test_policy_join(tmp_path):
    x = recover_inputs(tmp_path, payload())
    assert x.shape[0] == 510 and x.excluded.sum() == 70
    assert x.query("state == 'Louisiana' and year == 2016").expand.item() == pytest.approx(0.5027)
    path = tmp_path / "expansion_state_year.csv"
    raw = pd.read_csv(path)
    pd.concat([raw, raw.iloc[:1]]).to_csv(path, index=False)
    with pytest.raises(ValueError, match="Duplicate"):
        policy(tmp_path)
    raw.loc[0, "expand"] = 1
    raw.to_csv(path, index=False)
    with pytest.raises(ValueError, match="dates"):
        policy(tmp_path)


def test_summaries():
    d = payload()
    assert len(d["models"]) >= 64 and len(d["loo"]) == 176
    assert len(d["replication"]) == 4 and len(d["nonlinear"]) == 2
    for r in d["replication"] + d["nonlinear"]:
        assert abs(r["b"] - r["ref_b"]) < 5.1e-8 and abs(r["se"] - r["ref_se"]) < 5.1e-8
    for k in ("models", "att", "events", "subgroups", "loo", "coefficients"):
        for r in d[k]:
            assert r["lo"] <= r["b"] <= r["hi"] and r["se"] >= 0 and 0 <= r["p"] <= 1
    x = pd.DataFrame(d["states"])
    g = pd.DataFrame(d["groups"])
    assert x.n.sum() == 6099005 and x.weight.sum() == d["meta"]["weight"]
    assert (g.groupby("dimension").n.sum() == d["meta"]["n"]).all()
    assert g.n.min() >= 100 and x.n.min() >= 100
    assert x[x.excluded].weight.isna().all()


def test_reject_unapproved():
    with pytest.raises(ValueError, match="Unreviewed"):
        release(dict(**payload(), raw=[]))
    d = payload()
    d["states"][0]["n"] = 5
    with pytest.raises(ValueError, match="Small cell"):
        release(d)


@pytest.mark.private
@pytest.mark.skipif(not RAW.is_file(), reason="Private validation requires the authorized local DTA")
def test_real_data():
    from src.data import hardware

    hardware()
    f, recount = ingest(policy(), verify())
    assert [recount[k] for k in ("raw", "ages", "educ", "household", "n")] == [8225393] * 3 + [
        7641331,
        6099005,
    ]
    assert len(f) == 6099005 and f.somecollege.sum() == 983108
    assert (f.perwt > 0).all() and (f.past_hours != f.hours).sum() == 410787
    log = (REP / "01_clean_and_model.log").read_text(encoding="utf8")
    d = payload()
    assert reference(d["models"], log) == (d["replication"], d["nonlinear"])
    check_summary(d["summary"], log)
    check_controls(d["coefficients"], log)


@pytest.mark.private
@pytest.mark.skipif(not RAW.is_file(), reason="Requires original research package")
def test_all_empirical_tables():
    """Re-estimate rather than reading a fitted object. Compare each released field."""
    from src.data import hardware
    from src.pipeline import generate, validate_release

    hardware()
    panel = policy()
    f, stats = ingest(panel, verify())
    fresh = generate(f, stats, panel)
    validate_release(fresh)
    frozen = payload()
    assert fresh["meta"] == frozen["meta"]
    for name, rows in fresh.items():
        if name == "meta":
            continue
        for a, b in zip(rows, frozen[name], strict=True):
            assert a.keys() == b.keys()
            for field, value in a.items():
                if isinstance(value, (float, np.floating)):
                    assert value == pytest.approx(b[field], abs=1e-8, rel=1e-8), (name, field)
                else:
                    assert value == b[field], (name, field)
