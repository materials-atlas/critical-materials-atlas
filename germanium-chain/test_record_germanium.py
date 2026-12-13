"""Tests of the calculations and files behind the germanium study.

Run from the repository root:  python -m pytest germanium-chain -q
"""

import json
import re
import sys
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import record_germanium as g  # noqa: E402


@pytest.fixture(scope="module")
def inputs():
    return g.load(g.INPUTS)


@pytest.fixture(scope="module")
def results(inputs):
    return g.evaluate(inputs)


def test_builder_checks_pass(results):
    assert results["eu"]["years"]["2025"]["kg"] > 0


def test_origins_add_to_published_totals():
    m = g.load(g.EU_TRADE)["metal"]
    for year, total in m["annual_totals"].items():
        assert sum(r["kg"] for r in m["annual_by_origin"] if r["period"] == year) == total["kg"]
        assert sum(r["eur"] for r in m["annual_by_origin"] if r["period"] == year) == total["eur"]


def test_same_series_as_sister_studies():
    """The optical-fibre study uses the same line and period; the figures must be identical."""
    sister = HERE.parent / "fibre-optics-chain" / "data" / "ge_metal_imports.json"
    if not sister.exists():
        pytest.skip("sister study not present")
    other = json.loads(sister.read_text(encoding="utf-8"))
    mine = g.load(g.EU_TRADE)["metal"]
    for key in ("annual_totals", "annual_by_origin", "monthly_totals", "export_totals"):
        assert mine[key] == other[key]


def test_member_states_add_to_monthly_totals():
    m = g.load(g.EU_TRADE)["metal"]
    for period, total in m["monthly_totals"].items():
        rows = [r for r in m["monthly_by_importer_and_origin"] if r["period"] == period]
        assert abs(sum(r["kg"] for r in rows) - total["kg"]) <= 100 * max(len(rows), 1)


def test_oxide_thresholds_are_ordered(results):
    for y, o in results["eu"]["oxide"].items():
        assert o["high"] <= o["central"] <= o["low"] <= o["kg"]
        assert o["ge"] == pytest.approx(o["central"] * 0.69)


def test_high_value_mass_is_below_total(results):
    for y, b in results["eu"]["balance"].items():
        assert b["imp_kg_hv"] <= b["imp_kg"] and b["exp_kg_hv"] <= b["exp_kg"]


def test_usgs_2022_rows(inputs):
    o = inputs["production"]["usgs_ofr_2022_primary"]
    assert sum(o["production_t"].values()) == o["total_t"] == 210
    assert o["production_t"]["China"] / o["total_t"] == pytest.approx(0.857, abs=0.001)


def test_prodcom_german_figure_repeats_under_gallium_code(results):
    p = results["eu"]["prodcom"]
    assert [y for y in p if p[y]["same_as_gallium"]] == ["2023", "2024", "2025"]


def test_register_keeps_capacity_and_output_apart():
    plants = g.load(g.PLANTS)
    for p in plants["plants"]:
        assert p["capacity"] and p["output"]
        assert all(s in plants["sources"] for s in p["sources"])


def test_page_has_no_unfilled_names_and_keeps_address():
    page = g.ARTICLE.read_text(encoding="utf-8")
    assert not re.findall(r"\$[a-z_]+\b", page)
    assert '<link rel="canonical" href="https://criticalmaterialsatlas.org/germanium-chain/germanium-chain">' in page
    assert f"<h1>{g.TITLE}</h1>" in page
    assert "Revision note · 29 November 2026" in page


def test_chokepoint_keys_unchanged():
    data = json.loads(g.OUT.read_text(encoding="utf-8"))
    assert set(data["chokepoint"]) == {"product", "stage", "mechanism", "physics", "holder", "share", "control", "conf"}
    assert data["chokepoint"]["mechanism"] == "byproduct" and data["chokepoint"]["conf"] == "estimate"


def test_no_forbidden_columns_in_data():
    for f in (HERE / "data").glob("*"):
        text = f.read_text(encoding="utf-8")
        assert "netwgt" not in text
        assert not ('"reporter"' in text and '"partner"' in text)
