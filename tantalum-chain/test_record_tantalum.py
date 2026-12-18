"""Tests for the tantalum note builder. Run from the repository root: python -m pytest tantalum-chain -q"""
from __future__ import annotations

import base64
import csv
import importlib.util
import json
from pathlib import Path
import re

import pytest

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
SPEC = importlib.util.spec_from_file_location("record_tantalum", HERE / "record_tantalum.py")
rt = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(rt)


@pytest.fixture(scope="module")
def built():
    inputs = rt.load(rt.INPUTS)
    results = rt.evaluate(inputs)
    results["europe"] = rt.evaluate_europe(inputs)
    page = rt.render(inputs, results)
    return inputs, results, page


def test_page_has_no_unfilled_placeholder(built):
    page = built[2]
    assert not re.search(r"\$[a-z_][a-z_0-9]*\b", page.replace("$3.2 billion", ""))


def test_title_address_and_favicon_kept(built):
    page = built[2]
    assert f"<h1>{rt.escape(rt.TITLE)}</h1>" in page
    assert 'href="https://criticalmaterialsatlas.org/tantalum-chain/tantalum-chain"' in page
    assert 'href="/favicon.svg"' in page


def test_dated_notes_kept(built):
    page = built[2]
    assert "Revision note · 29 November 2026" in page and "Rebuild note · 16 December 2026" in page


def test_every_table_is_wrapped(built):
    page = built[2]
    assert page.count("<table") == page.count('class="table-wrap"')


def test_chokepoint_block_keys_and_mechanism():
    data = json.loads((HERE / "out" / "tantalum_chain.json").read_text(encoding="utf-8"))
    c = data["chokepoint"]
    assert c["mechanism"] == "governance"
    assert set(c) == {"product", "stage", "mechanism", "physics", "holder", "share", "control", "conf"}
    assert data["three_layers"]["links_file"] == "data/sourcing_links.json"


def test_ore_enters_through_germany_and_congo_rwanda_stopped(built):
    eu = built[1]["europe"]
    assert {m for y in rt.EU_YEARS for m in eu["members"]["ore_conf"][y]} == {"Germany"}
    assert eu["ore_drc_rw_share"]["2024"] == 0 and eu["ore_drc_rw_share"]["2025"] == 0
    assert eu["last_month_drc_rw"] == {"DR Congo": "2022-10", "Rwanda": "2023-05"}


def test_same_series_as_sister_studies(built):
    """8103 20 00 (defence-chain) and 2615 90 00 (steel-alloys-chain, shared layer) must give the same EU imports."""
    lines = built[1]["europe"]["lines"]
    defence = json.loads((ROOT / "defence-chain" / "data" / "europe_own_slices.json").read_text(encoding="utf-8"))
    for y, rec in defence["products"]["tantalum"]["imports"].items():
        assert lines["unwrought"]["years"][y]["kg"] == rec["kg"] and lines["unwrought"]["years"][y]["eur"] == rec["eur"]
    steel = json.loads((ROOT / "europe-own" / "data" / "steel-alloys-chain.json").read_text(encoding="utf-8"))

    def find(o):
        if isinstance(o, dict):
            if o.get("key") == "niobium_tantalum_vanadium_ores":
                return o
            for v in o.values():
                f = find(v)
                if f:
                    return f
        elif isinstance(o, list):
            for v in o:
                f = find(v)
                if f:
                    return f
    ores = find(steel)
    for y, rec in ores["imports"]["years"].items():
        assert lines["ore"]["years"][y]["kg"] == rec["kg"] and lines["ore"]["years"][y]["eur"] == rec["eur"]


def test_sourcing_links_schema():
    d = json.loads((HERE / "data" / "sourcing_links.json").read_text(encoding="utf-8"))
    assert d["schema"] == "sourcing-links/1"
    need = {"id", "buyer", "buyer_country", "seller", "seller_country", "product", "stage", "relation", "period", "share",
            "quote", "source", "locator", "class", "europe", "china"}
    ids = set()
    for link in d["links"]:
        assert need <= set(link), link["id"]
        assert link["class"] in d["definitions"]["classes"]
        assert link["source"] in d["sources"]
        assert link["quote"] or link["class"] == "inference from trade"
        assert link["id"] not in ids
        ids.add(link["id"])


def test_published_tables_pass_the_guard():
    for path in (HERE / "data").glob("*.csv"):
        with path.open(encoding="utf-8") as fh:
            head = next(csv.reader(fh))
        assert not ({"reporter", "partner"} <= set(head)), path.name
        assert "netwgt" not in head, path.name


def test_no_local_paths_or_tool_names_in_study_files():
    words = [base64.b64decode(w).decode() for w in ("Q2xhdWRl", "QW50aHJvcGlj", "R3Jvaw==", "Q29kZXg=", "Q2hhdEdQVA==", "T3BlbkFJ")]
    local = "C:\\" + "Us" + "ers"
    for path in list(HERE.glob("*.py")) + list(HERE.glob("*.md")) + list(HERE.glob("*.in")) + list(HERE.glob("*.json")) + list((HERE / "data").glob("*")) + [HERE / "tantalum-chain.html"]:
        if path.name.startswith("library"):
            continue
        text = path.read_text(encoding="utf-8", errors="replace")
        assert local not in text, path.name
        for w in words:
            assert not re.search(r"\b" + w + r"\b", text), (path.name, w)


def test_inside_goods_ranges_and_czechia_intake(built):
    """Second reading, 16 December 2026: the combined range of the two goods and the comparison with Czechia's intake."""
    eu = built[1]["europe"]
    cap, nb, mat = eu["content"]["capacitors"], eu["inside"]["notebooks"]["t"], eu["content_as_material"]
    assert round(cap["central"] + nb["central"]) == 239 and round(mat["central"]) == 139
    assert round(cap["low"] + nb["low"]) == 151 and round(cap["high"] + nb["high"]) == 277
    assert round(mat["low"]) == 122 and round(mat["high"]) == 158
    assert cap["low"] + nb["low"] <= mat["high"]  # the ranges overlap, only at the low end of the goods
    cz = (eu["members"]["unwrought"]["Czechia"][0] + eu["cz_unwrought_intra"]) / 1000
    assert round(cz, 1) == 21.3 and cz < cap["low"]
    page = built[2]
    assert "overlap only between 151 and 158 tonnes" in page and "received 21.3 tonnes of unwrought tantalum and powder" in page


def test_ore_split_between_confidential_and_published(built):
    og = built[1]["europe"]["ore_grade"]
    assert round((og["candidate_kg"]["2025"] - og["visible_candidate_kg"]["2025"]) / 1000) == 288
    assert round(og["visible_candidate_kg"]["2025"] / 1000) == 6


def test_link_counts_and_ngo_links(built):
    links = built[1]["europe"]["links"]
    assert links["total"] == 26 and links["europe"] == 20
    assert links["suspended"] == 2 and links["processing_stopped"] == 1 and links["silent"] == 7 and links["ngo"] == 2
    d = json.loads((HERE / "data" / "sourcing_links.json").read_text(encoding="utf-8"))
    for link in d["links"]:
        if link["class"] == "NGO investigation":
            assert link.get("position") and link["source"] == "gw_2026" and not link["europe"]
