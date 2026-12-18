"""Tests of the vanadium study. Run from the repository root: python -m pytest vanadium-chain -q"""
from __future__ import annotations

import base64
import csv
import json
import re
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
PAGE = HERE / "vanadium-chain.html"
DATA = HERE / "data"


def build():
    subprocess.run([sys.executable, str(HERE / "record_vanadium.py")], check=True, capture_output=True)


def text():
    return PAGE.read_text(encoding="utf-8")


def test_builder_runs_and_fills_every_placeholder():
    build()
    html = text()
    assert not re.search(r"\$[a-z_]+", html)
    assert "revised <time datetime=\"2026-12-16\">16 December 2026</time>" in html


def test_head_keeps_canonical_and_favicons():
    html = text()
    assert '<link rel="canonical" href="https://criticalmaterialsatlas.org/vanadium-chain/vanadium-chain">' in html
    assert 'href="/favicon.svg"' in html and 'apple-touch-icon' in html
    assert ".table-wrap th, .table-wrap td { min-width: 4.5rem; vertical-align: top; }" in html


def test_every_table_is_wrapped_and_has_a_question():
    html = text()
    tables = html.count("<table>")
    assert tables == html.count('<div class="table-wrap" tabindex="0" role="region" aria-label=')
    for cap in re.findall(r"<caption>(.*?)</caption>", html, flags=re.S):
        assert "?" in cap, cap[:80]


def test_question_answer_and_findings_open_the_page():
    html = text()
    assert html.index("<strong>Question.</strong>") < html.index('<ol class="findings">') < html.index('id="europe"')
    answer = re.search(r"<strong>Answer\.</strong>(.*?)</p>", html, flags=re.S).group(1)
    assert len(re.findall(r"[.!?](\s|$)", answer.strip())) == 3


def test_no_web_archive_or_withdrawn_source():
    html = text()
    assert "web.archive.org" not in html and "nzsteel" not in html


def test_modelled_figures_are_labelled():
    html = text()
    for key in ("of the vanadium in the EU", "Vanadium inside imported goods"):
        i = html.index(key)
        assert "Modelled" in html[max(0, i - 2500):i + 200]


def test_data_files_follow_the_site_rules():
    for path in DATA.glob("*.csv"):
        with path.open(encoding="utf-8") as f:
            header = next(csv.reader(f))
        assert not ("reporter" in header and "partner" in header), path.name
        assert "netwgt" not in header, path.name


def test_eu_imports_match_the_sister_study_for_ferrovanadium():
    sister = HERE.parent / "steel-alloys-chain" / "data" / "eu_imports_by_origin.csv"
    if not sister.exists():
        return
    def read(p):
        with p.open(encoding="utf-8") as f:
            return {(r["year"], r["origin"]): (r["kg"], r["eur"]) for r in csv.DictReader(f) if r["cn8"] == "72029200"}
    assert read(DATA / "eu_imports_by_origin.csv") == read(sister)


def test_sourcing_links_schema():
    d = json.loads((DATA / "sourcing_links.json").read_text(encoding="utf-8"))
    assert d["schema"] == "sourcing-links/1"
    need = {"id", "buyer", "buyer_country", "seller", "seller_country", "product", "stage", "relation", "period", "share", "quote", "source", "locator", "class", "europe", "china"}
    for link in d["links"]:
        assert need <= set(link), link["id"]
        assert link["source"] in d["sources"], link["id"]
        assert link["class"].split(" (")[0] in d["definitions"]["classes"], link["class"]
        if link["class"] == "inference from trade":
            assert link["seller"].startswith("none named") or "exporters" in link["seller"] or "importers" in link["buyer"]


def test_three_layers_block_in_the_evidence_json():
    d = json.loads((HERE / "out" / "vanadium_chain.json").read_text(encoding="utf-8"))
    rows = d["three_layers"]["rows"]
    assert [r["stage"] for r in rows] == ["Slag, ore and residues", "Vanadium oxide", "Ferrovanadium"]
    for r in rows:
        assert {"layer1", "layer2", "layer3"} <= set(r)
    assert set(d["chokepoint"]) >= {"product", "stage", "mechanism", "physics", "holder", "share", "control", "conf"}
    assert d["chokepoint"]["mechanism"] == "byproduct"


def test_no_private_words_or_paths():
    words = [base64.b64decode(w).decode() for w in ("Y2xhdWRl", "YW50aHJvcGlj", "Y2hhdGdwdA==", "b3BlbmFp", "Z3Jvaw==", "Y29kZXg=", "cmV2aWV3ZXI=")]
    home = "C:" + "\\" + "Us" + "ers"
    for path in list(HERE.glob("*.py")) + list(HERE.glob("*.md")) + list(HERE.glob("*.in")) + list(DATA.glob("*")) + [PAGE]:
        if path.name == Path(__file__).name or path.is_dir():
            continue
        body = path.read_text(encoding="utf-8").lower()
        assert home.lower() not in body, path.name
        for w in words:
            assert not re.search(r"\b" + re.escape(w) + r"\b", body), (path.name, w)


def test_second_reading_fixes_hold():
    d = json.loads((HERE / "out" / "vanadium_chain.json").read_text(encoding="utf-8"))
    c = d["results"]["europe"]["contained"]
    # Russian slag of 2024 counts for Russia in the low case too
    assert 0.44 < c["2024"]["russia_share"][0] < 0.46 and c["2024"]["russia_slag_t"][0] > 1000
    assert 0.46 < c["2025"]["russia_share"][0] < 0.48
    g = d["results"]["europe"]["goods"]
    assert g["tool"]["v_t"][0] == 0 and g["hss"]["v_t"][0] == 0
    assert 2600 < g["oat"]["tool_hss_grades"][0] < 2800
    html = text()
    assert "45% to 59%" in html and "74.8% for US ferrovanadium imports" in html
    assert "Nižší výroba oproti stanovenému ročnímu plánu" in html
    assert "all EU imports of vanadium products" not in html and "the unit-value signal is a signal" not in html
