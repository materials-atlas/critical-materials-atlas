"""Tests of the helium builder.

Run from the repository root:  python -m pytest helium-chain -q
"""
import base64
import copy
import csv
import glob
import json
import os
import re
import sys

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import record_helium as m  # noqa: E402


@pytest.fixture(scope="module")
def built():
    inputs = m.load(m.INPUTS)
    base = m.evaluate(inputs)
    eu = m.evaluate_europe(inputs, base)
    page = m.render(inputs, base, eu)
    return inputs, base, eu, page


def load(name):
    with open(os.path.join(HERE, "data", name), encoding="utf-8") as f:
        return json.load(f)


def test_page_builds_and_passes_its_own_checks(built):
    page = built[3]
    m.page_checks(page)
    assert not re.search(r"\$[a-z_]", page)


def test_page_opens_with_the_question_and_findings(built):
    page = built[3]
    q, f, w = page.index('id="question"'), page.index('id="findings"'), page.index('id="world"')
    assert q < f < w
    for anchor in ("lines", "weight", "members", "plants", "layers", "episode", "goods", "practice", "reference"):
        assert f'id="{anchor}"' in page


def test_every_table_states_its_question(built):
    page = built[3]
    for cap in re.findall(r"<caption>(.*?)</caption>", page, flags=re.S):
        assert "?" in cap, cap[:80]


def test_every_table_is_wrapped_for_phones(built):
    page = built[3]
    tables = page.count("<table")
    wrapped = len(re.findall(r'<div class="table-wrap" tabindex="0" role="region" aria-label="[^"]+">\s*<table', page))
    assert tables == wrapped
    assert ".table-wrap th, .table-wrap td { min-width: 4.5rem; vertical-align: top; }" in page


def test_content_readings_are_bounded_and_ordered(built):
    eu = built[2]
    s = eu["scenarios"]["2024"]
    assert s["declared_less_low_value"] < s["declared"] < s["mass_as_helium"] < s["factsheet_method"]
    assert eu["below_pure"]


def test_a_failed_check_stops_the_build(built):
    inputs = copy.deepcopy(built[0])
    inputs["comext"]["extra_eu_helium"]["2024"]["total_eur"] *= 1.5
    with pytest.raises(SystemExit):
        m.evaluate_europe(inputs, built[1])


def test_shared_series_equal_the_silicon_study():
    """CN 2804 29 90 (neon, krypton, xenon) is also used by the silicon-chip study: values must match; a net mass may
    differ by a Eurostat revision of a few kilograms between the two extracts."""
    sister = os.path.join(os.path.dirname(HERE), "silicon-chip", "data", "eu_trade.json")
    if not os.path.exists(sister):
        pytest.skip("sister study not present")
    with open(sister, encoding="utf-8") as f:
        b = json.load(f)["annual"]["28042990"]
    a = load("eu_trade.json")["annual"]["28042990"]
    for y in b:
        for flow in ("imports", "exports"):
            assert a[y][flow]["eur"] == b[y][flow]["eur"], (y, flow)
            assert abs(a[y][flow]["kg"] - b[y][flow]["kg"]) <= 0.0001 * b[y][flow]["kg"] + 10, (y, flow)


def test_sourcing_links_follow_their_schema():
    s = load("sourcing_links.json")
    fields = {"id", "buyer", "buyer_country", "seller", "seller_country", "product", "stage", "relation", "period", "share",
              "quote", "source", "locator", "class", "europe", "china"}
    ids = set()
    for link in s["links"]:
        assert fields <= set(link), link["id"]
        assert link["source"] in s["sources"]
        assert link["class"] in s["definitions"]["classes"]
        assert link["id"] not in ids
        ids.add(link["id"])


def test_three_layers_block_is_written():
    with open(os.path.join(HERE, "out", "helium_chain.json"), encoding="utf-8") as f:
        d = json.load(f)
    assert len(d["three_layers"]["rows"]) == 3
    assert d["chokepoint"]["mechanism"] == "byproduct"


def test_data_csv_columns_pass_the_publication_guard():
    for path in glob.glob(os.path.join(HERE, "data", "*.csv")):
        with open(path, encoding="utf-8", newline="") as f:
            header = [h.strip().lower() for h in next(csv.reader(f))]
        assert not ("reporter" in header and "partner" in header), path
        assert "netwgt" not in header, path
    for path in glob.glob(os.path.join(HERE, "data", "*.json")):
        with open(path, encoding="utf-8") as f:
            assert '"netwgt"' not in f.read(), path


def test_study_files_name_no_person_path_or_tool():
    user_dir = "Us" + "ers"
    names = base64.b64decode("XGJDbGF1ZGVcYnxcYkdQVFxifFxiZ3Jva1xifFxiY29kZXhcYnxcYk9wZW5BSVxifFxiQW50aHJvcGljXGI=").decode()
    pattern = re.compile(r"[A-Za-z]:\\" + user_dir + "|C:/" + user_dir + "|" + names, re.I)
    paths = [m.TEMPLATE, m.INPUTS, m.ARTICLE, m.OUT] + glob.glob(os.path.join(HERE, "*.md")) + glob.glob(os.path.join(HERE, "*.py")) \
        + glob.glob(os.path.join(HERE, "data", "*"))
    for path in paths:
        with open(path, encoding="utf-8") as f:
            assert not pattern.search(f.read()), path


def test_second_reading_numbers(built):
    """Fixes of 16 December 2026: Polish output of 2024 in the balance, net-import reliance, NIST conversion, RMIS rise."""
    inputs, base, eu, page = built
    pl = load("eu_reference.json")["poland"]
    assert eu["poland_output_2024_mm3"] == pl["odolanow_purified_helium_2024_mm3"] == 2.66
    assert abs(eu["consumption_2024"]["declared"] - (eu["net_2024"]["declared"] + 2.66)) < 1e-9
    assert [round(100 * eu["reliance_2024"][k]) for k in ("declared_less_low_value", "declared", "mass_as_helium")] == [87, 90, 90]
    t = eu["totals"]
    assert round(t["2024"]["kg"] * eu["m3_per_kg"] / 1e6, 1) == 45.8
    o24, o25 = eu["origins"]["2024"], eu["origins"]["2025"]
    rise_cnch = o25["CN"]["kg"] + o25["CH"]["kg"] - o24["CN"]["kg"] - o24["CH"]["kg"]
    assert rise_cnch > t["2025"]["kg"] - t["2024"]["kg"] > 0
    assert "45.8 million cubic metres" in page and "6,294 tonnes" in page and "2.66 million cubic metres" in page
    assert "largest exporting plant" not in page and "purified there" not in page
