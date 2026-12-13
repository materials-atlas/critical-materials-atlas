"""Tests for the copper study: the builder's checks pass on the files in the repository, the page is complete, and the
data files keep the shape the site's publication guard accepts. Run from the repository root:
    python -m pytest copper-chain -q
"""
from __future__ import annotations

import csv
import importlib.util
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
SPEC = importlib.util.spec_from_file_location("record_copper", HERE / "record_copper.py")
rc = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(rc)


def test_world_checks_pass():
    results = rc.evaluate(rc.load(rc.INPUTS))
    assert results["mine"]["2024"]["ranked"][0] == "Chile"


def test_europe_checks_pass_and_add_up():
    eu = rc.load(rc.EU_INPUTS)
    e = rc.europe_evaluate(eu)
    f = e["forms"]
    for key in f:
        for y in rc.EP_YEARS:
            assert f[key][y]["net_kg"] == f[key][y]["imp_kg"] - f[key][y]["exp_kg"]
    scrap = sum(f[k]["2025"]["imp_kg"] for k in rc.SCRAP)
    assert scrap == f["scrap"]["2025"]["imp_kg"]
    for k in ("concentrate", "cathode"):
        assert abs(sum(e["origins"][k]["2025"].values()) - 1) < 1e-9
    ru = e["episode_russia"]
    for y in ("2019", "2021", "2022", "2023", "2024", "2025"):
        assert abs(ru["total"][y] - ru["annual_eu_ru"][y]) < 1e6   # member-state monthly sums match the EU annual figure


def test_page_is_complete(tmp_path):
    inputs = rc.load(rc.INPUTS)
    results = rc.evaluate(inputs)
    eu = rc.load(rc.EU_INPUTS)
    page = rc.render(inputs, results, rc.europe_render(eu, rc.europe_evaluate(eu), results))
    rc.page_checks(page)
    assert "$" not in page.replace("US$", "").replace("$$", "")
    assert '<link rel="canonical" href="https://criticalmaterialsatlas.org/copper-chain/copper-chain">' in page
    assert page.count("<table") == page.count("</table>")
    assert page.count("Question answered") >= 10


def test_data_files_pass_the_publication_guard():
    for path in (HERE / "data").glob("*.csv"):
        with path.open(encoding="utf-8", newline="") as f:
            cols = set(next(csv.reader(f)))
        assert not ({"reporter", "partner"} <= cols), path.name
        assert "netwgt" not in cols, path.name


def test_registers_keep_capacity_apart_from_output():
    eu = json.loads((HERE / "data" / "europe_inputs.json").read_text(encoding="utf-8"))
    for p in eu["plants"]:
        assert len(p["output_kt"]) == len(eu["plant_years"])
        assert "capacity" in p and p["capacity"]
        assert all(k in eu["sources"] for k in p["src"])
    for q in eu["quotes"].values():
        assert q["src"] in eu["sources"]
