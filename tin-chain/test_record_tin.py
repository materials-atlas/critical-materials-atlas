"""Tests of the tin study builder.

Run from the repository root:  python -m pytest tin-chain -q
"""
import base64
import csv
import glob
import json
import os
import re
import sys

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import europe_section as eu  # noqa: E402
import record_tin as m  # noqa: E402


@pytest.fixture(scope="module")
def built():
    inputs = m.load(m.INPUTS)
    results = m.evaluate(inputs)
    d = eu.load()
    r = eu.evaluate(d)
    eu.checks(d, r)
    world = {"mine_cn": results["mine"]["2024"]["share"]["China"], "smelter_cn": results["smelter_2023"]["share"]["China"]}
    refs = "".join(f'\n    <li><a href="{m.escape(s["url"], quote=True)}">{m.escape(s["title"])}</a> · {m.escape(s["vintage"])}</li>'
                   for s in d["x"]["sources"].values())
    page = m.render(inputs, results, eu.render(d, r, world), refs)
    m.page_checks(page)
    return inputs, results, d, r, page


def test_page_is_current(built):
    page = built[4]
    with open(m.ARTICLE, encoding="utf-8") as f:
        assert f.read() == page, "tin-chain.html is stale: run python tin-chain/record_tin.py"


def test_title_address_head_kept(built):
    page = built[4]
    assert f"<h1>{m.TITLE}</h1>" in page
    assert '<link rel="canonical" href="https://criticalmaterialsatlas.org/tin-chain/tin-chain">' in page
    assert 'rel="icon" href="/favicon.svg"' in page
    assert ".table-wrap th, .table-wrap td { min-width: 4.5rem; vertical-align: top; }" in page
    assert "Revision note · 29 November 2026" in page and "Revision note · 16 December 2026" in page
    assert not re.search(r"\$[a-z_]", page)


def test_question_and_answer_open_the_page(built):
    page = built[4]
    art = page.split("<article>", 1)[1]
    assert art.lstrip().startswith("<h2>The question and the answer</h2>")
    answer = re.search(r"<strong>Answer\.</strong>(.*?)</p>", art, re.S).group(1)
    assert len(re.findall(r"[.!?](?:\s|$)", answer.strip())) == 3


def test_every_table_states_its_question_and_is_wrapped(built):
    page = built[4]
    for cap in re.findall(r"<caption>(.*?)</caption>", page, re.S):
        if "eu_" in cap:
            continue
    eu_part = page.split("<h2>The world chain</h2>")[0]
    for cap in re.findall(r"<caption>(.*?)</caption>", eu_part, re.S):
        assert cap.startswith("Question:"), cap[:80]
    for t in re.finditer(r"<table>", page):
        before = page[max(0, t.start() - 200):t.start()]
        assert 'class="table-wrap"' in before


def test_modelled_figures_are_labelled(built):
    page = built[4]
    for heading in ("Tin inside goods", "What the customs lines hold"):
        i = page.find(heading)
        assert i > 0
        assert "Modelled" in page[i:i + 20000]


def test_findings_numbers_come_from_data(built):
    r, page = built[3], built[4]
    assert eu.pct(r["origins"]["2025"]["origins"]["Indonesia"]["share"]) in page
    assert eu.t(r["episode"]["2024-04"]["indonesia_kg"]) in page
    assert eu.t(r["goods_total"]["imports_low_kg"]) in page


def test_three_layers_and_links(built):
    d, r = built[2], built[3]
    with open(os.path.join(HERE, "out", "tin_chain.json"), encoding="utf-8") as f:
        data = json.load(f)
    assert "three_layers" in data and len(data["three_layers"]["rows"]) == 5
    assert data["chokepoint"]["mechanism"] == "governance"
    links = d["links"]
    classes = set(links["definitions"]["classes"])
    sources = set(d["x"]["sources"])
    need = ("id", "buyer", "buyer_country", "seller", "seller_country", "product", "stage", "relation", "period", "share",
            "quote", "source", "locator", "class", "europe", "china")
    ids = set()
    for link in links["links"]:
        for k in need:
            assert k in link, (link.get("id"), k)
        assert link["class"] in classes
        assert link["source"] in sources
        assert link["id"] not in ids
        ids.add(link["id"])
        if link["class"] == "inference from trade":
            assert "not named" in link["buyer"]


def test_data_files_pass_the_publication_guard():
    for path in glob.glob(os.path.join(HERE, "data", "*.csv")):
        with open(path, encoding="utf-8") as f:
            head = next(csv.reader(f))
        assert not ({"reporter", "partner"} <= set(head)), path
        assert "netwgt" not in head, path


def test_bulk_derivation_rules():
    # the United Kingdom is outside the EU in 2019 too: it must appear as an origin of 2019 imports
    with open(os.path.join(HERE, "data", "eu_annual.csv"), encoding="utf-8") as f:
        rows = [r for r in csv.DictReader(f) if r["cn8"] == "80011000" and r["period"] == "2019" and r["flow"] == "import"]
    assert any(r["origin"] == "United Kingdom" and int(r["kg"]) > 1_000_000 for r in rows)


def test_no_private_words_or_paths():
    words = [base64.b64decode(w).decode() for w in (
        "Y2xhdWRl", "YW50aHJvcGlj", "b3BlbmFp", "Y2hhdGdwdA==", "Z3Jvaw==", "Y29kZXg=", "Y29waWxvdA==", "Z2VtaW5p")]
    path_hint = "C:" + chr(92) + "Us" + "ers"
    files = [p for p in glob.glob(os.path.join(HERE, "**", "*"), recursive=True)
             if os.path.isfile(p) and p.endswith((".py", ".json", ".md", ".in", ".csv", ".html")) and "__pycache__" not in p]
    for p in files:
        with open(p, encoding="utf-8", errors="replace") as f:
            text = f.read()
        low = text.lower()
        for w in words:
            assert not re.search(r"\b" + re.escape(w) + r"\b", low), (os.path.basename(p), "a private word")
        assert path_hint.lower() not in low and "c:/us" + "ers" not in low, os.path.basename(p)


def test_second_reading_numbers(built):
    """Second reading, 16 December 2026: each corrected sentence carries the number the data give."""
    d, r, page = built[2], built[3], built[4]
    b = r["balance"]["2025"]
    net = b["imports_kg"] - b["exports_kg"]
    lo_out, hi_out = net / (net + b["production_kg"] - 5_000_000), net / (net + b["production_kg"] + 5_000_000)
    assert round(100 * lo_out) == 70 and round(100 * hi_out) == 54  # lower output, higher reliance
    assert "with output of 10,000 or 20,000 tonnes, reliance in 2025 would read 70% or 54%" in page
    ep = r["episode"]
    assert round(r["episode_trough_total_kg"] / 1000) == 2175 and round(r["episode_base_total_kg"] / 1000) == 2289
    assert round(ep["2024-04"]["total_kg"] / 1000) == 2295 and "(April alone: 2,295 tonnes)" in page
    tp = r["tinplate"]
    assert round((tp["tin_exp_low_kg"] - tp["tin_imp_low_kg"]) / 1000) == 1760
    assert round((tp["tin_exp_high_kg"] - tp["tin_imp_high_kg"]) / 1000) == 7041
    assert "imports 139 times larger in 2018, 4,802 times in 2022 and 1,077 times in 2024" in page
    assert "equal to 40% of its smelter output of 177,000 tonnes" in page and "34,000 tonnes, to 19%" in page
    o = r["origins"]["2025"]["origins"]
    assert sum(1 for k, v in o.items() if k != "Other origins" and v["share"] >= 0.05) == 6
    assert "RMIS puts 99.7% of the EU's refined output of 2021" in page
