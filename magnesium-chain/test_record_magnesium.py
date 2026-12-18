"""Tests for the magnesium note: the builder's checks pass, the page has no unfilled field, the European tables add up,
the data files keep the site's rules, and the aluminium figures equal those of the aluminium note."""
from __future__ import annotations

import base64
import csv
import importlib.util
import json
from pathlib import Path
import re

import pytest

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("record_magnesium", HERE / "record_magnesium.py")
rm = importlib.util.module_from_spec(spec)
spec.loader.exec_module(rm)


@pytest.fixture(scope="module")
def built():
    inputs = rm.load(rm.INPUTS)
    results = rm.evaluate(inputs)
    europe = rm.evaluate_europe(inputs, results)
    rm.check_europe(inputs, results, europe)
    page = rm.render(inputs, results, europe)
    rm.page_checks(page)
    return inputs, results, europe, page


def test_page_has_no_unfilled_field_and_keeps_title(built):
    page = built[3]
    assert not re.search(r"\$[a-z_]", page)
    assert f"<h1>{rm.escape(rm.TITLE)}</h1>" in page
    assert 'datetime="2026-12-16"' in page
    assert '<link rel="canonical" href="https://criticalmaterialsatlas.org/magnesium-chain/magnesium-chain">' in page
    assert 'href="/favicon.svg"' in page


def test_page_opens_with_question_and_three_sentence_answer(built):
    page = built[3]
    body = page[page.index("<article>"):]
    first_h2 = re.search(r"<h2>(.*?)</h2>", body).group(1)
    assert first_h2 == "The question and the short answer"
    answer = re.search(r"<p><strong>Answer\.</strong>(.*?)</p>", body).group(1)
    sentences = [s for s in re.split(r"(?<=[a-z0-9%)])\.\s", answer.strip()) if s]
    assert len(sentences) == 3


def test_every_table_is_wrapped_and_captioned(built):
    page = built[3]
    tables = page.count("<table>")
    assert tables == page.count('<div class="table-wrap" tabindex="0" role="region" aria-label=')
    assert tables == page.count("<caption>")


def test_origins_add_to_extra_eu_totals(built):
    e = built[2]
    for line, rec in e["lines"].items():
        if line.startswith("8104"):
            assert sum(o["share"] for o in rec["top_origins"]) <= 1.0001


def test_monthly_adds_to_annual():
    annual, monthly = {}, {}
    with (HERE / "data" / "eu_trade_annual.csv").open(encoding="utf-8") as f:
        for r in csv.DictReader(f):
            if r["flow"] == "import" and r["country"] == "EXT_EU27_2020":
                annual[(r["year"], r["line"])] = int(r["kg"])
    with (HERE / "data" / "eu_monthly.csv").open(encoding="utf-8") as f:
        for r in csv.DictReader(f):
            if r["origin"] == "EXT_EU27_2020":
                key = (r["month"][:4], r["line"])
                monthly[key] = monthly.get(key, 0) + int(r["kg"])
    for key, kg in monthly.items():
        if key in annual:
            assert abs(kg - annual[key]) <= max(1000, 0.002 * annual[key]), key


def test_content_scenarios_are_ordered():
    f = json.loads((HERE / "data" / "content_factors.json").read_text(encoding="utf-8"))
    for group in ("magnesium_lines", "aluminium_forms", "aluminium_semis", "aluminium_goods"):
        for code, rec in f[group].items():
            if isinstance(rec, dict) and "central" in rec:
                assert rec["low"] <= rec["central"] <= rec["high"], code
    assert f["cars"]["low"] <= f["cars"]["central"] <= f["cars"]["high"]


def test_sourcing_links_follow_the_schema():
    d = json.loads((HERE / "data" / "sourcing_links.json").read_text(encoding="utf-8"))
    assert d["schema"] == "sourcing-links/1"
    fields = {"id", "buyer", "buyer_country", "seller", "seller_country", "product", "stage", "relation", "period", "share",
              "quote", "source", "locator", "class", "europe", "china"}
    ids = set()
    for link in d["links"]:
        assert fields <= set(link), link["id"]
        assert link["source"] in d["sources"], link["id"]
        assert link["class"] in d["definitions"]["classes"], link["id"]
        assert link["quote"].strip()
        assert link["id"] not in ids
        ids.add(link["id"])


def test_same_series_as_aluminium_note():
    """The aluminium figures used for the magnesium inside goods equal the aluminium note's own table."""
    sister = HERE.parent / "aluminium-chain" / "data" / "eu_imports_by_origin.csv"
    if not sister.exists():
        pytest.skip("aluminium note not present")
    lines = {"76012020", "76012030", "76012040", "76012080", "7604", "7605", "7606", "7607", "7608"}
    theirs = {}
    with sister.open(encoding="utf-8") as f:
        for r in csv.DictReader(f):
            if r["line"] in lines and r["year"] in ("2020", "2024", "2025"):
                key = (r["year"], r["line"])
                theirs[key] = theirs.get(key, 0) + int(float(r["kg"]))
    with (HERE / "data" / "aluminium_imports.csv").open(encoding="utf-8") as f:
        ours = {(r["year"], r["line"]): int(r["kg"]) for r in csv.DictReader(f) if r["origin"] == "EXT_EU27_2020"}
    assert ours == theirs


def test_data_files_keep_the_site_rules():
    banned = [base64.b64decode(w).decode() for w in ("Q2xhdWRl", "QW50aHJvcGlj", "Q2hhdEdQVA==", "T3BlbkFJ", "R3Jvaw==", "Q29kZXg=")]
    home = "C:\\" + "Us" + "ers"
    for path in list((HERE / "data").glob("*")) + [HERE / "article.html.in", HERE / "evidence_inputs.json", HERE / "PRODUCTION.md", HERE / "README.md"]:
        text = path.read_text(encoding="utf-8")
        assert home not in text, path.name
        for word in banned:
            assert not re.search(r"\b" + word + r"\b", text), (path.name, word)
        if path.suffix == ".csv":
            header = text.splitlines()[0].split(",")
            assert not ({"reporter", "partner"} <= set(header)), path.name
            assert "netwgt" not in header, path.name


# Second reading, 16 December 2026: the numbers whose wording changed are checked here.

def test_content_ranges_one_at_a_time_and_all_lines(built):
    e = built[2]
    oat = e["content_one_at_a_time"]
    y = max(e["content"]["central"])
    assert round(min(v[0] for v in oat.values()) / 1e6, 1) == 127.9
    assert round(max(v[1] for v in oat.values()) / 1e6, 1) == 130.3
    assert round(e["content"]["low"][y] / 1e6, 1) == 126.7 and round(e["content"]["high"][y] / 1e6, 1) == 131.3
    page = built[3]
    assert "gives 127.9 to 130.3 thousand tonnes, and moving all three together 126.7 to 131.3" in page


def test_october_2021_fall_is_42_percent_on_unrounded_months(built):
    ed = built[2]["episode_derived"]
    assert ed["low_month"] == "2021-10"
    assert round(-ed["sep_to_low"], 3) == 0.423


def test_cars_are_the_26_lines_of_8703_without_snow_vehicles_and_golf_cars():
    src = (HERE / "fetch_magnesium_comext.py").read_text(encoding="utf-8")
    codes = re.findall(r'"(8703\d{4})"', src)
    assert len(codes) == len(set(codes)) == 26
    assert not any(c.startswith("870310") for c in codes)
    goods = json.loads((HERE / "data" / "goods_2025.json").read_text(encoding="utf-8"))
    cars = goods["cars_2025_by_origin"]
    assert cars["EXT_EU27_2020"]["units"] == 4380512
    assert round(cars["CN"]["units"] / cars["EXT_EU27_2020"]["units"], 3) == 0.233


def test_factors_cited_to_table_42_match_the_table():
    # Bell (2017), Table 42, printed p. 69, read from the page image: average Mg content of Al alloys by application.
    table42 = {"buildings": 0.008, "automotive": 0.010, "aerospace": 0.020, "truck_rail_marine": 0.010, "cans": 0.016,
               "foil_other_packaging": 0.005, "machinery": 0.010, "cable": 0.001, "electrical_other": 0.001,
               "consumer_durables": 0.005, "other": 0.005, "destructive": 0.005, "weighted_average": 0.009}
    shipments = {"buildings": 2692, "automotive": 2863, "aerospace": 98, "truck_rail_marine": 1299, "cans": 1261,
                 "foil_other_packaging": 975, "machinery": 699, "cable": 474, "electrical_other": 487,
                 "consumer_durables": 353, "other": 209, "destructive": 319}
    assert abs(sum(shipments.values()) - 11728) <= 1  # the printed rows add to 11,729 (rounding in the source)
    weighted = sum(shipments[k] * table42[k] for k in shipments) / 11728
    assert round(weighted, 3) == table42["weighted_average"]
    f = json.loads((HERE / "data" / "content_factors.json").read_text(encoding="utf-8"))
    assert f["aluminium_semis"]["7605"]["central"] == table42["cable"]
    assert f["aluminium_goods"]["7614"]["central"] == table42["cable"]
    assert f["aluminium_semis"]["7606"]["central"] == table42["weighted_average"]
    assert f["aluminium_forms"]["benchmarks"]["bell2017_all_unwrought_alloys"] == table42["weighted_average"]
    assert f["aluminium_goods"]["7612"]["central"] == table42["cans"]
    assert f["aluminium_semis"]["7607"]["high"] == table42["foil_other_packaging"]
