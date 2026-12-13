"""Tests for the phosphate evidence note. Run from the repository root: python -m pytest phosphate-food-chain -q"""
import csv
import importlib.util
import json
import re
from pathlib import Path

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("record_phosphate", HERE / "record_phosphate.py")
rp = importlib.util.module_from_spec(spec)
spec.loader.exec_module(rp)

D = rp.load()
R = rp.evaluate(D)


def test_balance_reproduces_research_values():
    # values computed independently from the same Comext and USGS tables
    expect = {"2019": 0.916, "2020": 0.915, "2021": 0.911, "2022": 0.870, "2023": 0.876}
    for y, v in expect.items():
        assert round(R["bal"][y]["outside"], 3) == v
    assert round(R["bal"]["2024"]["acid"], 1) == 659.9          # measured kg P2O5 / 1e6
    assert round(R["bal"]["2021"]["imports"], 0) == 4097


def test_finished_share_and_faostat_ratio():
    assert f"{100 * R['fao']['2024']['ratio']:.1f}" == "38.8"
    for y in ("2019", "2020", "2021", "2022", "2023"):
        assert R["bal"][y]["finished_share"] < 0.5


def test_other_finished_reproduces_filed_row():
    assert round(R["of_kg"] / 1e6, 1) == 2930.0
    assert f"{100 * R['of_ru']:.1f}" == "42.8"
    assert len(R["of"]) == 6


def test_named_origins_sum_to_totals():
    for (code, year), rows in D["origins"].items():
        total = D["lines"][(code, year, "import")]["kg"]
        assert sum(o["kg"] for o in rows) == total, (code, year)


def test_measured_lines_only_where_customs_has_the_unit():
    measured = set(D["I"]["measured_p2o5_lines"])
    for (code, year, flow), rec in D["lines"].items():
        if rec["p2o5"] is not None and rec["kg"] > 0 and code in D["I"]["lines"] and D["I"]["lines"][code]["stage"] != "other":
            assert code in measured, code


def test_no_core_line_before_2025():
    core = D["I"]["core_lines"]["codes"]
    for m in D["I"]["measures"]:
        hit = [c for c in m["lines"] if any(c.startswith(k) for k in core)]
        assert (not hit) == (m["date"] < "2025-07-01")


def test_page_is_filled_and_clean():
    html = (HERE / "phosphate-food-chain.html").read_text(encoding="utf-8")
    assert "$" not in html
    assert "<h1>Phosphorus entering the EU, 2019 to 2025: rock, acid, fertiliser and Europe's own plants</h1>" in html
    assert 'rel="canonical" href="https://criticalmaterialsatlas.org/phosphate-food-chain/phosphate-food-chain"' in html
    assert 'datetime="2026-12-13"' in html
    assert "Archive: the note filed on 25 November 2026" in html
    assert html.count("<svg") == 4
    for svg in re.findall(r"<svg.*?</svg>", html, flags=re.S):
        assert "<title>" in svg
    text = re.sub(r"<[^>]+>", " ", html)
    for word in ("C:\\", ("/Us" + "ers/"), "\\Users\\"):
        assert word not in text, word


def test_csv_columns_pass_the_publication_guard():
    for path in (HERE / "data").glob("*.csv"):
        with open(path, encoding="utf-8", newline="") as f:
            header = next(csv.reader(f))
        assert not ({"reporter", "partner"} <= set(header)), path.name
        assert "netwgt" not in header, path.name


def test_chokepoint_block_kept():
    ev = json.loads((HERE / "out" / "phosphate_chain.json").read_text(encoding="utf-8"))
    assert set(ev["chokepoint"]) == {"product", "stage", "mechanism", "physics", "holder", "share", "control", "conf", "research"}
    assert ev["chokepoint"]["mechanism"] == "geological"
