"""Tests for the cobalt study. Run from the repository root: python -m pytest cobalt-chain -q"""
import csv
import importlib.util
from collections import defaultdict
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("record_cobalt", HERE / "record_cobalt.py")
rc = importlib.util.module_from_spec(spec)
spec.loader.exec_module(rc)


def rows(name, folder=HERE / "data"):
    with (folder / name).open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


@pytest.fixture(scope="module")
def built():
    inputs, eu = rc.load(rc.INPUTS), rc.load(rc.EUROPE)
    world = rc.evaluate(inputs)
    europe = rc.evaluate_europe(eu, inputs)
    return inputs, eu, world, europe


def test_page_renders_without_placeholders(built):
    inputs, eu, world, europe = built
    page = rc.render(inputs, world, eu, europe)
    assert "$" not in page.replace("US$", "")
    assert '<time datetime="2026-12-13">13 December 2026</time>' in page


def test_csv_columns_follow_the_publication_rule():
    for path in (HERE / "data").glob("*.csv"):
        header = next(csv.reader(path.open(encoding="utf-8")))
        assert not ({"reporter", "partner"} <= set(header)), path.name
        assert "netwgt" not in header, path.name


def test_monthly_sums_match_annual_totals():
    annual = {(r["line"], r["year"]): float(r["kg"]) for r in rows("eu_imports_annual.csv") if r["origin"] == "EXTRA_EU"}
    monthly = defaultdict(float)
    for r in rows("eu_imports_monthly.csv"):
        if r["origin"] == "EXTRA_EU":
            monthly[(r["line"], r["month"][:4])] += float(r["kg"])
    for line in ("81052000", "28220000", "28332930"):
        for year in ("2019", "2022", "2024", "2025"):
            assert abs(monthly[(line, year)] / annual[(line, year)] - 1) < 0.01, (line, year)


def test_same_series_as_the_battery_study():
    other = HERE.parent / "battery-chain" / "data" / "customs_annual.csv"
    if not other.exists():
        pytest.skip("battery study data not present")
    theirs = {(r["line"], r["period"]): float(r["kg"]) for r in rows("customs_annual.csv", other.parent)}
    ours = {(r["line"], r["year"]): float(r["kg"]) for r in rows("eu_imports_annual.csv") if r["origin"] == "EXTRA_EU"}
    for year in ("2022", "2023", "2024", "2025"):
        assert abs(theirs[("28332930", year)] - ours[("28332930", year)]) <= 1, year
    nmc = sum(float(r["kg"]) for r in rows("eu_imports_monthly.csv") if r["line"] == "28419040" and r["origin"] == "EXTRA_EU"
              and "2026-01" <= r["month"] <= "2026-09")
    assert abs(theirs[("28419040", "2026-01..09")] - nmc) <= 1


def test_plant_register_keeps_capacity_and_output_apart():
    for p in rows("plants.csv"):
        assert p["capacity"] and p["output"], p["operator"]
        assert p["capacity"] != p["output"], p["operator"]


def test_modelled_nmc_range_is_ordered(built):
    nmc = built[3]["nmc"]
    assert nmc["co_t"]["NMC811"] < nmc["co_t"]["NMC622"] < nmc["co_t"]["NMC111"]
