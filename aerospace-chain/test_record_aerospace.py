"""Tests of the calculations behind the civil aero-engine study.

Run from the repository root:  python -m pytest aerospace-chain -q
"""

import copy
import csv
import re
import sys
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import record_aerospace as m  # noqa: E402


@pytest.fixture(scope="module")
def data():
    return m.load()


@pytest.fixture(scope="module")
def results(data):
    return m.evaluate(data)


def test_hhi_single_country_is_ten_thousand():
    assert m.hhi([5]) == pytest.approx(10000)


def test_hhi_equal_countries():
    assert m.hhi([1, 1, 1, 1]) == pytest.approx(2500)


def test_hhi_ignores_units_and_zeros():
    assert m.hhi([900, 100, 0]) == pytest.approx(m.hhi([9, 1])) == pytest.approx(8200)


def test_sponge_output_hhi_and_china_share(results):
    sp = results["sponge"]
    assert sp["sum"][2025] == pytest.approx(366300)
    assert sp["share"][2025]["China"] == pytest.approx(260000 / 366300)
    assert round(sp["hhi"][2019]) == 2902 and round(sp["hhi"][2025]) == 5324


def test_utilisation_is_output_over_year_end_capacity(results):
    sp = results["sponge"]
    assert sp["util"][2025]["Russia"] == pytest.approx(25000 / 46500)
    assert sp["util"][2023]["Japan"] == pytest.approx(57000 / 65200)


def test_grade_split_rebuilds_jrc_from_whole_country_capacity(results):
    g = results["grade"]
    assert g["three_kt"] == pytest.approx(65.2 + 46.5 + 26.0)
    assert g["china_kt"] == pytest.approx(157 - 137.7)
    assert round(g["aviation_hhi_printed"]) == 3014


def test_grade_split_stops_when_a_printed_share_does_not_match(data):
    sp = m.sponge_tables(data["sponge"])
    jrc = copy.deepcopy(data["inputs"]["jrc_capacity_2023"])
    jrc["aviation_grade_shares_pct"]["Japan"] = 35
    with pytest.raises(SystemExit):
        m.grade_split(sp, jrc)


def test_certified_output_is_an_all_grade_sum(results):
    sp = results["sponge"]
    assert sp["certified"][2025] == pytest.approx(53000 + 25000 + 16000)
    assert sp["certified_no_ru"][2025] == pytest.approx(53000 + 16000)


def test_origins_reconcile_with_extra_eu_total(results):
    total, rows = m.origin_rows(results["origins"], m.UNWROUGHT, "2025")
    assert total == pytest.approx(m.imp(results, m.UNWROUGHT, 2025), rel=0.005)
    assert sum(r[2] for r in rows) == pytest.approx(1.0)


def test_trade_tables_stop_when_origins_do_not_add_up(data):
    broken = dict(data)
    broken["origin"] = [r for r in data["origin"] if not (r["line"] == m.UNWROUGHT and r["year"] == "2025"
                                                           and r["origin"] == "KZ")]
    with pytest.raises(SystemExit):
        m.trade_tables(broken)


def test_russia_windows_are_monthly_means():
    monthly = {"L": {"extra-EU": {}, "RU": {}}}
    for key, label, a, b in m.WINDOWS:
        y, mo = int(a[:4]), int(a[5:])
        while f"{y}-{mo:02d}" <= b:
            monthly["L"]["extra-EU"][f"{y}-{mo:02d}"] = 1000.0
            monthly["L"]["RU"][f"{y}-{mo:02d}"] = 250.0
            mo += 1
            if mo == 13:
                y, mo = y + 1, 1
    w = m.russia_windows(monthly, ["L"])
    assert w["L"]["pre"]["months"] == 37
    assert w["L"]["pre"]["ru_t_month"] == pytest.approx(0.25)
    assert w["L"]["y26"]["ru_share"] == pytest.approx(0.25)


def test_russian_unwrought_fell_81_percent(results):
    w = results["windows"][m.UNWROUGHT]
    assert round(100 * (w["y25"]["ru_t_month"] / w["pre"]["ru_t_month"] - 1)) == -81


def test_modelled_buy_multiplies_deliveries_by_weight():
    block = {"weights": {"A": 10, "B": 2}, "model_map": {"X|a": "A", "X|b": "B"},
             "one_at_a_time": [{"label": "a at b", "model": "X|a", "weight_of": "B"}]}
    rows = [{"maker": "X", "year": "2025", "model": "a", "deliveries": "3"},
            {"maker": "X", "year": "2025", "model": "b", "deliveries": "5"},
            {"maker": "X", "year": "2025", "model": "c", "deliveries": "7"},
            {"maker": "X", "year": "2025", "model": "Total", "deliveries": "15"}]
    out = m.modelled_buy(rows, block, 2025)
    assert out["central_t"] == 40
    assert out["variants"][0]["tonnes"] == 16
    assert out["uncovered"] == [{"key": "X|c", "deliveries": 7}]


def test_modelled_buy_2025_central_and_range(results):
    b = results["buy"][2025]
    assert b["central_t"] == 35490
    assert sorted(v["tonnes"] for v in b["variants"]) == [35490 - 57 * 127 + 57 * 18, 35490 - 88 * 116 + 88 * 59]


def test_page_builds_without_unfilled_names(results):
    page = m.render(results)
    assert re.search(r"\$\{?[a-z_]{3,}", page) is None
    assert "<h1>Where civil aero-engine supply can tighten</h1>" in page
    assert 'href="https://criticalmaterialsatlas.org/aerospace-chain/aerospace-chain"' in page
    assert "Filed text of 25 November 2026" in page


def test_chokepoint_keeps_its_keys_and_mechanism(results):
    c = m.chokepoint(results)
    assert set(c) == {"product", "stage", "mechanism", "physics", "holder", "share", "control", "conf", "research"}
    assert c["mechanism"] == "capability"


def test_published_tables_respect_the_column_rules():
    for path in (HERE / "data").glob("*.csv"):
        with path.open(encoding="utf-8") as handle:
            header = next(csv.reader(handle))
        assert not ({"reporter", "partner"} <= set(header)), path.name
        assert "netwgt" not in header, path.name
