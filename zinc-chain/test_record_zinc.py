"""Tests for the zinc study: the builder's checks pass on the files in the repository, the page is complete, the
European tables add up, and the data files keep the shape the site's publication guard accepts. Run from the
repository root:
    python -m pytest zinc-chain -q
"""
from __future__ import annotations

import base64
import csv
import importlib.util
import json
from pathlib import Path
import re
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
SPEC = importlib.util.spec_from_file_location("record_zinc", HERE / "record_zinc.py")
rz = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(rz)
import europe_section as es  # noqa: E402

# words that must not appear in the study's files, base64-encoded so that this file does not carry them
_BANNED = [base64.b64decode(w).decode() for w in ("Y2xhdWRl", "YW50aHJvcGlj", "Z3Jvaw==", "Y29kZXg=", "Y2hhdGdwdA==", "b3BlbmFp")]
_HOME = "C:\\" + "Us" + "ers"


def build_parts():
    inputs = rz.load(rz.INPUTS)
    results = rz.evaluate(inputs)
    ei = es.load("europe_inputs.json")
    world = {"cn_mine": rz.pct(results["mine"]["2024"]["share"]["China"]), "cn_sm": rz.pct(results["smelter"]["china_2022"])}
    eu, trade = es.evaluate(ei, world)
    es.checks(eu, ei)
    return inputs, results, ei, eu, trade


def test_world_and_europe_checks_pass():
    inputs, results, ei, eu, _ = build_parts()
    assert results["mine"]["2024"]["ranked"][0] == "China"
    assert eu["groups"]["concentrate"]["top"][0][0] == "PE"


def test_origin_shares_add_up():
    _, _, _, eu, t = build_parts()
    for g in ("concentrate", "metal", "alloys"):
        for y in ("2019", "2022", "2025"):
            total = sum(v for (yy, gg, o), v in t.by_origin.items() if yy == y and gg == g)
            assert abs(total - t.imp[(y, g)]) < 1
    # monthly origin rows of a year add to the annual figure
    for g in ("concentrate", "metal"):
        m = sum(v for (p, gg, o), v in t.mon_o.items() if p.startswith("2024") and gg == g)
        assert abs(m - t.imp[("2024", g)]) < 1


def test_member_state_rows_add_to_the_eu_total():
    _, _, _, _, t = build_parts()
    for g in ("concentrate", "metal"):
        s = sum(v for (y, gg, i), v in t.importer.items() if y == "2025" and gg == g)
        assert abs(s - t.imp[("2025", g)]) < 1


def test_content_and_inside_goods_ranges_are_ordered():
    _, _, _, eu, _ = build_parts()
    c = eu["content"]
    assert c["imp_zn"]["low"] < c["imp_zn"]["mid"] < c["imp_zn"]["high"]
    z = eu["inside"]["zn"]
    assert z["all_low"] <= min(z["coat_low"], z["thick_low"]) <= z["central"] <= max(z["coat_high"], z["thick_high"]) <= z["all_high"]


def test_page_is_complete():
    inputs, results, ei, eu, _ = build_parts()
    page = rz.render(inputs, results, (eu, ei))
    rz.page_checks(page)
    assert not re.search(r"\$[a-z_]", page)
    assert '<link rel="canonical" href="https://criticalmaterialsatlas.org/zinc-chain/zinc-chain">' in page
    assert '<link rel="icon" href="/favicon.svg"' in page
    assert page.count("<table") == page.count("</table>")
    assert page.count("Question:") >= 20
    assert "The question: where does the EU get its zinc" in page


def test_data_files_pass_the_publication_guard():
    for path in (HERE / "data").glob("*.csv"):
        with path.open(encoding="utf-8", newline="") as f:
            cols = set(next(csv.reader(f)))
        assert not ({"reporter", "partner"} <= cols), path.name
        assert "netwgt" not in cols, path.name


def test_registers_and_links_are_sourced():
    ei = json.loads((HERE / "data" / "europe_inputs.json").read_text(encoding="utf-8"))
    for p in ei["plants"]:
        assert "capacity_t" in p and ("output" in p)
        assert all(k in ei["sources"] for k in p["sources"])
    for q in ei["quotes"].values():
        assert q["source"] in ei["sources"]
    links = json.loads((HERE / "data" / "sourcing_links.json").read_text(encoding="utf-8"))
    classes = set(links["definitions"]["classes"])
    for x in links["links"]:
        assert x["class"] in classes, x["id"]
        assert x["source"] in ei["sources"] or x["source"] == "comext", x["id"]
        for k in ("buyer", "seller", "relation", "period", "share", "quote", "europe", "china"):
            assert k in x, (x["id"], k)


def test_out_json_keeps_the_chokepoint_block_and_adds_three_layers():
    rz.build()
    d = json.loads((HERE / "out" / "zinc_chain.json").read_text(encoding="utf-8"))
    assert set(d["chokepoint"]) == {"product", "stage", "mechanism", "physics", "holder", "share", "control", "conf"}
    assert d["chokepoint"]["mechanism"] == "capability"
    assert len(d["three_layers"]["rows"]) == 4


def test_no_names_or_local_paths_in_study_files():
    for path in list(HERE.glob("*.py")) + list(HERE.glob("*.in")) + list(HERE.glob("*.md")) + list((HERE / "data").glob("*")):
        if path.name == Path(__file__).name or not path.is_file():
            continue
        text = path.read_text(encoding="utf-8", errors="replace")
        assert _HOME not in text, path.name
        low = text.lower()
        for w in _BANNED:
            assert not re.search(r"\b" + re.escape(w) + r"\b", low), (path.name, "banned word")


def test_second_reading_figures():
    """figures corrected on 16 December 2026 after a second reading, recomputed from the data"""
    inputs, results, ei, eu, _ = build_parts()
    page = " ".join(re.sub(r"<[^>]+>", " ", rz.render(inputs, results, (eu, ei))).split())
    # links: named and naming none add up to all links; a seller recorded as 'none named (...)' is not named
    links = eu["links"]
    named = sum(1 for x in links if es.names(x))
    assert named == 12 and len(links) - named == 6 and len(links) == 18
    assert not es.names({"seller": "none named (steel recycling furnaces)", "relation": "origin not stated"})
    assert "12 name a seller, origin or owner and 6 name none" in page
    # Germany's 2023 output was 300 tonnes, printed as 0.3 thousand
    assert "Germany (165 to 0.3 thousand tonnes)" in page
    # China: the 2022 smelter-mine gap is below the zinc in its concentrate imports at the low grade
    smi = inputs["smelter_2022"]
    gap = (smi["china_primary"] - smi["mine_china_2022"]) * 1000
    assert results["trade_defects"]["china_conc_imports_2022_t"] * eu["content"]["grade_low"] > gap
    # the title's "exported almost none of its metal": 2024 exports against its 2022 smelter output
    u = results["trade_by_weight"]["unwrought"]
    own = results["china_unwrought_export_share"] * u["world_tonnes"] / (smi["rows"]["China"] * 1000)
    assert own < 0.005 and "0.2% of the 6.36 million tonnes its smelters made in 2022" in page
    # the suppliers list is the two largest of each market, Mexico and India included
    assert "Canada and Mexico (United States)" in page and "Peru and India (Japan)" in page
    # the Budel stop is given in the company's words, not as a finding
    assert "Nyrstar wrote: “Chinese overcapacity" in page and "names “Chinese overcapacity”" not in page
