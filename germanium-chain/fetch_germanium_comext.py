"""Derive the EU customs tables of the germanium note from Eurostat Comext (DS-045409).

Network, run by hand; the site build never calls it. No key and no account are needed.
Usage, from the repository root:

    python germanium-chain/fetch_germanium_comext.py --cache DIRECTORY

DIRECTORY must be outside the repository. Each Eurostat response is saved there as received and is read
from there on a later run. The script writes `data/eu_germanium_trade.json`:

- CN 8112 92 95 (unwrought germanium; germanium powders): EU-27 imports from outside the EU by declared
  origin, annual 2019 to 2025; by importing member state and origin, annual 2019 to 2025 and monthly from
  January 2022 to September 2026; EU-27 totals by month; EU-27 exports to outside the EU by destination,
  annual 2019 to 2025 and monthly totals.
- CN 8112 92 21 (waste and scrap of the metals of 8112 92, germanium among them) and CN 8112 99 40
  (germanium, other): EU-27 imports from outside the EU by origin, annual 2019 to 2025.
- CN 2825 60 00 (germanium oxides and zirconium dioxide): every importing-member-state and declared-origin
  cell of imports from outside the EU, annual 2022 to 2025, so that the builder can sort cells by value per kg.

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
YEARS = [str(y) for y in range(2019, 2026)]
SPECIAL = {"QP", "QQ", "QR", "QS", "QU", "QV", "QW", "QX", "QY", "QZ"}


def response(cache, name, **selection):
    path = Path(cache) / f"{name}.json"
    if not path.exists():
        query = urlencode({"format": "JSON", "lang": "EN", "indicators": INDICATORS, **selection}, doseq=True)
        with urlopen(Request(f"{API}?{query}", headers={"User-Agent": "Mozilla/5.0"}), timeout=300) as r:
            body = r.read()
        if b'"value"' not in body:
            raise SystemExit(f"no data set returned for {name}")
        path.write_bytes(body)
        (Path(cache) / f"{name}.url.txt").write_text(f"{API}?{query}\n", encoding="utf-8")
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


def by_importer(table):
    rows = [{"period": t, "importer": rep, "origin": par, **v} for (rep, par, t), v in table.items()
            if rep in EU and named(par) and (v["kg"] or v["eur"])]
    return sorted(rows, key=lambda r: (r["period"], r["importer"], r["origin"]))


def eu_by_partner(table, word):
    rows = [{"period": t, word: par, **v} for (rep, par, t), v in table.items()
            if rep == "EU27_2020" and named(par) and (v["kg"] or v["eur"])]
    totals = {t: v for (rep, par, t), v in table.items() if rep == "EU27_2020" and par == "EXT_EU27_2020"}
    return sorted(rows, key=lambda r: (r["period"], r[word])), dict(sorted(totals.items()))


def check_sum(rows, totals, tolerance_per_row=0):
    for period, total in totals.items():
        for unit in ("kg", "eur"):
            got = sum(r[unit] for r in rows if r["period"] == period)
            n = sum(1 for r in rows if r["period"] == period)
            if abs(got - total[unit]) > tolerance_per_row * n:
                raise SystemExit(f"rows do not add to the extra-EU total for {period} ({unit}): {got} against {total[unit]}")


def metal(cache):
    c = "81129295"
    a_eu = cells(response(cache, f"{c}_A_imp_eu27", freq="A", flow="1", product=c, reporter="EU27_2020", time=YEARS))
    a_ms = cells(response(cache, f"{c}_A_imp_ms", freq="A", flow="1", product=c, reporter=EU, time=YEARS))
    m_ms = cells(response(cache, f"{c}_M_imp_ms", freq="M", flow="1", product=c, reporter=EU, time=MONTHS))
    m_eu = cells(response(cache, f"{c}_M_imp_eu27", freq="M", flow="1", product=c, reporter="EU27_2020", time=MONTHS))
    x_eu = cells(response(cache, f"{c}_A_exp_eu27", freq="A", flow="2", product=c, reporter="EU27_2020", time=YEARS))
    xm_eu = cells(response(cache, f"{c}_M_exp_eu27", freq="M", flow="2", product=c, reporter="EU27_2020", time=MONTHS))
    origin, totals = eu_by_partner(a_eu, "origin")
    check_sum(origin, totals)
    annual_ms = by_importer(a_ms)
    check_sum(annual_ms, totals, tolerance_per_row=100)
    monthly_ms = by_importer(m_ms)
    _, monthly_totals = eu_by_partner(m_eu, "origin")
    check_sum(monthly_ms, monthly_totals, tolerance_per_row=100)
    exports, export_totals = eu_by_partner(x_eu, "destination")
    check_sum(exports, export_totals)
    _, export_monthly = eu_by_partner(xm_eu, "destination")
    return {"line": c, "text": "Unwrought germanium; germanium powders",
            "annual_by_origin": origin, "annual_totals": totals, "annual_by_importer_and_origin": annual_ms,
            "monthly_by_importer_and_origin": monthly_ms, "monthly_totals": monthly_totals,
            "exports_by_destination": exports, "export_totals": export_totals, "export_monthly_totals": export_monthly}


def other_lines(cache):
    out = {}
    for c, text in (("81129221", "Waste and scrap of niobium, rhenium, gallium, indium, vanadium and germanium (excl. ashes and residues)"),
                    ("81129940", "Germanium, other than unwrought, powders, waste and scrap")):
        a_eu = cells(response(cache, f"{c}_A_imp_eu27", freq="A", flow="1", product=c, reporter="EU27_2020", time=YEARS))
        origin, totals = eu_by_partner(a_eu, "origin")
        check_sum(origin, totals)
        x_eu = cells(response(cache, f"{c}_A_exp_eu27", freq="A", flow="2", product=c, reporter="EU27_2020", time=YEARS))
        xrows, xtot = eu_by_partner(x_eu, "destination")
        check_sum(xrows, xtot)
        out[c] = {"text": text, "annual_by_origin": origin, "annual_totals": totals,
                  "exports_by_destination": xrows, "export_totals": xtot}
    c = "28256000"
    a_ms = cells(response(cache, f"{c}_A_imp_ms", freq="A", flow="1", product=c, reporter=EU, time=YEARS))
    out[c] = {"text": "Germanium oxides and zirconium dioxide",
              "cells": [r for r in by_importer(a_ms) if r["period"] >= "2022"]}
    return out


def main():
    if "--cache" not in sys.argv:
        raise SystemExit("usage: fetch_germanium_comext.py --cache DIRECTORY (outside the repository)")
    cache = Path(sys.argv[sys.argv.index("--cache") + 1]).resolve()
    if HERE.parent == cache or HERE.parent in cache.parents:
        raise SystemExit("the cache folder must be outside the repository")
    cache.mkdir(parents=True, exist_ok=True)
    m = metal(cache)
    o = other_lines(cache)
    updated = sorted({json.loads(p.read_text(encoding="utf-8")).get("updated") for p in cache.glob("*.json")} - {None})
    head = {"dataset": "Eurostat Comext DS-045409, EU trade since 1988 by HS2-4-6 and CN8", "updated": updated,
            "flow": "imports into the EU-27 from outside the EU (exports: to outside the EU); trade between member states is not included",
            "units": {"kg": "net mass, kilograms (published in 100 kg)", "eur": "statistical value, euros"},
            "origin": "declared country of origin, ISO 3166 alpha-2 as Eurostat uses them",
            "importer": "member state whose statistics record the import"}
    DATA.mkdir(exist_ok=True)
    (DATA / "eu_germanium_trade.json").write_text(json.dumps({**head, "metal": m, "other_lines": o}, indent=0, ensure_ascii=False) + "\n",
                                                   encoding="utf-8", newline="\n")
    print("wrote data/eu_germanium_trade.json; data updated", updated)


if __name__ == "__main__":
    main()
