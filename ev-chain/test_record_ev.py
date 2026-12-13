"""Tests of the EV study builder. Run from the repository root: python -m pytest ev-chain -q"""

from __future__ import annotations

import csv
import json
import re
import sys
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import ev_records as R  # noqa: E402
import record_ev  # noqa: E402


@pytest.fixture(scope="module")
def built():
    inputs = json.loads((HERE / "evidence_inputs.json").read_text(encoding="utf-8"))
    comext = R.load("comext_ev.json")
    regs = R.load("registrations.json")
    prodcom = R.load("prodcom_ev.json")
    res = record_ev.evaluate(inputs, comext, regs, prodcom)
    return inputs, comext, regs, prodcom, res


def test_member_cells_add_up_to_published_totals(built):
    _, comext, _, _, res = built
    for year in ("2023", "2024", "2025"):
        assert res["split"]["CN"][year]["total"][0] == R.eu_total(comext, R.BEV, "CN", year)[0]
        assert res["split"]["EXT"][year]["total"][0] == R.eu_total(comext, R.BEV, "EXT", year)[0]


def test_filed_line_shares_still_hold(built):
    res = built[4]
    assert res["split"]["CN"]["2025"]["total"][0] == 437190
    assert res["split"]["EXT"]["2025"]["total"][0] == 738789
    assert round(100 * res["side"]["2025"]["line_share_units"], 1) == 59.2
    assert round(100 * res["side"]["2025"]["line_share_value"], 1) == 42.9


def test_classes_partition_the_line(built):
    res = built[4]
    for year in record_ev.YEARS:
        cell = res["split"]["CN"][year]
        parts = [cell[k] for k in ("light", "mixed", "car", "no_units")]
        assert [sum(p[i] for p in parts) for i in range(3)] == cell["total"]


def test_classify_cell_thresholds():
    assert R.classify_cell([10, 1990, 0]) == "light"
    assert R.classify_cell([10, 7000, 0]) == "mixed"
    assert R.classify_cell([10, 12000, 0]) == "car"
    assert R.classify_cell([0, 500, 10]) == "no_units"


def test_light_floor_is_a_mass_bound(built):
    res = built[4]
    cn = res["split"]["CN"]["2025"]
    hidden = cn["light"][0] - res["light_floor"]["2025"]
    assert hidden * cn["car"][1] / cn["car"][0] == pytest.approx(cn["light"][1], rel=1e-9)


def test_windows_and_value_per_car(built):
    w = built[4]["windows"]
    assert w["pre"]["cn_car"][0] == 382818
    assert w["post1"]["cn_car"][0] == 291445
    assert w["post2"]["cn_car"][0] > w["pre"]["cn_car"][0]
    assert w["post2"]["phev_cn"][0] > w["post1"]["phev_cn"][0] > w["pre"]["phev_cn"][0]


def test_quota_adds_up(built):
    inputs, res = built[0], built[4]
    assert sum(u for _, u in inputs["safeguard"]["quota_quarters_china"]) == 191780
    assert res["quota"]["recent_months"] == ["2026-07", "2026-08", "2026-09"]


def test_modelled_ranges_bracket_central(built):
    md = built[4]["modelled"]
    assert md["gwh"]["low"] < md["gwh"]["central"] < md["gwh"]["high"]
    assert md["magnets_kg_low"] < md["magnets_central"] < md["magnets_kg_high"]
    assert md["magnets_share_high"] > md["magnets_central"]


def test_prodcom_anchor(built):
    assert built[4]["prodcom"]["2024"]["q"] == 1629320


def test_build_writes_page_without_placeholders(tmp_path, monkeypatch):
    monkeypatch.setattr(record_ev, "RECORD", tmp_path / "ev_chain.json")
    monkeypatch.setattr(record_ev, "ARTICLE", tmp_path / "ev-chain.html")
    record_ev.build()
    page = (tmp_path / "ev-chain.html").read_text(encoding="utf-8")
    assert not re.search(r"\$[a-z_]+", page)
    assert '<link rel="canonical" href="https://criticalmaterialsatlas.org/ev-chain/ev-chain">' in page
    assert "<h1>Electric-vehicle supply depends on where cars and parts are made</h1>" in page
    assert 'id="filed-trade-followup"' in page
    record = json.loads((tmp_path / "ev_chain.json").read_text(encoding="utf-8"))
    assert record["chokepoint"]["mechanism"] == "capability"
    assert set(record["chokepoint"]) == {"product", "stage", "mechanism", "physics", "holder", "share", "control",
                                         "conf", "research"}


def test_data_files_respect_the_publication_guard():
    for path in (HERE / "data").glob("*.csv"):
        with path.open(encoding="utf-8") as handle:
            header = next(csv.reader(handle))
        names = {h.lower() for h in header}
        assert not ({"reporter", "partner"} <= names), path.name
        assert "netwgt" not in names, path.name


def test_statements_have_dates_and_urls():
    with (HERE / "data" / "statements.csv").open(encoding="utf-8") as handle:
        rows = list(csv.DictReader(handle))
    assert rows
    for row in rows:
        assert re.fullmatch(r"\d{4}-\d{2}-\d{2}", row["date"])
        assert row["url"].startswith("https://")
        assert row["quote"]
