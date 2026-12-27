"""Independent release-level reconciliation and corruption checks."""

import copy
import json

import pytest

from src.sql_runner import RELEASE, open_release, reconcile, run_all


@pytest.fixture(scope="module")
def data():
    return json.loads(RELEASE.read_text(encoding="utf-8-sig"))


@pytest.fixture(scope="module")
def results(data):
    return run_all(data)


def test_portfolio(data, results):
    assert len(results) == 26
    assert reconcile(data, results) > 2000
    assert len(results["12_ranking"]) == data["meta"]["states"] * len(data["meta"]["years"])


def test_excluded_states_never_enter_denominators(data):
    with open_release(data) as db:
        missing = db.execute("SELECT count(*) FROM state_year WHERE excluded AND n IS NULL").fetchone()[
            0
        ]
        assert missing == len(data["meta"]["excluded"]) * len(data["meta"]["years"])
        assert db.execute("SELECT count(*) FROM panel WHERE excluded").fetchone()[0] == 0
        assert db.execute("SELECT current_setting('enable_external_access')").fetchone() == (False,)


@pytest.mark.parametrize(
    ("query", "key"),
    [
        ("16_weight_audit", "population_delta"),
        ("17_join_audit", "duplicates"),
        ("19_weight_sensitivity", "unweighted_pct"),
        ("23_coverage_decomposition", "within_pp"),
        ("24_cluster_precision", "coefficient_shift"),
        ("26_influence", "without_state"),
    ],
)
def test_bad_output_is_rejected(data, results, query, key):
    corrupted = copy.deepcopy(results[query])
    corrupted[0][key] += 1
    with pytest.raises(ValueError, match="SQL reconciliation failed"):
        reconcile(data, {**results, query: corrupted})
