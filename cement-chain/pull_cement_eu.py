"""Turn the saved Eurostat answers into the small tables in data/.

Reads files kept OUTSIDE the repository (written by fetch_cement_eu.py), so the site build never runs it.
Usage, from the repository root:

    python cement-chain/pull_cement_eu.py RAW_FOLDER

RAW_FOLDER holds the JSON-stat answers of Comext dataset DS-045409. Writes to cement-chain/data/ (mass in
kilograms, value in euros; a zero row is left out):

  eu_trade_annual.csv    EU-27 trade with countries outside the EU by year, customs code, flow and country (the
                         declared origin for imports, the destination for exports), 2019 to 2025
  eu_totals_annual.csv   Eurostat's own totals for the same codes: outside the EU (EXT_EU27_2020) and between
                         member states (INT_EU27_2020)
  eu_monthly.csv         EU-27 imports from outside the EU by month, customs code and origin, from January 2019
  eu_members_annual.csv  trade of each member state by code, flow and country (other member states included)
  eurostat_meta.json     the date of Eurostat's update and the months covered

A country is outside the EU when its code is a two-letter code that is not one of the 27 member states and not one
of Eurostat's codes for unspecified trade between member states (QR, QV, QY).
"""
from __future__ import annotations

from collections import defaultdict
import csv
import json
from pathlib import Path
import sys

DATA = Path(__file__).resolve().parent / "data"
EU = set("AT BE BG CY CZ DE DK EE ES FI FR GR HR HU IE IT LT LU LV MT NL PL PT RO SE SI SK".split())
INTRA_UNSPEC = {"QR", "QV", "QY"}
TOTALS = {"EXT_EU27_2020": "outside the EU", "INT_EU27_2020": "between member states"}
FLOW = {"1": "imports", "2": "exports"}


def cells(path):
    """JSON-stat answer -> one dict per published cell, and the update date."""
    d = json.loads(path.read_text(encoding="utf-8"))
    dims, sizes = d["id"], d["size"]
    keys = []
    for k in dims:
        index = d["dimension"][k]["category"]["index"]
        keys.append(sorted(index, key=index.get))
    out = []
    for flat, val in d["value"].items():
        n, coords = int(flat), []
        for s in reversed(sizes):
            coords.append(n % s)
            n //= s
        coords = coords[::-1]
        rec = {k: keys[i][c] for i, (k, c) in enumerate(zip(dims, coords))}
        rec["value"] = val
        out.append(rec)
    return out, d.get("updated")


def gather(files):
    """-> {(reporter, partner, product, flow, time): [kg, eur]}"""
    t = defaultdict(lambda: [0.0, 0.0])
    updated = set()
    for path in files:
        rows, upd = cells(path)
        updated.add(upd)
        for r in rows:
            key = (r["reporter"], r["partner"], r["product"], r["flow"], r["time"])
            if r["indicators"] == "QUANTITY_IN_100KG":
                t[key][0] += r["value"] * 100.0
            elif r["indicators"] == "VALUE_IN_EUROS":
                t[key][1] += r["value"]
    return t, updated


def outside(code):
    return len(code) == 2 and code not in EU and code not in INTRA_UNSPEC


def num(x):
    return int(round(x))


def write(name, header, rows):
    DATA.mkdir(exist_ok=True)
    with open(DATA / name, "w", encoding="utf-8", newline="\n") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(header)
        w.writerows(rows)
    print(f"wrote data/{name}: {len(rows)} rows")


def main():
    if len(sys.argv) < 2:
        raise SystemExit(__doc__)
    raw = Path(sys.argv[1]).resolve()
    if Path(__file__).resolve().parent.parent in [raw, *raw.parents]:
        raise SystemExit("The raw folder must be outside the repository.")
    meta = {"dataset": "DS-045409", "updated": set()}

    t, upd = gather(sorted(raw.glob("core_annual_eu_*.json")) + sorted(raw.glob("extra_annual_eu_*.json")))
    meta["updated"] |= upd
    rows, tot = [], []
    for (rep, par, prod, flow, time), (kg, eur) in sorted(t.items()):
        if kg == 0 and eur == 0:
            continue
        if par in TOTALS:
            tot.append([time, prod, FLOW[flow], TOTALS[par], num(kg), num(eur)])
        elif outside(par):
            rows.append([time, prod, FLOW[flow], par, num(kg), num(eur)])
    write("eu_trade_annual.csv", ["year", "code", "flow", "country", "kg", "eur"], rows)
    write("eu_totals_annual.csv", ["year", "code", "flow", "scope", "kg", "eur"], tot)

    t, upd = gather(sorted(raw.glob("core_monthly_eu_*.json")))
    meta["updated"] |= upd
    rows, months = [], set()
    for (rep, par, prod, flow, time), (kg, eur) in sorted(t.items()):
        if (kg or eur) and (outside(par) or par == "EXT_EU27_2020"):
            rows.append([time, prod, "outside the EU" if par == "EXT_EU27_2020" else par, num(kg), num(eur)])
            months.add(time)
    write("eu_monthly.csv", ["month", "code", "origin", "kg", "eur"], rows)
    meta["first_month"], meta["last_month"] = min(months), max(months)

    t, upd = gather(sorted(raw.glob("members_annual_*.json")))
    meta["updated"] |= upd
    rows = []
    for (rep, par, prod, flow, time), (kg, eur) in sorted(t.items()):
        if (kg or eur) and (len(par) == 2 or par in TOTALS):
            rows.append([time, rep, prod, FLOW[flow], TOTALS.get(par, par), num(kg), num(eur)])
    write("eu_members_annual.csv", ["year", "member", "code", "flow", "country", "kg", "eur"], rows)

    meta["updated"] = sorted(u for u in meta["updated"] if u)
    (DATA / "eurostat_meta.json").write_text(json.dumps(meta, indent=1) + "\n", encoding="utf-8", newline="\n")
    print(meta)


if __name__ == "__main__":
    main()
