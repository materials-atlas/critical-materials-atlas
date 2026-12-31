"""Tests for the tantalum note builder. Run from the repository root: python -m pytest tantalum-chain -q"""
from __future__ import annotations

import base64
import csv
from html import escape, unescape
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
    assert "Revision note · 31 December 2026" in page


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


# --- lower case for ore, 31 December 2026: a concentrate blended below the transport exemption ---------------------------

NEW_SOURCES = ("iaea_ssr6_2018", "iaea_ssr6_2025", "tic_norm_guide_2016", "tic_norm_page", "tic_senes_2007", "tic_bulletin_185", "tic_specs",
               "us_patent_6641641", "pilbara_2017", "ecb_exr")
NEW_QUOTES = (("exemption", "quote"), ("tic_guide", "quote"), ("tic_2021", "quote"), ("tic_2021", "quote_sand"), ("patent", "quote"),
              ("tic_specs", "quote_payable"), ("tic_specs", "quote_grade"))


def _text(fragment):
    return re.sub(r"\s+", " ", unescape(re.sub(r"<[^>]+>", " ", fragment)))


def _between(page, start, end):
    i = page.index(start)
    return page[i:page.index(end, i + len(start))]


def test_lower_case_for_ore_is_present(built):
    """Fails if the lower case, its section, its row or its dated note is missing, or if the three earlier grades were changed."""
    inputs, results, page = built
    g = inputs["europe"]["ore_grade_scenarios"]
    assert (g["ta2o5_low"], g["ta2o5_central"], g["ta2o5_high"]) == (0.2, 0.27, 0.35)
    assert g["ta2o5_blended"] == 0.10 and g["uv_threshold_eur_kg"] == 15
    eu = results["europe"]
    ore, mat = eu["content"]["ore"], eu["content_as_material"]
    assert [round(ore[k]) for k in ("blended", "low", "central", "high")] == [24, 48, 65, 84]
    assert [round(mat[k]) for k in ("blended", "low", "central", "high")] == [98, 122, 139, 158]
    assert eu["blending"]["exemption_bq_g"] == 10
    assert '<h2 id="blending">' in page and '<h2 id="revision-2026-12-31">Revision note · 31 December 2026</h2>' in page
    assert "Ore at concentrate unit values, lower case: blended for transport" in page
    assert "48 / 65 / 84" in page  # the row of the three grades is kept as it was
    assert 'href="#blending"' in page
    for key in NEW_SOURCES:
        assert escape(inputs["sources"][key]["url"], quote=True) in page, key
    for block, key in NEW_QUOTES:
        assert escape(inputs["europe"]["blending"][block][key]) in page, (block, key)


def test_lower_case_recomputed_from_the_tables(built):
    """Independent of the builder: tonnage, value, implied grade and lower-case content of 2025, from data/eu_annual.csv."""
    inputs, results, page = built
    kg = eur = low_kg = 0
    with (HERE / "data" / "eu_annual.csv").open(encoding="utf-8", newline="") as fh:
        for r in csv.DictReader(fh):
            if r["cn8"] in ("26159000", "2615XXXX") and r["year"] == "2025" and r["flow"] == "import" and r["origin"] != "Extra-EU total" and int(r["kg"]) > 0:
                uv = int(r["eur"]) / int(r["kg"])
                if uv >= 15:
                    kg, eur = kg + int(r["kg"]), eur + int(r["eur"])
                elif uv >= 8:
                    low_kg += int(r["kg"])
    price = inputs["us"]["price_tantalite_usd_kg_ta2o5"]["2025"]
    rate = inputs["europe"]["blending"]["usd_per_eur"]["years"]["2025"]
    ta = kg * 0.10 * inputs["ta_in_ta2o5"] / 1000
    implied = eur / kg * rate / price
    b = results["europe"]["blending"]
    assert abs(b["ore_t"] - ta) < 1e-9 and abs(b["years"]["2025"]["implied_grade"] - implied) < 1e-12 and b["years"]["2025"]["added_at_alt_kg"] == low_kg
    section = _text(_between(page, '<h2 id="blending">', '<h2 id="plants">'))
    assert f"At 10% the {kg / 1000:,.0f} tonnes of 2025 carried {ta:,.0f} tonnes of tantalum, against 48, 65 and 84 at the three grades" in section
    assert f"That grade was {100 * implied:.0f}% in 2025" in section
    assert f"the importer would have paid {implied / 0.10:.1f} times the USGS price" in section
    assert f"such a concentrate is worth {0.10 * price / rate:,.1f} euros a kilogram, just above the line of 15" in section
    assert f"would add {low_kg / 1000:,.0f} tonnes in 2025 ({100 * low_kg / kg:.1f}% of the tonnage counted)" in section
    assert f'<td class="n">{kg / 1000:,.0f}</td><td class="n">{eur / kg:,.1f}</td><td class="n">{price:,.0f}</td>' in page


def test_no_typed_number_in_the_lower_case_text(built):
    """Every number in the new finding, section and note comes from the record; a figure typed into the text, which could
    drift from the record, fails here. The few typed constants that are not results are listed."""
    inputs, results, page = built
    eu, E = results["europe"], inputs["europe"]
    b, g, t = eu["blending"], E["ore_grade_scenarios"], E["blending"]["tic_2007"]
    ore, mat, y = eu["content"]["ore"], eu["content_as_material"], b["years"]
    t5 = t["table_b5"]
    p = lambda x: f"{100 * x:.0f}%"  # noqa: E731
    n = lambda x, d=0: f"{x:,.{d}f}"  # noqa: E731
    A, lots = b["largest_alt_row"], b["low_lots_confidential"]
    allowed = {p(g[k]) for k in ("ta2o5_low", "ta2o5_central", "ta2o5_high", "ta2o5_blended")}
    allowed |= {n(ore[k]) for k in ore} | {n(mat[k]) for k in mat}
    allowed |= {n(eu["content"]["capacitors"]["central"] + eu["inside"]["notebooks"]["t"]["central"]),
                n(eu["content"]["capacitors"]["low"] + eu["inside"]["notebooks"]["t"]["low"])}
    allowed |= {str(b["exemption_bq_g"]), str(E["blending"]["exemption"]["table_value_bq_g"]), str(g["uv_threshold_eur_kg"]), str(g["screen_alt_eur_kg"])}
    allowed |= {str(t["shipments_tantalite"]), p(t["share_above_10"])} | {f"{v:g}" for v in t["total_bq_g"].values()}
    allowed |= {f"{v:g}%" for v in t5["ta2o5_pct"].values()} | {str(v) for v in t5.values() if isinstance(v, int)}
    allowed |= {f'{t5["bq_g_per_pct_ta2o5"]["median"]:.2f}', f'{b["activity_central_at_median_bq_g"]:.1f}'} | {p(v) for v in b["grade_at_exemption"].values()}
    allowed |= {str(v) for v in E["blending"]["tic_2021"]["range_bq_g"]} | {p(E["blending"]["usgs_trade_grade"]["value"])}
    allowed |= {f'{E["blending"]["primary_concentrate"][k]}%' for k in ("low_pct", "high_pct")}
    for yr, v in y.items():
        allowed |= {yr, n(v["kg"] / 1000), n(v["eur_kg"], 1), n(v["price_usd_kg_ta2o5"]), f'{v["usd_per_eur"]:.3f}', p(v["implied_grade"]), n(v["blended_eur_kg"], 1),
                    p(v["screen_grade"]), n(v["added_at_alt_kg"] / 1000), f'{100 * v["added_at_alt_kg"] / v["kg"]:.1f}%'}
        allowed |= {p(o["implied_grade"]) for o in v["origins"].values()}
    allowed |= {f'{b["price_ratio_last"]:.1f}', p(b["screen_alt_grade"]), n(A["kg"] / 1000), n(A["eur_kg"], 1), n(A["months_low_kg"] / 1000), n(A["months_low_max_eur_kg"], 1),
                n(A["months_high_kg"] / 1000), n(A["months_high_min_eur_kg"]), n(eu["ore_grade"]["visible_candidate_kg"]["2025"] / 1000),
                n(b["low_lots_published_last"][0]["kg"] / 1000, 1), n(b["low_lots_published_last"][0]["eur_kg"], 1), str(len(lots)), n(sum(x["kg"] for x in lots) / 1000),
                p(min(x["implied_grade"] for x in lots)), p(max(x["implied_grade"] for x in lots)), str(len(y))}
    # typed constants: dates of documents and notes, Class 7, the isotopes, "9% or 10%", the numbers inside source labels, and the 27 of EU-27
    typed = {"2007", "2021", "2026", "2000", "2016", "2017", "2018", "7", "238", "232", "9%", "10%", "16", "31", "20", "185", "6,641,641", "27"}
    quotes = [E["blending"][block][key] for block, key in NEW_QUOTES]
    finding = re.search(r"<li><strong>If the concentrate was blended down.*?</li>", page, re.S).group(0)
    parts = {"finding": finding, "section": _between(page, '<h2 id="blending">', '<h2 id="plants">'),
             "note": _between(page, '<h2 id="revision-2026-12-31">', "<!-- research-studies:start")}
    token = re.compile(r"\d[\d,]*(?:\.\d+)?%?")
    for name, fragment in parts.items():
        text = _text(fragment)
        for q in quotes:  # the words of a source are checked against the inputs by the test above, not against the results
            text = text.replace(q, " ")
        text = re.sub(r"(Ta|Nb)2O5|U3O8|ThO2", " ", text)
        found = {m.group(0).rstrip(",") for m in token.finditer(text)}
        stray = {x for x in found if x not in allowed and x not in typed}
        assert not stray, (name, sorted(stray))
