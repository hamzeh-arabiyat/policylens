"""Local service contract. All provider calls are mocked before opt-in."""

from __future__ import annotations

from types import SimpleNamespace
from unittest.mock import MagicMock

import pytest
from fastapi.testclient import TestClient

from src import api
from src.assistant_tools import release

client = TestClient(api.app)


@pytest.fixture(autouse=True)
def offline(monkeypatch):
    for name in ("OPENAI_API_KEY", "OPENAI_MODEL", "POLICYLENS_ENABLE_OPENAI"):
        monkeypatch.delenv(name, raising=False)
    api._choose.cache_clear()
    sdk = MagicMock()
    monkeypatch.setattr(api, "_openai_client", sdk)
    yield sdk
    api._choose.cache_clear()


def test_public_surface():
    assert client.get("/api/health").json()["status"] == "ok"
    for address in ["/.env", "/usa_00002.dta", "/api/sql", "/src/api.py"]:
        assert client.get(address).status_code == 404
    assert client.get("/api/health", headers={"host": "example.org"}).status_code == 400


def test_compare_estimators():
    req = {
        "operation": "compare_estimators",
        "outcome": "hours",
        "comparison": "Not yet",
    }
    response = client.post("/api/research", json=req)
    assert response.status_code == 200
    result = response.json()
    assert result["filters"] == req
    rows = {row["spec"]: row for row in result["records"]}
    assert set(rows) == {"original", "clustered", "group_time"}
    source = next(r for r in release()["models"] if r["spec"] == "clustered" and r["outcome"] == "hours")
    assert rows["clustered"] == source
    assert rows["group_time"]["comparison"] == "Not yet"


@pytest.mark.parametrize(
    ("operation", "filters", "table"),
    [
        ("get_model_results", {"spec": "unweighted", "outcome": "employed"}, "models"),
        ("get_sample_statistics", {}, "summary"),
        ("get_state_trends", {"state": "Illinois"}, "states"),
        (
            "get_confidence_intervals",
            {"spec": "original", "outcome": "medicaid"},
            "models",
        ),
        ("get_event_study", {"comparison": "Never", "outcome": "hours"}, "events"),
        (
            "get_subgroup_results",
            {"dimension": "Sex", "outcome": "anycov"},
            "subgroups",
        ),
        ("get_robustness_results", {"outcome": "medicaid"}, "models"),
        ("get_methodology", {}, "dictionary"),
        ("get_data_quality", {}, "flow"),
    ],
)
def test_released_lookups(operation, filters, table):
    result = client.post("/api/research", json={"operation": operation, **filters})
    assert result.status_code == 200
    data = result.json()
    expected = [r for r in release()[table] if all(r[key] == value for key, value in filters.items())]
    assert data["source"] == table
    assert data["records"] == expected and len(expected) > 0


def test_comparison_requires_complete_match():
    payload = {
        "operation": "compare_states",
        "state": "Texas",
        "other_state": "Illinois",
        "year": 2018,
    }
    response = client.post("/api/research", json=payload).json()
    assert {r["state"] for r in response["records"]} == {"Texas", "Illinois"}
    assert all(r["year"] == 2018 and r["n"] >= 100 for r in response["records"])
    for unavailable in ["California", "Atlantis"]:
        assert (
            client.post("/api/research", json=dict(payload, other_state=unavailable)).status_code == 404
        )
    assert client.post("/api/research", json=dict(payload, other_state="Texas")).status_code == 422


@pytest.mark.parametrize(
    "payload",
    [
        {"operation": "SELECT * FROM people"},
        {"operation": "get_model_results", "spec": "1; DROP TABLE samples"},
        {"operation": "get_model_results", "outcome": "premium"},
        {"operation": "get_model_results", "state": "Texas"},
        {"operation": "get_model_results", "year": 2015},
        {"operation": "get_event_study", "comparison": "everyone"},
        {"operation": "get_state_trends", "state": "Illinois", "year": 2030},
        {"operation": "get_state_trends", "state": "Texas", "year": "2019"},
        {"operation": "compare_states", "state": "Texas"},
        {"operation": "get_sample_statistics", "file": "private.txt"},
    ],
)
def test_unknown_or_ignored_filters_rejected(payload):
    assert client.post("/api/research", json=payload).status_code == 422


def test_guide_off_by_default(offline, monkeypatch):
    monkeypatch.setenv("OPENAI_API_KEY", "unused-mock-key")
    monkeypatch.setenv("OPENAI_MODEL", "mock-selected")
    assert client.post("/api/guide", json={"topic": "cluster"}).status_code == 503
    offline.assert_not_called()


def test_optional_guide_mocks_provider(monkeypatch, offline):
    for key, value in [
        ("OPENAI_API_KEY", "unused-mock-key"),
        ("OPENAI_MODEL", "example-sdk-model"),
        ("POLICYLENS_ENABLE_OPENAI", "1"),
    ]:
        monkeypatch.setenv(key, value)
    parse = offline.return_value.responses.parse
    parse.return_value = SimpleNamespace(output_parsed=api.GuideChoice(guide="assignment"))
    topic = {"topic": "cluster"}
    assert client.post("/api/guide", json={**topic, "question": "sensitive text"}).status_code == 422
    assert (
        client.post("/api/guide", json=topic, headers={"origin": "https://example.org"}).status_code
        == 403
    )
    parse.assert_not_called()
    for _ in range(2):
        assert client.post("/api/guide", json=topic).json() == {"guide": "assignment"}
    parse.assert_called_once()
    args = parse.call_args.kwargs
    assert args["input"] == "Topic cluster. Allowed IDs assignment or precision."
    assert args["model"] == "example-sdk-model" and args["store"] is False
    assert set(args) == {"model", "store", "text_format", "instructions", "input"}
    assert "sensitive" not in repr(args) and "unused-mock-key" not in repr(args)
    # Valid structured output can still be inappropriate for the requested topic.
    assert client.post("/api/guide", json={"topic": "sources"}).status_code == 503
    parse.side_effect = TimeoutError("provider details must stay private")
    response = client.post("/api/guide", json={"topic": "sample"})
    assert response.status_code == 503 and "provider details" not in response.text


def test_context_choices_match_browser():
    import re

    from src.assistant_tools import ROOT

    code = (ROOT / "web/src/assistant.ts").read_text(encoding="utf-8")
    mapping = code.split("const allowedGuides:", 1)[1].split("=", 1)[1].split("}", 1)[0]
    pairs = re.findall(r"""(\w+)\s*:\s*\[\s*["'](\w+)["']\s*,\s*["'](\w+)["']\s*,?\s*\]""", mapping)
    assert len(pairs) == len(api.GUIDES)
    assert {name: (first, second) for name, first, second in pairs} == api.GUIDES
