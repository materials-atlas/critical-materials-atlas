"""Tests for the transformer procurement page. Run from the repository root:  python -m pytest grid-chain -q"""
from __future__ import annotations

import csv
import json
import re
from pathlib import Path
from runpy import run_path

import pytest

HERE = Path(__file__).resolve().parent
EVIDENCE = run_path(str(HERE / "evidence.py"))
BUILDER = run_path(str(HERE / "record_grid.py"))


@pytest.fixture(scope="module")
def records():
    return EVIDENCE["evaluate"]()


@pytest.fixture(scope="module")
def page():
    trade = json.loads((HERE / "out/grid_trade.json").read_text(encoding="utf-8"))
    return BUILDER["render"](BUILDER["combine"](), trade)


def test_us_counts_above_100_mva_match_the_census_extract(records):
    years = records["us"]["years"]
    assert (years["2019"]["units"], years["2025"]["units"]) == (617, 2268)
    assert round(years["2019"]["usd"] / 1e9, 2) == 0.62 and round(years["2025"]["usd"] / 1e9, 2) == 2.77


def test_member_states_add_to_eu_total_above_10_mva(records):
    trade = records["trade"]
    assert abs(sum(r["eur"] for r in trade["large_members"]) - trade["large_total_2025"]["eur"]) < 1000


def test_item_counts_are_not_unit_counts(records):
    items = records["items"]
    assert items["eu_items"] > 10 * items["prodcom_units"]
    assert items["china_kg_per_item"] < 2000


def test_exposure_2024_reproduces_filed_figures(records):
    ex = records["ex"]
    assert round(ex["transformers"]["share_supply_2024"], 4) == 0.0913
    assert ex["transformers"]["share_supply"] > ex["transformers"]["share_supply_2024"]
    assert "missing" in ex["inverters"]


def test_comext_first_half_2026_matches_producer_statement(records):
    assert abs(records["st"]["goes_h1_2026_kg"] / 1e6 - 129.9) < 0.5


def test_modelled_range_brackets_central(records):
    emb = records["emb"]
    lo, hi = emb["kg_range_t"]
    assert lo < emb["central_t"] < hi
    assert emb["central_t"] < 0.15 * records["st"]["goes_2025"]["kg"] / 1000


def test_csv_files_avoid_reporter_partner_pairs_and_netwgt():
    for path in (HERE / "data").glob("*.csv"):
        with open(path, encoding="utf-8", newline="") as handle:
            header = [h.lower() for h in next(csv.reader(handle))]
        assert not ("reporter" in header and "partner" in header), path.name
        assert "netwgt" not in header, path.name


def test_page_keeps_title_address_and_fills_every_field(page):
    assert "<h1>When does transformer procurement delay the grid?</h1>" in page
    assert 'rel="canonical" href="https://criticalmaterialsatlas.org/grid-chain/grid-chain"' in page
    assert "${" not in page
    assert "Correction, 24 November 2026" in page and "Added 25 November 2026" in page
    assert '<time datetime="2026-12-13">' in page


def test_modelled_figures_are_labelled(page):
    section = page[page.index('id="embedded"'):page.index('id="orders"')]
    assert "Modelled" in section


def test_every_svg_mark_has_a_title(page):
    for svg in re.findall(r"<svg.*?</svg>", page, flags=re.S):
        for mark in re.findall(r"<rect[^>]*fill=\"#(?:0e7c74|b7791f|aab5ba|15323a)\"[^>]*>(?!<title>)", svg):
            assert 'width="10" height="10"' in mark, mark   # legend swatches only


def test_no_private_or_tool_names_in_written_files():
    import base64
    user_dir = "Us" + "ers"
    names = base64.b64decode("Y2xhdWRlfGdyb2t8Y29kZXh8b3BlbmFpfGFudGhyb3BpY3x0b21hcw==").decode()
    banned = re.compile(names + r"|C:\\" + user_dir + "|C:/" + user_dir, re.I)
    for name in ("grid-chain.html", "article.html.in", "evidence.py", "record_grid.py", "evidence_inputs.json",
                 "PRODUCTION.md", "README.md", "NOTES.md", "data/README.md"):
        path = HERE / name
        if path.exists():
            assert not banned.search(path.read_text(encoding="utf-8")), name
