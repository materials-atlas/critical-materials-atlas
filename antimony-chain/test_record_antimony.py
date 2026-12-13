"""Tests for the antimony note: the builder's checks pass, the page has no unfilled field, and the EU figures equal
those of the defence note where both use the same customs line and year."""
from __future__ import annotations

import csv
import importlib.util
import json
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("record_antimony", HERE / "record_antimony.py")
ra = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ra)


@pytest.fixture(scope="module")
def built():
    inputs = ra.load(ra.INPUTS)
    results = ra.evaluate(inputs)
    results["europe"] = ra.europe(results)
    return inputs, results, ra.render(inputs, results)


def test_page_has_no_unfilled_field(built):
    page = built[2]
    import re
    assert not re.search(r"\$[a-z_]", page)
    assert "<h1>Antimony: the EU makes its own oxide; its metal came mostly from Tajikistan in 2025, and China&#x27;s share fell below 1%</h1>" in page
    assert 'datetime="2026-12-13"' in page


def test_origins_add_to_totals():
    trade = json.loads((HERE / "data" / "eu_trade.json").read_text(encoding="utf-8"))
    for code, line in trade["lines"].items():
        for year, rec in line["imports"].items():
            total = sum(o["kg"] for o in rec["origins"].values())
            assert abs(total - rec["kg"]) <= max(101, 0.002 * rec["kg"]), (code, year)


def test_monthly_file_matches_annual_2026():
    trade = json.loads((HERE / "data" / "eu_trade.json").read_text(encoding="utf-8"))
    sums = {}
    with (HERE / "data" / "eu_monthly.csv").open(encoding="utf-8") as handle:
        for row in csv.DictReader(handle):
            if row["month"].startswith("2026"):
                sums[row["cn8"]] = sums.get(row["cn8"], 0) + int(row["kg"])
    for code, kg in sums.items():
        assert abs(kg - trade["lines"][code]["imports"]["2026"]["kg"]) <= 101, code


def test_no_forbidden_columns():
    for path in (HERE / "data").glob("*.csv"):
        header = path.read_text(encoding="utf-8").splitlines()[0].split(",")
        assert not ({"reporter", "partner"} <= set(header))
        assert "netwgt" not in header


def test_same_series_as_defence_note():
    """Where the defence note shows the same CN line and year, the figures must be equal."""
    sister = HERE.parent / "defence-chain" / "data" / "antimony_forms.json"
    if not sister.exists():
        pytest.skip("defence note data not present")
    forms = json.loads(sister.read_text(encoding="utf-8"))["forms"]
    trade = json.loads((HERE / "data" / "eu_trade.json").read_text(encoding="utf-8"))["lines"]
    for form in forms.values():
        line = trade[form["code"]]["imports"]
        for year, rec in form["years"].items():
            mine = line[year]
            assert mine["kg"] == rec["kg"], (form["code"], year)
            assert mine["origins"].get("CN", {"kg": 0})["kg"] == rec["china_kg"], (form["code"], year)
            assert abs(mine["eur"] - rec["eur"]) <= 10, (form["code"], year)


def test_modelled_figures_are_labelled(built):
    page = built[2]
    assert page.count('<span class="conf estimate">Modelled</span>') >= 2
    assert "(Modelled)" in page
