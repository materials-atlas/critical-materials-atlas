"""Tests of the calculations behind the solar study.

Run from the repository root:  python -m pytest solar-chain -q
"""
import json
import re
import sys
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import record_solar as r  # noqa: E402
import solar_flow  # noqa: E402


@pytest.fixture(scope="module")
def inputs():
    return json.loads((HERE / "evidence_inputs.json").read_text(encoding="utf-8"))


@pytest.fixture(scope="module")
def results(inputs):
    return r.evaluate(inputs)


def test_module_watts_per_kilogram():
    # 22.7% x 1000 W/m2 / 11.6 kg/m2
    assert r.w_per_kg(0.227, 11.6) == pytest.approx(19.569, abs=1e-3)
    assert r.module_gw(1_000_000, 0.227, 11.6) == pytest.approx(19.569, abs=1e-3)


def test_wafer_grams_per_watt():
    # 130 um x 2.329 g/cm3 = 302.77 g/m2; at 25.4% that is 1.192 g/W
    assert r.wafer_g_per_w(130, 0.254) == pytest.approx(1.192, abs=1e-3)
    assert r.wafer_gw(972.5, 130, 0.254) == pytest.approx(0.816, abs=1e-3)


def test_thinner_wafers_give_more_watts():
    assert r.wafer_gw(100, 110, 0.254) > r.wafer_gw(100, 130, 0.254) > r.wafer_gw(100, 150, 0.254)


def test_annual_figures_match_the_research_extract(results):
    mod = results["mod"]
    assert mod["2025"]["t"] == pytest.approx(4_467_807.0)
    assert mod["2022"]["eur_kg"] == pytest.approx(5.09)
    assert round(results["eurkg_fall"]) == 65
    assert results["polyx"]["2025"]["t"] == pytest.approx(26_073.4)


def test_modelled_2025_range(results):
    g = results["gw"]["2025"]
    assert round(g["central"], 1) == 82.8
    assert round(g["low"], 1) == 73.0 and round(g["high"], 1) == 85.0
    assert g["low"] <= g["central"] <= g["high"]


def test_pv_wafer_lane_is_a_small_fraction_of_the_assumed_one(results, inputs):
    w = results["waf"]
    assert round(w["gw_year"], 1) == 1.1
    assert w["gw_year"] < inputs["factors"]["assumed_wafer_lane_gw_per_year"] / 5
    assert w["it_t"] / w["t"] > 0.9


def test_polysilicon_grade_gap(results):
    g = results["grade"]["2025"]
    assert g["rest_eur_kg"] > 10 * g["cn_eur_kg"]


def test_member_states_add_up(results):
    ms = results["ms"]
    assert ms["extra_sum"] == pytest.approx(results["mod"]["2025"]["t"], rel=0.01)
    assert ms["ranked"][0] == "NL"


def test_no_intra_eu_cell_arrivals_in_the_data():
    rows = r.read_csv("member_state_flows.csv")
    cells = [x for x in rows if x["product"] == "85414200" and x["flow"] == "import"]
    assert cells and all(x["intra_tonnes"] == "" for x in cells)


def test_data_files_pass_the_publication_guard():
    for path in (HERE / "data").glob("*.csv"):
        header = path.read_text(encoding="utf-8").splitlines()[0].lower().split(",")
        assert not ("reporter" in header and "partner" in header), path.name
        assert "netwgt" not in header, path.name


def test_filed_model_still_reproduces_its_figures():
    filed = json.loads(solar_flow.INPUTS.read_text(encoding="utf-8"))
    out = solar_flow.evaluate(filed)
    assert out["closed_route"]["upper_bound_gw_per_year"] == 1.5
    assert round(out["closed_route"]["share_of_module_nameplate"], 3) == 0.045
    assert out["scenarios"]["open"]["point_output_gw"] == pytest.approx(5.0)


def test_page_is_built_and_clean():
    record = r.build()
    html = (HERE / "solar-chain.html").read_text(encoding="utf-8")
    assert "<h1>What limits solar module manufacturing?</h1>" in html
    assert '<link rel="canonical" href="https://criticalmaterialsatlas.org/solar-chain/solar-chain">' in html
    assert not re.search(r"\$[A-Za-z_{]", html.split('id="trade-appendix"')[0])
    assert 'id="filed-2026-11-24"' in html and "Calculated ceiling" in html
    assert record["chokepoint"]["mechanism"] == "thermodynamic"
    assert "C:" + "\\" not in html and "C:/" not in html
