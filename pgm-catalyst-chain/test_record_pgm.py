"""Tests for the platinum-group metals study. Run from the repository root:  python -m pytest pgm-catalyst-chain -q"""
from __future__ import annotations

import csv
import importlib.util
import json
import re
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("record_pgm", HERE / "record_pgm.py")
rp = importlib.util.module_from_spec(spec)
spec.loader.exec_module(rp)


@pytest.fixture(scope="module")
def built():
    inputs = rp.load(rp.INPUTS)
    data = rp.load_data()
    res = rp.evaluate(inputs, data)
    page = rp.render(inputs, res, data)
    return inputs, data, res, page


def test_page_has_no_placeholder_and_keeps_address(built):
    page = built[3]
    assert not re.search(r"\$[A-Za-z_]", page)
    assert '<link rel="canonical" href="https://criticalmaterialsatlas.org/pgm-catalyst-chain/pgm-catalyst-chain">' in page
    assert "<h1>Platinum, palladium and rhodium: supply by metal, Europe&#x27;s refiners and the record since 2022</h1>" in page
    assert 'datetime="2026-12-13"' in page


def test_filed_texts_are_kept(built):
    page = built[3]
    assert "Correction, 25 November 2026." in page
    assert "Revision note · 25 November 2026" in page
    assert "Two screens of exposure" in page          # filed, inside <details>
    assert "Revision note · 13 December 2026" in page


def test_origins_add_to_totals(built):
    res = built[2]
    for code, rec in res["trade"].items():
        for y, r in rec["years"].items():
            assert abs(sum(r["origins"].values()) - r["imports"]) <= max(1.0, 0.001 * r["imports"]), (code, y)


def test_russian_palladium_record(built):
    ru = built[2]["russia"]
    assert ru["by_member"]["IT"]["2025"] == pytest.approx(ru["origin_rows"]["2025"]["RU"], abs=1)
    assert "2025" not in ru["by_member"]["DE"] or ru["by_member"]["DE"]["2025"] == 0
    assert ru["ru_share"]["2019"] > 0.4 > 0.2 > ru["ru_share"]["2025"]


def test_supply_plan_starts_at_johnson_matthey_2025(built):
    res = built[2]
    jm = res["jm"]
    for m, metal in (("pt", "Platinum"), ("pd", "Palladium")):
        total = sum(jm[f"{metal}|{k}"][2025] for k in ("primary_south_africa", "primary_zimbabwe", "primary_north_america",
                                                        "primary_russia", "primary_others"))
        assert res["supply_plan"]["results"][m]["central"]["world"][0] == pytest.approx(total, abs=0.5)
        w = res["supply_plan"]["results"][m]["central"]["world"]
        assert all(b <= a + 1e-9 for a, b in zip(w, w[1:]))     # the plans only lower supply


def test_demand_model_identity(built):
    inputs, res = built[0], built[2]
    iea = inputs["rebuild_2026_12_13"]["iea"]["ev_share_of_car_sales"]
    expected = (1 - 0.50 * 0.70) / (1 - iea["2025"] * 0.70)
    assert res["demand_model"]["central"][2035] == pytest.approx(expected)
    assert res["demand_model"]["f35_min"] < res["demand_model"]["central"][2035] < res["demand_model"]["f35_max"]


def test_balance_identity(built):
    for metal, b in built[2]["balance_2025"].items():
        assert b["primary"] + b["secondary"] - b["demand"] == b["movement_in_stocks"]


def test_data_files_obey_the_publication_guard():
    for path in (HERE / "data").glob("*.csv"):
        with open(path, encoding="utf-8", newline="") as f:
            header = next(csv.reader(f))
        assert not ({"reporter", "partner"} <= set(header)), path.name
        assert "netwgt" not in header, path.name
    assert not list(HERE.glob("*.html.in.html"))
    assert sorted(p.name for p in HERE.glob("*.html")) == ["library.html", "pgm-catalyst-chain.html"]


def test_no_local_paths_in_repository_files():
    user_dir = "Us" + "ers"
    banned = re.compile(r"[A-Za-z]:\\(" + user_dir + r"|[A-Z][a-z]+\\)|/" + user_dir + r"/|/home/")
    for path in HERE.rglob("*"):
        if path.is_file() and path.suffix in (".py", ".md", ".json", ".csv", ".in", ".html") and "__pycache__" not in path.parts:
            if path.name == Path(__file__).name:
                continue
            text = path.read_text(encoding="utf-8", errors="replace")
            assert not banned.search(text), path.name


def test_chokepoint_block_keys_unchanged():
    out = json.loads((HERE / "out" / "pgm_chain.json").read_text(encoding="utf-8"))
    assert set(out["chokepoint"]) == {"product", "stage", "mechanism", "physics", "holder", "share", "control", "conf", "research"}
    assert out["chokepoint"]["mechanism"] == "geological"
