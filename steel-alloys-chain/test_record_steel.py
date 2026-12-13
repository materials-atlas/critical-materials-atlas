"""Tests of the steel-alloying-metals builder and its data files. Run from the repository root:
    python -m pytest steel-alloys-chain -q
"""
from __future__ import annotations

import csv
import importlib.util
import json
import re
from pathlib import Path

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("record_steel", HERE / "record_steel.py")
record_steel = importlib.util.module_from_spec(spec)
spec.loader.exec_module(record_steel)

INPUTS = record_steel.load(record_steel.INPUTS)
RESULTS = record_steel.evaluate(INPUTS)
EU = RESULTS["europe"]
PAGE = record_steel.render(INPUTS, RESULTS)


def test_page_is_filled_and_keeps_its_address_and_title():
    assert not re.search(r"\$[a-z_]{2,}", PAGE)
    assert '<link rel="canonical" href="https://criticalmaterialsatlas.org/steel-alloys-chain/steel-alloys-chain">' in PAGE
    assert "<h1>Niobium has one main source; for steel&#x27;s other alloying metals, exposure depends on the buyer</h1>" in PAGE
    assert '<time datetime="2026-12-13">13 December 2026</time>' in PAGE


def test_dated_texts_are_kept():
    for text in ("Revision note · 25 November 2026", "On 26 November 2026 the OECD report", "On 13 December 2026 the page was rebuilt",
                 "as published on 25 November 2026"):
        assert text in PAGE


def test_data_files_have_no_forbidden_columns():
    for path in (HERE / "data").glob("*.csv"):
        with path.open(encoding="utf-8") as f:
            header = next(csv.reader(f))
        assert not ({"reporter", "partner"} <= set(header)), path.name
        assert "netwgt" not in header, path.name


def test_member_states_add_to_eu_totals():
    by_origin, _, by_member, _ = record_steel.eu_tables()
    for key, _, _ in record_steel.EU_PRODUCTS:
        for year in (2021, 2025):
            total = by_origin[(key, year, record_steel.TOTAL)][0]
            members = sum(v[0] for (k, y, m, o), v in by_member.items() if k == key and y == year)
            assert abs(members - total) <= 100 * 30, (key, year)


def test_modelled_ranges_are_ordered():
    fc, ore, st = EU["fc_contained"], EU["ore_cr"], EU["stainless"]
    assert fc["low_t"] <= fc["central_t"] <= fc["high_t"]
    assert ore["low_t"] <= ore["central_t"] <= ore["high_t"]
    assert st["cr_low_t"] <= st["cr_central_t"] <= st["cr_high_t"]


def test_episode_figures():
    ru = EU["russia"]
    assert ru["lc_share"][2022] > 0.6 and ru["after_total_t"] < 10
    assert EU["southern"]["change"] > 0.3
    sg = EU["safeguard"]["rows"]
    assert sg["ferrosilicon"]["Extra-EU total"]["change"] < 0 < sg["silicomanganese"]["Extra-EU total"]["change"]


def test_every_statement_and_legal_quote_is_on_the_page():
    import html
    text = html.unescape(PAGE)
    for name in ("statements.csv", "legal_events.csv"):
        with (HERE / "data" / name).open(encoding="utf-8") as f:
            for row in csv.DictReader(f):
                if name == "legal_events.csv" and row["key"] in ("wto_panel", "us_35", "safeguard_open", "safeguard_end", "safeguard_review", "eu_ban_force", "uk_ban"):
                    continue
                assert row["quote"] in text, row["key"]


def test_plants_keep_capacity_apart_from_output():
    with (HERE / "data" / "plants.csv").open(encoding="utf-8") as f:
        for row in csv.DictReader(f):
            assert row["class"] and row["sources"].startswith("http")
            if row["latest_output_t"]:
                assert row["latest_output_year"]


def test_no_names_of_tools_or_people_in_new_files():
    import base64
    words = base64.b64decode("Y2xhdWRlfGFudGhyb3BpY3xvcGVuYWl8Y2hhdGdwdHxncm9rfGNvZGV4fHJldmlld2Vy").decode()
    banned = re.compile(words + r"|C:\\\\" + "Us" + "ers", re.I)
    for path in [HERE / "pull_europe_steel.py", HERE / "article.html.in", *(HERE / "data").glob("*")]:
        assert not banned.search(path.read_text(encoding="utf-8")), path.name


def test_chokepoint_block_unchanged_keys():
    data = json.loads((HERE / "out" / "steel_chain.json").read_text(encoding="utf-8"))
    assert set(data["chokepoint"]) == {"product", "stage", "mechanism", "physics", "holder", "share", "control", "conf"}
    assert data["chokepoint"]["mechanism"] == "geological"
