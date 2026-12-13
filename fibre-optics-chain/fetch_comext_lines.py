"""Derive the EU customs tables for germanium metal, germanium dioxide and germanium tetrachloride.

Network, run by hand; the site build never calls it. No key or account is needed.
Usage, from the repository root:

    python fibre-optics-chain/fetch_comext_lines.py --cache DIRECTORY

DIRECTORY must be outside the repository. Each Eurostat response is saved there as received and is
read from there on a later run. The script writes two derived files in `data/`:

- `ge_metal_imports.json`: CN 8112 92 95 (unwrought germanium; germanium powders). EU-27 imports from
  outside the EU by declared origin, annual 2019 to 2025; the same by importing member state and
  origin, and monthly from January 2022; EU-27 exports by destination.
- `ge_compound_lines.json`: CN 2825 60 00 (germanium oxides and zirconium dioxide) and CN 2827 39 85
  (other chlorides), and CN 2812 19 90 (chlorides of non-metals, other), where some customs place germanium
  tetrachloride: every importer-and-origin cell of imports from outside the EU, and every importer-and-member-
  state cell of arrivals, annual 2022 to 2025, so that the builder can sort the cells by value per kilogram. CN 8112 92 21 (waste and scrap of the
  metals of 8112 92) and CN 8112 99 40 (germanium, other): annual EU-27 totals by origin.

Net mass is published in units of 100 kg and kept in kilograms; value in euros.
"""

from __future__ import annotations

from decimal import Decimal
import json
from pathlib import Path
import sys
import time
from urllib.parse import urlencode
from urllib.request import Request, urlopen

HERE = Path(__file__).resolve().parent
DATA = HERE / "data"
API = "https://ec.europa.eu/eurostat/api/comext/dissemination/statistics/1.0/data/DS-045409"
EU = "AT BE BG HR CY CZ DK EE FI FR DE GR HU IE IT LV LT LU MT NL PL PT RO SK SI ES SE".split()
INDICATORS = ["QUANTITY_IN_100KG", "VALUE_IN_EUROS"]
MONTHS = [f"{y}-{m:02d}" for y in range(2022, 2027) for m in range(1, 13) if (y, m) <= (2026, 9)]
YEARS = ["2019", "2020", "2021", "2022", "2023", "2024", "2025"]
SPECIAL = {"QP", "QQ", "QR", "QS", "QU", "QV", "QW", "QX", "QY", "QZ"}


def response(cache, name, **selection):
    path = Path(cache) / f"{name}.json"
    if not path.exists():
        query = urlencode({"format": "JSON", "lang": "EN", "indicators": INDICATORS, **selection}, doseq=True)
        with urlopen(Request(f"{API}?{query}", headers={"User-Agent": "Mozilla/5.0"}), timeout=300) as r:
            path.write_bytes(r.read())
        time.sleep(2)
    return json.loads(path.read_text(encoding="utf-8"))


def cells(dataset):
    if dataset.get("status"):
        raise SystemExit("Eurostat flags some observations; read them before using the table")
    ids, sizes = dataset["id"], dataset["size"]
    labels = [{i: c for c, i in dataset["dimension"][k]["category"]["index"].items()} for k in ids]
    out = {}
    for position, value in dataset["value"].items():
        index, coordinates = int(position), []
        for size, lab in reversed(list(zip(sizes, labels))):
            index, offset = divmod(index, size)
            coordinates.append(lab[offset])
        row = dict(zip(ids, reversed(coordinates)))
        cell = out.setdefault((row["reporter"], row["partner"], row["time"]), {"kg": 0, "eur": 0})
        if row["indicators"] == INDICATORS[0]:
            kg = Decimal(str(value)) * 100
            if kg < 0 or kg != kg.to_integral_value():
                raise SystemExit(f"unexpected net mass {value}")
            cell["kg"] = int(kg)
        else:
            cell["eur"] = int(value)
    return out


def named(origin):
    return len(origin) == 2 and origin not in EU and origin not in SPECIAL


def extra_eu_rows(table):
    """Importer-and-origin cells with a named origin outside the EU, sorted."""
    rows = [{"period": t, "importer": rep, "origin": par, **v} for (rep, par, t), v in table.items()
            if rep in EU and named(par) and (v["kg"] or v["eur"])]
    return sorted(rows, key=lambda r: (r["period"], r["importer"], r["origin"]))


def eu_by_origin(table, flow_word):
    rows = [{"period": t, flow_word: par, **v} for (rep, par, t), v in table.items()
            if rep == "EU27_2020" and named(par) and (v["kg"] or v["eur"])]
    totals = {t: v for (rep, par, t), v in table.items() if rep == "EU27_2020" and par == "EXT_EU27_2020"}
    return sorted(rows, key=lambda r: (r["period"], r[flow_word])), dict(sorted(totals.items()))


def check_sum(rows, totals, key="period", tolerance_per_row=0):
    for period, total in totals.items():
        for unit in ("kg", "eur"):
            got = sum(r[unit] for r in rows if r[key] == period)
            if abs(got - total[unit]) > tolerance_per_row * sum(1 for r in rows if r[key] == period):
                raise SystemExit(f"rows do not add to the published extra-EU total for {period} ({unit}): {got} against {total[unit]}")


def metal(cache):
    a_eu = cells(response(cache, "81129295_A_imports_eu27", freq="A", flow="1", product="81129295", reporter="EU27_2020", time=YEARS))
    a_ms = cells(response(cache, "81129295_A_imports_ms_x_partner", freq="A", flow="1", product="81129295", reporter=EU, time=YEARS))
    m_ms = cells(response(cache, "81129295_M_imports_ms_x_partner", freq="M", flow="1", product="81129295", reporter=EU, time=MONTHS))
    m_eu = cells(response(cache, "81129295_M_imports_eu27", freq="M", flow="1", product="81129295", reporter="EU27_2020", time=MONTHS))
    x_eu = cells(response(cache, "81129295_A_exports_eu27", freq="A", flow="2", product="81129295", reporter="EU27_2020", time=YEARS))
    by_origin, totals = eu_by_origin(a_eu, "origin")
    check_sum(by_origin, totals)
    annual_ms = extra_eu_rows(a_ms)
    check_sum(annual_ms, totals, tolerance_per_row=100)
    monthly_ms = extra_eu_rows(m_ms)
    _, monthly_totals = eu_by_origin(m_eu, "origin")
    check_sum(monthly_ms, monthly_totals, tolerance_per_row=100)
    exports, export_totals = eu_by_origin(x_eu, "destination")
    check_sum(exports, export_totals)
    return {"line": "81129295", "text": "Unwrought germanium; germanium powders",
            "annual_by_origin": by_origin, "annual_totals": totals,
            "annual_by_importer_and_origin": annual_ms,
            "monthly_by_importer_and_origin": monthly_ms, "monthly_totals": monthly_totals,
            "exports_by_destination": exports, "export_totals": export_totals}


def compounds(cache):
    out = {}
    for code, text in (("28256000", "Germanium oxides and zirconium dioxide"),
                       ("28273985", "Chlorides (excl. ammonium, calcium, magnesium, aluminium, iron, cobalt, nickel, tin and mercury chloride)"),
                       ("28121990", "Chlorides and chloride oxides (excl. of phosphorus, carbonyl dichloride \"phosgene\", sulphur monochloride, sulphur dichloride and thionyl chloride)")):
        a_ms = cells(response(cache, f"{code}_A_imports_ms_x_partner", freq="A", flow="1", product=code, reporter=EU, time=YEARS))
        rows = [r for r in extra_eu_rows(a_ms) if r["period"] >= "2022"]
        intra = [{"period": t, "importer": rep, "consigned_from": par, **v} for (rep, par, t), v in a_ms.items()
                 if rep in EU and par in EU and t >= "2022" and (v["kg"] or v["eur"])]
        out[code] = {"text": text, "rows": rows, "arrivals_from_member_states": sorted(intra, key=lambda r: (r["period"], r["importer"], r["consigned_from"]))}
    for code in ("81129221", "81129940"):
        a_eu = cells(response(cache, f"{code}_A_imports_eu27", freq="A", flow="1", product=code, reporter="EU27_2020", time=YEARS))
        by_origin, totals = eu_by_origin(a_eu, "origin")
        check_sum(by_origin, totals)
        out[code] = {"annual_by_origin": [r for r in by_origin if r["period"] >= "2022"],
                     "annual_totals": {k: v for k, v in totals.items() if k >= "2022"}}
    out["81129221"]["text"] = "Niobium, rhenium, gallium, indium, vanadium and germanium waste and scrap (excl. ashes and residues containing these metals)"
    out["81129940"]["text"] = "Articles of germanium, n.e.s."
    return out


def main():
    if "--cache" not in sys.argv:
        raise SystemExit("usage: fetch_comext_lines.py --cache DIRECTORY (outside the repository)")
    cache = Path(sys.argv[sys.argv.index("--cache") + 1]).resolve()
    if HERE.parent in cache.parents:
        raise SystemExit("the cache folder must be outside the repository")
    cache.mkdir(parents=True, exist_ok=True)
    updated = {json.loads(p.read_text(encoding="utf-8")).get("updated") for p in cache.glob("*.json")}
    DATA.mkdir(exist_ok=True)
    head = {"dataset": "Eurostat Comext DS-045409, EU trade since 1988 by HS2-4-6 and CN8",
            "updated": sorted(u for u in updated if u),
            "flow": "imports into the EU-27 from outside the EU; arrivals from other member states are not included",
            "units": {"kg": "net mass, kilograms (published in 100 kg)", "eur": "statistical value, euros"},
            "origin": "declared country of origin; codes are ISO 3166 alpha-2 as Eurostat uses them",
            "importer": "member state whose statistics record the import"}
    m = metal(cache)
    (DATA / "ge_metal_imports.json").write_text(json.dumps({**head, **m}, indent=0, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")
    c = compounds(cache)
    (DATA / "ge_compound_lines.json").write_text(json.dumps({**head, "lines": c}, indent=0, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")
    print("wrote data/ge_metal_imports.json and data/ge_compound_lines.json; data updated", head["updated"])


if __name__ == "__main__":
    main()
