"""Tests of the nickel builder and its data files. Run from the repository root:
    python -m pytest nickel-chain -q
"""
from __future__ import annotations

import csv
import importlib.util
import re
from pathlib import Path

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("record_nickel", HERE / "record_nickel.py")
record_nickel = importlib.util.module_from_spec(spec)
spec.loader.exec_module(record_nickel)

INPUTS = record_nickel.load(record_nickel.INPUTS)
RESULTS = record_nickel.evaluate(INPUTS)
RESULTS["europe"] = record_nickel.europe(INPUTS)
EU = RESULTS["europe"]
RESULTS["stainless"] = record_nickel.stainless(INPUTS, EU["lines"], EU["modelled"])
ST = RESULTS["stainless"]
PAGE = record_nickel.render(INPUTS, RESULTS)


def test_page_is_filled_and_keeps_its_address_title_and_dated_texts():
    assert not re.search(r"\$[a-z_]{2,}", PAGE)
    assert '<link rel="canonical" href="https://criticalmaterialsatlas.org/nickel-chain/nickel-chain">' in PAGE
    assert "<h1>Indonesia mined 62% of nickel in 2024 and leads the export of four intermediate forms, mostly to China; refined metal has many exporters</h1>" in PAGE
    assert '<time datetime="2026-12-16">16 December 2026</time>' in PAGE
    for text in ("Revision note · 28 November 2026", "Revision note · 13 December 2026", "Revision note · 16 December 2026",
                 "Finding of 28 November 2026"):
        assert text in PAGE


def test_data_files_have_no_forbidden_columns():
    for path in (HERE / "data").glob("*.csv"):
        with path.open(encoding="utf-8") as f:
            header = next(csv.reader(f))
        assert not ({"reporter", "partner"} <= set(header)), path.name
        assert "netwgt" not in header, path.name


def test_named_origins_add_up_to_the_extra_eu_total():
    rows = list(csv.DictReader((HERE / "data" / "eu_trade_annual.csv").open(encoding="utf-8")))
    totals, named = {}, {}
    for r in rows:
        key = (r["cn8"], r["year"], r["flow"])
        if r["origin"] == "Extra-EU total":
            totals[key] = int(r["kg"])
        else:
            named[key] = named.get(key, 0) + int(r["kg"])
    for key, total in totals.items():
        if total > 10000000:
            assert abs(named.get(key, 0) / total - 1) < 0.015, key


def test_capacity_is_never_output():
    for p in EU["plants"]:
        assert p["capacity_basis"], p["plant"]
        if p["output_2024_t"] and p["capacity_t"]:
            assert p["output_basis"] != p["capacity_basis"], p["plant"]


def test_modelled_ranges_bracket_the_central_figure():
    for form, (central, low, high) in EU["modelled"]["content_t"].items():
        assert low <= central <= high, form
    lo, hi = EU["modelled"]["russia_share"]
    assert lo < hi


def test_every_modelled_figure_is_labelled_on_the_page():
    body = PAGE.split('id="findings"')[1].split('id="world"')[0]
    for phrase in ("Nickel content (Modelled)", "Inside stainless steel (official statistic; Modelled)"):
        assert phrase in body
    assert body.count('<span class="conf estimate">Modelled</span>') >= 2


def test_sister_series_are_equal():
    lines = EU["lines"]
    steel = HERE.parent / "steel-alloys-chain" / "data" / "eu_imports_by_origin.csv"
    if steel.exists():
        row = [r for r in csv.DictReader(steel.open(encoding="utf-8"))
               if r["cn8"] == "72026000" and r["year"] == str(EU["year"]) and r["origin"] == "Extra-EU total"][0]
        assert int(row["kg"]) == lines["ferronickel"]["kg"]


def test_no_local_path_in_the_page_or_data():
    import json
    texts = [PAGE] + [p.read_text(encoding="utf-8") for p in (HERE / "data").glob("*.json")] + [(HERE / "data" / "README.md").read_text(encoding="utf-8")]
    for t in texts:
        low = t.lower()
        for word in ("c:\\", "/users/", "atlas-private"):
            assert word not in low, word


def test_stainless_classes_add_up_and_cover_every_year():
    rows = list(csv.DictReader((HERE / "data" / "eu_stainless_annual.csv").open(encoding="utf-8")))
    totals, named = {}, {}
    for r in rows:
        key = (r["year"], r["flow"], r["nickel_class"], r["form"])
        if r["origin"] == "Extra-EU total":
            totals[key] = int(r["kg"])
        else:
            named[key] = named.get(key, 0) + int(r["kg"])
    for key, total in totals.items():
        assert named.get(key, 0) == total, key
    assert ST["full"] == list(range(2019, ST["last_full"] + 1))


def test_every_upper_line_has_a_twin_or_is_wire():
    lines = list(csv.DictReader((HERE / "data" / "stainless_lines.csv").open(encoding="utf-8")))
    for l in lines:
        if l["nickel_class"] == "ge_2.5" and l["cn8"][:4] != "7223":
            assert l["paired_line"], l["cn8"]


def test_scenarios_are_ordered_and_ranges_bracket_the_centre():
    y = ST["last_full"]
    for yy in ST["years"]:
        a, d = (ST["ni"][s][yy]["ge"] for s in ("A", "D"))
        assert d < a
    for s, o in ST["oat"].items():
        for lo, hi in o["inputs"].values():
            assert lo <= o["central"] + 1 and hi >= o["central"] - 1, s
    assert ST["lt_case"]["low"] <= ST["lt_case"]["central"] <= ST["lt_case"]["high"]
    # chromium share of the steel stays inside the family contents
    steel = sum(ST["tonnes"][y][g] for g in ("ge", "lt", "ns", "wire"))
    for s in ("A", "B", "C", "D"):
        assert 0.115 < ST["cr"][s][y]["all"] / steel < 0.225


def test_stainless_section_is_labelled_modelled_and_answers_its_question():
    body = PAGE.split('id="misses"')[1].split('id="recycling"')[0]
    assert "how much nickel enters the EU inside stainless steel, and from where" in body
    assert body.count('<span class="conf estimate">Modelled</span>') >= 2
    assert "8% to 12% nickel for all of them" in body


# ------------------------------------------------------------------ second reading, 16 December 2026
def plain(html):
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", html))


def test_favicon_head_is_kept():
    assert '<link rel="icon" href="/favicon.svg" type="image/svg+xml">' in PAGE


def test_unwrought_metal_low_case_is_the_legal_floor_for_nickel():
    c, lo, hi = EU["modelled"]["content_t"]["metal"]
    kg = EU["lines"]["metal"]["kg"]
    assert abs(c - kg * 0.99 / 1000) < 1 and abs(lo - kg * 0.975 / 1000) < 1 and abs(hi - kg / 1000) < 1
    assert round(EU["modelled"]["central_total_t"], -3) == 218000


def test_chromium_in_stainless_sentence_and_scenario_table():
    y = ST["last_full"]
    cr = {s: ST["cr"][s][y]["all"] / 1e6 for s in "ABCD"}
    assert (round(min(cr.values())), round(max(cr.values())), round(cr["B"])) == (350, 364, 353)
    weight = sum(ST["tonnes"][y][g] for g in ("ge", "lt", "ns", "wire"))
    text = plain(PAGE)
    assert "All the stainless steel imported under headings 7218 to 7223, 2.05 million tonnes, carried 350 to 364 thousand tonnes of chromium on the same scenarios." in text
    assert f"carried 350 to 364 thousand tonnes of chromium, about {100 * cr['B'] * 1e6 / weight:.1f}% of its weight under B" in text
    # the scenario table: nickel in the upper lines (with the wire) under A to D, and chromium in all lines under B, 2025
    table = PAGE[PAGE.index("<caption>Modelled nickel in EU-27 imports in the lines at 2.5% nickel or more (with"):]
    row = re.search(r"<tr><th scope=\"row\">2025</th>(.*?)</tr>", table).group(1)
    cells = [c.replace(",", "") for c in re.findall(r'<td class="n">([^<]*)</td>', row)]
    ni = [round((ST["ni"][s][y]["ge"] + ST["ni"][s][y]["wire"]) / 1e6) for s in "ABCD"]
    assert cells == [str(x) for x in ni] + [str(round(ST["ni"]["B"][y]["ns"] / 1e6)), str(round(cr["B"]))]


def test_indonesia_signal_is_stated_and_not_used():
    sg = ST["signal"]["Indonesia"]
    assert not sg["used"] and sg["matched_kg"] < 5e7
    assert f"its slope, −{abs(100 * sg['slope']):.1f} (±{100 * sg['se']:.1f}), is not used" in plain(PAGE)


def test_world_trade_captions_say_net_weight():
    for cap in re.findall(r"<caption>(.*?)</caption>", PAGE, flags=re.S):
        if "BACI" in cap:
            assert "gross weight" not in cap, cap[:80]
    assert "143,980 against 143,844" in PAGE and round(EU["lines"]["metal"]["by_year_kg"][2024] / 1000) - 143844 == 136
