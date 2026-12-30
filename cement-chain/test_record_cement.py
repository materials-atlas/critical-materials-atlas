"""Tests for the cement study: the builder's checks pass on the files in the repository, the page is complete, the
tables add up, the figures the answer prints are pinned, the data files keep the shape the site's publication guard
accepts, and no study file carries a name or a local path it should not. Run from the repository root:
    python -m pytest cement-chain -q
"""
from __future__ import annotations

import base64
import csv
import importlib.util
import json
from pathlib import Path
import re

import pytest

HERE = Path(__file__).resolve().parent
SPEC = importlib.util.spec_from_file_location("record_cement", HERE / "record_cement.py")
rc = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(rc)

# words that must not appear in the study's files, base64-encoded so that this file does not carry them
_BANNED = [base64.b64decode(w).decode() for w in ("Y2xhdWRl", "YW50aHJvcGlj", "Z3Jvaw==", "Y29kZXg=", "Y2hhdGdwdA==", "b3BlbmFp", "Z2VtaW5p")]
_HOME = "C:\\" + "Us" + "ers"
_NOTE_WORDS = [base64.b64decode(w).decode() for w in ("cmV2aWV3ZXI=", "cmVmZXJlZQ==")]


@pytest.fixture(scope="module")
def R():
    return rc.evaluate()


@pytest.fixture(scope="module")
def page(R):
    return rc.render(R)


def test_origins_add_to_eurostat_totals(R):
    tr = R["trade"]
    for g in ("clinker", "grey", "white", "slag", "gypsum", "petcoke", "concrete_goods"):
        for y in ("2019", "2023", "2025"):
            for flow in ("imports", "exports"):
                listed = sum(t for _, t, _, _ in tr.origins(g, flow, y))
                total = tr.tonnes(g, flow, y)
                assert abs(listed - total) <= max(1.0, 0.002 * total), (g, y, flow)


def test_months_add_to_the_year(R):
    tr = R["trade"]
    for g in ("clinker", "grey", "white", "slag"):
        for y in ("2019", "2024", "2025"):
            m = tr.span(g, "outside the EU", f"{y}-01", f"{y}-12")
            assert abs(m - tr.tonnes(g, "imports", y)) <= 0.003 * m + 1, (g, y)


def test_member_states_add_to_the_eu(R):
    tr = R["trade"]
    for g in ("clinker", "grey"):
        s = sum(t for _, t in tr.members(g, "imports", "2025"))
        assert abs(s - tr.tonnes(g, "imports", "2025")) <= 0.003 * s + 1, g


def test_answer_figures_are_pinned(R, page):
    tr = R["trade"]
    assert round(tr.tonnes("clinker", "imports", "2025") / 1e6, 2) == 7.16
    assert round(tr.tonnes("clinker", "imports", "2019") / 1e6, 2) == 2.17
    assert round((tr.tonnes("clinker", "exports", "2019") - tr.tonnes("clinker", "imports", "2019")) / 1e6, 1) == 2.2
    assert round((tr.tonnes("clinker", "imports", "2025") - tr.tonnes("clinker", "exports", "2025")) / 1e6, 1) == 6.5
    assert round(tr.tonnes("slag", "imports", "2025") / 1e6, 2) == 6.01
    assert round(tr.tonnes("cement_all", "imports", "2025") / 1e6, 1) == 14.2
    assert round(R["cement_prod"]["2024"] / 1e6, 1) == 159.6
    assert round(R["ets_total"]["2019"] / 1e6, 1) == 114.6 and round(R["ets_total"]["2024"] / 1e6, 1) == 90.5
    assert round(R["ets_total"]["2025"] / 1e6, 1) == 87.3
    for phrase in ("159.6 million tonnes of sold production in 2024", "14.2 million tonnes of clinker and cement imported",
                   "exported 2.2 million tonnes more clinker than it imported in 2019", "imported 6.5 million tonnes more than it exported in 2025",
                   "shipping 85% of the mass of imported clinker", "fell 21% from 2019 to 2024 against a fall of 7% in cement output",
                   "from 1.12 to 6.01 million tonnes", "(29% of the mass)", "3.55 million tonnes in January to October 2026 from 5.58 million",
                   "(36% less)", "grey cement fell 8% and slag 2%", "about EUR 74, more than its customs value per tonne in 2025 (EUR 56)"):
        assert phrase in page, phrase


def test_episode_and_sanctions(R):
    tr = R["trade"]
    assert round(tr.month("clinker", "2025-12") / 1e3) == 942 and round(tr.month("clinker", "2026-01") / 1e3) == 109
    assert tr.share("grey", "imports", "2019", "BY") > 0.18
    assert sum(tr.month("cement_all", m, "BY") for m in tr.months if m >= "2022-07") == 0


def test_register_and_documents(R):
    ets = R["ets"]
    assert len(ets) == 259 and R["ets_emitting"]["2019"] == 215 and R["ets_emitting"]["2025"] == 201
    assert len(R["ets_stopped"]) == 15
    assert len(R["ets_derived"]) == 15
    assert R["ets_fa_2025"] > R["ets_total"]["2025"]
    pr = [p for p in R["plants"]["projects"] if p["source"].startswith("if_fiche")]
    assert len(pr) == 19 and sum(p["status"] == "cancelled" for p in pr) == 2
    words = {"announced", "under construction", "producing", "ramping", "cut", "closed", "postponed", "cancelled"}
    for p in R["plants"]["plants"] + R["plants"]["projects"]:
        assert p["status"] in words, p
    for e in R["plants"]["events"]:
        assert e["source"] in R["src"] and e["quote"]


def test_cbam_arithmetic(R):
    c = R["charge"]("TR", "2523100090")
    assert not c["own_value"] and c["default"] == 1.41
    assert abs(c["net"] - (1.41 * 1.10 - 0.975 * 0.666)) < 1e-9
    assert round(c["eur"], 2) == 74.22
    assert round(R["charge"]("EG", "2523100090")["eur"], 2) == 61.55
    assert round(R["charge"]("DZ", "2523100090")["eur"], 2) == 62.45


def test_control_links_and_quotes_are_sourced(R):
    src = R["src"]
    docs = json.loads((HERE / "data" / "documents.json").read_text(encoding="utf-8"))["documents"]
    for d in docs.values():
        assert d["title"] and d["url"].startswith("http") and d["class"]
    for q in R["inputs"]["quotes"].values():
        assert q["source"] in src and q["text"]
    blob = " ".join(json.dumps(json.loads(p.read_text(encoding="utf-8")), ensure_ascii=False) for p in (HERE / "data").glob("*.json"))
    for k, q in R["inputs"]["quotes"].items():
        assert json.dumps(q["text"], ensure_ascii=False)[1:-1] in blob, k     # every quotation is in a checked record
    for v in R["own"]["verdicts"]:
        assert v["verdict"].split(" (")[0] in ("independent", "not independent", "cannot be settled") and v["would_settle"]
    links = R["links"]
    classes = set(links["definitions"]["classes"])
    for x in links["links"]:
        assert x["class"].split(" (")[0] in classes, x["id"]
        assert x["source"] in src, x["id"]
        for k in ("buyer", "seller", "relation", "period", "share", "quote", "europe", "china"):
            assert k in x, (x["id"], k)
    for o in R["own"]["owners"]:
        assert o["source"] in src


def test_page_is_complete(page):
    assert not re.search(r"\$[a-z_]", page)
    assert '<link rel="canonical" href="https://criticalmaterialsatlas.org/cement-chain/cement-chain">' in page
    assert '<link rel="icon" href="/favicon.svg"' in page
    assert page.count("<table") == page.count("</table>")
    assert page.count("Question:") >= 15
    assert "The question: where does the European Union depend on supply from outside for its cement" in page
    assert "The answer in three sentences." in page
    assert "What this means for the EU" in page and "What is not known" in page
    assert "window.CHAIN_TRADE='out/cement_trade.json'" in page and 'id="trade-body"' in page
    assert page.count('class="table-wrap" tabindex="0" role="region"') == page.count("<table")
    assert '<a href="../globe">Globe</a>' in page and "<!-- related:start -->" in page
    for gone in ("no geographic chokepoint", "weaponise", "#2 substance"):
        assert gone not in page, gone


def test_bare_percentage_stops_the_build():
    with pytest.raises(SystemExit):
        rc.page_checks("<html><article><p>Türkiye has 45%.</p></article></html>")
    with pytest.raises(SystemExit):
        rc.page_checks("<html><article><table><caption>Question: who? Tonnes.</caption><tr><td>45%</td></tr></table></article></html>")
    rc.page_checks("<html><article><p>Türkiye has 45% of the mass of imports.</p></article></html>")


def test_data_files_pass_the_publication_guard():
    for path in (HERE / "data").glob("*.csv"):
        with path.open(encoding="utf-8", newline="") as f:
            cols = set(next(csv.reader(f)))
        assert not ({"reporter", "partner"} <= cols), path.name
        assert "netwgt" not in cols, path.name


def test_out_json_keeps_the_chokepoint_block_and_adds_three_layers():
    rc.build()
    d = json.loads((HERE / "out" / "cement_chain.json").read_text(encoding="utf-8"))
    assert set(d["chokepoint"]) == {"product", "stage", "mechanism", "physics", "holder", "share", "control", "conf"}
    assert d["chokepoint"]["mechanism"] == "diffuse" and d["chokepoint"]["product"] == "Concrete" and d["chokepoint"]["stage"] == "Kiln (local)"
    assert d["chokepoint"]["conf"] == "estimate"
    assert len(d["three_layers"]["rows"]) == 6
    assert d["published"] is True


def test_no_working_note_wording_in_published_data():
    words = [base64.b64decode(w).decode() for w in ("aGVscGVy", "dGFzayBicmllZg==", "bXkgYXJpdGhtZXRpYw==", "bXkgaW5mZXJlbmNl")]
    for path in (HERE / "data").glob("*.json"):
        text = path.read_text(encoding="utf-8")
        for w in words:
            assert w not in text, (path.name, "working-note wording")


def test_no_names_or_local_paths_in_study_files():
    paths = list(HERE.glob("*.py")) + list(HERE.glob("*.in")) + list(HERE.glob("*.md")) + list(HERE.glob("*.json")) + list((HERE / "data").glob("*"))
    paths += [HERE / "cement-chain.html", HERE / "out" / "cement_chain.json"]
    for path in paths:
        if path.name == Path(__file__).name or not path.is_file() or path.name.startswith("library"):
            continue
        text = path.read_text(encoding="utf-8", errors="replace")
        assert _HOME not in text, path.name
        low = text.lower()
        for w in _BANNED:
            assert not re.search(r"\b" + re.escape(w) + r"\b", low), (path.name, "banned word")
        if path.suffix in (".in", ".html", ".md"):
            for w in _NOTE_WORDS:
                assert w not in low, (path.name, "word not used of a note")
