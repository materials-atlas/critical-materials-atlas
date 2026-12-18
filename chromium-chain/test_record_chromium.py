"""Tests of the chromium builder and its data files. Run from the repository root:
    python -m pytest chromium-chain -q
"""
from __future__ import annotations

import base64
import csv
import importlib.util
import json
import re
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
spec = importlib.util.spec_from_file_location("record_chromium", HERE / "record_chromium.py")
record_chromium = importlib.util.module_from_spec(spec)
spec.loader.exec_module(record_chromium)

INPUTS = record_chromium.load(record_chromium.INPUTS)
RESULTS = record_chromium.evaluate(INPUTS)
record_chromium.EUROPE = record_chromium.chain_europe.run()
EU = record_chromium.EUROPE[1]
PAGE = record_chromium.render(INPUTS, RESULTS)


def text(html):
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", html))


def test_page_is_filled_and_keeps_its_address_and_title():
    assert not re.search(r"\$[a-z_]{2,}", PAGE)
    assert '<link rel="canonical" href="https://criticalmaterialsatlas.org/chromium-chain/chromium-chain">' in PAGE
    assert "<h1>The EU made about half the ferrochromium it took in 2025 and bought half its imports from South Africa</h1>" in PAGE
    assert '<time datetime="2026-12-16">16 December 2026</time>' in PAGE
    assert '<link rel="icon" href="/favicon.svg" type="image/svg+xml">' in PAGE


def test_dated_texts_are_kept():
    for t in ("Revision note · 28 November 2026", "Revision note · 16 December 2026"):
        assert t in PAGE


def test_question_answer_and_findings_open_the_page():
    body = PAGE[PAGE.index("<article>"):]
    assert body.index("Question.") < body.index("<h2>Findings</h2>") < body.index("three layers")
    answer = text(body[body.index("Answer."):body.index("</section>")])
    sentences = [s for s in answer[len("Answer."):].strip().split(". ") if s.strip()]
    assert len(sentences) == 3, sentences


def test_data_files_have_no_forbidden_columns():
    for path in (HERE / "data").glob("*.csv"):
        with path.open(encoding="utf-8") as f:
            header = next(csv.reader(f))
        assert not ({"reporter", "partner"} <= set(header)), path.name
        assert "netwgt" not in header, path.name


def test_same_series_as_the_steel_alloys_study():
    lines = EU["lines"]
    assert round(lines["fecr_hc"]["2025"]["kg"] / 1000) == 454628
    assert round(lines["fecr_lc"]["2025"]["kg"] / 1000) == 51982
    assert round(lines["ore"]["2025"]["kg"] / 1000) == 207384
    assert round(EU["hc_cr"]["central_t"] / 1000) == 248
    sister = ROOT / "steel-alloys-chain" / "out" / "steel_chain.json"
    if sister.exists():
        s = json.loads(sister.read_text(encoding="utf-8"))["results"]["europe"]
        assert round(s["fc_contained"]["central_t"] / 1000) == round(EU["hc_cr"]["central_t"] / 1000)
        assert round(s["ore_cr"]["central_t"] / 1000) == round(EU["material_cr"]["ore"]["central_t"] / 1000)
        assert round(s["stainless"]["imports_t"] / 1000) == round(EU["goods"]["steel_import"]["kg"] / 1e6)


def test_modelled_ranges_are_ordered_and_labelled():
    for k, v in EU["material_cr"].items():
        assert v["low_t"] <= v["central_t"] <= v["high_t"] + 1e-6, k
    for k, v in EU["goods"].items():
        if isinstance(v, dict) and "kg" in v:
            assert v["low_t"] <= v["high_t"], k
    assert "All results in this section are <strong>Modelled</strong>" in PAGE


def test_member_states_add_to_eu_totals():
    tot = EU["lines"]["fecr_hc"]["2025"]["kg"]
    s = 0
    with (HERE / "data" / "eu_members_annual.csv").open(encoding="utf-8") as f:
        for r in csv.DictReader(f):
            if r["cn8"] in ("72024110", "72024190") and r["year"] == "2025" and r["origin"] == "Extra-EU total":
                s += int(r["kg"])
    assert abs(s - tot) <= 0.002 * tot


def test_sourcing_links_follow_the_schema():
    d = json.loads((HERE / "data" / "sourcing_links.json").read_text(encoding="utf-8"))
    fields = {"id", "buyer", "buyer_country", "seller", "seller_country", "product", "stage", "relation", "period", "share",
              "quote", "source", "locator", "class", "europe", "china"}
    for link in d["links"]:
        assert set(link) == fields
        assert link["source"] in d["sources"]
        assert link["class"] in d["definitions"]["classes"]


def test_three_layers_in_the_json():
    out = json.loads((HERE / "out" / "chromium_chain.json").read_text(encoding="utf-8"))
    assert {r["stage"] for r in out["three_layers"]["rows"]} == {"Chromite ore", "Ferrochromium", "Chromium metal", "Chromium chemicals", "Stainless steel"}
    assert out["chokepoint"]["mechanism"] == "thermodynamic"


def test_every_table_is_wrapped_and_has_a_question():
    tables = re.findall(r"<table>.*?</table>", PAGE, flags=re.S)
    assert PAGE.count('<div class="table-wrap" tabindex="0" role="region"') >= len(tables) - 1
    eu_part = PAGE[PAGE.index("Question."):PAGE.index("<h2>The world record</h2>")]
    for cap in re.findall(r"<caption>(.*?)</caption>", eu_part, flags=re.S):
        assert "?" in cap, cap[:80]


def test_no_names_or_paths_in_the_study_files():
    words = [base64.b64decode(w).decode() for w in ("Y2xhdWRl", "YW50aHJvcGlj", "Y2hhdGdwdA==", "b3BlbmFp", "Z3Jvaw==", "Y29kZXg=")]
    path_mark = "C:" + "\\" + "Us" + "ers"
    for path in list(HERE.glob("*.py")) + list(HERE.glob("*.json")) + list(HERE.glob("*.md")) + list(HERE.glob("*.in")) + list((HERE / "data").glob("*")):
        if path.name == Path(__file__).name:
            continue
        body = path.read_text(encoding="utf-8", errors="replace")
        low = body.lower()
        for w in words:
            assert not re.search(r"\b" + w + r"\b", low), (path.name, w)
        assert path_mark not in body and "C:/" + "Us" + "ers" not in body, path.name


# ------------------------------------------------------------------ second reading, 16 December 2026
NICKEL = ROOT / "nickel-chain"


def test_chromium_in_stainless_is_the_nickel_studys_figure():
    """Same imports, same scenarios: the chromium inside imported stainless steel equals the nickel study's, to the tonne."""
    nk = json.loads((NICKEL / "out" / "nickel_chain.json").read_text(encoding="utf-8"))["results"]["stainless"]
    st = EU["goods"]["steel_import"]
    for s in "ABCD":
        assert abs(st["scenarios_t"][s] - nk["cr"][s]["2025"]["all"] / 1000) < 1e-6, s
    assert round(st["low_t"] / 1000) == 350 and round(st["central_t"] / 1000) == 353 and round(st["high_t"] / 1000) == 364
    # the figures as printed on the two pages
    npage = text((NICKEL / "nickel-chain.html").read_text(encoding="utf-8"))
    m = re.search(r"carried ([\d,]+) to ([\d,]+) thousand tonnes of chromium, about ([\d.]+)% of its weight under B", npage)
    assert m, "the nickel page's chromium sentence was not found"
    cpage = text(PAGE)
    assert f"({m.group(1)} to {m.group(2)} on the four grade-mix scenarios" in cpage
    assert f"Stainless steel, all lines of headings 7218 to 7223 2,051,197 353 ({m.group(1)} to {m.group(2)})" in cpage
    assert f"about {m.group(3)}% of the steel's weight under B" in cpage
    assert "The scenarios for its chromium are those of the atlas's nickel study" in cpage


def test_nickel_classes_of_the_stainless_lines_agree_with_the_nickel_study():
    mine = {x["code"]: x["nickel_class"] for x in json.loads((HERE / "data" / "stainless_lines.json").read_text(encoding="utf-8"))["lines"]}
    name = {"ge_2.5": "nickel 2.5% or more", "ni_28_31": "nickel 2.5% or more", "lt_2.5": "nickel under 2.5%", "not_stated": "no nickel split"}
    with (NICKEL / "data" / "stainless_lines.csv").open(encoding="utf-8") as f:
        for r in csv.DictReader(f):
            if r["cn8"] in mine and r["nickel_class"] in name:
                assert mine[r["cn8"]] == name[r["nickel_class"]], r["cn8"]


def test_scrreen_difference_is_in_the_tonnage():
    sc = record_chromium.chain_europe.load("europe_inputs.json")["scrreen3_hc_2024"]
    implied = sc["chromium_kt"] / sc["factor"]
    assert round(implied) == 393 and round(EU["hc_kg_2024"] / 1e6) == 361
    assert round(EU["hc_kg_2024"] / 1e6 * sc["factor"]) == 202 and round(EU["hc_cr_2024_t"] / 1000) == 199
    assert "which implies about 393 thousand tonnes of alloy; at 56% the tonnage read here would hold 202 thousand" in text(PAGE)


def test_smallest_quarters_and_dichromate_share():
    q = sorted(EU["quarters"], key=lambda x: x["kg"])
    assert [x["q"] for x in q[:2]] == ["2026 Q3", "2026 Q1"]
    assert round(q[0]["kg"] / 1000) == 59483 and round(q[1]["kg"] / 1000) == 59528
    d = EU["lines"]["dichromate"]["2025"]
    assert d["top"][0][0] == "South Africa" and round(100 * d["top"][0][1][0] / d["kg"]) == 83
    assert "South Africa supplied 83% by mass of the EU-27's 27,180 tonnes of sodium dichromate imports from outside the EU in 2025" in text(PAGE)
