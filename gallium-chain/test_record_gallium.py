"""Tests of the gallium builder and its data files. Run from the repository root:
    python -m pytest gallium-chain -q
"""
from __future__ import annotations

import csv
import importlib.util
import json
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("record_gallium", HERE / "record_gallium.py")
rg = importlib.util.module_from_spec(spec)
spec.loader.exec_module(rg)


def inputs():
    d = rg.DATA
    return (rg.load(rg.INPUTS), rg.load(rg.RECORDS), rg.load(d / "eu_annual.json"), rg.read_csv(d / "eu_monthly_origin.csv"),
            rg.read_csv(d / "eu_monthly_member.csv"), rg.read_csv(d / "eu_monthly_exports.csv"), rg.load(d / "related_lines.json"),
            rg.load(d / "prodcom.json"), rg.load(d / "names.json"))


@pytest.fixture(scope="module")
def results():
    return rg.evaluate(*inputs())


def test_page_renders_without_fields(results):
    i = inputs()
    page = rg.render(i[0], i[1], results, i[-1])
    assert "$q_" not in page and "$eu_" not in page
    assert "<h1>" + rg.TITLE + "</h1>" in page
    assert 'datetime="2026-12-13"' in page
    for word in ("stranglehold", "weaponis", "dominate"):
        assert word not in page.lower()


def test_monthly_tables_add_up(results):
    e = results["europe"]["eu"]
    annual = rg.load(rg.DATA / "eu_annual.json")
    for y in rg.YEARS:
        assert e[y]["kg"] == annual["years"][y]["imports_extra_eu"]["kg"]


def test_same_series_as_defence_study(results):
    """Where the defence study uses the same line and months, the figures must be equal."""
    path = HERE.parent / "defence-chain" / "data" / "ga_ge_comext.json"
    if not path.exists():
        pytest.skip("defence study data not present")
    d = json.loads(path.read_text(encoding="utf-8"))
    by_month = {r["month"]: r for r in d["gallium"]["monthly"]}
    mine = {}
    for r in rg.read_csv(rg.DATA / "eu_monthly_origin.csv"):
        m = r["month"].replace("-", "")
        mine.setdefault(m, [0, 0])
        mine[m][0] += int(r["kg"])
        mine[m][1] += int(r["eur"])
    for m, r in by_month.items():
        assert mine[m][0] == r["kg"], m
        assert abs(mine[m][1] - r["eur"]) <= 2, m


def test_csv_columns_pass_publication_guard():
    for path in rg.DATA.glob("*.csv"):
        with path.open(encoding="utf-8", newline="") as fh:
            head = next(csv.reader(fh))
        assert not ("reporter" in head and "partner" in head), path.name
        assert "netwgt" not in head, path.name


def test_no_local_paths_in_study_files():
    for path in list(HERE.glob("*.md")) + list(HERE.glob("*.py")) + list(HERE.glob("*.json")) + list((HERE / "data").glob("*")):
        if path.is_file() and path.name != Path(__file__).name:
            text = path.read_text(encoding="utf-8", errors="replace")
            for bad in (":" + "\\Users", ":" + "/Users", "atlas" + "-private"):
                assert bad not in text, path.name


def test_modelled_bounds(results):
    mag = results["europe"]["modelled_magnets"]
    assert mag["gallium_low_kg"] < mag["gallium_high_kg"]
    assert 0.48 < results["europe"]["gaas_gallium_share"] < 0.49
