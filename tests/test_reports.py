"""Cross-format verification of the published contract, with no licensed inputs."""

import json
import re
import zipfile
from pathlib import Path
from xml.etree import ElementTree as ET

import pymupdf
import pytest

from src.report_graphics import FIGURES, LABELS
from src.reports import PUBLIC, generate

SOURCE = PUBLIC / "data" / "results.json"
REPORTS = PUBLIC / "reports"
D = json.loads(SOURCE.read_text(encoding="utf-8"))


def test_generated_print_editions(tmp_path: Path):
    """Compare a new build and the downloads to independently formatted primary estimates."""
    generate(SOURCE, tmp_path, xlsx=False)
    for filename in ("brief.pdf", "technical.pdf"):
        with pymupdf.open(tmp_path / filename) as rebuilt, pymupdf.open(REPORTS / filename) as published:
            assert len(published) == len(rebuilt)
            assert len(published) == 2 if filename == "brief.pdf" else len(published) >= 12
            text = "\n".join(page.get_text() for page in published)
            assert text == "\n".join(page.get_text() for page in rebuilt)
            assert f"{D['meta']['n']:,}" in text
            for row in D["models"]:
                if row["spec"] != "clustered":
                    continue
                factor = 1 if row["outcome"] == "hours" else 100
                for key in ("b", "lo", "hi"):
                    assert f"{row[key] * factor:+.2f}" in text
            if filename == "technical.pdf":
                for row in D["replication"] + D["nonlinear"]:
                    assert f"{row['ref_b']:.7f}" in text
                    assert f"{row['se']:.7f}" in text
                assert "placebo" in text.lower()
                assert "synthetic" in text.lower()
                assert len(published[-1].get_links()) >= 8
            for page in published:
                assert page.rect.contains(page.get_text("blocks")[0][:4])
                assert all(page.rect.contains(w[:4]) for w in page.get_text("words"))
                assert "\ufffd" not in page.get_text()


@pytest.mark.parametrize("name", FIGURES)
def test_figure_integrity(name: str):
    fig = REPORTS / "figures" / name
    with pymupdf.open(fig.with_suffix(".pdf")) as doc:
        assert len(doc) == 1
        assert "IPUMS USA" in doc[0].get_text()
        assert len(doc[0].get_drawings()) >= 5
    svg = ET.parse(fig.with_suffix(".svg"))
    assert svg.findtext("{*}title")
    assert not svg.findall(".//{*}script")
    png = pymupdf.Pixmap(str(fig.with_suffix(".png")))
    assert png.width >= 1800 and png.height >= 900 and not png.is_unicolor


def test_prevent_incomplete_export(tmp_path: Path):
    bad = json.loads(SOURCE.read_text(encoding="utf-8"))
    row = next(r for r in bad["models"] if r["spec"] == "clustered")
    row["n"] -= 1
    path = tmp_path / "wrong.json"
    path.write_text(json.dumps(bad))
    with pytest.raises(ValueError, match="Unverified primary contrast"):
        generate(path, tmp_path, False)
    assert not (tmp_path / "brief.pdf").exists()


def sheet_values(page: ET.Element) -> dict:
    """Read the serializer's typed worksheet values and caches without opening a desktop app."""
    values = {}
    for c in page.findall(".//{*}c"):
        val = c.findtext("{*}v")
        kind = c.get("t", "n")
        assert kind != "e", c.attrib
        if c.find("{*}f") is not None:
            assert val is not None, c.attrib
        if val is not None:
            values[c.attrib["r"]] = float(val) if kind == "n" else val
    return values


def test_workbook_caches_and_reconciliation():
    with zipfile.ZipFile(REPORTS / "workbook.xlsx") as z:
        assert z.testzip() is None
        assert all("externalLinks/" not in p and not p.endswith(".bin") for p in z.namelist())
        wb = ET.fromstring(z.read("xl/workbook.xml"))
        names = [s.attrib["name"] for s in wb.findall(".//{*}sheet")]
        assert names[0] == "Overview"
        tabs = {}
        for i, name in enumerate(names, 1):
            page = ET.fromstring(z.read(f"xl/worksheets/sheet{i}.xml"))
            values = sheet_values(page)
            assert values["B3"] == name
            tabs[name] = values
            for tag in ("hyperlinks", "printOptions", "pageMargins", "pageSetup", "drawing"):
                assert len(page.findall("{*}" + tag)) <= 1
            if name in {
                "Models",
                "States",
                "Event study",
                "Subgroups",
                "Omissions",
                "Staggered",
                "Cohorts",
            }:
                panes = page.findall(".//{*}pane")
                assert len(panes) == 1 and panes[0].get("state") == "frozen"
                assert panes[0].get("ySplit") == "6"
            if name == "Checks":
                assert len(page.findall(".//{*}conditionalFormatting")) >= 1
            if name == "Assumptions":
                links = page.findall(".//{*}f")
                assert all(link.text.startswith('HYPERLINK("https://') for link in links)
                assert len(links) >= 6
        for i, key in enumerate(LABELS, 10):
            row = next(v for v in D["models"] if v["spec"] == "clustered" and v["outcome"] == key)
            for col, k in zip("DEFGI", ["b", "lo", "hi", "p", "n"], strict=True):
                factor = 100 if key != "hours" and k in {"b", "lo", "hi"} else 1
                assert tabs["Overview"][col + str(i)] == pytest.approx(factor * row[k])
        for sheet, key, start in [
            ("Models", "models", "D"),
            ("Event study", "events", "E"),
            ("Cohorts", "cohorts", "G"),
            ("Subgroups", "subgroups", "G"),
            ("Omissions", "loo", "D"),
            ("Staggered", "att", "D"),
        ]:
            for i, row in enumerate(D[key], 7):
                for idx, v in enumerate(["b", "se", "lo", "hi", "p"]):
                    assert tabs[sheet][chr(ord(start) + idx) + str(i)] == pytest.approx(row[v])
        for i, row in enumerate(D["states"], 7):
            assert tabs["States"]["B" + str(i)] == row["state"]
            assert tabs["States"]["C" + str(i)] == row["year"]
            for c, k in zip(
                "KLMNOPQR",
                ["n", "weight", "anycov", "medicaid", "uninsured", "employed", "hours", "workedhours"],
                strict=True,
            ):
                if row["excluded"]:
                    assert c + str(i) not in tabs["States"]
                else:
                    assert tabs["States"][c + str(i)] == pytest.approx(row[k])
        for j in range(7, 14):
            assert tabs["Checks"][f"F{j}"] == "Matches"
        tables = [p for p in z.namelist() if re.search(r"tables/table\d+\.xml$", p)]
        assert all(ET.fromstring(z.read(t)).find("{*}autoFilter") is not None for t in tables)
        assert len(tables) >= 10
        charts = [p for p in z.namelist() if re.search(r"charts/chart\d+\.xml$", p)]
        assert len(charts) == 4
        for path in charts:
            xml = ET.fromstring(z.read(path))
            series = xml.findall(".//{*}ser")
            assert len(series) == 2
            for item in series:
                formulas = [f.text for f in item.findall(".//{*}f")]
                assert len(formulas) == 2
                assert all("$7:" in f and f.endswith("$16") for f in formulas)
                assert item.find(".//{*}ln") is not None
