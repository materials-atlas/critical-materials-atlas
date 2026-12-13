"""Turn the cached Eurostat responses into the small tables in lithium-chain/data/.

Reads files outside the repository (the cache written by fetch_lithium_comext.py); the site build never calls it.

    python lithium-chain/pull_lithium_data.py --cache DIR

Writes, in data/:
  eu_annual.csv          EU-27 trade with countries outside the EU, by line, year and flow (kg, EUR)
  eu_monthly.csv         the same by month
  eu_origins.csv         EU-27 imports from outside the EU by declared origin, line and year (kg, EUR)
  eu_destinations.csv    EU-27 exports to outside the EU by destination, line and year (kg, EUR)
  importers.csv          imports by declaring member state, line and year: from outside the EU and from other members
  exporters.csv          exports to outside the EU by declaring member state, line and year, with the tonnage to six destinations
  importers_monthly.csv  imports by declaring member state, month and declared origin (outside the EU only), for the
                         lithium chemicals and the lithium-mineral line
  prodcom.csv            PRODCOM sold production by reporting country and year, with Eurostat's flags and bases
Years run 2019 to 2025; "2026-01..09" is January to September 2026, the last month with data.
"""
from __future__ import annotations

import argparse
import csv
from collections import defaultdict
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
OUT = HERE / "data"
MEMBERS = set("AT BE BG CY CZ DE DK EE ES FI FR GR HR HU IE IT LT LU LV MT NL PL PT RO SE SI SK".split())
AGGREGATES = {"EXT_EA", "EXT_EA21", "EXT_EU", "EXT_EU27_2020", "INT_EA", "INT_EA21", "INT_EU", "INT_EU27_2020", "WORLD"}
MONTHLY_BY_MEMBER = ("28252000", "28369100", "25309040")
LAST = "2026-09"
FLOW = {"1": "import", "2": "export"}
EXPORT_TO = ("CN", "RU", "GB", "KR", "TR", "US")


def cells(path):
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    ids, size = data["id"], data["size"]
    cats = [list(data["dimension"][k]["category"]["index"]) for k in ids]
    strides = [1] * len(size)
    for i in range(len(size) - 2, -1, -1):
        strides[i] = strides[i + 1] * size[i + 1]
    for k, v in data["value"].items():
        k = int(k)
        yield {dim: cats[i][(k // strides[i]) % size[i]] for i, dim in enumerate(ids)}, v, data.get("updated")


def period_of(month):
    return month[:4] if month[:4] <= "2025" else "2026-01..09"


def write(name, header, rows):
    with (OUT / name).open("w", encoding="utf-8", newline="\n") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(header)
        w.writerows(rows)
    print(f"wrote data/{name}: {len(rows)} rows")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--cache", required=True)
    args = parser.parse_args()
    cache = Path(args.cache).resolve()
    OUT.mkdir(exist_ok=True)
    stamps = set()
    # (line, month, flow, partner) -> [kg, eur] for the EU-27 as reporter
    eu = defaultdict(lambda: [0.0, 0.0])
    for path in sorted((cache / "comext").glob("*_EU27_2020_*.json")):
        for key, v, stamp in cells(path):
            stamps.add(stamp)
            if key["time"] > LAST or key["indicators"] == "SUPPLEMENTARY_QUANTITY":
                continue
            slot = eu[(key["product"], key["time"], FLOW[key["flow"]], key["partner"])]
            if key["indicators"] == "QUANTITY_IN_100KG":
                slot[0] += v * 100
            else:
                slot[1] += v
    # (line, month, importer, partner) -> [kg, eur], imports only
    mem = defaultdict(lambda: [0.0, 0.0])
    xmem = defaultdict(lambda: [0.0, 0.0])
    for path in sorted((cache / "comext").glob("*_MEMBERS_*.json")):
        for key, v, stamp in cells(path):
            stamps.add(stamp)
            if key["time"] > LAST or key["indicators"] == "SUPPLEMENTARY_QUANTITY":
                continue
            if key["flow"] == "2":
                if key["partner"] in ("EXT_EU27_2020",) + EXPORT_TO:
                    slot = xmem[(key["product"], period_of(key["time"]), key["reporter"], key["partner"])]
                    if key["indicators"] == "QUANTITY_IN_100KG":
                        slot[0] += v * 100
                    else:
                        slot[1] += v
                continue
            slot = mem[(key["product"], key["time"], key["reporter"], key["partner"])]
            if key["indicators"] == "QUANTITY_IN_100KG":
                slot[0] += v * 100
            else:
                slot[1] += v
    # checks: named origins against the extra-EU total; member states against the EU-27
    monthly, annual = defaultdict(lambda: [0.0, 0.0]), defaultdict(lambda: [0.0, 0.0])
    origins, dests = defaultdict(lambda: [0.0, 0.0]), defaultdict(lambda: [0.0, 0.0])
    named = defaultdict(float)
    for (line, month, flow, partner), (kg, eur) in eu.items():
        per = period_of(month)
        if partner == "EXT_EU27_2020":
            for store, k in ((monthly, (line, month, flow)), (annual, (line, per, flow))):
                store[k][0] += kg
                store[k][1] += eur
        elif partner not in AGGREGATES and partner not in MEMBERS:
            target = origins if flow == "import" else dests
            target[(line, per, partner)][0] += kg
            target[(line, per, partner)][1] += eur
            named[(line, per, flow)] += kg
    for (line, per, flow), (kg, eur) in annual.items():
        if kg > 100000 and abs(named[(line, per, flow)] / kg - 1) > 0.02:
            if flow == "import":
                raise SystemExit(f"named partners do not add to the extra-EU total: {line} {per} {flow}")
            print(f"exports: partners {named[(line, per, flow)]:,.0f} kg against an extra-EU total of {kg:,.0f} kg ({line} {per})")
    importers = defaultdict(lambda: [0.0, 0.0, 0.0, 0.0])
    by_member_month = []
    member_months = set()
    for (line, month, rep, partner), (kg, eur) in mem.items():
        member_months.add((line, month))
        per = period_of(month)
        if partner == "EXT_EU27_2020":
            importers[(line, per, rep)][0] += kg
            importers[(line, per, rep)][1] += eur
        elif partner == "INT_EU27_2020":
            importers[(line, per, rep)][2] += kg
            importers[(line, per, rep)][3] += eur
        if line in MONTHLY_BY_MEMBER and kg > 0 and (partner == "EXT_EU27_2020" or (partner not in AGGREGATES and partner not in MEMBERS)):
            by_member_month.append((line, month, rep, "EXTRA_EU" if partner == "EXT_EU27_2020" else partner, round(kg), round(eur)))
    sums = defaultdict(float)
    for (line, per, rep), vals in importers.items():
        sums[(line, per)] += vals[0]
    for (line, per, flow), (kg, eur) in annual.items():
        if flow == "import" and kg > 100000 and (line, per) in sums and abs(sums[(line, per)] / kg - 1) > 0.02:
            raise SystemExit(f"member states do not add to the EU-27 extra-EU imports: {line} {per}")
    missing = sorted({(line, m) for (line, m, f, p) in eu if f == "import"} - member_months)
    if missing:
        print("months with no member-state response:", len(missing), missing[:6])
    write("eu_annual.csv", ["line", "period", "months", "flow", "kg", "eur"],
          sorted((l, p, 9 if p.startswith("2026") else 12, f, round(v[0]), round(v[1])) for (l, p, f), v in annual.items()))
    write("eu_monthly.csv", ["line", "month", "flow", "kg", "eur"],
          sorted((l, m, f, round(v[0]), round(v[1])) for (l, m, f), v in monthly.items()))
    write("eu_origins.csv", ["line", "period", "origin", "kg", "eur"],
          sorted((l, p, o, round(v[0]), round(v[1])) for (l, p, o), v in origins.items() if v[0] or v[1]))
    write("eu_destinations.csv", ["line", "period", "destination", "kg", "eur"],
          sorted((l, p, o, round(v[0]), round(v[1])) for (l, p, o), v in dests.items() if v[0] or v[1]))
    write("importers.csv", ["line", "period", "importer", "kg_extra_eu", "eur_extra_eu", "kg_intra_eu", "eur_intra_eu"],
          sorted((l, p, r, round(v[0]), round(v[1]), round(v[2]), round(v[3])) for (l, p, r), v in importers.items() if any(v)))
    ex = defaultdict(dict)
    for (line, per, rep, partner), (kg, eur) in xmem.items():
        ex[(line, per, rep)][partner] = (kg, eur)
    write("exporters.csv", ["line", "period", "exporter", "kg_extra_eu", "eur_extra_eu"] + [f"kg_to_{c.lower()}" for c in EXPORT_TO],
          sorted((l, p, r, round(d.get("EXT_EU27_2020", (0, 0))[0]), round(d.get("EXT_EU27_2020", (0, 0))[1]))
                 + tuple(round(d.get(c, (0, 0))[0]) for c in EXPORT_TO) for (l, p, r), d in ex.items() if d.get("EXT_EU27_2020", (0, 0))[0] or d.get("EXT_EU27_2020", (0, 0))[1]))
    write("importers_monthly.csv", ["line", "month", "importer", "origin", "kg", "eur"], sorted(by_member_month))
    # PRODCOM
    rows = []
    for path in sorted((cache / "prodcom").glob("*.json")):
        dataset = path.name.split("_")[0]
        rec = defaultdict(dict)
        for key, v, stamp in cells(path):
            rec[(key["product"], key["time"], key["reporter"])][key["indicators"]] = v
        for (code, year, rep), r in rec.items():
            if rep != "EU27_2020" and rep not in MEMBERS:
                continue
            if not (rep == "EU27_2020" or r.get("PRODQNT") or r.get("PRODVAL") or r.get("PQNTFLAG") or r.get("PVALFLAG")):
                continue
            rows.append((code, dataset, year, rep, r.get("PRODQNT"), r.get("QNTUNIT"), (r.get("PQNTFLAG") or "").lstrip(":"), r.get("PQNTBASE"),
                         r.get("PRODVAL"), (r.get("PVALFLAG") or "").lstrip(":"), r.get("PVALBASE")))
    write("prodcom.csv", ["code", "dataset", "year", "country", "quantity", "unit", "quantity_flag", "quantity_base",
                          "value_eur", "value_flag", "value_base"], sorted(rows, key=lambda r: (r[0], r[1], r[2], r[3] != "EU27_2020", r[3])))
    print("data stamps:", sorted(s for s in stamps if s))


if __name__ == "__main__":
    main()
