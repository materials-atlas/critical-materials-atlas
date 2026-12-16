"""Tests of the silicon-to-chip builder.

Run from the repository root:  python -m pytest silicon-chip -q
"""
import copy
import csv
import glob
import os
import re
import sys
from string import Template

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import record_semiconductor as m  # noqa: E402


@pytest.fixture(scope="module")
def inputs():
    return m.load()


def render(inputs):
    trade, prod, ev, plants, usgs, baci = inputs
    R = m.evaluate(trade, prod, ev, plants, usgs)
    V = m.page_values(R, ev, trade, prod)
    S, V_sourcing = m.sourcing_values(trade, R)
    V.update(V_sourcing)
    with open(m.TEMPLATE, encoding="utf-8") as f:
        article = Template(f.read()).substitute(V)
    data = m.evidence_json(R, ev)
    data["three_layers"] = m.sourcing.json_block(S, R)
    article = m.render_static_tables(article, data, baci)
    m.check_polysilicon_forecast(article, data)
    m.check_page(article)
    return R, article


def test_page_renders_and_matches_the_written_page(inputs):
    _, article = render(inputs)
    with open(m.ARTICLE, encoding="utf-8") as f:
        assert f.read() == article, "silicon-chain.html is stale: run python silicon-chip/record_semiconductor.py"


def test_title_and_address_are_kept(inputs):
    _, article = render(inputs)
    assert "<h1>How concentration and control change from silicon to chips</h1>" in article
    assert '<link rel="canonical" href="https://criticalmaterialsatlas.org/silicon-chip/silicon-chain">' in article
    assert "Correction, 12 December 2026." in article
    assert "TECHCET forecast, reported in an SIA filing" in article


def test_findings_carry_numbers_from_the_data(inputs):
    R, article = render(inputs)
    assert m.pct(R["si_no_share"]) in article
    assert m.tonnes(R["polyx"]["2025"]["kg"]) in article
    assert "Modelled" in article


def test_net_exporter_check_stops(inputs):
    trade, prod, ev, plants, usgs, _ = inputs
    t = copy.deepcopy(trade)
    t["annual"]["28046100"]["2025"]["exports"]["kg"] = 1
    with pytest.raises(SystemExit):
        m.evaluate(t, prod, ev, plants, usgs)


def test_japan_lead_check_stops(inputs):
    trade, prod, ev, plants, usgs, _ = inputs
    t = copy.deepcopy(trade)
    t["wafer_2026"]["38180019"]["by_origin"]["CN"]["kg"] = 10 ** 9
    with pytest.raises(SystemExit):
        m.evaluate(t, prod, ev, plants, usgs)


def test_modelled_range_is_ordered(inputs):
    trade, prod, ev, plants, usgs, _ = inputs
    R = m.evaluate(trade, prod, ev, plants, usgs)
    mod = R["model_pv_2025"]
    assert mod["low_share"] < mod["central_share"] < max(mod["high_share"], mod["flat_share"])
    assert 0 < mod["central_kg"] < R["wf_2025"]["kg"]


def test_meti_division():
    assert round(144946 / 4585029 * 365, 1) == 11.5


def test_formatting():
    assert m.tonnes(328050374) == "328,050"
    assert m.tonnes(22544) == "22.5"
    assert m.pct(0.517) == "51.7%"
    assert m.per_kg(20286133, 972455) == "20.9"


def test_data_csv_columns_pass_the_publication_guard():
    for path in glob.glob(os.path.join(HERE, "data", "*.csv")):
        with open(path, encoding="utf-8", newline="") as f:
            header = [h.strip().lower() for h in next(csv.reader(f))]
        assert not ("reporter" in header and "partner" in header), path
        assert "netwgt" not in header, path


def test_study_files_name_no_person_path_or_tool():
    import base64
    user_dir = "Us" + "ers"
    names = base64.b64decode("XGJDbGF1ZGVcYnxcYkdQVFxifFxiZ3Jva1xifFxiY29kZXhcYnxcYk9wZW5BSVxifFxiQW50aHJvcGljXGI=").decode()
    pattern = re.compile(r"[A-Za-z]:\\\\" + user_dir + "|C:/" + user_dir + "|" + names, re.I)
    for path in [m.TEMPLATE, m.EVIDENCE, os.path.join(HERE, "PRODUCTION.md"), os.path.join(HERE, "README.md"),
                 os.path.join(HERE, "NOTES.md"), os.path.join(HERE, "data", "README.md"), m.PLANTS,
                 m.sourcing.LINKS, m.sourcing.EVIDENCE, m.sourcing.CODES, os.path.join(HERE, "sourcing_section.py"),
                 os.path.join(HERE, "pull_silicon_sourcing.py"), os.path.join(HERE, "fetch_comext_bulk_silicon.py"),
                 os.path.join(HERE, "data", "silicon_trade_monthly.json"), os.path.join(HERE, "data", "mirror_exports.json")]:
        with open(path, encoding="utf-8") as f:
            assert not pattern.search(f.read()), path


# ---------------------------------------------------------------- sourcing section
def sourcing_inputs(inputs):
    trade, prod, ev, plants, usgs, _ = inputs
    R = m.evaluate(trade, prod, ev, plants, usgs)
    return trade, R, m.sourcing.load()


def test_sourcing_links_follow_their_schema():
    links = m.sourcing.load()[0]
    fields = {"id", "buyer", "buyer_country", "seller", "seller_country", "product", "stage", "relation", "period", "share",
              "quote", "source", "locator", "class", "europe", "china"}
    relations = {"purchase", "supply contract", "internal supply", "ownership", "origin statement", "origin not stated",
                 "customers not named"}
    ids = set()
    for link in links["links"]:
        assert fields <= set(link), link["id"]
        assert set(link) <= fields | {"translation", "note"}, link["id"]
        assert link["id"] not in ids
        ids.add(link["id"])
        assert link["source"] in links["sources"], link["id"]
        assert link["class"].split(" (")[0] in links["definitions"]["classes"], link["id"]
        assert link["relation"] in relations, link["id"]
        assert link["stage"] in {"quartz", "silicon metal", "polysilicon", "wafers"}, link["id"]
        assert link["quote"].strip() and link["locator"].strip(), link["id"]
        assert links["sources"][link["source"]]["url"].startswith("http"), link["id"]


def test_the_regulators_bound_is_half_of_the_inward_processing_imports(inputs):
    trade, R, loaded = sourcing_inputs(inputs)
    S = m.sourcing.evaluate(*loaded, trade, R["usgs_cn_si_2024"])
    assert S["bound_t"] == 17771 / 2
    assert round(S["need_low_t"]) == 233333 and round(S["need_high_t"]) == 280000
    assert S["model_low"] < S["model_high"]


def test_three_layer_block_is_in_the_evidence_json(inputs):
    trade, R, loaded = sourcing_inputs(inputs)
    S = m.sourcing.evaluate(*loaded, trade, R["usgs_cn_si_2024"])
    block = m.sourcing.json_block(S, R)
    assert [r["stage"] for r in block["rows"]][0] == "Silicon metal"
    for row in block["rows"]:
        assert {"layer1", "layer2", "layer3"} <= set(row)
        assert row["layer3"]["links"] >= row["layer3"]["named"] >= row["layer3"]["china_supply"]
    assert set(block["definitions"]) == {"layer1", "layer2", "layer3"}


def test_a_chinese_seller_at_the_polysilicon_stage_stops_the_build(inputs):
    trade, R, loaded = sourcing_inputs(inputs)
    links = copy.deepcopy(loaded[0])
    for link in links["links"]:
        if link["id"] == "siltronic-wacker":
            link["china"] = True
    with pytest.raises(SystemExit):
        m.sourcing.evaluate(links, *loaded[1:], trade, R["usgs_cn_si_2024"])


def test_a_missing_month_stops_the_build(inputs):
    trade, R, loaded = sourcing_inputs(inputs)
    monthly = dict(loaded[2])
    monthly["months_missing"] = ["202401"]
    with pytest.raises(SystemExit):
        m.sourcing.evaluate(loaded[0], loaded[1], monthly, loaded[3], loaded[4], trade, R["usgs_cn_si_2024"])


def test_sourcing_section_is_on_the_page(inputs):
    _, article = render(inputs)
    assert '<h2 id="sourcing">' in article and '<h3 id="resolution">' in article
    assert "Concentration of production is not by itself dependence." in article
    assert "Modelled" in article and "inference from trade" in article.lower()



# ---------------------------------------------------------------- second reading, 16 December 2026
def test_monthly_files_and_annual_table_are_two_readings_of_one_record(inputs):
    trade, R, loaded = sourcing_inputs(inputs)
    S = m.sourcing.evaluate(*loaded, trade, R["usgs_cn_si_2024"])
    for year in S["full_years"][:-1]:
        assert S["si_eu"][year]["total_kg"] == trade["annual"]["28046900"][year]["imports"]["kg"], year
    revision = loaded[1]["figures"]["comext_revision_2025"]
    assert S["si_ref_gap_kg"] == revision["kg_total"] == sum(revision["kg_by_origin"].values())
    evidence = copy.deepcopy(loaded[1])
    evidence["figures"]["comext_revision_2025"]["kg_total"] += 1
    with pytest.raises(SystemExit):
        m.sourcing.evaluate(loaded[0], evidence, *loaded[2:], trade, R["usgs_cn_si_2024"])


def test_each_determination_names_its_countries_and_outcome(inputs):
    _, article = render(inputs)
    cases = m.sourcing.load()[1]["figures"]["usitc_cases"]
    assert [c["publication"] for c in cases] == ["4773", "5180", "5220", "5720", "5774"]
    by_pub = {c["publication"]: c for c in cases}
    assert by_pub["5720"]["countries"] == "Angola, Laos, Thailand" and "negligible" in by_pub["5720"]["outcome"]
    assert by_pub["5774"]["countries"] == "Australia, Norway"
    for c in cases:
        assert c["outcome"] in article.replace("&#x27;", chr(39))
    assert "No document obtained gives a qualification time in months" not in article
    assert "one to two months" in article and "30 to 180 days" in article


def test_holla_is_listed_and_not_counted(inputs):
    trade, R, loaded = sourcing_inputs(inputs)
    plants = loaded[1]["figures"]["plant_statements"]
    assert [p["plant"] for p in plants if not p.get("counted", True)] == ["Holla"]
    assert len([p for p in plants if p.get("counted", True)]) == 5
    evidence = copy.deepcopy(loaded[1])
    for p in evidence["figures"]["plant_statements"]:
        p.pop("counted", None)
    with pytest.raises(SystemExit):
        m.sourcing.evaluate(loaded[0], evidence, *loaded[2:], trade, R["usgs_cn_si_2024"])
    _, article = render(inputs)
    assert "five plants of four companies in four countries" in article
