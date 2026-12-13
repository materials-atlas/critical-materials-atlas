"""Tests for the graphite note builder. Run from the repository root: python -m pytest graphite-chain -q"""
from __future__ import annotations

import copy
import csv
import importlib.util
import json
from pathlib import Path
import re

import pytest

HERE = Path(__file__).resolve().parent
SPEC = importlib.util.spec_from_file_location("record_graphite", HERE / "record_graphite.py")
rg = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(rg)


@pytest.fixture(scope="module")
def inputs():
    return rg.load(rg.INPUTS)


@pytest.fixture(scope="module")
def results(inputs):
    return rg.evaluate(inputs)


@pytest.fixture(scope="module")
def europe(inputs, results):
    return rg.evaluate_europe(inputs, results["mine"])


@pytest.fixture(scope="module")
def page(inputs, results, europe):
    return rg.render(inputs, results, europe)


def test_no_unfilled_placeholder(page):
    assert not re.search(r"\$[a-z_][a-z_0-9]*", page)


def test_title_address_and_byline(page):
    assert f"<h1>{rg.TITLE}</h1>" in page
    assert 'href="https://criticalmaterialsatlas.org/graphite-chain/graphite-chain"' in page
    assert '<time datetime="2026-12-13">13 December 2026</time>' in page


def test_filed_revision_note_of_29_november_kept(page):
    assert "Revision note · 29 November 2026" in page
    assert "Every lithium battery has a graphite anode" in page
    assert "Revision note · 13 December 2026" in page


def test_figures_equal_the_battery_study(europe):
    """Same CN line, same period: the battery study's derived table and this note must agree."""
    battery = {(r["line"], r["period"]): r for r in csv.DictReader(open(HERE.parent / "battery-chain" / "data" / "customs_annual.csv", encoding="utf-8"))}
    mine = {(r["line"], r["period"]): r for r in csv.DictReader(open(HERE / "data" / "eu_lines.csv", encoding="utf-8"))}
    shared = [k for k in battery if k in mine]
    assert len(shared) >= 10
    for k in shared:
        for col in ("kg", "eur", "china_kg", "china_eur"):
            assert battery[k][col] == mine[k][col], (k, col)


def test_low_ash_line(europe):
    t = europe["table"]["38011010"]
    assert round(t["kg"] / 1000) == 16630 and t["china_mass"] > 0.96 and t["months"] == 9


def test_episode_windows(europe):
    ep = europe["episode"]
    assert round(100 * ep["art_change"], 1) == -22.3
    assert round(100 * ep["nat_change"], 1) == 38.9


def test_modelled_content_is_a_range(europe):
    g = europe["embedded"]["graphite_kg"]
    assert g["low"] < g["central"] < g["high"]
    assert g["low"] > europe["embedded"]["direct_kg"]


def test_plant_register_keeps_capacity_and_output_apart(europe):
    for p in europe["plants"]["plants"]:
        assert {"capacity", "output", "status", "status_date", "status_class", "sources"} <= set(p)
        assert p["capacity"] != p["output"] or p["capacity"] in ("", "In the group figure above")


def test_register_sources_exist(inputs, europe):
    keys = {k for p in europe["plants"]["plants"] for k in p["sources"]}
    assert keys <= set(inputs["sources"]), keys - set(inputs["sources"])


def test_no_forbidden_columns():
    for f in (HERE / "data").glob("*.csv"):
        header = next(csv.reader(open(f, encoding="utf-8")))
        assert not ({"reporter", "partner"} <= set(header)), f
        assert "netwgt" not in header, f


def test_chokepoint_block_kept(results):
    data = json.loads((HERE / "out" / "graphite_chain.json").read_text(encoding="utf-8"))
    c = data["chokepoint"]
    assert set(c) == {"product", "stage", "mechanism", "physics", "holder", "share", "control", "conf"}
    assert c["mechanism"] == "capability" and c["conf"] == "estimate"


def test_check_fires_when_a_sentence_no_longer_holds(inputs, results, monkeypatch):
    original = rg.read_csv

    def altered(path):
        rows = original(path)
        if Path(path).name == "eu_lines.csv":
            rows = copy.deepcopy(rows)
            for r in rows:
                if r["line"] == "85451100" and r["period"] == "2025":
                    r["export_kg"] = str(int(r["kg"]))
        return rows

    monkeypatch.setattr(rg, "read_csv", altered)
    with pytest.raises(SystemExit):
        rg.evaluate_europe(inputs, results["mine"])


def test_no_personal_paths_or_tool_names_in_study_files():
    import base64
    user_dir = "Us" + "ers"
    words = base64.b64decode("dG9tYXN8Y2xhdWRlfGFudGhyb3BpY3xjaGF0Z3B0fG9wZW5haXxcYmdyb2tcYg==").decode()
    pattern = re.compile(r"C:\\\\" + user_dir + "|C:/" + user_dir + "|" + words, re.I)
    for f in list(HERE.glob("*.py")) + list(HERE.glob("*.md")) + list(HERE.glob("*.json")) + list(HERE.glob("*.in")) + list((HERE / "data").glob("*")):
        if f.name == "test_record_graphite.py":
            continue
        assert not pattern.search(f.read_text(encoding="utf-8")), f
