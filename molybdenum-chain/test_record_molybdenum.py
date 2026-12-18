"""Tests of the molybdenum builder and its data files. Run from the repository root:
    python -m pytest molybdenum-chain -q
"""
from __future__ import annotations

import base64
import csv
import importlib.util
import json
import re
from pathlib import Path

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("record_molybdenum", HERE / "record_molybdenum.py")
rm = importlib.util.module_from_spec(spec)
spec.loader.exec_module(rm)

INPUTS = rm.load(rm.INPUTS)
EU_IN = rm.load(rm.EU_INPUTS)
WORLD = rm.evaluate(INPUTS)
EU, LINKS = rm.evaluate_europe(EU_IN, WORLD)
PAGE = (HERE / "molybdenum-chain.html").read_text(encoding="utf-8")


def test_page_is_filled_and_keeps_its_address_title_and_head():
    assert not re.search(r"\$[a-z_]{2,}", PAGE)
    assert '<link rel="canonical" href="https://criticalmaterialsatlas.org/molybdenum-chain/molybdenum-chain">' in PAGE
    assert "<h1>The EU imports its molybdenum from the Americas; China supplied under 1% in 2025 (content estimated), except unwrought metal</h1>" in PAGE
    assert '<link rel="icon" href="/favicon.svg" type="image/svg+xml">' in PAGE
    assert '<time datetime="2026-12-16">16 December 2026</time>' in PAGE
    assert "window.CHAIN_TRADE='out/molybdenum_trade.json'" in PAGE


def test_question_is_answered_first_and_dated_notes_are_kept():
    first_h2 = PAGE.index("<h2>")
    assert PAGE.index("<strong>Question.</strong>") < first_h2 and PAGE.index("<strong>Answer.</strong>") < first_h2
    for text in ("Revision note · 16 December 2026", "Revision note · 29 November 2026"):
        assert text in PAGE


def test_every_table_is_wrapped_and_states_its_question():
    tables = PAGE.count("<table>")
    assert tables == PAGE.count('<div class="table-wrap') - 0
    captions = re.findall(r"<caption>(.*?)</caption>", PAGE, flags=re.S)
    assert len(captions) == tables
    assert all(c.startswith("Question:") or "World exports by customs code" in c for c in captions)


def test_data_files_have_no_forbidden_columns():
    for path in (HERE / "data").glob("*.csv"):
        with path.open(encoding="utf-8") as f:
            header = next(csv.reader(f))
        assert not ({"reporter", "partner"} <= set(header)), path.name
        assert "netwgt" not in header, path.name


def test_ferromolybdenum_series_equals_the_steel_study():
    steel = {(r["year"], r["origin"]): int(r["kg"]) for r in csv.DictReader((rm.STEEL_DIR / "data" / "eu_imports_by_origin.csv").open(encoding="utf-8"))
             if r["cn8"] == "72027000"}
    ours = {(r["year"], r["country"]): int(r["kg"]) for r in csv.DictReader((HERE / "data" / "eu_trade_annual.csv").open(encoding="utf-8"))
            if r["cn8"] == "72027000" and r["flow"] == "imports"}
    assert steel == ours


def test_content_ranges_are_ordered_and_net_is_below_gross():
    for code, rec in EU["lines"].items():
        if "mo_kg" in rec:
            assert 0 <= rec["mo_kg"][0] <= rec["mo_kg"][1] <= rec["kg"], code
    c = EU["content"]
    assert c["net"][0] <= c["net"][1] <= c["imports"][1]
    i = EU["inside"]
    assert i["stainless_mo_kg"]["low"] <= i["stainless_mo_kg"]["central"] <= i["stainless_mo_kg"]["high"]


def test_sourcing_links_follow_the_schema():
    d = json.loads((HERE / "data" / "sourcing_links.json").read_text(encoding="utf-8"))
    classes = set(d["definitions"]["classes"])
    ids = [l["id"] for l in d["links"]]
    assert len(ids) == len(set(ids))
    for l in d["links"]:
        assert l["source"] in d["sources"], l["id"]
        assert l["class"].replace(" (by the seller)", "") in classes, l["id"]
        for k in ("buyer", "seller", "stage", "relation", "period", "share", "quote", "europe", "china"):
            assert k in l, (l["id"], k)


def test_three_layers_block_is_written():
    out = json.loads(rm.OUT.read_text(encoding="utf-8"))
    tl = out["three_layers"]
    assert len(tl["rows"]) == 5 and tl["links"] == len(LINKS["links"])
    assert out["chokepoint"]["mechanism"] == "byproduct"


def test_no_private_paths_or_names_in_the_study_files():
    words = [base64.b64decode(w).decode() for w in ("Q2xhdWRl", "QW50aHJvcGlj", "R1BU", "T3BlbkFJ", "R3Jvaw==", "Q29kZXg=")]
    home = "C:\\" + "Us" + "ers"
    for path in HERE.rglob("*"):
        if path.is_file() and path.suffix in (".py", ".json", ".csv", ".md", ".in", ".html") and "__pycache__" not in path.parts:
            text = path.read_text(encoding="utf-8", errors="replace")
            assert home not in text, path.name
            if path.name != Path(__file__).name:
                for w in words:
                    assert not re.search(r"\b" + re.escape(w) + r"\b", text), (path.name, "a tool name")


def test_second_reading_fixes_hold():
    c = EU["content"]
    # the same-scenario net lies inside the opposite-ends net
    assert c["net"][0] <= c["net_same_scenario"][0] <= c["net_same_scenario"][1] <= c["net"][1]
    # concentrate low grade is the lower of the two US years printed by USGS (2022: 13,700 / 28,800)
    assert abs(c["factors"]["26139000"][0] - 13700 / 28800) < 1e-9
    assert abs(c["factors"]["26139000"][1] - 0.93 * 0.5994) < 1e-9
    # all three industry gaps, and World Mining Data between USGS and the association for 2024
    gaps = WORLD["china_estimate_gap_t"]
    assert len(gaps) == 3 and 39000 < gaps[1] < 41500
    w = INPUTS["industry_estimates"]["wmd2026"]
    assert (w["china_t"], w["world_t"]) == (116500, 280616)
    assert "116,500" in PAGE and "41.5%" in PAGE
    # Plansee: the stated 31% is Plansee Limitada's registered holding at September 2026
    assert EU_IN["companies"]["molymet_plansee_limitada_share_sep_2026"] == 0.3118 and "31.18%" in PAGE
    assert 0.8 < EU["roasted_exports_be_nl"] < 0.9
    assert "No customs line measures molybdenum" not in PAGE and "came 231" not in PAGE
