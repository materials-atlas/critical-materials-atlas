"""Checks of the battery page against its records. Run: python -m pytest battery-chain -q (from the repository root)."""

import base64
import csv
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import record_battery  # noqa: E402

RECORD, HTML = record_battery.build()
DATA = HERE / "data"


def rows(name):
    with open(DATA / name, encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle))


def annual(line, period):
    return next(r for r in rows("customs_annual.csv") if r["line"] == line and r["period"] == period)


def test_no_placeholder_left_and_title_kept():
    assert "${" not in HTML
    assert "<h1>When can battery factories replace disrupted inputs?</h1>" in HTML
    assert 'rel="canonical" href="https://criticalmaterialsatlas.org/battery-chain/battery-chain"' in HTML
    assert '<time datetime="2026-12-13">13 December 2026</time>' in HTML


def test_published_csv_columns():
    for path in DATA.glob("*.csv"):
        header = path.read_text(encoding="utf-8").splitlines()[0].lower().split(",")
        assert not ("reporter" in header and "partner" in header), path.name
        assert "netwgt" not in header, path.name


def test_accumulator_figures_recomputed_from_the_monthly_table():
    monthly = [r for r in rows("customs_monthly.csv") if r["line"] == "85076000" and r["month"].startswith("2025")]
    assert len(monthly) == 12
    kg = sum(int(r["kg"]) for r in monthly)
    cn = sum(int(r["china_kg"]) for r in monthly)
    assert kg == int(annual("85076000", "2025")["kg"])
    assert f"{kg / 1000:,.0f} tonnes of lithium-ion accumulators" in HTML
    assert f"{cn / kg * 100:.1f}% of the mass" in HTML


def test_new_lines_and_importers():
    nmc = annual("28419040", "2026-01..09")
    other = annual("28419070", "2026-01..09")
    share = int(nmc["kg"]) / (int(nmc["kg"]) + int(other["kg"]))
    assert f"held {share * 100:.1f}% of the mass" in HTML
    imp = [r for r in rows("importers.csv") if r["line"] == "38011010" and r["period"] == "2026-01..09"]
    pl = sum(int(r["kg"]) for r in imp if r["importer"] == "PL") / int(annual("38011010", "2026-01..09")["kg"])
    assert f"{pl * 100:.1f}% declared by Poland" in HTML


def test_episode_record_and_no_causal_claim():
    m = {(r["line"], r["month"]): r for r in rows("customs_monthly.csv")}
    before = sum(int(m[("38011000", f"2023-{x}")]["china_kg"]) for x in ("09", "10", "11"))
    year_earlier = sum(int(m[("38011000", f"2022-{x}")]["china_kg"]) for x in ("09", "10", "11"))
    assert before < year_earlier
    assert "already " + f"{abs(before / year_earlier - 1) * 100:.1f}% lower" in HTML
    assert "The record does not show what caused the fall." in HTML
    for phrase in ("because of the controls", "caused by the controls", "due to the controls", "as a result of the licensing"):
        assert phrase not in HTML


def test_modelled_figures_are_labelled():
    text = re.sub(r"<[^>]+>", " ", HTML)
    for key in ("bev_gwh_low", "nmc_gwh_low", "acc_gwh_low"):
        value = RECORD["results"][key]
        assert value in text
    section = HTML[HTML.index('id="embedded"'):HTML.index('id="unknown"')]
    assert section.count("Modelled") >= 3


def test_plant_register_keeps_capacity_apart_from_output():
    plants = json.loads((DATA / "plants.json").read_text(encoding="utf-8"))
    for plant in plants["cells"]:
        assert "capacity_text" in plant and "output" in plant
        if plant["output"]:
            assert plant["output_class"], plant["place"]
    operating = [p for p in plants["cells"] if p["state_class"] == "operating" and p["capacity_gwh"]]
    total = sum(p["capacity_gwh"] for p in operating)
    assert f"{total:,.1f}".rstrip("0").rstrip(".") + " GWh a year" in HTML


def test_filed_release_kept_and_reproduced():
    assert "Release of 24 November 2026, superseded" in HTML
    assert "Across the full period, NMC811 loses 23.25% and LFP loses 38%." in HTML
    traced = RECORD["filed_2026_11_24"]["model"]["cases"]["traced"]
    assert abs(traced["NMC811"]["horizon_loss_fraction"] - 0.2325) < 1e-9


def test_chokepoint_block_unchanged():
    ck = RECORD["chokepoint"]
    assert set(ck) == {"product", "stage", "mechanism", "research", "physics", "holder", "share", "control", "conf"}
    assert ck["mechanism"] == "capability" and ck["conf"] == "estimate"


def test_anonymity_and_style_of_written_files():
    # the word list is encoded so that this file does not itself contain the words it rules out
    words = base64.b64decode("Y2xhdWRlfGFudGhyb3BpY3xjaGF0Z3B0fG9wZW5haXxncm9rfGNvZGV4fGdwdC1cZHxsbG18bGFuZ3VhZ2UgbW9kZWx8cmV2aWV3ZXJ8YXVkaXQ=").decode()
    banned = re.compile(r"\b(" + words + r")\b", re.I)
    for name in ("article.html.in", "record_battery.py", "README.md", "NOTES.md", "PRODUCTION.md", "evidence_inputs.json",
                 "data/README.md", "data/plants.json", "data/practice.json", "pull_battery_data.py", "battery-chain.html",
                 "test_record_battery.py"):
        text = (HERE / name).read_text(encoding="utf-8")
        assert not banned.search(text), name
        drive, home = "C:" + chr(92), "/" + "Us" + "ers/"
        assert drive not in text and home not in text, name
    prose = re.sub(r"<[^>]+>", " ", HTML[HTML.index("<article>"):HTML.index('<section id="filed">')])
    assert "—" not in prose.replace("— a research layer", "")
