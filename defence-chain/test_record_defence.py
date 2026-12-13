"""Tests for the defence note builder. Run from the repository root: python -m pytest defence-chain -q"""
from __future__ import annotations

import csv
import copy
import importlib.util
import json
from pathlib import Path
import re

import pytest

HERE = Path(__file__).resolve().parent
SPEC = importlib.util.spec_from_file_location("record_defence", HERE / "record_defence.py")
rd = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(rd)


@pytest.fixture(scope="module")
def evidence():
    return rd.build_evidence()


@pytest.fixture(scope="module")
def page(evidence):
    return rd.render(evidence, rd.load(rd.OUT / "defence_trade.json"))


def test_page_has_no_unfilled_placeholder(page):
    assert not re.search(r"\$[a-z_]+\b", page)


def test_title_and_address_kept(page):
    assert "<h1>Materials and trade in defence supply chains</h1>" in page
    assert 'href="https://criticalmaterialsatlas.org/defence-chain/defence-chain"' in page


def test_chokepoint_block_unchanged(evidence):
    c = evidence["chokepoint"]
    assert c["mechanism"] == "capability" and set(c) >= {"product", "stage", "mechanism", "physics", "holder", "share", "control", "conf"}


def test_corrections_of_12_december_stay(page):
    assert "Correction, 12 December 2026." in page
    assert "of which ores and concentrates (CN 2617 10 00)" in page


def test_gallium_and_germanium_are_separate(evidence):
    gg = evidence["gallium_germanium"]
    assert gg["gallium"]["code"] == "81129289" and gg["germanium"]["code"] == "81129295"
    assert round(gg["gallium"]["years"]["2025"]["kg"]) == 22544
    assert round(gg["germanium"]["years"]["2025"]["kg"]) == 8307


def test_new_download_matches_filed_antimony_series(evidence):
    w = evidence["antimony_forms"]["forms"]["metal"]["windows"]
    assert w["earlier"]["tonnes_per_month"] == pytest.approx(1504.73, abs=0.02)
    assert w["later"]["china_tonnes_per_month"] == pytest.approx(7.66, abs=0.02)


def test_capacity_never_equals_output(evidence):
    for p in evidence["plants_measures"]["plants"]["plants"]:
        assert p["capacity"] != p["output"] or p["capacity"] in ("None", "Not published")


def test_published_csv_has_no_forbidden_columns():
    for path in list((HERE / "data").glob("*.csv")) + list((HERE / "out").glob("*.csv")):
        with path.open(encoding="utf-8") as handle:
            header = next(csv.reader(handle))
        assert not ({"reporter", "partner"} <= set(header)) and "netwgt" not in header, path.name


def test_no_html_fragment_files():
    assert not [p for p in HERE.glob("*.html") if p.name not in ("defence-chain.html", "library.html")]


def test_builder_stops_when_a_sentence_no_longer_matches(monkeypatch):
    original = rd.load

    def altered(path):
        data = original(path)
        if Path(path).name == "ga_ge_comext.json":
            data = copy.deepcopy(data)
            for row in data["germanium"]["monthly"]:
                if row["month"].startswith("2025") and "CN" in row["origins"]:
                    row["origins"]["CN"]["kg"] = row["kg"]
        return data

    monkeypatch.setattr(rd, "load", altered)
    with pytest.raises(SystemExit):
        rd.ga_ge_evidence()


def test_no_named_people_or_local_paths(page):
    for text in (page, json.dumps(rd.load(HERE / "data" / "plants.json"))):
        assert "C:\\" not in text and "Users" not in text
