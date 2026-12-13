"""Tests of the data-centre evidence review.

Run from the repository root:  python -m pytest data-centre-chain -q
"""

import csv
import json
import re
import sys
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import record_data_centre as r  # noqa: E402


@pytest.fixture(scope="module")
def inputs():
    return r.load(r.INPUTS)


@pytest.fixture(scope="module")
def results(inputs):
    return r.evaluate_all(inputs)


def test_builder_runs_and_fills_every_field(inputs, results):
    page, info, waits = r.render(inputs, results, r.load(r.TRADE), r.load(r.STUDY), r.evaluate(r.load(r.ASSUMPTIONS)))
    assert not re.search(r"\$[a-z_]+", page)
    assert "Correction, 12 December 2026" in page
    assert "8542.31.00.40" in page


def test_ireland_shares_match_gwh(results):
    for row in results["ireland"]["rows"]:
        share = 100 * int(row["data_centres_gwh"]) / int(row["all_metered_gwh"])
        assert abs(share - int(row["share_published_pct"])) <= 0.5
    assert results["ireland"]["gwh_2025"] == 7663


def test_member_state_sum_is_not_called_eu_total(results):
    ms = results["members"]
    assert ms["with_value"] < 27
    assert 44 < ms["total_gwh"] / 1000 < 46


def test_waits_conversion():
    item = {"gate": "x", "from": "2026-01", "to_year": 2036, "kind": "k", "source": "s", "dated": "2026-01-15"}
    out = r.waits({"figures": {"waits": [item, {"gate": "y", "low_months": 12, "high_months": 18, "kind": "k",
                                                 "source": "s", "dated": "2026"}]}}, None)
    assert out[0]["low"] == 120
    assert out[1]["high"] == 18


def test_processing_units_match_shared_layer(results):
    shared = r.ROOT / "europe-own" / "data" / "data-centre-chain.json"
    if not shared.exists():
        pytest.skip("shared layer not present")
    data = json.loads(shared.read_text(encoding="utf-8"))
    product = next(p for p in data["products"] if p["key"] == "processing_units")
    ours = results["imports"]["pu"]["years"]
    for year, cell in product["imports"]["years"].items():
        assert ours[year]["eur"] == cell["eur"]
        assert ours[year]["kg"] == cell["kg"]


def test_lead_time_conversion(results):
    weeks = next(x for x in results["lead"]["rows"] if x["row"] == "38")
    assert weeks["low_m"] == pytest.approx(128 * 12 / 52.18)
    assert results["lead"]["assumed"] < results["lead"]["shortest_power"]


def test_no_forbidden_csv_columns():
    for path in (HERE / "data").glob("*.csv"):
        header = next(csv.reader(path.open(encoding="utf-8")))
        assert not ({"reporter", "partner"} <= set(header)), path.name
        assert "netwgt" not in header, path.name


def test_no_local_paths_in_study_files():
    pattern = re.compile("[A-Za-z]:[\\/]" + "Users" + "|/" + "home/")
    for path in list(HERE.glob("*.py")) + list(HERE.glob("*.md")) + list(HERE.glob("*.json")) + list((HERE / "data").glob("*")):
        if path.is_file() and path.name != Path(__file__).name:
            text = path.read_text(encoding="utf-8", errors="replace")
            assert not pattern.search(text), path.name
