"""Tests of the nickel builder and its data files. Run from the repository root:
    python -m pytest nickel-chain -q
"""
from __future__ import annotations

import csv
import importlib.util
import re
from pathlib import Path

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("record_nickel", HERE / "record_nickel.py")
record_nickel = importlib.util.module_from_spec(spec)
spec.loader.exec_module(record_nickel)

INPUTS = record_nickel.load(record_nickel.INPUTS)
RESULTS = record_nickel.evaluate(INPUTS)
RESULTS["europe"] = record_nickel.europe(INPUTS)
EU = RESULTS["europe"]
PAGE = record_nickel.render(INPUTS, RESULTS)


def test_page_is_filled_and_keeps_its_address_title_and_dated_texts():
    assert not re.search(r"\$[a-z_]{2,}", PAGE)
    assert '<link rel="canonical" href="https://criticalmaterialsatlas.org/nickel-chain/nickel-chain">' in PAGE
    assert "<h1>Indonesia mined 62% of nickel in 2024 and leads the export of four intermediate forms, mostly to China; refined metal has many exporters</h1>" in PAGE
    assert '<time datetime="2026-12-13">13 December 2026</time>' in PAGE
    for text in ("Revision note · 28 November 2026", "Revision note · 13 December 2026", "Finding of 28 November 2026"):
        assert text in PAGE


def test_data_files_have_no_forbidden_columns():
    for path in (HERE / "data").glob("*.csv"):
        with path.open(encoding="utf-8") as f:
            header = next(csv.reader(f))
        assert not ({"reporter", "partner"} <= set(header)), path.name
        assert "netwgt" not in header, path.name


def test_named_origins_add_up_to_the_extra_eu_total():
    rows = list(csv.DictReader((HERE / "data" / "eu_trade_annual.csv").open(encoding="utf-8")))
    totals, named = {}, {}
    for r in rows:
        key = (r["cn8"], r["year"], r["flow"])
        if r["origin"] == "Extra-EU total":
            totals[key] = int(r["kg"])
        else:
            named[key] = named.get(key, 0) + int(r["kg"])
    for key, total in totals.items():
        if total > 10000000:
            assert abs(named.get(key, 0) / total - 1) < 0.015, key


def test_capacity_is_never_output():
    for p in EU["plants"]:
        assert p["capacity_basis"], p["plant"]
        if p["output_2024_t"] and p["capacity_t"]:
            assert p["output_basis"] != p["capacity_basis"], p["plant"]


def test_modelled_ranges_bracket_the_central_figure():
    for form, (central, low, high) in EU["modelled"]["content_t"].items():
        assert low <= central <= high, form
    lo, hi = EU["modelled"]["russia_share"]
    assert lo < hi


def test_every_modelled_figure_is_labelled_on_the_page():
    body = PAGE.split('id="findings"')[1].split('id="world"')[0]
    for phrase in ("Nickel content (Modelled)", "Inside stainless steel (official statistic; Modelled)"):
        assert phrase in body
    assert body.count('<span class="conf estimate">Modelled</span>') >= 2


def test_sister_series_are_equal():
    lines = EU["lines"]
    steel = HERE.parent / "steel-alloys-chain" / "data" / "eu_imports_by_origin.csv"
    if steel.exists():
        row = [r for r in csv.DictReader(steel.open(encoding="utf-8"))
               if r["cn8"] == "72026000" and r["year"] == str(EU["year"]) and r["origin"] == "Extra-EU total"][0]
        assert int(row["kg"]) == lines["ferronickel"]["kg"]
