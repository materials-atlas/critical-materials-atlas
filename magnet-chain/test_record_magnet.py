"""Tests of the calculations behind the magnet study.

Run from the repository root:  python -m pytest magnet-chain -q
"""

import json
import re
import sys
from html import escape
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))

import chain_data as c  # noqa: E402
import record_magnet as m  # noqa: E402


def test_hhi_single_origin_is_one():
    assert m.hhi([10]) == 1


def test_hhi_equal_origins():
    assert m.hhi([5, 5, 5, 5]) == pytest.approx(0.25)


def test_hhi_does_not_depend_on_units():
    assert m.hhi([900, 100]) == pytest.approx(m.hhi([9, 1])) == pytest.approx(0.82)


def test_hhi_of_total_leaves_unnamed_mass_out_of_the_sum():
    # 900 and 90 named, 10 without a named origin: shares are taken of the total of 1,000
    assert m.hhi_of_total([900, 90], 1000) == pytest.approx(0.81 + 0.0081)
    assert m.hhi_of_total([900, 90], 1000) < m.hhi([900, 90])
    assert m.hhi_of_total([600, 400], 1000) == pytest.approx(m.hhi([600, 400]))


def test_origin_concentration_bounds_bracket_named_index():
    year = {"total": {"kg": 1000}, "named": {"A": {"kg": 900}, "B": {"kg": 90}}, "unnamed": {"Q": {"kg": 10}}}
    out = m.origin_concentration(year)
    low, high = out["all_import_hhi_bounds"]
    assert out["unnamed_origin_kg"] == 10
    assert low < out["named_origin_hhi"] < high
    assert low == pytest.approx(m.hhi_of_total([900, 90], 1000))
    assert high == pytest.approx((910 ** 2 + 90 ** 2) / 1000 ** 2)


def test_origin_concentration_stops_when_origins_do_not_add_up():
    year = {"total": {"kg": 1000}, "named": {"A": {"kg": 900}}, "unnamed": {}}
    with pytest.raises(SystemExit):
        m.origin_concentration(year)


def test_period_by_origin_sums_and_reconciles():
    months = {
        "2025-01": {"total": {"kg": 110, "eur": 11}, "partners": {"CN": {"kg": 100, "eur": 10}, "JP": {"kg": 10, "eur": 1}}},
        "2025-02": {"total": {"kg": 50, "eur": 5}, "partners": {"CN": {"kg": 50, "eur": 5}}},
    }
    origins, total = m.period_by_origin(months, ["2025-01", "2025-02"])
    assert total == {"kg": 160, "eur": 16}
    assert origins["CN"] == {"kg": 150, "eur": 15}
    months["2025-02"]["total"]["kg"] = 60
    with pytest.raises(SystemExit):
        m.period_by_origin(months, ["2025-01", "2025-02"])


def test_shortfall_arithmetic():
    rows = m.shortfall(20000, 1000, cuts=(0.10, 0.50))
    assert rows[0]["missing_year_t"] == pytest.approx(2000)
    assert rows[0]["missing_quarter_t"] == pytest.approx(500)
    assert rows[0]["other_quarter_t"] == pytest.approx(250)
    assert rows[0]["multiple_of_other"] == pytest.approx(2.0)
    assert rows[0]["other_needed_t"] == pytest.approx(3000)
    assert rows[0]["other_needed_multiple"] == pytest.approx(3.0)
    assert rows[1]["missing_year_t"] == pytest.approx(10000)
    # the multiple is the same for a quarter as for a year
    assert rows[1]["missing_quarter_t"] / rows[1]["other_quarter_t"] == pytest.approx(rows[1]["multiple_of_other"])


def us_census():
    return {"years": {
        "2023": {
            "all_origins": {"sintered_smco": {"usd": 5, "declared_kg": 500, "air_kg": 1, "vessel_kg": 1},
                            "sintered_ndfeb": {"usd": 95, "declared_kg": 500, "air_kg": 48, "vessel_kg": 50}},
            "china": {"sintered_smco": {"usd": 1, "declared_kg": None, "air_kg": 1, "vessel_kg": 0},
                      "sintered_ndfeb": {"usd": 99, "declared_kg": None, "air_kg": 9, "vessel_kg": 90}}},
        "2024": {
            "all_origins": {"sintered_smco": {"usd": 10, "declared_kg": 500, "air_kg": 4, "vessel_kg": 6},
                            "sintered_ndfeb": {"usd": 90, "declared_kg": 500, "air_kg": 40, "vessel_kg": 50}},
            "china": {"sintered_smco": {"usd": 1, "declared_kg": None, "air_kg": 1, "vessel_kg": 0},
                      "sintered_ndfeb": {"usd": 99, "declared_kg": None, "air_kg": 9, "vessel_kg": 90}}},
    }}


def test_us_split_uses_value_and_shipped_weight():
    out = m.us_split(us_census())["2024"]
    assert out["all_origins"]["value_share"] == pytest.approx(0.10)
    assert out["all_origins"]["shipped_share"] == pytest.approx(0.10)
    assert out["all_origins"]["declared_share"] == pytest.approx(0.50)
    assert out["all_origins"]["smco_usd_per_shipped_kg"] == pytest.approx(1.0)
    assert out["china"]["declared_share"] is None
    assert out["china"]["shipped_share"] == pytest.approx(0.01)


def test_extremes_carry_their_year():
    us = m.us_split(us_census())
    out = m.extremes(us, ["2023", "2024"], "all_origins", "value_share")
    assert out == {"min": pytest.approx(0.05), "min_year": "2023", "max": pytest.approx(0.10), "max_year": "2024"}


def test_rounding_band():
    assert m.rounding_band({"units": 600000, "rounding_base": 200000}) == (400000, 600000, 800000)
    assert m.rounding_band({"units": 1629320, "rounding_base": None}) == (1629320, 1629320, 1629320)


def demand_inputs():
    return {
        "central": {
            "kg_per_motor": {"value": 1.5}, "pm_share": {"value": 0.5}, "pm_share_phev": {"value": 1.0}, "wind_kg_per_mw": {"value": 600},
            "wind_pm_share": {"offshore": {"value": 1.0}, "onshore": {"value": 0.1}},
        },
        "alternatives": {
            "kg_per_motor": [{"value": 1.0, "source": "a", "page": 1}, {"value": 4.0, "source": "b", "page": 2}],
            "pm_share": [{"value": 1.0, "source": "a", "page": 1}],
            "wind_kg_per_mw": [{"value": 1200, "source": "c", "page": 3}],
        },
        "wind_gw": {"2024": {"eu27_total": 12.0, "eu27_onshore": 10.0}},
    }


def example_vehicles():
    return {"battery_electric": {"units": 1000000, "rounding_base": None},
            "hybrid_plug_in": {"units": 600000, "rounding_base": 200000},
            "hybrid_not_plug_in": {"units": 1500000, "rounding_base": 300000}}


def test_worked_example_central():
    out = m.worked_example(example_vehicles(), demand_inputs(), "2024")
    central = out["central"]
    assert central["battery_electric"] == pytest.approx(750)       # 1,000,000 x 0.5 x 1.5 kg
    assert central["hybrid_plug_in"] == pytest.approx(900)         # 600,000 x 100% x 1.5 kg: every plug-in hybrid
    assert central["hybrid_not_plug_in"] == 0                      # left out of the central example
    assert central["wind_offshore"] == pytest.approx(1200)         # 2 GW x 100% x 600 kg per MW
    assert central["wind_onshore"] == pytest.approx(600)           # 10 GW x 10% x 600 kg per MW
    assert central["total"] == pytest.approx(3450)
    assert out["gw_with_magnets"] == pytest.approx(3.0)


def test_worked_example_changes_one_input_at_a_time():
    out = m.worked_example(example_vehicles(), demand_inputs(), "2024")
    changes = {item["key"]: item for item in out["changes"]}
    assert changes["kg_per_motor_1"]["difference_t"] == pytest.approx(-550)     # vehicles 1,650 t x (1 / 1.5 - 1)
    assert changes["kg_per_motor_4"]["difference_t"] == pytest.approx(2750)     # vehicles 1,650 t x (4 / 1.5 - 1)
    assert changes["pm_share_1"]["difference_t"] == pytest.approx(750)          # battery-electric cars double; plug-in hybrids stay
    assert changes["phev_units_low"]["difference_t"] == pytest.approx(-300)     # 200,000 fewer x 100% x 1.5 kg
    assert changes["phev_units_high"]["difference_t"] == pytest.approx(300)
    assert changes["other_hybrids_included"]["difference_t"] == pytest.approx(1125)
    assert changes["wind_kg_per_mw_1200"]["difference_t"] == pytest.approx(1800)  # wind doubles
    # each change moves one input only: the totals differ from the central total by that difference
    for item in out["changes"]:
        assert item["total_t"] == pytest.approx(out["central"]["total"] + item["difference_t"])


def test_evaluate_runs_on_the_study_data_and_reproduces_the_filed_figures():
    results = m.evaluate(m.load(m.INPUTS))
    assert round(results["imports_t"]["2024"]["total_t"], 3) == 20028.179
    assert round(results["imports_t"]["latest"]["total_t"]) == 19955
    assert round(results["episode"]["china_decline"], 3) == 0.077
    assert round(results["filed_check"]["gap_offset"], 3) == 0.111
    assert results["falls"][0]["missing_year_t"] > results["falls"][0]["other_year_t"]
    assert round(results["falls"][0]["other_needed_t"]) == 3277
    assert len(results["monthly_series"]) == 45
    assert round(results["worked_example"]["central"]["total"]) == 4519
    assert round(results["worked_example"]["central"]["hybrid_plug_in"]) == 900      # 600,000 x 100% x 1.5 kg
    assert round(results["imports_by_origin"]["2025"]["concentration_index"], 3) == 0.878
    assert round(results["us_split"]["2026"]["all_origins"]["smco_usd_per_shipped_kg"], 1) == 9.0
    assert round(results["us_split"]["2025"]["all_origins"]["smco_usd_per_shipped_kg"], 1) == 10.6
    assert round(results["us_split"]["2024"]["all_origins"]["smco_usd_per_shipped_kg"], 1) == 114.3
    assert round(results["imports_by_origin"]["latest_year_before"]["china_share"], 3) == 0.934


def page_text():
    inputs = m.load(m.INPUTS)
    page = m.render(inputs, m.evaluate(inputs))
    return page, re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", re.sub(r"<svg.*?</svg>", " ", page, flags=re.S)))


def test_page_has_no_unfilled_names_and_keeps_its_address():
    page, _ = page_text()
    assert "$" not in page.replace("$5.0B", "").replace("$388.4M", "")
    assert '<link rel="canonical" href="https://criticalmaterialsatlas.org/magnet-chain/magnet-chain">' in page
    assert 'id="trade-body"' in page and "window.CHAIN_TRADE='out/magnet_trade.json'" in page
    assert 'id="scope-addendum"' in page and 'id="origin-addendum"' in page
    assert '<table style="min-width:52rem">' in page


def test_page_wording():
    page, text = page_text()
    for phrase in ("NdFeB imports", "emand coverage", "five EU sites", "9% to 66%", "16.8% of", "figures add up", "Exhibit",
                   "wind output", "leanest", "14.6%", "can be bounded", "may be the larger flow",
                   "1,490", "116,000", "One comparison gives its scale", "not counted anywhere on this page", "three of them",
                   "chokepoint", "stranglehold"):
        assert phrase not in text, phrase
    # the page opens with the question, the answer and the findings, each finding with its class, before any section
    opening = text[text.index("The question."):text.index("Magnets inside imported goods Modelled")]
    order = [opening.index(phrase) for phrase in (
        "The answer in three sentences", "Three kinds of mass.", "Declared as magnets (official statistic, line mass).",
        "Inside imported goods (Modelled, magnet mass).", "From China, both ways", "Not estimated",
        "Rare earths inside the declared magnets (Modelled, rare-earth mass).", "Samarium-cobalt against NdFeB", "What Europe makes",
        "The Estonian plants", "The 2025 licensing", "Not known.")]
    assert order == sorted(order)
    for phrase in ("The EU-27 imported 20,888 tonnes of line mass under CN 8505 11 10 in 2025, 93.7% of it with China as declared origin",
                   "net imports were about 19,900 tonnes", "about 2% of the mass (1% to 4%)",
                   "for goods it is the origin of the good, not of the magnet",
                   "For 2025 as a whole China-origin line mass was 7.2% higher.", "the record does not show the cause",
                   "No record opened states that either plant has closed."):
        assert phrase in opening, phrase
    # wording withdrawn on 11 December 2026: each said more than its section, or contradicted another sentence
    for phrase in ("The EU makes no rare-earth metal", "did not jump", "do not agree.", "held about", "most are stand-up scooters",
                   "The supplier is Russian", "not a small role", "cannot be right", "None operating", "by mass;",
                   "no interruption", "All import figures are", "A ceiling:", "falls under the ferro-alloy line", "running down",
                   "cast in-house at two", "half of it light and half heavy", "a mine relationship in China supplies"):
        assert phrase not in text, phrase
    # everything beyond a division carries the label
    assert page.count('<span class="conf estimate">Modelled</span>') >= 8
    # the caveat on magnets inside goods stays with the direct-import figures
    assert text.count("are declared as those goods and are not counted") >= 2
    assert "If those origins alone were to make it up, with demand unchanged and magnets interchangeable" in text
    # the diffusion assumption is stated with what happens without it
    elements = text[text.index("From line mass to rare-earth mass: the chain of conversions"):text.index("Samarium-cobalt against NdFeB: output, price and use")]
    assert "Without that assumption the model gives 748 tonnes of dysprosium and 135 of terbium" in elements
    assert "a consistency check and not a confirmation" in elements
    # the goods without a factor, the scenario and the limits of the goods section are visible
    inside = text[text.index("Magnets inside imported goods Modelled"):text.index("Magnets declared as magnets: imports by declared origin")]
    assert "Goods for which no factor could be sourced" in inside and "It is left out of every total." in inside
    assert "an illustration of scale under the stated condition, not an estimate" in inside
    assert "The figures are gross" in inside and "where the magnets in it were made is not recorded" in inside
    # the trade of a country is not the trade of a plant, and the metal statistics are not added up
    chain = text[text.index("Europe's chain, stage by stage"):text.index("Grades and specifications: what public records show")]
    assert "Nothing in the statistics identifies the exporter." in chain
    assert "Identical entries under three codes are not three measurements" in chain
    assert "an entry for Hungary of 57,435 tonnes worth EUR 87,928, which implies about EUR 1.5 a tonne" in chain
    assert "from a Russian supplier" in chain and "This is a comparison of scale, not a production rate" in chain
    assert "They do not name a company." in chain and "rests on the statements of the company" in chain
    licensing = text[text.index("The 2025 licensing, by member state The chart"):text.index("What is not known")]
    assert "No company document found states a stoppage at a named plant in the EU." in licensing
    assert "EU-27 19,568 9,047 8,348 -7.7% -699" in licensing          # the table agrees with the finding to one decimal
    assert "is a forecast" in licensing and "which cover different periods and different groups of firms" in licensing
    assert "The record does not show what caused them." in licensing
    # the company's sentence about a mine is quoted, and the steps it skips are named
    assert "We have a relationship with a rare earth mine in China to provide either SmCo alloy or samarium" in text
    assert "A mine yields ore, not alloy." in text and "From a mine to a magnet alloy." in text


def test_statements_are_printed_as_filed():
    page, _ = page_text()
    rows = c.table("statements_selected.csv")
    assert len(rows) == 10
    for row in rows:
        assert escape(row["exact_quote"]) in page, row["date"]
        assert c.day(row["date"]) in page


def test_page_has_its_tables_and_charts():
    page, _ = page_text()
    assert page.count("<table") >= 30
    assert page.count("<svg") == 7
    assert 'class="chart"' not in page
    for mark in ("<rect", "<title>"):
        assert page.count(mark) > 20


# ---------------------------------------------------------------- calculations added on 11 December 2026

def model_inputs():
    return json.loads((c.DATA / "model_inputs.json").read_text(encoding="utf-8"))


def test_element_run_arithmetic():
    inp = {
        "application_shares_central": {"assessed_share_of_market": 1.0, "shares_of_assessed": {"a": 0.5, "b": 0.5},
                                       "class_of": {"a": "low", "b": "high", "not assessed": "low"}},
        "non_alloy_share_of_declared_mass": {"central": 0.0}, "smco_mass_share": {"central": 0.10},
        "grain_boundary_diffusion": {"share_of_output": 0.5, "reduction_central": 0.5, "applies_to": ["high"]},
        "dy_table_by_class_pct": {"low": 0.0, "high": 8.0},
        "tb_share_of_dy_plus_tb": {"central": 0.25}, "ndfeb_total_rare_earth_share": {"central": 0.30},
        "pr_share_of_nd_plus_pr": {"central": 0.25}, "sm_share_of_smco_mass": {"central": 0.25},
    }
    out = c.element_run(inp, 1000)
    assert out["smco_t"] == pytest.approx(100) and out["ndfeb_t"] == pytest.approx(900)
    assert out["Sm"] == pytest.approx(25)
    # half the mass is the high grade at 8%, cut by 0.5 x 0.5: heavy rare earths are 3% of NdFeB
    assert out["heavy_share_of_ndfeb"] == pytest.approx(0.03)
    assert out["Dy"] == pytest.approx(900 * 0.03 * 0.75) and out["Tb"] == pytest.approx(900 * 0.03 * 0.25)
    assert out["Nd"] + out["Pr"] == pytest.approx(900 * 0.27)
    assert out["Pr"] == pytest.approx(900 * 0.27 * 0.25)
    # the four NdFeB elements always add to the total rare-earth share
    assert out["Nd"] + out["Pr"] + out["Dy"] + out["Tb"] == pytest.approx(900 * 0.30)


def test_element_run_stops_on_shares_that_do_not_add_up():
    inp = model_inputs()
    with pytest.raises(SystemExit):
        c.element_run(inp, 1000, mix=[("a", 0.5, "N")])


def test_element_model_changes_one_input_at_a_time():
    inp = model_inputs()
    out = c.element_model(inp, {"2025": 20000.0})["2025"]
    central, changes = out["central"], {item["key"]: item for item in out["changes"]}
    assert len(changes) == 17
    # samarium content changes samarium only
    for key in ("sm_low", "sm_high"):
        assert all(changes[key][e] == pytest.approx(central[e]) for e in ("Nd", "Pr", "Dy", "Tb"))
        assert changes[key]["Sm"] != pytest.approx(central["Sm"])
    # the terbium split moves mass between dysprosium and terbium and nothing else
    assert changes["tb_low"]["Dy"] + changes["tb_low"]["Tb"] == pytest.approx(central["Dy"] + central["Tb"])
    # without diffusion there is more dysprosium and less neodymium, and the total of the four is unchanged
    assert changes["no_diffusion"]["Dy"] > 2 * central["Dy"] and changes["no_diffusion"]["Nd"] < central["Nd"]
    assert sum(changes["no_diffusion"][e] for e in ("Nd", "Pr", "Dy", "Tb")) == pytest.approx(sum(central[e] for e in ("Nd", "Pr", "Dy", "Tb")))
    for e in c.ELEMENTS:
        assert out["range"][e][0] <= central[e] <= out["range"][e][1]


def test_us_split_placed_on_eu_origins():
    year = {"all_origins": {"sintered_smco": {"usd": 10, "air_kg": 3, "vessel_kg": 3},
                            "sintered_ndfeb": {"usd": 190, "air_kg": 44, "vessel_kg": 50}},
            "china": {"sintered_smco": {"usd": 2, "air_kg": 1, "vessel_kg": 0},
                      "sintered_ndfeb": {"usd": 98, "air_kg": 9, "vessel_kg": 40}}}
    # by value: China 2 of 100, other origins 8 of 100; with 90% China the EU line would be 0.9 x 2% + 0.1 x 8%
    assert c.us_on_eu_weights(year, 0.9, "usd") == pytest.approx(0.026)
    # by shipped weight: China 1 of 50, other origins 5 of 50
    assert c.us_on_eu_weights(year, 0.9, "shipped") == pytest.approx(0.9 * 0.02 + 0.1 * 0.10)
    assert c.us_on_eu_weights(year, 1.0, "usd") == pytest.approx(0.02)


def test_day_and_source_text():
    assert c.day("2025-06-04") == "4 June 2025"
    assert c.source_text("JRC 2023 p.59 (77% of BEVs use PM motors) [rows 25-26]") == "JRC 2023 p.59 (77% of BEVs use permanent-magnet motors)"
    assert c.source_text("COMPUTED from two assumptions: 200 kW x 21.6 g per kW [rows 123, 125]") == "Computed from two assumptions: 200 kW × 21.6 g per kW"


def test_added_sections_reproduce_the_filed_figures():
    n = m.evaluate(m.load(m.INPUTS))["chain"]
    el = n["elements"]
    assert [round(el["2025"]["central"][e]) for e in c.ELEMENTS] == [4308, 1436, 336, 61, 104]
    assert [round(el["2024"]["central"][e]) for e in c.ELEMENTS] == [4131, 1377, 322, 58, 100]
    assert round(n["without_diffusion"]["2025"]["Dy"]) == 748 and round(n["without_diffusion"]["2025"]["Tb"]) == 135
    assert round(n["four_elements_t"]["2024"]) == 5888 and round(n["content_over_kfw_2024"], 1) == 24.1
    routes = n["type_routes"]
    assert round(routes["china_2021"][0], 4) == 0.0134 and round(routes["world_2020"], 4) == 0.0213
    assert [round(x, 4) for x in routes["us_on_eu_mass"]] == [0.0107, 0.0279]
    assert round(routes["estimate_t"]["central"]) == 418
    chain = n["europe_chain"]
    assert round(chain["estonia_compounds"]["2024"]["t"]) == 1280 and round(chain["estonia_compounds"]["2022"]["t"]) == 3515
    assert round(chain["russia"]["2025"]["import_t"]) == 3918 and round(chain["russia"]["2024"]["export_t"]) == 0
    assert round(chain["estonia_metal"][chain["latest"]]["t"]) == 103
    assert round(chain["magnets_sold"]["DE"]["2024"]["t"]) == 2917
    assert round(chain["eu_2024_without_hungary_t"], -1) == 4860
    states = n["member_states"]
    assert round(states["PL"]["apr_sep_change_pct"]) == -42 and round(states["EU27_2020"]["apr_sep_change_t"]) == -699
    assert round(n["exports_2025"]["t"]) == 988 and round(n["exports_2025"]["net_imports_t"], -2) == 19900


def test_heading_names_the_measure_and_the_year():
    title = m.title(m.evaluate(m.load(m.INPUTS)))
    assert title == ("Rare-earth magnets entering the EU, 2023 to 2026: what is declared, what is inside, and "
                     "what Europe makes")
    assert "direct imports" not in title
