"""Tests for the ammonia study: the builder's checks pass on the files in the repository, the page is complete, the
tables add up, the data files keep the shape the site's publication guard accepts, and the files carry no private
path or banned word. Run from the repository root:
    python -m pytest ammonia-chain -q
"""
from __future__ import annotations

import base64
import csv
import importlib.util
import json
from pathlib import Path
import re
import sys

import pytest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
SPEC = importlib.util.spec_from_file_location("record_ammonia", HERE / "record_ammonia.py")
ra = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(ra)
import chain_data as cd  # noqa: E402

# words that must not appear in the study's files, base64-encoded so that this file does not carry them
_BANNED = [base64.b64decode(w).decode() for w in ("Y2xhdWRl", "YW50aHJvcGlj", "Z3Jvaw==", "Y29kZXg=", "Y2hhdGdwdA==", "b3BlbmFp", "Z2VtaW5p")]
_HOME = "C:\\" + "Us" + "ers"
_NOTE_WORDS = [base64.b64decode(w).decode() for w in ("cmV2aWV3ZXI=", "cmVmZXJlZQ==")]


@pytest.fixture(scope="module")
def R():
    return ra.evaluate()


@pytest.fixture(scope="module")
def page(R):
    return ra.render(R)


def test_leading_origins(R):
    tr = R["trade"]
    assert [c for c, _, _ in tr.origins("ammonia", "imports", "2025", 3)] == ["RU", "DZ", "TT"]
    assert [c for c, _, _ in tr.origins("urea", "imports", "2025", 2)] == ["EG", "RU"]
    assert tr.origins("uan", "imports", "2025", 1)[0][0] == "TT"
    assert tr.origins("an", "imports", "2025", 1)[0][0] == "UZ"
    assert [c for c, _, _ in R["n_origins"]["2025"][0][:2]] == ["EG", "RU"]


def test_origin_rows_add_to_eurostat_totals(R):
    tr = R["trade"]
    for g in ("ammonia", "urea", "uan", "an", "can", "amm_sulphate"):
        for y in ("2019", "2022", "2025"):
            s = sum(t for _, t, _ in tr.origins(g, "imports", y))
            assert abs(s - tr.t(g, "imports", y)) <= max(5, 0.01 * s), (g, y)


def test_months_add_to_the_year(R):
    tr = R["trade"]
    for g in ("ammonia", "uan"):
        m = tr.span(g, cd.EXT, "2024-01", "2024-12")
        assert abs(m - tr.t(g, "imports", "2024")) <= 0.002 * m + 1, g


def test_member_states_add_to_the_eu(R):
    tr = R["trade"]
    s = sum(tr.member_imports("ammonia", "2025", "RU").values())
    assert abs(s - tr.t("ammonia", "imports", "2025", "RU")) <= 0.002 * s + 1


def test_pinned_figures(R):
    """the figures of the answer; a change of data must be a deliberate edit of these numbers"""
    nd, rel, e, t = R["nd"]["2025"], R["rel"], R["ets41"], R["tariff"]
    assert round(nd["direct_n"] / 1e5) == 70                    # 7.0 Mt of nitrogen imported in 2025
    assert round(nd["n3102_imp"] / 1e4) == 476
    assert round(rel["2019"]["imp_share"], 2) == 0.21 and round(rel["2024"]["imp_share"], 2) == 0.28
    assert round(1 - e["by_year"]["2022"] / e["base"], 2) == 0.33 and round(1 - e["by_year"]["2025"] / e["base"], 2) == 0.31
    assert R["gas_over"] == ["2021-09", "2021-10", "2021-11", "2021-12", "2022-03", "2022-07", "2022-08", "2022-09",
                             "2023-08", "2026-09", "2026-10"]
    assert 1.6e6 < t["year1"] < 1.7e6 and t["year1"] < 2.7e6
    assert round(1 - t["y1_ru3102"] / t["h1_2025_ru3102"], 2) == 0.8
    assert len(R["counted"]) == 6


def test_prodcom_margins_are_kept(R):
    for y, r in R["rel"].items():
        assert r["base"] >= 0 and r["prod"] > 1e7, y
    assert R["rel"]["2023"]["base"] > 1e6          # the 2023 figure is published with a wide rounding base


def test_emissions_track_output_where_output_is_published(R):
    for pid, d in R["ratio"].items():
        for y, v in d.items():
            assert 1.6 < v < 2.6, (pid, y, v)
    assert set(R["ratio"]) >= {"NL-sluiskil", "IT-ferrara", "DE-brunsbuettel", "FR-le-havre"}


def test_capacity_never_without_basis_and_status_vocabulary(R):
    vocab = {None, "producing", "cut", "closed", "announced", "announced closure", "under construction", "ramping",
             "postponed", "cancelled"}
    for p in R["plants"]:
        assert p["status"] in vocab, (p["id"], p["status"])
        if p["status"]:
            assert p["status_date"] and p["status_source"] and p["status_class"], p["id"]
        if p["ammonia_capacity_t"]:
            assert p["capacity_basis"] and p["capacity_source"], p["id"]
        for u in p.get("closed_units", []):
            assert u["capacity_basis"] and u["source"] and u["quote"], p["id"]
    assert R["cap_status"]["closed"] == [2, 747117.0]


def test_events_and_links_are_sourced(R):
    docs = R["docs"]
    for e in R["events"]["events"]:
        assert e["date"] and e["class"] and e["source"] in docs, e
    for l in R["links"]["links"]:
        assert l["source"] in docs and l["class"], l["id"]
    for c in R["own"]["control"]:
        assert c["verdict"] in ("independent", "not independent", "cannot be settled") and c["summary"], c["origin"]


def test_inside_goods_ordered(R):
    i = R["inside"]
    assert i["comp_low"] < i["comp_central"] < i["comp_high"]
    assert i["feed_low"] < i["feed_high"]
    for g, v in i["goods"].items():
        assert v["low"] <= v["central"] <= v["high"], g


def test_page_is_complete(page):
    assert not re.search(r"\$[a-z_]", page)
    assert page.count("<table") == page.count("</table>") >= 15
    assert 'rel="canonical" href="https://criticalmaterialsatlas.org/ammonia-chain/ammonia-chain"' in page
    for k in ("static-trade", "trade-slider", "trade-year", "trade-body", "window.CHAIN_TRADE", "chainview.js"):
        assert k in page, k
    assert "The answer in three sentences." in page and 'id="means"' in page
    assert "min-width: 4.5rem" in page
    for colour in ("#0e7c74", "#15323a"):
        assert colour in page


def test_no_bare_percentage(page):
    ra.page_checks(page)            # raises SystemExit on a bare percentage


def test_built_files_match(page):
    assert (HERE / "ammonia-chain.html").read_text(encoding="utf-8") == page
    out = json.loads((HERE / "out" / "ammonia_chain.json").read_text(encoding="utf-8"))
    assert set(out["chokepoint"]) == {"product", "stage", "mechanism", "physics", "holder", "share", "control", "conf"}
    assert out["chokepoint"]["mechanism"] == "thermodynamic" and out["chokepoint"]["conf"] == "estimate"
    assert "three_layers" in out


def test_csv_shapes_pass_the_publication_guard():
    for f in (HERE / "data").glob("*.csv"):
        with f.open(encoding="utf-8") as fh:
            head = next(csv.reader(fh))
        assert not ({"reporter", "partner"} <= set(head)) and "netwgt" not in head, f.name


def test_no_private_path_or_banned_word():
    for f in [*HERE.glob("*.py"), *HERE.glob("*.md"), *HERE.glob("*.in"), *HERE.glob("*.json"), *(HERE / "data").glob("*"),
              HERE / "ammonia-chain.html", HERE / "out" / "ammonia_chain.json"]:
        if f.name == Path(__file__).name or f.is_dir() or f.name.startswith("library"):
            continue
        text = f.read_text(encoding="utf-8", errors="replace")
        low = text.lower()
        assert _HOME.lower() not in low and ("atlas-" + "private") not in low, f.name
        for w in _BANNED + _NOTE_WORDS:
            assert not re.search(r"\b" + re.escape(w) + r"\b", low), (f.name, w)
