"""Write the small customs and production tables in data/ from the Eurostat extract kept with the source files.

Not run by the site's builder. Run from the repository root with the folder that holds the tidy Comext extract
(comext_long.csv, written from Eurostat Comext DS-045409 responses of 13 December 2026, data stamp 13 November 2026):

    python battery-chain/pull_battery_data.py <folder with comext_long.csv>

It also reads the shared PRODCOM figures in europe-own/data/battery-chain.json (read only). Outputs (see data/README.md):
customs_annual.csv, customs_monthly.csv, importers.csv, importers_monthly.csv, goods_with_batteries.csv, prodcom.csv.
No column is named reporter, partner or netwgt: the importer is the member state, the origin is the declared origin.
"""
from __future__ import annotations

import csv
import json
import sys
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
DATA = HERE / "data"
SHARED = HERE.parent / "europe-own" / "data" / "battery-chain.json"
EU = set("AT BE BG CY CZ DE DK EE ES FI FR GR HR HU IE IT LT LU LV MT NL PL PT RO SE SI SK".split())
INTRA = {"XX", "QY", "QV", "QW"}
LAST = "2026-09"


def write(name, header, rows):
    with open(DATA / name, "w", encoding="utf-8", newline="\n") as handle:
        out = csv.writer(handle, lineterminator="\n")
        out.writerow(header)
        out.writerows(rows)
    print(name, len(rows))


def main(folder):
    rows = list(csv.DictReader(open(Path(folder) / "comext_long.csv", encoding="utf-8")))
    n = lambda x: int(x) if x not in ("", None) else 0
    monthly = defaultdict(dict)       # (line, month) -> origin -> (kg, eur)
    members = defaultdict(dict)       # (line, month) -> importer -> {"all": (kg, eur), "CN": (kg, eur)}
    annual_members = defaultdict(dict)
    goods = []
    for r in rows:
        if r["period"] > LAST and len(r["period"]) == 7:
            continue
        kg, eur = n(r["kg"]), n(r["eur"])
        if r["set"] == "M":
            monthly[(r["product"], r["period"])][r["partner"]] = (kg, eur)
        elif r["set"] == "S":
            key = "all" if r["partner"] == "EXT_EU27_2020" else r["partner"]
            members[(r["product"], r["period"])].setdefault(r["reporter"], {})[key] = (kg, eur)
        elif r["set"] == "AS":
            key = "all" if r["partner"] == "EXT_EU27_2020" else r["partner"]
            annual_members[(r["product"], r["period"])].setdefault(r["reporter"], {})[key] = (kg, eur)
        elif r["set"] == "A" and r["reporter"] == "EU27_2020" and r["flow"] == "1" and r["partner"] in ("EXT_EU27_2020", "CN"):
            goods.append((r["product"], r["period"], r["partner"], kg, eur, n(r["su"])))

    # monthly totals and China
    mrows = []
    for (line, month), parts in sorted(monthly.items()):
        total = parts.get("EXT_EU27_2020", (0, 0))
        china = parts.get("CN", (0, 0))
        mrows.append((line, month, total[0], total[1], china[0], china[1]))
    write("customs_monthly.csv", ("line", "month", "kg", "eur", "china_kg", "china_eur"), mrows)

    # annual by line with the three leading origins by mass
    period = lambda m: m[:4] if m[:4] <= "2025" else "2026-01..09"
    agg = defaultdict(lambda: defaultdict(lambda: [0, 0]))
    count = defaultdict(int)
    for (line, month), parts in monthly.items():
        p = period(month)
        count[(line, p)] += 1
        for origin, (kg, eur) in parts.items():
            if origin == "EXT_EU27_2020" or (len(origin) == 2 and origin not in EU and origin not in INTRA):
                agg[(line, p)][origin][0] += kg
                agg[(line, p)][origin][1] += eur
    arows = []
    for (line, p), parts in sorted(agg.items()):
        total = parts.get("EXT_EU27_2020", [0, 0])
        named = sorted(((o, v) for o, v in parts.items() if o != "EXT_EU27_2020"), key=lambda kv: -kv[1][0])
        china = parts.get("CN", [0, 0])
        top = []
        for origin, (kg, _eur) in named[:3]:
            top += [origin, kg]
        top += [""] * (6 - len(top))
        arows.append((line, p, count[(line, p)], total[0], total[1], china[0], china[1], *top))
    write("customs_annual.csv", ("line", "period", "months", "kg", "eur", "china_kg", "china_eur",
                                 "origin_1", "origin_1_kg", "origin_2", "origin_2_kg", "origin_3", "origin_3_kg"), arows)

    # importing member states: annual (from monthly sets, and annual sets for lines without monthly member data)
    imp = defaultdict(lambda: [0, 0, 0, 0])
    for (line, month), states in members.items():
        for state, v in states.items():
            acc = imp[(line, period(month), state)]
            a, c = v.get("all", (0, 0)), v.get("CN", (0, 0))
            acc[0] += a[0]; acc[1] += a[1]; acc[2] += c[0]; acc[3] += c[1]
    for (line, year), states in annual_members.items():
        for state, v in states.items():
            a, c = v.get("all", (0, 0)), v.get("CN", (0, 0))
            imp[(line, year, state)] = [a[0], a[1], c[0], c[1]]
    out = [(l, p, s, *v) for (l, p, s), v in sorted(imp.items()) if v[0] or v[2]]
    # lithium lines: importing member states from the shared layer (all origins; China not split there)
    shared = json.loads(SHARED.read_text(encoding="utf-8"))
    for product in shared["products"]:
        if product["key"] not in ("lithium_carbonate", "lithium_hydroxide"):
            continue
        line = product["lines"][0]["code"]
        for row in product["members"]["rows"]:
            for year, kg in row["kg"].items():
                if kg:
                    out.append((line, year, row["importer"], kg, row["eur"][year], "", ""))
    write("importers.csv", ("line", "period", "importer", "kg", "eur", "china_kg", "china_eur"), sorted(out))

    # monthly imports by member state, graphite lines (episode)
    graphite = {"38011000", "38011010", "38011090", "25041000"}
    write("importers_monthly.csv", ("line", "month", "importer", "kg", "china_kg"),
          [(l, m, s, v.get("all", (0, 0))[0], v.get("CN", (0, 0))[0])
           for (l, m), states in sorted(members.items()) if l in graphite
           for s, v in sorted(states.items()) if v.get("all", (0, 0))[0] or v.get("CN", (0, 0))[0]])

    write("goods_with_batteries.csv", ("line", "year", "origin_scope", "kg", "eur", "units"),
          [(l, y, "all" if p == "EXT_EU27_2020" else p, kg, eur, su)
           for l, y, p, kg, eur, su in sorted(goods) if l.startswith(("8703", "8711", "8471", "8517"))])

    # PRODCOM from the shared layer
    shared = json.loads(SHARED.read_text(encoding="utf-8"))
    prow = []
    for product in shared["products"]:
        for item in product["production"]:
            for year, entry in item["years"].items():
                eu = entry["eu27"]
                published = ";".join(f'{m["country"]}:{m["value_eur"] if m["value_eur"] is not None else ""}:{m["value_flag"] or ""}'
                                     for m in entry["members_published"])
                prow.append((product["key"], item["code"], item["dataset"], item["label"], item["unit"] or "", year,
                             "" if eu["quantity"] is None else eu["quantity"], eu["quantity_flag"] or "",
                             "" if eu["quantity_rounding_base"] is None else eu["quantity_rounding_base"],
                             "" if eu["value_eur"] is None else eu["value_eur"], eu["value_flag"] or "",
                             "" if eu["value_rounding_base"] is None else eu["value_rounding_base"],
                             published, ";".join(entry["members_confidential"])))
    write("prodcom.csv", ("product", "code", "dataset", "label", "unit", "year", "eu27_quantity", "quantity_flag",
                          "quantity_base", "eu27_value_eur", "value_flag", "value_base", "members_published_value",
                          "members_confidential"), prow)


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("usage: python battery-chain/pull_battery_data.py <folder with comext_long.csv>")
    main(sys.argv[1])
