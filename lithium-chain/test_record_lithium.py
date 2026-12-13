"""Checks of the lithium page against its records. Run: python -m pytest lithium-chain -q (from the repository root)."""

import csv
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import record_lithium  # noqa: E402

INPUTS = record_lithium.load(record_lithium.INPUTS)
RESULTS = record_lithium.evaluate(INPUTS)
HTML = record_lithium.render(INPUTS, RESULTS)
DATA = HERE / "data"


def rows(name):
    with open(DATA / name, encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle))


def annual(line, period, flow="import"):
    return next(r for r in rows("eu_annual.csv") if r["line"] == line and r["period"] == period and r["flow"] == flow)


def test_no_placeholder_left_title_and_address_kept():
    assert not re.findall(r"\$[a-z_][a-z0-9_]*", HTML)
    assert f"<h1>{record_lithium.TITLE}</h1>" in HTML
    assert 'rel="canonical" href="https://criticalmaterialsatlas.org/lithium-chain/lithium-chain"' in HTML
    assert '<time datetime="2026-12-13">13 December 2026</time>' in HTML
    assert "Revision note · 29 November 2026" in HTML and "Revision note · 13 December 2026" in HTML


def test_published_csv_columns():
    for path in DATA.glob("*.csv"):
        header = path.read_text(encoding="utf-8").splitlines()[0].lower().split(",")
        assert not ("reporter" in header and "partner" in header), path.name
        assert "netwgt" not in header, path.name


def test_annual_equals_sum_of_months():
    monthly = rows("eu_monthly.csv")
    for line in ("28369100", "28252000"):
        for year in ("2022", "2025"):
            kg = sum(int(r["kg"]) for r in monthly if r["line"] == line and r["flow"] == "import" and r["month"].startswith(year))
            assert abs(kg - int(annual(line, year)["kg"])) <= 12


def test_same_series_as_the_battery_study():
    # battery-chain/data/customs_annual.csv, same lines, periods and data stamp
    assert round(int(annual("28369100", "2025")["kg"]) / 1000) == 8172
    assert round(int(annual("28252000", "2025")["kg"]) / 1000) == 3437
    assert round(int(annual("28419040", "2026-01..09")["kg"]) / 1000) == 53465
    assert "8,172 tonnes of lithium carbonate" in HTML and "3,437 tonnes of lithium oxide and hydroxide" in HTML


def test_member_states_add_to_the_eu_total():
    imp = rows("importers.csv")
    for line in ("28369100", "28252000", "25309040"):
        kg = sum(int(r["kg_extra_eu"]) for r in imp if r["line"] == line and r["period"] == "2025")
        assert abs(kg / int(annual(line, "2025")["kg"]) - 1) < 0.02


def test_chinese_share_of_2026_hydroxide_in_text():
    origins = rows("eu_origins.csv")
    cn = next(int(r["kg"]) for r in origins if r["line"] == "28252000" and r["period"] == "2026-01..09" and r["origin"] == "CN")
    share = cn / int(annual("28252000", "2026-01..09")["kg"])
    assert f"{100 * share:.1f}% of them were of Chinese origin" in HTML


def test_modelled_figures_are_labelled():
    text = re.sub(r"<[^>]+>", " ", HTML)
    for phrase in ("lithium-ion accumulators, at the cathode contents", "hold about"):
        i = text.find(phrase)
        assert i >= 0
        assert "Modelled" in text[i: i + 600]


def test_capacity_never_written_as_output():
    plants = json.loads((DATA / "plants.json").read_text(encoding="utf-8"))
    for p in plants["plants"]:
        if p["capacity_t"]:
            assert f'{p["capacity_t"]:,}' not in p["output"], p["operator"]


def test_quotes_on_the_page_are_those_saved():
    ep = json.loads((DATA / "episode.json").read_text(encoding="utf-8"))["records"]
    for key in ("zw_2022", "zw_2026_suspension", "eu_ru_2022"):
        assert ep[key]["quote"].replace('"', "&quot;")[:60] in HTML.replace("&#x27;", "'") or ep[key]["quote"][:60] in HTML
