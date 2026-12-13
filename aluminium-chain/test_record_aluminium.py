"""Tests of the aluminium builder and its data files. Run from the repository root:

    python -m pytest aluminium-chain -q
"""
from __future__ import annotations

import csv
import importlib.util
import json
from pathlib import Path
import re

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("record_aluminium", HERE / "record_aluminium.py")
ra = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ra)


def _built():
    inputs = ra.load(ra.INPUTS)
    results = ra.evaluate(inputs)
    return inputs, results, ra.render(inputs, results)


def test_page_renders_without_placeholders():
    _, _, page = _built()
    assert not re.search(r"\$[a-z_]{2,}", page)
    assert "<h1>Aluminium production is concentrated in China, and bauxite trade in Guinea</h1>" in page
    assert '<link rel="canonical" href="https://criticalmaterialsatlas.org/aluminium-chain/aluminium-chain">' in page
    assert '<time datetime="2026-12-13">13 December 2026</time>' in page


def test_every_chart_mark_has_a_title():
    _, _, page = _built()
    for svg in re.findall(r"<svg.*?</svg>", page, flags=re.S):
        marks = re.findall(r"<(path|rect)\b[^>]*fill=\"#(?:15323a|0e7c74|b7791f|aab5ba)\"[^>]*>(?!<title>)", svg)
        legend = re.findall(r"<rect[^>]*width=\"1[12]\"[^>]*/>", svg)
        assert len(marks) <= len(legend)


def test_smelter_register_adds_up():
    eu = json.loads(ra.EU_INPUTS.read_text(encoding="utf-8"))
    sm = eu["smelters"]
    assert len(sm) == 13 and sum(s["capacity_t"] for s in sm) == 2281000
    for s in sm:
        assert s["offline_dec_2026_t"] <= s["capacity_t"]
        assert s["offline_mar_2025_t"] is None or s["offline_mar_2025_t"] <= s["capacity_t"]


def test_guinea_weighting_recomputes():
    rows = [r for r in csv.DictReader((HERE / "data" / "guinea_export_quality.csv").open(encoding="utf-8"))
            if r["bulletin"] == "N22" and r["al2o3_pct"] and r["moisture_pct"]]
    t = sum(int(r["exports_t"]) for r in rows)
    grade = sum(int(r["exports_t"]) * float(r["al2o3_pct"]) for r in rows) / t
    assert abs(grade - 44.777) < 0.01
    simple = sum(float(r["al2o3_pct"]) for r in rows) / len(rows)
    assert abs(simple - 44.21) < 0.01        # the bulletin's printed MOYENNE is the simple mean


def test_unwrought_months_add_to_years():
    monthly = {}
    for r in csv.DictReader((HERE / "data" / "eu_unwrought_monthly_by_origin.csv").open(encoding="utf-8")):
        monthly[r["month"][:4]] = monthly.get(r["month"][:4], 0) + int(r["kg"])
    annual = {}
    for r in csv.DictReader((HERE / "data" / "eu_imports_by_origin.csv").open(encoding="utf-8")):
        if r["product"].startswith("unwrought"):
            annual[r["year"]] = annual.get(r["year"], 0) + int(r["kg"])
    for y in ("2019", "2021", "2022", "2023", "2024", "2025"):
        assert abs(monthly[y] - annual[y]) / annual[y] < 0.001


def test_no_forbidden_columns_or_paths():
    for f in (HERE / "data").glob("*.csv"):
        header = next(csv.reader(f.open(encoding="utf-8")))
        assert not ({"reporter", "partner"} <= set(header)), f.name
        assert "netwgt" not in header, f.name
    for f in list(HERE.glob("*.py")) + list(HERE.glob("*.md")) + list(HERE.glob("*.in")) + list((HERE / "data").glob("*")):
        text = f.read_text(encoding="utf-8", errors="ignore")
        assert not re.search(r"[A-Za-z]:\\\\?[A-Z][a-z]+\\\\", text), f.name


def test_chokepoint_block_keeps_its_keys():
    data = json.loads((HERE / "out" / "aluminium_chain.json").read_text(encoding="utf-8"))
    cp = data["chokepoint"]
    assert set(cp) == {"product", "stage", "mechanism", "physics", "holder", "share", "control", "conf"}
    assert cp["mechanism"] == "thermodynamic" and cp["conf"] == "estimate"
