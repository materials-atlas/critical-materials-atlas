"""Tests for the tungsten study: data tables, the builder's arithmetic and agreement with the shared EU layer.

Run from the repository root:  python -m pytest tungsten-chain -q
"""
from __future__ import annotations

import csv
import json
import re
import sys
from collections import defaultdict
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import record_tungsten as rt  # noqa: E402

DATA = HERE / "data"


@pytest.fixture(scope="module")
def built():
    inputs = rt.load(rt.INPUTS)
    results = rt.evaluate(inputs)
    return inputs, results, rt.render(inputs, results)


def rows(name):
    with (DATA / name).open(encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


def test_page_has_no_unfilled_placeholder(built):
    page = built[2]
    assert not re.search(r"\$[a-z_][a-z0-9_]*", page.split("<article>")[1].split("</article>")[0])


def test_no_forbidden_csv_columns():
    for f in DATA.glob("*.csv"):
        head = f.read_text(encoding="utf-8").splitlines()[0].split(",")
        assert not ("reporter" in head and "partner" in head), f.name
        assert "netwgt" not in head, f.name


@pytest.mark.parametrize("name,keys,col", [("eu_annual.csv", ("cn8", "year", "flow"), "origin"),
                                           ("eu_monthly.csv", ("cn8", "month"), "origin"),
                                           ("eu_members_annual.csv", ("cn8", "year", "importer"), "origin"),
                                           ("eu_members_exports.csv", ("cn8", "year", "exporter"), "destination")])
def test_origins_add_up_to_the_extra_eu_total(name, keys, col):
    tot, parts = defaultdict(int), defaultdict(int)
    for r in rows(name):
        k = tuple(r[c] for c in keys)
        if r[col] == "Extra-EU total":
            tot[k] += int(r["kg"])
        else:
            parts[k] += int(r["kg"])
    assert tot
    for k, v in tot.items():
        assert abs(parts[k] - v) <= 2, (name, k, v, parts[k])


def test_months_add_up_to_the_year():
    ann = {(r["cn8"], r["year"]): int(r["kg"]) for r in rows("eu_annual.csv") if r["flow"] == "import" and r["origin"] == "Extra-EU total"}
    mon = defaultdict(int)
    for r in rows("eu_monthly.csv"):
        if r["origin"] == "Extra-EU total":
            mon[(r["cn8"], r["month"][:4])] += int(r["kg"])
    for (code, year), kg in ann.items():
        if year in ("2023", "2024", "2025"):
            assert abs(mon[(code, year)] - kg) <= max(1200, 0.002 * kg), (code, year, kg, mon[(code, year)])


def test_figures_equal_the_shared_eu_layer(built):
    """The defence study's copy of the shared EU layer reads the same five lines; the 2022-2025 figures must be equal."""
    shared = HERE.parent / "defence-chain" / "data" / "europe_own_slices.json"
    if not shared.exists():
        pytest.skip("the defence study's EU tables are not present")
    d = json.loads(shared.read_text(encoding="utf-8"))
    prods = d.get("products", {})
    if not isinstance(prods, dict):
        pytest.skip("the defence study's EU tables have another structure")
    keymap = {"tungsten_ore": "ore", "tungstates": "tungstates", "tungsten_carbide": "carbide", "tungsten_powders": "powder",
              "tungsten_unwrought": "unwrought"}
    lines = built[1]["europe"]["lines"]
    checked = 0
    for skey, key in keymap.items():
        p = prods.get(skey)
        if not p or "imports" not in p:
            continue
        for year, cell in p["imports"].items():
            mine = lines[key]["series"][year]
            assert mine["imports_kg"] == cell["kg"], (key, year)
            assert mine["imports_eur"] == cell["eur"], (key, year)
            assert abs(mine["china_share"] * mine["imports_kg"] - p["china_kg"][year]) < 1, (key, year)
            assert mine["exports_kg"] == p["exports"][year]["kg"], (key, year)
            checked += 1
    if checked == 0:
        pytest.skip("shared layer has another structure")


def test_content_factors_are_fractions(built):
    for key, (cen, lo, hi, _) in rt.content_factors(built[0]).items():
        assert 0 < lo <= cen <= hi <= 1, key


def test_modelled_net_import_range_brackets_central(built):
    e = built[1]["europe"]
    lo = min(min(s) for s in e["net_w_swings"].values())
    hi = max(max(s) for s in e["net_w_swings"].values())
    assert lo <= e["net_w_central"] <= hi


def test_eu_mine_output_is_the_sum_of_three_countries(built):
    m = built[0]["europe"]["usgs_mine_w"]
    assert built[1]["europe"]["mine_w"]["2024"] == m["Austria"][-1] + m["Portugal"][-1] + m["Spain"][-1] == 2185
