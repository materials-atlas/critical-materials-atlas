"""Tests for the rare-earths note builder. Run from the repository root: python -m pytest rare-earths-chain -q"""
from __future__ import annotations

import base64
import copy
import csv
import importlib.util
import json
from pathlib import Path
import re

import pytest

HERE = Path(__file__).resolve().parent
SPEC = importlib.util.spec_from_file_location("record_rare_earths", HERE / "record_rare_earths.py")
rr = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(rr)


@pytest.fixture(scope="module")
def inputs():
    return rr.load(rr.INPUTS)


@pytest.fixture(scope="module")
def results(inputs):
    return rr.evaluate(inputs)


@pytest.fixture(scope="module")
def page(inputs, results):
    return rr.render(inputs, results)


def test_page_has_no_unfilled_placeholder(page):
    assert not re.search(r"\$[a-z_][a-z_0-9]*\b", page)


def test_title_and_address_kept(page):
    import html as _html
    assert f"<h1>{_html.escape(rr.TITLE)}</h1>" in page
    assert 'href="https://criticalmaterialsatlas.org/rare-earths-chain/rare-earths-chain"' in page


def test_chokepoint_block_keeps_its_keys_and_mechanism():
    data = rr.load(rr.OUT)
    c = data["chokepoint"]
    assert set(c) == {"product", "stage", "mechanism", "physics", "holder", "share", "control", "conf"}
    assert c["mechanism"] == "capability" and c["conf"] == "estimate"


def test_dated_texts_kept(page):
    assert "Revision note · 29 November 2026" in page
    assert "Revision note · 13 December 2026" in page


def test_group_rows_add_to_the_totals(results):
    e = results["europe"]
    groups = e["groups"]
    compounds = sum(g["t"] for k, g in groups.items() if k.endswith("_cpd") or k == "ce_cpd")
    metals = sum(g["t"] for k, g in groups.items() if k in ("alloys", "cela_met", "prndsm_met", "gdtbdy_met", "euy_met", "sc_met", "low_met"))
    assert compounds == pytest.approx(e["totals"][rr.YEAR]["compounds"]["t"], abs=0.01)
    assert metals == pytest.approx(e["totals"][rr.YEAR]["metals"]["t"], abs=0.01)


def test_member_states_add_to_the_eu_total():
    annual = rr.load(rr.DATA / "comext_annual_eu.json")["by_line"]
    members = rr.load(rr.DATA / "comext_annual_member_states.json")["by_line"]
    for code in ("28461000", "28469040", "28469060"):
        eu = annual[code][rr.YEAR]["imports"]["_extra_eu"]["kg"]
        ms = sum(v["imports"].get("_extra_eu", {}).get("kg", 0) for v in members[code][rr.YEAR].values())
        assert abs(ms - eu) <= 100 * 27, code   # member states' mass is rounded to 100 kg before the EU total is formed


def test_monthly_record_adds_to_the_year():
    annual = rr.load(rr.DATA / "comext_annual_eu.json")["by_line"]
    monthly = rr.load(rr.DATA / "comext_monthly_eu.json")["by_line"]
    for code in ("28469060", "28469070"):
        year = sum(monthly[code][m]["_extra_eu"]["kg"] for m in monthly[code] if m.startswith("2025") and "_extra_eu" in monthly[code][m])
        assert year == pytest.approx(annual[code]["2025"]["imports"]["_extra_eu"]["kg"], rel=0.01), code


def test_equal_to_the_export_controls_study(results):
    w = results["europe"]["export_controls_windows"]
    assert (round(w["cn_pre"], 2), round(w["cn_post"], 2)) == tuple(results["controls_study"]["hree_china_t_month"])


def test_equal_to_the_platinum_group_study(results):
    theirs = json.loads((HERE.parent / "pgm-catalyst-chain" / "data" / "eu_trade_by_origin.json").read_text(encoding="utf-8"))
    flows = theirs["lines"]["84213200"]["flows"]["imports"]["2025"]["total"]
    assert results["europe"]["containers"]["84213200"]["t"] * 1000 == pytest.approx(flows["kg"], abs=1)


def test_every_quotation_has_a_listed_source(inputs):
    plants = rr.load(rr.DATA / "plants.json")["plants"]
    keys = set(inputs["sources"]) | {"iea_ree"}
    for p in plants:
        for q in p["quotes"]:
            assert q["source"] in keys, (p["id"], q["source"])
    for k, q in inputs["europe"]["quotes"].items():
        assert q["source"] in keys, k


def test_capacity_is_never_given_as_output():
    for p in rr.load(rr.DATA / "plants.json")["plants"]:
        assert p["capacity"] != p["output"]
        assert "capacity" not in p["output"].lower() or "percent capacity" in p["output"]


def test_published_files_have_no_forbidden_columns():
    for path in list((HERE / "data").glob("*.csv")) + list((HERE / "out").glob("*.csv")):
        with path.open(encoding="utf-8") as handle:
            header = next(csv.reader(handle))
        assert not ({"reporter", "partner"} <= set(header)) and "netwgt" not in header, path.name


def test_no_html_fragment_files():
    assert not [p for p in HERE.glob("*.html") if p.name not in ("rare-earths-chain.html", "library.html")]


def test_builder_stops_when_a_sentence_no_longer_matches(inputs, monkeypatch):
    original = rr.load

    def altered(path):
        data = original(path)
        if Path(path).name == "comext_monthly_eu.json":
            data = copy.deepcopy(data)
            for month, rec in data["by_line"]["28469060"].items():
                if "2025-11" <= month <= "2026-04" and "CN" in rec:
                    rec["CN"]["kg"] *= 20
        return data

    monkeypatch.setattr(rr, "load", altered)
    with pytest.raises(SystemExit):
        rr.evaluate(inputs)


def test_no_local_paths_or_tool_names(page):
    words = [base64.b64decode(w).decode() for w in (b"Q2xhdWRl", b"QW50aHJvcGlj", b"Q2hhdEdQVA==", b"Z3Jvaw==", b"Q29kZXg=")]
    home = "C:" + "\\" + "Us" + "ers"
    texts = [page] + [p.read_text(encoding="utf-8") for p in HERE.rglob("*") if p.suffix in (".json", ".md", ".in", ".py") and p.name != Path(__file__).name]
    for text in texts:
        assert home not in text
        for w in words:
            assert not re.search(r"\b" + w + r"\b", text, re.I), w
