"""Tests of the calculations and files behind the optical-fibre study.

Run from the repository root:  python -m pytest fibre-optics-chain -q
"""

import json
import re
import sys
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import record_fibre as f  # noqa: E402


@pytest.fixture(scope="module")
def inputs():
    return f.load(f.INPUTS)


@pytest.fixture(scope="module")
def results(inputs):
    return f.evaluate(inputs)


def test_builder_checks_pass(results):
    assert results["metal"]["totals"]["2025"]["kg"] > 0


def test_origins_add_to_published_totals(results):
    me = results["metal"]
    for p in ("2019", "2020", "2021", "2022", "2023", "2024", "2025"):
        assert sum(v["kg"] for v in me["cols"][p].values()) == me["totals"][p]["kg"]


def test_mol_fraction_converts_to_mass(inputs):
    r = f.per_km_results(inputs)
    x, mm = 0.0367, inputs["germanium_in_fibre"]["molar_mass"]
    expected = x * mm["GeO2"] / (x * mm["GeO2"] + (1 - x) * mm["SiO2"])
    assert r["geo2_mass_fraction"] == pytest.approx(expected)
    assert r["ge_mass_fraction"] == pytest.approx(expected * mm["Ge"] / mm["GeO2"])


def test_usgs_assumption_reproduces_its_per_km_figure(inputs):
    g = inputs["germanium_in_fibre"]
    assert g["usgs_single_mode_core_g_per_km"] * g["usgs_assumed_ge_in_core"] == pytest.approx(0.0039, abs=0.0001)


def test_lower_threshold_counts_more_dioxide(results):
    for y in f.YEARS:
        c = results["compounds"]["dioxide"][y]["candidates"]
        assert c["high"]["kg"] <= c["central"]["kg"] <= c["low"]["kg"]


def test_contained_scales_with_length(inputs):
    r = f.per_km_results(inputs)
    world = inputs["fibre_length"]["cru_world_demand_million_fkm"]["2025"]
    for k, g_per_km in r["bases_g_per_km"].items():
        assert r["contained_t"][k] == pytest.approx(world * g_per_km)
        assert r["input_t"][k][0] < r["input_t"][k][1]


def test_cable_groups_add_up():
    cm = f.load(f.DATA / "submarine_cables.json")["summary"]
    assert sum(g["built_2020_2024"]["systems"] for g in cm["groups"]) == cm["systems_ready_2020_2024"]
    assert sum(g["planned"]["systems"] for g in cm["groups"]) == cm["systems_planned"]


def test_page_is_complete():
    page = f.ARTICLE.read_text(encoding="utf-8")
    assert f"<h1>{f.TITLE}</h1>" in page
    assert '<time datetime="2026-12-13">' in page
    assert re.search(r"\$[a-z_]", page) is None
    assert 'id="correction-2026-12-12"' in page and 'id="germanium-line"' in page


def test_no_forbidden_files_or_words():
    for p in HERE.rglob("*.csv"):
        head = p.read_text(encoding="utf-8").splitlines()[0].lower().split(",")
        assert not ({"reporter", "partner"} <= set(head)) and "netwgt" not in head
    for p in [*HERE.glob("*.md"), *HERE.glob("*.json"), *HERE.glob("data/*"), *HERE.glob("*.html")]:
        text = p.read_text(encoding="utf-8")
        assert not re.search(r"[A-Za-z]:\\\\Users|[A-Za-z]:\\Users|/Us" "ers/", text), p
