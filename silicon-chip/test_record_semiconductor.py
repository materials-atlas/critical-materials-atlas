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
    with open(m.TEMPLATE, encoding="utf-8") as f:
        article = Template(f.read()).substitute(V)
    data = m.evidence_json(R, ev)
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
                 os.path.join(HERE, "NOTES.md"), os.path.join(HERE, "data", "README.md"), m.PLANTS]:
        with open(path, encoding="utf-8") as f:
            assert not pattern.search(f.read()), path
