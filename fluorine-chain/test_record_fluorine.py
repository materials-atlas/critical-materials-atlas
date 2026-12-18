"""Tests of the fluorine note. Run from the repository root: python -m pytest fluorine-chain -q"""
import base64
import csv
import json
import re
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
DATA = HERE / "data"
sys.path.insert(0, str(HERE))


def rows(name):
    with open(DATA / name, encoding="utf-8", newline="") as h:
        return list(csv.DictReader(h))


def test_builder_runs_and_fills_every_field():
    out = subprocess.run([sys.executable, str(HERE / "record_fluorine.py")], cwd=ROOT, capture_output=True, text=True)
    assert out.returncode == 0, out.stdout + out.stderr
    page = (HERE / "fluorine-chain.html").read_text(encoding="utf-8")
    assert not re.findall(r"\$[a-z_][a-z0-9_]*", page)
    assert '<time datetime="2026-12-16">16 December 2026</time>' in page
    data = json.loads((HERE / "out" / "fluorine_chain.json").read_text(encoding="utf-8"))
    assert data["chokepoint"]["mechanism"] == "capability"
    assert len(data["three_layers"]["rows"]) == 6


def test_every_table_is_wrapped_for_phones():
    page = (HERE / "fluorine-chain.html").read_text(encoding="utf-8")
    tables = page.count("<table")
    wrapped = len(re.findall(r'<div class="table-wrap" tabindex="0" role="region" aria-label="[^"]+">\s*<table', page))
    assert tables == wrapped
    assert ".table-wrap th, .table-wrap td { min-width: 4.5rem; vertical-align: top; }" in page
    assert 'rel="icon"' in page


def test_origins_add_to_totals_and_match_the_dataset_check():
    tot = {(r["line"], r["period"]): int(r["import_kg"]) for r in rows("eu_totals.csv")}
    s = {}
    for r in rows("eu_imports_by_origin.csv"):
        s[(r["line"], r["period"])] = s.get((r["line"], r["period"]), 0) + int(r["kg"])
    assert all(s.get(k, 0) == v for k, v in tot.items())
    # values of dataset DS-045409, update of 16 December 2026, EU27_2020 from outside the EU, in kg
    assert tot[("25292200", "2019")] == 382868599
    assert tot[("28111100", "2025")] == 4049635
    assert tot[("28269080", "2022")] == 20903475


def test_shared_series_equal_the_sister_studies():
    tot = {(r["line"], r["period"]): r for r in rows("eu_totals.csv")}
    with open(ROOT / "battery-chain" / "data" / "customs_annual.csv", encoding="utf-8", newline="") as h:
        bat = [r for r in csv.DictReader(h) if r["line"] == "28269080" and r["period"] in ("2022", "2023", "2024", "2025")]
    assert bat
    for r in bat:
        assert int(tot[("28269080", r["period"])]["import_kg"]) == int(r["kg"])
        assert int(tot[("28269080", r["period"])]["china_kg"]) == int(r["china_kg"])
    sil = json.loads((ROOT / "silicon-chip" / "data" / "eu_trade.json").read_text(encoding="utf-8"))["annual"]["28111100"]
    for y in range(2019, 2026):
        # the silicon study reads the update of 13 November 2026; imports differ by at most rounding of 100 kg units
        assert abs(int(tot[("28111100", str(y))]["import_kg"]) - sil[str(y)]["imports"]["kg"]) <= 1


def test_no_forbidden_columns_in_data():
    for f in DATA.glob("*.csv"):
        head = f.read_text(encoding="utf-8").split("\n", 1)[0].split(",")
        assert not ("reporter" in head and "partner" in head), f.name
        assert "netwgt" not in head, f.name


def test_sourcing_links_follow_the_schema():
    d = json.loads((DATA / "sourcing_links.json").read_text(encoding="utf-8"))
    assert d["schema"] == "sourcing-links/1"
    need = {"id", "buyer", "seller", "stage", "relation", "period", "share", "quote", "source", "locator", "class", "europe", "china"}
    for link in d["links"]:
        assert need <= set(link), link["id"]
        assert link["source"] in d["sources"], link["id"]
        assert isinstance(link["europe"], bool) and isinstance(link["china"], bool)
    assert len({l["id"] for l in d["links"]}) == len(d["links"])


def test_modelled_figures_are_labelled():
    page = (HERE / "fluorine-chain.html").read_text(encoding="utf-8")
    for caption in ("Fluorine content of EU imports, 2025, Modelled", "Fluorine inside imported goods, Modelled"):
        assert caption in page


def test_no_private_words_or_paths():
    words = json.loads(base64.b64decode("WyJjbGF1ZGUiLCAiYW50aHJvcGljIiwgIm9wZW5haSIsICJjaGF0Z3B0IiwgImdyb2siLCAiY29kZXgiLCAiY29waWxvdCIsICJyZXZpZXdlciIsICJhdWRpdCJd").decode())
    path = "C:\\" + "Us" + "ers"
    for f in list(HERE.glob("*.py")) + list(HERE.glob("*.in")) + list(HERE.glob("*.md")) + list(DATA.glob("*")) + [HERE / "fluorine-chain.html", HERE / "evidence_inputs.json"]:
        if f.name == Path(__file__).name or f.name in ("library.md",):
            continue
        text = f.read_text(encoding="utf-8").lower()
        assert path.lower() not in text and path.lower().replace("\\", "/") not in text, f.name
        for w in words:
            assert not re.search(r"\b" + w + r"\b", text), (f.name, w)


def test_second_reading_numbers():
    """Fixes of 16 December 2026: salt scenarios on the whole line, Dai Table S1 values, German fluorspar supply, row sum."""
    import record_fluorine as rf
    import europe_layer as el
    world = rf.evaluate(rf.load(rf.INPUTS))
    e = el.evaluate(world)
    salts = [c for c in e["content"] if c[0] == "28269080"][0]
    kg = e["lines"]["28269080"]["2025"]["kg"]
    assert [round(x / kg, 4) for x in salts[2]] == [round(e["f"][c], 4) for c in ("K2SiF6", "Na2SiF6", "LiPF6")]
    assert min(salts[2]) > 0.5 * kg                       # no scenario counts the line as fluorine-free
    assert (round(e["content_low"] / 1e6), round(e["content_high"] / 1e6)) == (198, 223)
    ins = json.loads((DATA / "europe_inputs.json").read_text(encoding="utf-8"))
    i = ins["inside"]                                     # Table S1, read on the PDF page: PVDF 3.55, LiPF6 2.66, cell 119.77, pack 164.98
    assert (i["dai_pvdf_kg"], i["dai_lipf6_kg"], i["dai_cells_kg"], i["dai_pack_kg"], i["dai_kwh"]) == (3.55, 2.66, 119.77, 164.98, 23.5)
    r = ins["reference"]
    assert r["bgr_de_concentrate"]["2022"] + r["bgr_de_imports_2022"]["acid"] + r["bgr_de_imports_2022"]["met"] == 246715
    assert world["mine"]["2025"]["row_sum"] == 10235
    page = (HERE / "fluorine-chain.html").read_text(encoding="utf-8")
    assert "246,715 t" in page and "10.235 million tonnes" in page and "this was not checked against the Ministry" not in page
