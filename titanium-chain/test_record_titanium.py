"""Tests of the titanium study's builder, data files and page.

Run from the repository root:  python -m pytest titanium-chain -q
"""

import base64
import csv
import json
import re
import sys
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import record_titanium as m  # noqa: E402


@pytest.fixture(scope="module")
def inputs():
    return m.load(m.INPUTS)


@pytest.fixture(scope="module")
def world(inputs):
    return m.evaluate_world(inputs)


@pytest.fixture(scope="module")
def europe(inputs, world):
    return m.evaluate_europe(inputs, world)


@pytest.fixture(scope="module")
def page(inputs, world, europe):
    return m.render(inputs, world, europe)


def test_tio2_to_titanium_factor_from_atomic_weights(europe):
    assert europe["ti_per_tio2"] == pytest.approx(47.867 / (47.867 + 2 * 15.999))


def test_grade_scenarios_are_ordered_and_bracket_scrreen(europe):
    sc = europe["ore"]["scenarios_tio2_t"]
    assert sc["low"] < sc["central"] < sc["high"]
    assert sc["low"] < europe["ore"]["scrreen_tio2_t"] < sc["high"]
    assert sc["high"] < europe["ore"]["total_t"]


def test_scrreen_rule_reproduces_its_published_consumption(europe):
    b = europe["bench"]
    assert b["ti_t_rule"] == pytest.approx(b["net_imports_t"] * 0.32)
    assert abs(b["rule_over_published"] - 1) < 0.02


def test_origin_shares_add_to_one(europe):
    assert sum(europe["ore"]["shares"].values()) == pytest.approx(1, abs=0.01)
    for y in ("2019", "2023", "2025"):
        assert sum(europe["pigment"][y]["shares"].values()) == pytest.approx(1, abs=0.01)


def test_metal_figures_equal_the_aerospace_study(europe):
    m_ = europe["metal"]
    assert round(m_["unwrought_t"]) == 15728
    assert round(m_["mill_t"]) == 31014
    assert m_["sponge_china_2025"] == pytest.approx(260000 / 366300)


def test_metal_tables_are_unchanged_copies_of_the_aerospace_tables():
    sister = HERE.parent / "aerospace-chain" / "data"
    if not sister.exists():
        pytest.skip("aerospace study not present")
    for name in ("eu_trade_annual.csv", "eu_imports_by_origin.csv", "eu_imports_by_importer.csv", "eu_imports_monthly.csv", "sponge_usgs.csv"):
        assert (HERE / "data" / ("metal_" + name)).read_bytes() == (sister / name).read_bytes(), name


def test_episode_periods_and_shares(europe):
    ep = europe["episode"]
    assert [x["months"] for x in ep[:4]] == [12, 7, 5, 11]
    for x in ep:
        assert 0 < x["china_share"] < 1
        assert x["china_t"] + x["other_t"] == pytest.approx(x["all_t"])


def test_inside_goods_one_at_a_time_ranges_contain_the_central_value(europe):
    ins = europe["inside"]
    assert ins["all_low"] < ins["central"] < ins["all_high"]
    for r in ins["oat"]:
        assert r["low"] <= ins["central"] <= r["high"]


def test_apparent_consumption_matches_the_commission_in_size(europe):
    ad = m.load(m.EUROPE)["ad_case"]
    assert abs(europe["apparent"][2023]["t"] / ad["consumption_t"][-1] - 1) < 0.05


def test_apparent_consumption_is_on_one_basis_tonnes_of_tio2(europe):
    # Second reading, 16 December 2026: PRODCOM counts TiO2; trade is converted (2823 at 100%, 3206 11 at 80-100%).
    ap = europe["apparent"][2023]
    assert ap["basis"] == "tonnes of TiO2"
    assert ap["t_low"] < ap["t"] < ap["t_high"]
    pc = europe["prodcom"][2023]["sum_t"]
    assert ap["t_high"] == pytest.approx(pc + europe["pigment"]["2023"]["t"] - europe["pigment"]["2023"]["exports_t"])
    assert round(ap["t"]) == 931013


def test_scrreen_oxide_stage_on_its_own_scope(europe):
    so = europe["scrreen_oxides"]
    assert abs(so["import_reliance"] - 0.18) < 0.02
    assert round(so["consumption_t_ti"]) == 380350
    assert so["import_reliance_latest"] > so["import_reliance"]


def test_norway_at_the_usgs_ratio_raises_the_central_scenario(europe):
    ore = europe["ore"]
    assert ore["norway_usgs_ratio"] == pytest.approx(410 / 690)
    no_kg = next(r["t"] for r in ore["rows"] if r["origin"] == "NO") * 1000
    extra = no_kg * (ore["norway_usgs_ratio"] - 0.445) / 1000
    assert ore["central_tio2_t_norway_at_usgs"] == pytest.approx(ore["scenarios_tio2_t"]["central"] + extra)
    assert min(ore["uv"][r["origin"]] for r in ore["rows"]) == ore["uv"]["NO"]


def test_unit_value_span_of_the_eu_lines(europe):
    uv = {k: x["uv_2025"] for k, x in europe["lines"].items()}
    assert min(uv, key=uv.get) == "26140000" and max(uv, key=uv.get) == "81089090"
    assert round(uv["81089090"] / uv["26140000"]) == 257


def test_modelled_metal_share_against_the_quoted_figures(world):
    m_ = world["modelled_metal_share"]
    assert 0.025 < m_["2019"]["share"] < 0.05
    assert m_["2024"]["share"] > 0.05 and m_["2025"]["share"] > 0.05
    assert m_["2025"]["share"] < m_["2024"]["share"]


def test_three_layers_counts(europe):
    tl = europe["three_layers"]
    links = m.load(m.LINKS)["links"]
    assert tl["links"] == len(links) == sum(r["layer3"]["links"] for r in tl["rows"])
    assert tl["links_china_supply"] == sum(r["layer3"]["china_supply"] for r in tl["rows"])


def test_sourcing_links_follow_the_schema():
    d = m.load(m.LINKS)
    classes = set(d["definitions"]["classes"])
    ids = set()
    for x in d["links"]:
        for f in ("id", "buyer", "seller", "stage", "relation", "period", "share", "quote", "source", "locator", "class", "europe", "china"):
            assert f in x, (x.get("id"), f)
        assert x["class"] in classes
        assert x["source"] in d["sources"]
        assert x["id"] not in ids
        ids.add(x["id"])


def test_page_has_no_unfilled_names_and_wraps_every_table(page):
    assert not re.search(r"\$[A-Za-z_]", page)
    assert page.count("<table") == page.count('<div class="table-wrap" tabindex="0" role="region" aria-label=')
    assert 'rel="icon"' in page and "canonical" in page
    assert ".table-wrap th, .table-wrap td { min-width: 4.5rem; vertical-align: top; }" in page


def test_every_table_states_its_question_or_basis(page):
    for cap in re.findall(r"<caption>(.*?)</caption>", page, flags=re.S):
        assert "Question" in cap or "World exports by customs code" in cap


def test_chokepoint_block_keeps_its_keys():
    d = json.loads((HERE / "out" / "titanium_chain.json").read_text(encoding="utf-8"))
    assert set(d["chokepoint"]) == {"product", "stage", "mechanism", "physics", "holder", "share", "control", "conf"}
    assert d["chokepoint"]["mechanism"] == "capability" and d["chokepoint"]["conf"] == "estimate"
    assert "three_layers" in d


def test_data_tables_pass_the_publication_guard():
    for path in (HERE / "data").glob("*.csv"):
        with open(path, encoding="utf-8", newline="") as h:
            head = next(csv.reader(h))
        assert not ("reporter" in head and "partner" in head), path.name
        assert "netwgt" not in head, path.name


def test_files_name_no_assistant_and_no_local_path():
    words = [base64.b64decode(w).decode() for w in ("Q2xhdWRl", "QW50aHJvcGlj", "Q2hhdEdQVA==", "T3BlbkFJ", "R3Jvaw==", "Q29kZXg=")]
    local = "C:" + "\\" + "Us" + "ers"
    for path in list(HERE.glob("*.py")) + list(HERE.glob("*.md")) + list(HERE.glob("*.in")) + list((HERE / "data").glob("*")):
        if path.name == Path(__file__).name or path.suffix not in (".py", ".md", ".in", ".json", ".csv"):
            continue
        text = path.read_text(encoding="utf-8")
        for w in words:
            assert w not in text, (path.name, w)
        assert local not in text and "/c/Us" + "ers" not in text, path.name


# Revision of 18 December 2026: deposits, grades and pigment routes

def test_deposit_flows_cover_the_lines_and_carry_ordered_grades(europe):
    d = europe["deposits"]
    for line, v in d["lines"].items():
        assert v["assigned_t"] + v["residual_t"] == pytest.approx(v["total_t"])
        assert v["residual_t"] < 0.03 * v["total_t"]
        assert v["tio2_t"]["low"] <= v["tio2_t"]["central"] <= v["tio2_t"]["high"]
    for x in d["flows"]:
        assert 0.40 <= x["grade"]["low"] <= x["grade"]["central"] <= x["grade"]["high"] <= 0.96, (x["origin"], x["importer"])


def test_deposit_classes_cite_their_sources_and_flows_use_known_classes():
    D = m.load(m.DEPOSITS)
    for f in D["flows_2025"]:
        assert f["class"] in D["classes"]
        assert f["importer"] in D["member_states"], f
    for o in D["origins"]:
        assert o["sources"], o["origin"]
        for s in o["sources"]:
            assert s["source"] in D["sources"] and s["quote"] and s["locator"]
    for x in D["route_requirements"] + D["impurities"]:
        assert x["source"] in D["sources"]


def test_unit_value_signal_orders_the_products(europe):
    d = europe["deposits"]
    a = d["anchors"]
    assert a["ilmenite_uv"] < 0.45 < 1.0 < a["rutile_uv"]
    for x in d["flows"]:
        if x["class"] == "unidentified":
            assert a["ilmenite_uv"] < x["uv"] < a["rutile_uv"]
            assert 0 < x["rutile_share"] < 1


def test_one_at_a_time_swings_reproduce_the_range(europe):
    d = europe["deposits"]
    ore, slag = d["lines"]["26140000"], d["lines"]["26209960"]
    res_lo = ore["residual_tio2_t"]["central"] - ore["residual_tio2_t"]["low"] + slag["residual_tio2_t"]["central"] - slag["residual_tio2_t"]["low"]
    assert sum(x["low"] for x in d["oat"]) - res_lo == pytest.approx(ore["tio2_t"]["low"] + slag["tio2_t"]["low"] - ore["tio2_t"]["central"] - slag["tio2_t"]["central"])
    assert d["oat"][0]["group"] == "unidentified_ZA"
    assert d["oat"] == sorted(d["oat"], key=lambda r: -r["swing"])


def test_rock_ilmenite_goes_only_where_sulphate_plants_stand(europe):
    d = europe["deposits"]
    rock = [x for x in d["flows"] if x["class"] == "rock_ilmenite"]
    assert rock and all(x["origin"] == "NO" and x["route"] in ("sulphate", "both") for x in rock)
    assert d["rock_share_of_ore"] == pytest.approx(sum(x["kg"] for x in rock) / 1000 / d["lines"]["26140000"]["total_t"])


def test_capacity_floor_and_bref_split(europe):
    c = europe["deposits"]["capacity"]
    assert c["eu27_2002"] == {"chloride": 215000, "sulphate": 952000}
    assert c["sulphate_floor_t"] + c["chloride_known_t"] + c["rest_t"] == pytest.approx(c["union_ip_t"])
    assert 0.45 < c["sulphate_floor_share"] < 0.55


def test_new_estimate_against_old_scenarios_and_scrreen(europe):
    d = europe["deposits"]
    ore = d["lines"]["26140000"]["tio2_t"]
    assert d["scrreen_tio2_t"] < ore["low"] < ore["central"] < ore["high"]
    assert d["old_low_tio2_t"] < ore["low"] and ore["high"] < d["old_high_tio2_t"]


def test_page_has_the_deposit_section_and_keeps_dated_notes(page):
    assert 'id="deposits"' in page
    assert "Revision note · 18 December 2026" in page and "Revision note · 16 December 2026" in page and "Revision note · 29 November 2026" in page
    assert '<time datetime="2026-12-18">' in page


# Extension of 18 December 2026: the producing countries' own official reports

def test_official_reports_cite_saved_sources_and_quote_them():
    D = m.load(m.DEPOSITS)
    for key, q in D["official_quotes"].items():
        assert q["source"] in D["sources"] and q["quote"] and q["locator"], key
    for k in ("eu_crm23", "dmf25", "nrcan25", "ga_facts", "sami23", "dera_cgs14", "mz_eiti13", "sl_eiti", "sn_itie24", "ua_eiti23"):
        assert D["sources"][k]["url"].startswith("http"), k
    assert D["za_slag_reading"]["low"] <= D["za_slag_reading"]["central"] <= D["za_slag_reading"]["high"]


def test_canadian_ore_is_read_as_slag(europe):
    d = europe["deposits"]
    ca = [x for x in d["flows"] if x["origin"] == "CA" and x["line"] == "26140000"]
    assert ca and all(x["class"] == "slag_ca" for x in ca)
    n = d["national"]["ca"]
    assert n["slag_central_t"] > n["mix_central_t"] and n["change_t"] == pytest.approx(n["slag_central_t"] - n["mix_central_t"])
    assert n["series"][2019]["ore_kt"] > 10 * n["series"][2024]["ore_kt"]
    assert d["by_band"]["slag declared as ore"] == pytest.approx(n["t"])


def test_south_african_record_against_its_official_exports(europe):
    d = europe["deposits"]
    za = d["national"]["za"]
    rows = {r["year"]: r for r in za["rows"]}
    assert rows[2022]["eu_imports_kt"] > rows[2022]["sa_exports_kt"] and rows[2023]["eu_imports_kt"] > rows[2023]["sa_exports_kt"]
    ore = d["lines"]["26140000"]["tio2_t"]
    assert ore["low"] < za["alt_total_central"] < ore["high"]
    assert za["alt_change"] == pytest.approx(za["slag_reading"]["central"] - d["by_origin"]["ZA"]["central"])


def test_unit_values_agree_with_the_producers_statistics(europe):
    n = europe["deposits"]["national"]
    assert n["sl"]["eu_uv23"] == pytest.approx(n["sl"]["official_rutile_uv23"], rel=0.05)
    wa = n["au"]["wa_uv25"]
    assert wa["ilmenite"] < n["au"]["eu_uv25"]["FR"] < wa["leucoxene"] < wa["synthetic rutile"] < n["au"]["eu_uv25"]["BE"]
    assert n["in"]["rupee_k_per_t"]["NL 2022-23"] < n["in"]["rupee_k_per_t"]["all 2022-23"]


def test_page_has_the_national_reports_table(page):
    assert 'id="national"' in page and "What the producing countries' own reports say" in page
    for word in ("Natural Resources Canada", "Geoscience Australia", "Indian Bureau of Mines", "Mineral Industry 2022/23", "EITI Ukraine"):
        assert word in page, word
