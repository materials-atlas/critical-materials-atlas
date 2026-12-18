"""Tests of the manganese study: the builder runs offline, every sentence check passes, and the published files keep the house rules.

Run from the repository root:  python -m pytest manganese-chain -q
"""
from __future__ import annotations

import base64
import csv
import importlib.util
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))


def load_builder():
    spec = importlib.util.spec_from_file_location("record_manganese", HERE / "record_manganese.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def build_page():
    m = load_builder()
    inputs = m.load(m.INPUTS)
    r = m.evaluate(inputs)
    return m, inputs, r, m.render(inputs, r)


def test_builder_checks_pass_and_page_is_filled():
    _, _, r, page = build_page()
    assert "$" not in re.sub(r"<script.*?</script>", "", page, flags=re.S).replace("US$", ""), "an unfilled template name is left"
    assert "<h1>" in page and "The question this note answers" in page
    assert r["europe"]["n_links"] == len(json.loads((HERE / "data" / "sourcing_links.json").read_text(encoding="utf-8"))["links"])


def test_every_table_is_wrapped_and_labelled():
    _, _, _, page = build_page()
    tables = page.count("<table")
    wrapped = len(re.findall(r'<div class="table-wrap" tabindex="0" role="region" aria-label="[^"]+">\s*<table', page))
    assert tables == wrapped
    assert ".table-wrap th, .table-wrap td { min-width: 4.5rem; vertical-align: top; }" in page
    assert 'rel="icon" href="/favicon.svg"' in page


def test_three_layers_block():
    m, _, r, _ = build_page()
    rows = r["europe"]["three_layers"]
    assert [x["stage"] for x in rows][:2] == ["Ore", "Ferromanganese and ferro-silico-manganese"]
    for x in rows:
        assert x["layer1"]["basis"] and x["layer2"]["basis"]


def test_sourcing_links_follow_the_schema():
    d = json.loads((HERE / "data" / "sourcing_links.json").read_text(encoding="utf-8"))
    need = {"id", "buyer", "buyer_country", "seller", "seller_country", "product", "stage", "relation", "period", "share", "quote",
            "translation", "source", "locator", "class", "europe", "china"}
    ids = set()
    for link in d["links"]:
        assert need <= set(link), link["id"]
        assert link["source"] in d["sources"], link["id"]
        assert link["class"] in d["definitions"]["classes"], link["id"]
        assert link["id"] not in ids
        ids.add(link["id"])


def test_data_files_pass_the_publication_guard():
    for f in (HERE / "data").glob("*.csv"):
        with f.open(encoding="utf-8", newline="") as fh:
            head = next(csv.reader(fh))
        assert not ({"reporter", "partner"} <= set(head)), f.name
        assert "netwgt" not in head, f.name


def test_no_fragment_saved_as_html_and_names_of_scripts():
    for f in HERE.rglob("*.html"):
        assert f.name in ("manganese-chain.html", "library.html"), f.name
    for f in HERE.glob("*.py"):
        text = f.read_text(encoding="utf-8")
        if f.name != Path(__file__).name and ("urlopen" in text or "import requests" in text):
            assert any(k in f.name for k in ("fetch_", "pull_")), f.name


def test_anonymity_of_published_files():
    # the word list is encoded so that this file does not itself carry the words
    words = base64.b64decode("Y2xhdWRlLGFudGhyb3BpYyxvcGVuYWksY2hhdGdwdCxncm9rLGNvZGV4LGdlbWluaSxsbG0sYXNzaXN0YW50").decode().split(",")
    local = "C:" + "\\" + "Us" + "ers"
    for f in list(HERE.glob("*.py")) + list(HERE.glob("*.md")) + list(HERE.glob("*.in")) + [HERE / "manganese-chain.html"] + list((HERE / "data").glob("*")):
        if f.name == "test_record_manganese.py" or not f.is_file():
            continue
        text = f.read_text(encoding="utf-8", errors="replace")
        low = text.lower()
        for w in words:
            assert not re.search(r"\b" + w + r"\b", low), (f.name, w)
        assert local not in text and "Us" + "ers/" not in text, f.name


def test_second_reading_figures():
    """figures corrected on 16 December 2026 after a second reading: each is recomputed from the data"""
    _, _, r, page = build_page()
    text = " ".join(re.sub(r"<[^>]+>", " ", page).split())
    e = r["europe"]
    sg = e["safeguard"]["lines"]
    # the safeguard sentence: ferromanganese fell from every large origin; South Africa and Malaysia rose for ferro-silico-manganese
    assert all(sg["femn"][o]["change"] < 0 for o in ("Norway", "India", "Malaysia", "South Africa"))
    assert sg["simn"]["South Africa"]["change"] > 0 and sg["simn"]["Malaysia"]["change"] > 0
    assert "South Africa 55%" in text and "Malaysia's from 3 to 17 thousand tonnes" in text
    # the Netherlands: largest declarant of each alloy line, 39% of the alloy mass together, not a majority
    L = e["lines"]
    g3 = ("femn_hc", "femn_ref", "simn")
    nl = sum(L[g]["kg"] * dict(L[g]["members"])["Netherlands"] for g in g3) / sum(L[g]["kg"] for g in g3)
    assert 0.38 < nl < 0.40 and "(39% of the alloy mass together)" in text
    # SCRREEN's ore suppliers as shares of imports alone (Romania's 3% left out)
    assert "they become 49% and 40%" in text
    # import reliance from the factsheet's own two figures: 212 / (212 + 10.5)
    assert round(100 * 212 / (212 + 10.5)) == 95 and "imports are 95% of mine output plus imports" in text
    # the deck: 0.5% of China's 2023 alloy output exported; 68% of 2024 exports under heading 8111
    assert round(100 * r["alloys_2023"]["china_exports_over_output"], 1) == 0.5
    assert "exported 0.5% of them" in text and "in 2024 it shipped 68% by weight" in text


def test_us_record_scenario_is_the_highest_for_gabon():
    """the US record gives Gabonese ore more manganese than the ceiling's sinter grade, so that scenario is not a middle one"""
    _, _, r, page = build_page()
    c = r["europe"]["content"]
    g = r["europe"]["us_grades"]["Gabon"]
    assert g["pooled"] > 0.56 and g["high"] > 0.6319  # sinter grade; manganese share of MnO2
    assert c["ore"]["us_record"] > c["ore"]["ceiling"] > c["ore"]["floor"]
    assert "middle scenario" not in page and "in the US-record one" in page
