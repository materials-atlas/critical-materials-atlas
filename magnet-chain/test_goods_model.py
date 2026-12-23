"""Tests of the Modelled magnet mass inside imported goods and of the page fragments of 16 December 2026.

Run from the repository root:  python -m pytest magnet-chain -q
"""

import json
import re
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import goods_model as g  # noqa: E402
import record_magnet as m  # noqa: E402
import revision_text as rt  # noqa: E402


def cell(units, kg):
    return {"units": units, "kg": kg, "eur": 0.0}


# ---------------------------------------------------------------- calculations

def test_period_label():
    assert g.period_label("2025") == "2025"
    assert g.period_label("2026-01 to 2026-10") == "January to October 2026"


def test_magnet_tonnes_by_units_and_by_mass():
    count = {"units": 1000.0, "units_china": 400.0, "t": 50.0, "t_china": 10.0}
    by_units = {"basis": "units", "kg": 2.0, "share": 0.5, "per_tonne": None}
    assert g.magnet_tonnes(by_units, count) == pytest.approx(1.0)            # 1,000 x 2 kg x 50%
    assert g.magnet_tonnes(by_units, count, "china") == pytest.approx(0.4)
    by_mass = {"basis": "mass", "kg": None, "share": None, "per_tonne": 0.002}
    assert g.magnet_tonnes(by_mass, count) == pytest.approx(0.1)
    assert g.magnet_tonnes(by_mass, count, "china") == pytest.approx(0.02)


def test_an_alternative_changes_only_what_it_names():
    good = {"basis": "units", "kg": 1.8, "share": 0.66, "alts": [{"label": "a", "kg": 1.0}, {"label": "b", "share": 0.98},
                                                                  {"label": "c", "basis": "mass", "per_tonne": 0.001}]}
    runs = dict(g.variants(good))
    assert runs["central"]["kg"] == 1.8 and runs["central"]["share"] == 0.66
    assert runs["a"]["kg"] == 1.0 and runs["a"]["share"] == 0.66
    assert runs["b"]["kg"] == 1.8 and runs["b"]["share"] == 0.98
    assert runs["c"]["basis"] == "mass" and runs["c"]["per_tonne"] == 0.001


def test_good_result_range_holds_the_central_value():
    good = {"basis": "units", "kg": 1.0, "share": 1.0, "alts": [{"label": "low", "kg": 0.5}, {"label": "high", "kg": 3.0}]}
    count = {"units": 2000.0, "units_china": 500.0, "t": 3000.0, "t_china": 700.0, "eur": 0.0, "raw_units": 2000.0, "has_units": True}
    row = g.good_result(good, count)
    assert (row["low"], row["magnet_t"], row["high"]) == pytest.approx((1.0, 2.0, 6.0))
    assert (row["china_low"], row["magnet_china_t"], row["china_high"]) == pytest.approx((0.25, 0.5, 1.5))
    assert row["china_share"] == pytest.approx(0.25)


def test_total_changes_one_good_at_a_time():
    rows = [{"magnet_t": 10.0, "magnet_china_t": 4.0, "low": 8.0, "high": 30.0, "china_low": 3.0, "china_high": 12.0},
            {"magnet_t": 5.0, "magnet_china_t": 1.0, "low": 1.0, "high": 6.0, "china_low": 0.2, "china_high": 1.2}]
    total = g.total_of(rows)
    assert total["central"] == 15.0 and total["china"] == 5.0
    assert total["one_low"] == 11.0          # the largest single fall is 4, in the second good
    assert total["one_high"] == 35.0         # the largest single rise is 20, in the first
    assert total["all_low"] == 9.0 and total["all_high"] == 36.0
    assert total["all_low"] <= total["one_low"] <= total["central"] <= total["one_high"] <= total["all_high"]


def test_implausible_car_counts_are_replaced_by_mass():
    origins = {g.ALL: cell(3000, 3_031_000), "CN": cell(1000, 1_800_000), "JP": cell(1000, 1_200_000), "GB": cell(1000, 31_000)}
    units = g.cleaned_units(origins, 400)
    assert units["CN"] == 1000 and units["JP"] == 1000
    assert units["GB"] == pytest.approx(31_000 / 1500)        # 31 kg a car: replaced by mass over the others' 1,500 kg
    # a mass with no count is treated the same way
    assert g.cleaned_units({"CN": cell(10, 15_000), "XX": cell(None, 30_000)}, 400)["XX"] == pytest.approx(20)


def test_provisional_months_are_checked_against_the_year_before():
    year_before = {g.ALL: cell(2000, 3_800_000), "CN": cell(1000, 1_900_000), "JP": cell(1000, 1_900_000)}
    months = {"2026-09": {g.ALL: cell(150, 285_000), "CN": cell(100, 190_000), "JP": cell(50, 95_000)},
              "2026-10": {g.ALL: cell(10_050, 285_000), "CN": cell(10_000, 190_000), "JP": cell(50, 95_000)}}
    log = []
    total, china = g.month_cleaned_units(months, year_before, 400, "phev", "87036010", log)
    assert china == pytest.approx(100 + 100)                  # October: 190 t at 1,900 kg a car, not 10,000 cars of 19 kg
    assert total == pytest.approx(300)
    assert len(log) == 1 and log[0]["month"] == "2026-10" and log[0]["units_declared"] == 10_000


def test_cars_from_china_are_counted_by_mass():
    cells = {"BE": {"units": 1000.0, "kg": 1_700_000.0}, "DE": {"units": 500.0, "kg": 800_000.0}, "NL": {"units": 2000.0, "kg": 400_000.0}}
    check = g.china_cells(cells, 700)
    assert check["kg_per_unit"] == pytest.approx(2_500_000 / 1500)           # the two cells heavy enough to be cars
    assert check["light_units"] == 2000 and check["light_kg_per_unit"] == pytest.approx(200)
    assert check["units"] == 3500
    # a month's count by mass does not depend on the declared units
    rows = {"2026-09": {"units_china": 100.0, "kg_china": 180_000.0}, "2026-10": {"units_china": 5000.0, "kg_china": 180_000.0}}
    series = g.series_by_mass(rows, {"2026": 1800.0})
    assert series["2026-09"] == pytest.approx(100.0) and series["2026-10"] == pytest.approx(100.0)


def test_counts_put_china_by_mass_and_other_origins_by_the_rule():
    cube = {"bev": {"2025": {"87038010": {g.ALL: cell(4000, 3_231_000), "CN": cell(2000, 1_700_000), "JP": cell(1000, 1_500_000), "GB": cell(1000, 31_000)}}}}
    count = g.counts(cube, "bev", "2025", 400, 1700.0)
    assert count["units_china"] == pytest.approx(1000)                       # 1,700 t at 1,700 kg a car, not the 2,000 declared
    assert count["units"] == pytest.approx(1000 + 1000 + 31_000 / 1500)


# ---------------------------------------------------------------- the study data

@pytest.fixture(scope="module")
def results():
    return m.evaluate(m.load(m.INPUTS))


@pytest.fixture(scope="module")
def page(results):
    html = m.render(m.load(m.INPUTS), results)
    return html, re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", re.sub(r"<svg.*?</svg>", " ", html, flags=re.S)))


def test_every_good_is_its_count_times_its_factor(results):
    goods = results["goods"]
    factors = {good["key"]: good for good in g.load_factors()["goods"]}
    year = goods["reference_year"]
    assert len(goods["goods"]) == len(factors) >= 20
    for key, good in goods["goods"].items():
        row, spec = good["by_period"][year], factors[key]
        if spec["basis"] == "units":
            assert row["magnet_t"] == pytest.approx(row["units"] * spec["kg"] * spec["share"] / 1000)
        else:
            assert row["magnet_t"] == pytest.approx(row["import_t"] * spec["per_tonne"])
        assert row["low"] <= row["magnet_t"] <= row["high"]
        assert row["magnet_china_t"] <= row["magnet_t"] + 1e-9


def test_totals_are_sums_and_ranges_are_nested(results):
    goods = results["goods"]
    for period in goods["periods"]:
        block = goods["totals"][period]
        rows = [good["by_period"][period] for good in goods["goods"].values()]
        assert block["all"]["central"] == pytest.approx(sum(row["magnet_t"] for row in rows))
        assert block["group1"]["central"] + block["group2"]["central"] == pytest.approx(block["all"]["central"])
        assert block["all"]["all_low"] <= block["all"]["one_low"] <= block["all"]["central"] <= block["all"]["one_high"] <= block["all"]["all_high"]
    assert goods["periods"][0] == "2019" and goods["latest"].startswith("2026-01 to ")


def test_the_magnet_line_of_the_new_update_stays_close_to_the_filed_series(results):
    comparison = results["goods"]["comparison"]
    assert comparison["declared_t"] == pytest.approx(results["imports_t"]["2025"]["total_t"])
    assert abs(comparison["declared_t_new_update"] / comparison["declared_t"] - 1) < 0.002
    assert comparison["china_share_inside"] < comparison["china_share_declared"]


def test_the_scenario_and_the_goods_without_a_factor_are_in_no_total(results):
    goods = results["goods"]
    year = goods["reference_year"]
    assert "wind" not in goods["goods"]
    assert goods["wind_scenario"][year]["low"] == 0.0 < goods["wind_scenario"][year]["magnet_t"] < goods["wind_scenario"][year]["high"]
    assert goods["wall_total"]["import_t"] > 1e6
    assert goods["wall_total"]["per_1pct_t"] == pytest.approx(goods["wall_total"]["import_t"] / 100)


def test_answer_has_three_sentences_and_they_are_on_the_page(results, page):
    html, text = page
    sentences = rt.answer(m.load(m.INPUTS), results)
    assert len(sentences) == 3
    for sentence in sentences:
        assert sentence in text
    assert text.index("The answer in three sentences") < text.index("Findings") < text.index("Magnets inside imported goods Modelled")
    record = json.loads(m.RECORD.read_text(encoding="utf-8"))
    assert set(record["chokepoint"]) == {"product", "stage", "mechanism", "physics", "holder", "share", "control", "conf", "research"}


def test_sentences_corrected_at_the_second_reading(results, page):
    _, text = page
    goods = results["goods"]
    year = goods["reference_year"]
    wall, comparison = goods["wall_total"], goods["comparison"]
    same = comparison["same_update"]
    # the goods without a factor: nine groups since 23 December 2026 (the fans other than household fans), and the subtotal named in the answer is part of their sum
    assert wall["groups"] == len(goods["walls"]) == 9
    assert wall["import_t"] == pytest.approx(sum(item["by_period"][year]["import_t"] for item in goods["walls"]))
    motors = [item for item in goods["walls"] if any(key.startswith("motor") or key == "generator" for key in item["keys"])]
    assert wall["motors_and_parts_t"] == pytest.approx(sum(item["by_period"][year]["import_t"] for item in motors))
    assert len(motors) == 2 and wall["import_t"] / 2 < wall["motors_and_parts_t"] < wall["import_t"]
    assert (f"while the magnets inside nine further groups of goods cannot be estimated from public records: {wall['import_t'] / 1e6:.2f} million tonnes of goods in {year}, "
            f"{wall['motors_and_parts_t'] / 1e6:.2f} million of them") in text
    # the goods section sets the goods beside the magnet line of the same update, and the shares do not depend on the update
    assert same["declared_t"] == pytest.approx(goods["declared_same_update"][year]["t"]) and same["declared_t"] != comparison["declared_t"]
    for key in ("inside_over_declared", "group1_over_declared", "china_inside_share_of_china_total"):
        assert round(100 * same[key]) == round(100 * comparison[key])
    inside = text[text.index("Magnets inside imported goods Modelled"):text.index("Magnets declared as magnets: imports by declared origin")]
    assert f"{same['declared_t']:,.0f} tonnes of line mass declared as magnets in {year}" in inside
    assert f"{comparison['declared_t']:,.0f} tonnes of line mass" not in inside
    # goods taken by count and goods taken by mass
    factors = {good["key"]: good for good in g.load_factors()["goods"]}
    assert sum(1 for spec in factors.values() if spec["basis"] == "units") == 15 and sum(1 for spec in factors.values() if spec["basis"] == "mass") == 8
    assert "the number of units for the fifteen goods whose factor is a magnet mass per unit, the declared mass for the eight goods" in inside
    # wording withdrawn at the second reading, and what replaced it
    for phrase in ("China-origin magnet tonnage", "arrives from Asia", "bound EU metal output", "ran at about half of capacity", "it ran at about half",
                   "What makes the magnet dear", "the cost is the cobalt", "record none of this", "Every tonnage on this page", "smaller groups",
                   "weighing 171 kg each", "where customs publish one", "two fifths of the flow", "neodymium and praseodymium the rest", "2.0 million tonnes"):
        assert phrase not in text, phrase
    for phrase in ("a fall of 427 tonnes out of the EU's fall of 699 tonnes", "running it at about 50 percent capacity",
                   "the majority of U.S. demand is in the form of imported products with the magnets embedded in them",
                   "If the motors with magnets weighed as much as the others", "neodymium and praseodymium the other 28.1%",
                   "the statistics give neither a total of rare-earth metal sold in the EU nor its split by element",
                   "its owner does not name who sells it", "they record no purity beyond it, no impurity and no magnet grade",
                   "Imported magnets are counted on this page in three kinds of mass"):
        assert phrase in text, phrase


def test_sections_follow_the_question(page):
    _, text = page
    order = [text.index(heading) for heading in (
        "The answer in three sentences", "Magnets inside imported goods Modelled", "Magnets declared as magnets: imports by declared origin",
        "From line mass to rare-earth mass: the chain of conversions", "Samarium-cobalt against NdFeB: output, price and use",
        "What the customs line measures", "Europe's chain, stage by stage", "The two Estonian plants: what the records show",
        "The plant register", "Grades and specifications: what public records show", "The 2025 licensing, by member state",
        "What is not known", "Appendix: a worked example")]
    assert order == sorted(order)


def test_every_kind_of_mass_is_named(page):
    html, text = page
    assert "Three kinds of mass." in text
    for phrase in ("tonnes of line mass under CN 8505 11 10", "All tonnages in this section are magnet mass", "Rare-earth mass, by element",
                   "All tonnages in this section are line mass", "tonnes of compounds as sold"):
        assert phrase in text, phrase
    conversions = text[text.index("From line mass to rare-earth mass"):text.index("Samarium-cobalt against NdFeB: output, price and use")]
    for step in ("1. Declared line mass", "3. Split by magnet type", "4. Rare earths in the NdFeB magnets", "5. Of which dysprosium and terbium",
                 "7. Praseodymium, and neodymium", "8. Terbium, and dysprosium", "9. Samarium in the samarium-cobalt magnets", "All rare earths in the line"):
        assert step in conversions, step
    assert "saves 65% of the dysprosium and terbium in them" in conversions


def test_estonian_plants_are_given_as_the_records_show_them(page):
    _, text = page
    section = text[text.index("The two Estonian plants: what the records show"):text.index("The plant register")]
    assert "No release of the owner, no report of the public broadcaster and no register entry opened on 16 December 2026 states that either plant has closed." in section
    assert "Whether the light rare-earth lines are running today is not documented." in section
    assert "production slow-downs and intermittent stoppages" in section and "temporarily idled" in section
    assert "mainly sold product samples" in section


def test_wording_stays_calm_and_the_page_has_its_exhibits(page):
    html, text = page
    lowered = text.lower()
    for word in ("stranglehold", "weaponis", "chokepoint", "the world's"):
        assert word not in lowered, word
    assert html.count('<span class="conf estimate">Modelled</span>') >= 8
    assert 'class="chart"' not in html and html.count("<svg") == 7 and html.count("<table") >= 30
    assert "$" not in html.replace("$5.0B", "").replace("$388.4M", "")


def test_plant_register_keeps_capacity_and_output_apart(page):
    html, text = page
    inputs = m.load(m.INPUTS)
    assert len(inputs["plants"]) == 34
    for plant in inputs["plants"]:
        assert set(plant) >= {"stage", "operator", "place", "eu", "status", "dates", "capacity", "output", "inputs", "owner", "basis", "sources"}
        assert all(key in inputs["sources"] for key in plant["sources"])
    assert "Published capacity" in text and "Published output" in text and "Origin of inputs, as stated" in text


# ---------------------------------------------------------------- follow-up of 23 December 2026: the feed of Sillamäe and Narva

def test_feed_of_the_estonian_plants_reproduces_the_customs_record(results):
    f = results["feed"]
    assert f["comext_update"] == "2026-12-16" and f["last_month"] == "2026-10"
    years = f["russia_by_year"]
    assert {year: round(item["russia_t"], 1) for year, item in years.items()} == {
        "2022": 4511.4, "2023": 4026.0, "2024": 3676.2, "2025": 3918.3, "2026": 2257.2}
    assert {year: round(item["extra_eu_t"], 1) for year, item in years.items()} == {
        "2022": 4711.2, "2023": 4357.9, "2024": 3676.5, "2025": 3921.5, "2026": 2327.2}
    assert all(item["russia_cerium_t"] == pytest.approx(item["russia_t"]) for item in years.values())   # all under CN 2846 10 00
    assert round(years["2025"]["russia_share"], 3) == 0.999
    assert f["months_without_russia"] == ["2023-06", "2026-10"]
    assert f["last_month_with_russia"] == "2026-09" and round(f["last_lot_t"], 1) == 59.4 and round(f["smallest_lot_before_t"], 1) == 99.0
    assert round(f["russia_by_month"]["2026-08"], 1) == 277.2 and f["russia_by_month"]["2026-10"] == 0
    metal = f["metal_latest"]
    assert (round(metal["WORLD"], 1), round(metal["VN"], 1), round(metal["TH"], 1), round(metal["CN"], 2), round(metal["JP"], 2)) == (123.1, 112.0, 8.0, 2.55, 0.37)
    assert [(period, round(value, 1)) for period, value in f["viet_nam_lots"]] == [("2026-03", 36.0), ("2026-06", 36.0), ("2026-08", 20.0), ("2026-10", 20.0)]
    ferro = f["ferro_alloy_line_china"]
    assert [round(ferro[year]["t"], 1) for year in ("2024", "2025", "2026")] == [19.0, 11.0, 30.0] and round(ferro["2026"]["eur"]) == 799076
    assert round(f["other_compounds_latest_t"], 1) == 70.0 and round(f["other_compounds_latest"]["NO"], 1) == 46.2 and round(f["other_compounds_latest"]["BR"], 1) == 20.8
    assert round(f["malaysia_compounds"]["2019"], 1) == 504.0 and f["metal_from_malaysia_or_australia_t"] == 0
    assert [round(f["us_compounds"][year], 1) for year in ("2021", "2022", "2023")] == [254.5, 196.0, 331.6] and f["us_compounds_since_2024_max_t"] < 0.1


def test_feed_of_the_estonian_plants_states_the_law_the_dates_and_the_links():
    inputs = m.load(m.INPUTS)
    feed = inputs["feed_2026_12_23"]
    law = feed["silmet"]["law"]
    assert law["import_annex"] == "XXI" and law["import_annex_has_2846"] is False and law["export_annex_with_2846"] == "XXIII"
    assert law["supplier_listed"] is False and law["consolidated_833"] == "2026-11-27" and law["consolidated_269"] == "2026-11-16"
    assert [item["date"] for item in feed["silmet"]["statements"]] == [
        "2021-07-07", "2026-10-08", "2026-10-08", "2026-10-09", "2026-10-10", "2026-10-10", "2026-10-13", "2026-10-14"]
    narva = feed["narva"]
    assert [(item["source"], item["date"], item["status"].split(";")[0]) for item in narva["links"]] == [
        ("neo_efr_2021", "2021-07-07", "Definitive supply agreement"), ("neo_hastings_2023", "2023-06-12", "Non-binding heads of agreement"),
        ("neo_meteoric_2024", "2024-05-01", "Non-binding memorandum"), ("neo_cyclic_2026", "2026-03-02", "Non-binding memorandum"),
        ("neo_carester_2026", "2026-08-31", "Binding term sheet"), ("neo_rainbow_2026", "2026-09-24", "Memorandum")]
    assert narva["verdict"] == "Cannot be settled" and narva["energy_fuels_titles_read"] == 74 and narva["energy_fuels_titles_naming_neo"] == 0
    funding = narva["funding"]
    assert "18.7 million Euros" in funding["jtf_2022"]["quote"] and funding["jtf_rate"] == 0.23 and funding["innovation_fund_eur_m"] == 126
    assert funding["innovation_fund_signature"] == "signature of the grant agreement by March 23, 2027"
    assert "3,000 MT TREO" in narva["links"][2]["quote"] and "900 MT of Nd-Pr oxide" in narva["links"][2]["quote"] and narva["links"][2]["later"]["page"] == 239
    for key in ("vm_20261009", "err_20261008", "err_20261010", "err_20261019", "reg833_cons", "reg2026_2846", "reg269_cons", "neo_efr_2021", "neo_hastings_2023",
                "neo_build_2023", "neo_meteoric_2024", "neo_cyclic_2026", "neo_carester_2026", "neo_rainbow_2026", "neo_jtf_2022", "mei_booklet", "mei_lynas_2026", "efr_releases"):
        assert key in inputs["sources"], key
    narva_rows = {plant["stage"]: plant for plant in inputs["plants"] if plant["place"] == "Narva, Estonia" and plant["status"] != "Planned"}
    assert "seller not named by the owner" in narva_rows["Alloy"]["inputs"] and "neo_carester_2026" in narva_rows["Alloy"]["sources"]
    assert "Who owns the sellers of the metal is not established" in narva_rows["Sintered NdFeB"]["inputs"]
    row = next(item for item in inputs["independence"] if item["origin"] == "Estonia (Narva)")
    assert row["status"].startswith("Cannot be settled") and "not established" in row["status"]


def test_feed_of_the_estonian_plants_on_the_page(page):
    import html as html_module
    html, text = page
    text = html_module.unescape(text)
    silmet = text[text.index("The Russian feed of the Sillamäe plant: the law, the dates and the customs record on 23 December 2026"):
                  text.index("The feed of the Narva magnet plant: the sourcing links on record")]
    for phrase in ("falls under one line, CN 2846 10 00, cerium compounds: 3,918 tonnes of compounds in 2025, 99.9% of the 3,921 tonnes",
                   "that annex lists no line of heading 2846 (rare-earth compounds) and none of heading 2805 (rare-earth metals)",
                   "So EU law sets no end date and no wind-down period for this supply on 23 December 2026.",
                   "2026, to October 284 287 393 366 116 297 178 277 59 0 n.p. n.p. 2,257 2,327 97.0%",
                   "2023 198 614 475 475 287 0 353",
                   "The last lot recorded is that of September 2026, 59 tonnes, the smallest since January 2022.",
                   "October 2026 has none, the first month without since June 2023.",
                   "70 tonnes of rare-earth compounds from other origins outside the EU, 46 from Norway, 21 from Brazil and 2.5 from China",
                   "Innovation Fund grant of up to EUR 126 million", "No grant agreement or decision opened states a deadline for the Russian feed."):
        assert phrase in silmet, phrase
    narva = text[text.index("The feed of the Narva magnet plant: the sourcing links on record"):text.index("The plant register")]
    for phrase in ("in four lots (36 in March, 36 in June, 20 in August, 20 in October)", "123 tonnes of rare-earth metal from all origins: 112 declared from Viet Nam, 91% of the total",
                   "19 tonnes in 2024, 11 in 2025 and 30 in January to October 2026, worth EUR 0.80 million", "This is an observation, not an identification.",
                   "255 tonnes in 2021, 196 in 2022 and 332 in 2023", "rare-earth compounds from Malaysia 504 tonnes in 2019",
                   "grant covers 23% of eligible costs", "Ownership and control of Narva's feed: cannot be settled.",
                   "No link on record covers metal or alloy, the input the plant melts.", "to be signed by 23 March 2027"):
        assert phrase in narva, phrase
    opening = text[text.index("The question."):text.index("Magnets inside imported goods Modelled")]
    assert "No EU act opened bans the import of rare-earth compounds from Russia or lists the supplier" in opening
    assert "who sells the Narva plant its metal" in opening
    assert 'id="silmet-feed"' in html and 'id="narva-feed"' in html and 'href="#narva-feed"' in html


def test_sentences_corrected_at_the_reading_of_23_december(results, page):
    import html as html_module
    _, text = page
    text = html_module.unescape(text)
    goods, chain = results["goods"], results["chain"]
    year = goods["reference_year"]
    factors = g.load_factors()
    by_key = {good["key"]: good for good in factors["goods"]}
    lines = list(__import__("csv").DictReader(open(g.DATA / "goods_lines.csv", encoding="utf-8")))
    # household fans: the compilation's factor is applied to CN 8414 51 00 only; the four 8414 59 lines are a group without a factor
    assert [row["cn8"] for row in lines if row["good"] == "fan"] == ["84145100"]
    assert [row["cn8"] for row in lines if row["good"] == "fan_other"] == ["84145915", "84145925", "84145935", "84145995"]
    fan = goods["goods"]["fan"]["by_period"][year]
    assert round(fan["import_t"]) == 105071 and fan["magnet_t"] == pytest.approx(fan["import_t"] * by_key["fan"]["per_tonne"])
    other = next(wall for wall in goods["walls"] if wall["keys"] == ["fan_other"])
    assert round(other["by_period"][year]["import_t"]) == 75133
    assert [round(goods["totals"][year][block]["central"]) for block in ("group1", "group2", "all")] == [3963, 8099, 12063]
    assert round(goods["wall_total"]["import_t"] / 1e6, 2) == 2.07
    # customs lines of the 23 goods that carry imports, and all lines of the table
    assert goods["lines_of_goods_with_data"] == 76 and goods["lines_of_goods"] == 77 and goods["lines"] == 119
    assert "for 23 goods, from the 76 customs lines of those goods that carry imports" in text and "lists 119, with those of the magnet line" in text
    # loudspeakers: widest relative to the central figure and largest rise of group 1; electric hand tools widest in tonnes
    speaker = goods["goods"]["speaker"]["by_period"][year]
    tools = goods["goods"]["tools"]["by_period"][year]
    assert round(speaker["high"]) == 1829 and round(speaker["high"] / speaker["magnet_t"]) == 63
    assert all(speaker["high"] / speaker["magnet_t"] >= good["by_period"][year]["high"] / good["by_period"][year]["magnet_t"] for good in goods["goods"].values())
    assert all(tools["high"] - tools["low"] >= good["by_period"][year]["high"] - good["by_period"][year]["low"] for good in goods["goods"].values())
    assert "gives 1,829 tonnes against 29, 63 times as much" in text and "electric hand tools, 2,558 to 7,994" in text
    # headphones: 0.93 g in 90 g is 10.3 kg a tonne, and the row is its declared mass times that
    head = goods["goods"]["headphone"]["by_period"][year]
    assert by_key["headphone"]["per_tonne"] == pytest.approx(0.93 / 90) and round(head["magnet_t"]) == 392
    assert "0.93 g per 90 g headphone: 10.3 kg of magnet per tonne" in text
    # cars: the mass per car of each line, and the rise from China
    cells = goods["china_car_cells"]
    assert [round(cells[key][year]["kg_per_unit"]) for key in ("bev", "phev", "hev", "ice")] == [1585, 1904, 1425, 986]
    assert "1,585 kg for battery-electric cars, 1,904 kg for plug-in hybrid cars" in text
    first = goods["years"][0]
    rise = {key: good["by_period"][year]["magnet_china_t"] - good["by_period"][first]["magnet_china_t"] for key, good in goods["goods"].items()}
    cars = sum(rise[key] for key in ("bev", "phev", "hev"))
    assert max(rise, key=rise.get) == "tools" and round(cars) == 838 and round(rise["tools"]) == 1020
    assert "838 of that rise is in battery-electric, plug-in hybrid and hybrid cars" in text
    # samarium oxide, and each figure beside its own assumption
    prices = m.load(m.INPUTS)["type_evidence"]["raw_material_prices"]["samarium_oxide_usd_per_kg"]
    assert (min(prices), max(prices)) == (2.01, 3.34) and "USD 2.01 to 3.34 per kilogram in 2021 to 2025" in text
    assert "9,300 tonnes of samarium-cobalt a year at 36% samarium and 13,400 tonnes at 25%" in text
    assert "322 tonnes of alloy in nine months at 32% rare earths and 343 tonnes at 30%" in text
    europe = chain["europe_chain"]
    assert europe["german_group_t"][1] > europe["german_group_t"][0]
    assert "(EUR 113), that is about 710 tonnes of magnets, Finland included, and divided by its value per kilogram of exports (EUR 167), about 480 tonnes" in text
    assert europe["eu_2025_without_hungary_t"] == pytest.approx(167640 - 164000)
    assert "about 3,640 tonnes without one implausible member-state entry" in text and "EU-27 about 3,640 without an implausible Hungarian entry of 164,000 tonnes" in text
    assert "it sold 110 to 152 tonnes a year" in text and "read as a year's capacity, those tonnages are 22% to 30% of it" in text
    # wording withdrawn at this reading, and what replaced it
    for phrase in ("The part that grows is cars", "widest single uncertainty", "a memorandum is not binding; a term sheet or an agreement is", "USD 2 to 3 per",
                   "without motors, is of the order", "described its plant at Hai Phong", "with 283 and 233 employees", "the last month in the data, September 2026",
                   "of the 500 tons that", "from 119 customs lines", "the grades that hold dysprosium or terbium, which are what", "made mostly from compounds imported from Russia"):
        assert phrase not in text, phrase
    for phrase in ("the one at Sillamäe with 283 employees", "as each document states it: the heads of agreement and the memoranda are not binding",
                   "would be integrated from the separation and refining of rare earths to sintering (“will achieve”)",
                   "samarium-cobalt magnet materials and NdFeB magnets, materials and powders that hold terbium or dysprosium",
                   "or samarium, which samarium-cobalt magnets use", "The update of 16 December 2026 adds October 2026",
                   "AC traction motors over 75 kW are in group 2", "are magnets inside electric hand tools"):
        assert phrase in text, phrase


def test_every_percentage_names_its_denominator(page):
    # rule of 22 December 2026: a percentage carries what it is a share of. The archive of the two notes filed on
    # 24 November 2026 (section id "filed") is kept word for word as filed and is left out of the scan; so are quotations.
    html, _ = page
    assert m.bare_percentages(html) == []
    assert m.bare_percentages("<body><p>China 62%.</p></body>")
    assert not m.bare_percentages("<body><p>China supplied 62% of the import mass.</p></body>")
    assert m.bare_percentages('<body><table><caption>Imports</caption><tr><td>China</td><td>62%</td></tr></table></body>')
    assert not m.bare_percentages('<body><table><caption>Share of import mass</caption><tr><td>China</td><td>62%</td></tr></table></body>')
    assert not m.bare_percentages('<body><section class="filed" id="filed"><p>The ratio is 11.1%.</p></section></body>')
    assert not m.bare_percentages("<body><p>It said “up to 62%”.</p></body>")
    text = html_module_unescape(html)
    for phrase in ("the United States took 30% of that tonnage", "China 94% of world output", "in which it holds a 20% stake",
                   "13% higher than in July 2024", "in per cent of the weight of the magnet", "of the line's customs value"):
        assert phrase in text, phrase


def html_module_unescape(value):
    import html as html_module
    return html_module.unescape(value)
