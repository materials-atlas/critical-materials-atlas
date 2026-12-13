"""Write the small European tables in data/ from the Eurostat extract kept with the source files.

Not run by the site's builder. Run from the repository root with the folder that holds the tidy extract
(comext_long.csv and prodcom_long.csv, written from the responses fetched by fetch_graphite_comext.py on
13 December 2026; Comext data stamp 13 November 2026, PRODCOM updates 20 October and 27 November 2026):

    python graphite-chain/pull_graphite_tables.py <folder with comext_long.csv and prodcom_long.csv>

It also reads, read only, the battery study's derived customs table (battery-chain/data/customs_annual.csv) and its
practice table (battery-chain/data/practice.json), so that the accumulator tonnage and the content factors used here are
the same figures as there. Outputs are listed in data/README.md. No column is named reporter, partner or netwgt: the
importer is the member state, the origin is the declared origin of the good.
"""
from __future__ import annotations

import csv
import json
import sys
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
DATA = HERE / "data"
BATTERY = HERE.parent / "battery-chain" / "data"
EU = set("AT BE BG CY CZ DE DK EE ES FI FR GR HR HU IE IT LT LU LV MT NL PL PT RO SE SI SK".split())
UNNAMED = {"XX", "QY", "QV", "QW", "QX", "QZ"}
LAST = "2026-09"
LINES = ["25041000", "25049000", "38011000", "38011010", "38011090", "38012010", "38012090", "38013000", "38019000",
         "85451100", "85451900", "68151090", "68151900"]
MONTHLY_LINES = ["25041000", "38011000", "38011010", "38011090", "85451100"]
MONTHLY_ORIGINS = ["CN", "MZ", "MG", "BR", "NO", "IN", "TZ", "CA", "JP", "US", "IS"]
PRODCOM_LABELS = {"08992910": "Natural graphite", "08992310": "Natural graphite",
                  "23991400": "Artificial graphite, colloidal, semi-colloidal graphite, and preparations",
                  "27901330": "Carbon electrodes for furnaces", "27901350": "Carbon electrodes (excluding for furnaces)",
                  "27901370": "Carbon brushes"}


def period_of(month):
    return month[:4] if month[:4] <= "2025" else "2026-01..09"


def write(name, header, rows):
    with open(DATA / name, "w", encoding="utf-8", newline="\n") as handle:
        out = csv.writer(handle, lineterminator="\n")
        out.writerow(header)
        out.writerows(rows)
    print(name, len(rows))


def main(folder):
    folder = Path(folder)
    rows = list(csv.DictReader(open(folder / "comext_long.csv", encoding="utf-8")))
    n = lambda x: int(x) if x not in ("", None) else 0
    monthly = defaultdict(dict)        # (line, month) -> origin -> (kg, eur)
    members_m = defaultdict(dict)      # (line, month) -> importer -> {"all": (kg, eur), "CN": (kg, eur)}
    annual_eu = defaultdict(dict)      # (line, year, flow) -> origin -> (kg, eur)
    annual_members = defaultdict(dict) # (line, year, flow) -> importer -> {"all":..., "CN":...}
    for r in rows:
        if r["freq"] == "M" and r["period"] > LAST:
            continue
        kg, eur = n(r["kg"]), n(r["eur"])
        if r["set"] == "M":
            monthly[(r["product"], r["period"])][r["partner"]] = (kg, eur)
        elif r["set"] == "S":
            key = "all" if r["partner"] == "EXT_EU27_2020" else r["partner"]
            members_m[(r["product"], r["period"])].setdefault(r["reporter"], {})[key] = (kg, eur)
        elif r["set"] == "A":
            annual_eu[(r["product"], r["period"], r["flow"])][r["partner"]] = (kg, eur)
        elif r["set"] == "AS" and r["partner"] in ("EXT_EU27_2020", "CN"):
            key = "all" if r["partner"] == "EXT_EU27_2020" else "CN"
            annual_members[(r["product"], r["period"], r["flow"])].setdefault(r["reporter"], {})[key] = (kg, eur)

    # annual EU-27 imports by line (sums of months, as in the battery study), exports from the annual set
    agg = defaultdict(lambda: defaultdict(lambda: [0, 0]))
    count = defaultdict(int)
    for (line, month), parts in monthly.items():
        p = period_of(month)
        count[(line, p)] += 1
        for origin, (kg, eur) in parts.items():
            if origin == "EXT_EU27_2020" or (len(origin) == 2 and origin not in EU):
                agg[(line, p)][origin][0] += kg
                agg[(line, p)][origin][1] += eur
    line_rows, origin_rows = [], []
    for (line, p), parts in sorted(agg.items()):
        total = parts.get("EXT_EU27_2020", [0, 0])
        named = sorted(((o, v) for o, v in parts.items() if o != "EXT_EU27_2020" and o not in UNNAMED), key=lambda kv: -kv[1][0])
        china = parts.get("CN", [0, 0])
        top = [x for o, v in named[:3] for x in (o, v[0])]
        top += [""] * (6 - len(top))
        exp = annual_eu.get((line, p, "2"), {}).get("EXT_EU27_2020") if len(p) == 4 else None
        line_rows.append([line, p, count[(line, p)], total[0], total[1], china[0], china[1]] + top
                         + [exp[0] if exp else "", exp[1] if exp else ""])
        keep = [o for o, v in named if total[0] and v[0] >= 0.005 * total[0]]
        rest = [0, 0]
        for o, v in named:
            if o in keep:
                origin_rows.append([line, p, o, v[0], v[1]])
            else:
                rest[0] += v[0]
                rest[1] += v[1]
        origin_rows.append([line, p, "other named origins", rest[0], rest[1]])
        unnamed = [sum(parts.get(o, [0, 0])[i] for o in UNNAMED) for i in (0, 1)]
        if unnamed[0] or unnamed[1]:
            origin_rows.append([line, p, "confidential or unnamed", unnamed[0], unnamed[1]])
    write("eu_lines.csv", ("line", "period", "months", "kg", "eur", "china_kg", "china_eur", "origin_1", "origin_1_kg",
                           "origin_2", "origin_2_kg", "origin_3", "origin_3_kg", "export_kg", "export_eur"), line_rows)
    write("eu_origins.csv", ("line", "period", "origin", "kg", "eur"), origin_rows)

    mrows = []
    for (line, month), parts in sorted(monthly.items()):
        if line not in MONTHLY_LINES:
            continue
        total = parts.get("EXT_EU27_2020", (0, 0))
        mrows.append([line, month, "all", total[0], total[1]])
        for o in MONTHLY_ORIGINS:
            v = parts.get(o, (0, 0))
            mrows.append([line, month, o, v[0], v[1]])
    write("eu_monthly.csv", ("line", "month", "origin", "kg", "eur"), mrows)

    # member states: annual (imports and exports, from outside the EU; China), plus January-September 2026 from months
    irows = []
    for (line, year, flow), parts in sorted(annual_members.items()):
        for importer, v in sorted(parts.items()):
            a, c = v.get("all", (0, 0)), v.get("CN", (0, 0))
            if a[0] or a[1]:
                irows.append([line, year, importer, "import" if flow == "1" else "export", a[0], a[1], c[0] if flow == "1" else "", c[1] if flow == "1" else ""])
    y26 = defaultdict(lambda: [0, 0, 0, 0])
    for (line, month), parts in members_m.items():
        if month >= "2026-01":
            for importer, v in parts.items():
                a, c = v.get("all", (0, 0)), v.get("CN", (0, 0))
                acc = y26[(line, importer)]
                acc[0] += a[0]; acc[1] += a[1]; acc[2] += c[0]; acc[3] += c[1]
    for (line, importer), acc in sorted(y26.items()):
        if acc[0] or acc[1]:
            irows.append([line, "2026-01..09", importer, "import"] + acc)
    write("importers.csv", ("line", "period", "importer", "flow", "kg", "eur", "china_kg", "china_eur"), irows)

    smrows = []
    for (line, month), parts in sorted(members_m.items()):
        for importer, v in sorted(parts.items()):
            a, c = v.get("all", (0, 0)), v.get("CN", (0, 0))
            if a[0] or c[0]:
                smrows.append([line, month, importer, a[0], c[0]])
    write("importers_monthly.csv", ("line", "month", "importer", "kg", "china_kg"), smrows)

    # PRODCOM: EU-27 and every member state with a figure or a confidentiality flag
    prows = []
    for r in csv.DictReader(open(folder / "prodcom_long.csv", encoding="utf-8")):
        country = r["decl"]
        if country != "EU27_2020" and country not in EU:
            continue
        if not any(r[k] for k in ("PRODVAL", "PRODQNT", "PVALFLAG", "PQNTFLAG")):
            continue
        if r["PRODVAL"] in ("0", "0.0") and r["PRODQNT"] in ("0", "0.0") and not r["PVALFLAG"]:
            continue
        prows.append([r["product"], r["dataset"], PRODCOM_LABELS[r["product"]], r["year"], "EU27" if country == "EU27_2020" else country,
                      r["PRODQNT"], r["PQNTFLAG"], r["PQNTBASE"], r["PRODVAL"], r["PVALFLAG"], r["PVALBASE"],
                      r["EXPQNT"], r["IMPQNT"]])
    write("prodcom.csv", ("code", "dataset", "label", "year", "country", "quantity_kg", "quantity_flag", "quantity_base",
                          "value_eur", "value_flag", "value_base", "export_kg", "import_kg"), prows)

    # the battery study's accumulator tonnage and content factors, copied so that both pages use the same figures
    acc = [r for r in csv.DictReader(open(BATTERY / "customs_annual.csv", encoding="utf-8")) if r["line"] == "85076000"]
    practice = json.loads((BATTERY / "practice.json").read_text(encoding="utf-8"))
    content = {c["key"]: c for c in practice["content"]}
    embedded = {
        "note": "Copied on 13 December 2026 from battery-chain/data/customs_annual.csv (Eurostat Comext DS-045409, data stamp "
                "13 November 2026) and battery-chain/data/practice.json (sources named there). Read only.",
        "accumulators_85076000": {r["period"]: {"kg": int(r["kg"]), "china_kg": int(r["china_kg"])} for r in acc},
        "content": {k: content[k] for k in ("greet2023_nmc811", "greet2023_lfp", "id3_teardown", "greet2020_nmc811", "greet2020_lfp")},
    }
    (DATA / "embedded.json").write_text(json.dumps(embedded, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
    print("embedded.json")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("usage: python graphite-chain/pull_graphite_tables.py <folder with comext_long.csv and prodcom_long.csv>")
    main(sys.argv[1])
