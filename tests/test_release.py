"""Release boundaries apply on both a private workstation and a new public checkout."""

import json

import pytest

from scripts.privacy import contents, path_ok, public
from src.data import ROOT
from src.pipeline import validate_release


@pytest.mark.parametrize(
    "path",
    [
        ".env",
        "secrets.json",
        "web/public/data/acs.csv",
        "docs/drafts.docx",
        "web/public/reports/raw.pdf",
        "src/private.env",
        "private/notes.md",
        "web/public/data/keys.json",
        "web/public/data/copy.parquet",
        "docs/screenshots/archive.zip",
        "src/usa_00002.dta",
        "test.sqlite",
    ],
)
def test_blocked_paths(path):
    assert not path_ok(path)


def test_bytes():
    for blob in [b"<stata_dta>", b"PAR1private", b"\x1f\x8bcompressed", b"sk-" + b"abc" * 10]:
        with pytest.raises(ValueError):
            contents("docs/analysis.md", blob)


def test_release_scope():
    assert public(ROOT / "web/public") == 23
    d = json.loads((ROOT / "web/public/data/results.json").read_text(encoding="utf8"))
    d["groups"][0]["extra"] = 1
    with pytest.raises(ValueError, match="Unreviewed column"):
        validate_release(d)
    d["groups"][0].pop("extra")
    next(x for x in d["states"] if x["excluded"])["anycov"] = 0.98
    with pytest.raises(ValueError, match="Excluded population"):
        validate_release(d)


def test_static_build():
    dist = ROOT / "web/dist"
    if not (dist / "index.html").exists():
        pytest.skip("Requires built site")
    assert public(dist, True) > 23
    assert (dist / "THIRD_PARTY_NOTICES.txt").stat().st_size > 1000
    assert not any(file.suffix in [".map", ".ts", ".dta", ".parquet"] for file in dist.rglob("*"))
