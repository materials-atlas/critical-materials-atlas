"""Make the small tables in `antimony-chain/data/` from the Eurostat responses downloaded by
`fetch_antimony_comext.py`.

Reads files outside the repository, so the site build never calls it. No network. Run by hand from the
repository root:

    python antimony-chain/pull_antimony_tables.py --cache DIR

Writes, in `data/`:
* `eu_trade.json`   for each customs line: EU-27 imports from outside the EU and exports to outside the EU
                    by year (2019 to 2025 from the annual series; 2026 from January to the last month of the
                    monthly series), imports by declared origin, and each member state's imports from
                    outside the EU (and, for oxides and unwrought metal, its exports to outside the EU);
* `eu_monthly.csv`  EU-27 imports from outside the EU by month and declared origin, every line
                    (columns cn8, month, origin, kg, eur);
* `members_monthly.csv`  each member state's imports from outside the EU by month and declared origin,
                    unwrought metal and oxides, January 2023 to the last month (cn8, month, importer,
                    origin, kg, eur);
* `prodcom.json`    PRODCOM sold production of antimony oxides, unwrought antimony and antimony ore,
                    EU-27 and member states, with Eurostat's flags.
"""
from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
DATA = HERE / "data"
EU = "AT BE BG CY CZ DE DK EE ES FI FR GR HR HU IE IT LT LU LV MT NL PL PT RO SE SI SK".split()
NOT_ORIGINS = {"EXT_EA", "EXT_EA21", "EXT_EU", "EXT_EU27_2020", "EXT_EU28", "EU27_2020_INTRA", "INT_EU27_2020",
               "WORLD", "EA", "EU", "EU27_2020", "EU28", "EUROZONE"}
LINES = {
    "26171000": "Antimony ores and concentrates",
    "28258000": "Antimony oxides",
    "81101000": "Unwrought antimony; antimony powders",
    "81102000": "Antimony waste and scrap",
    "81109000": "Articles of antimony, n.e.s.",
    "28309011": "Sulphides of calcium, of antimony or of iron",
    "26209100": "Slag, ash and residues, containing antimony, beryllium, cadmium, chromium or their mixtures",
    "78019100": "Unwrought lead, containing by weight antimony as the principal other element",
}
MEMBER_MONTHLY = ("81101000", "28258000")
YEARS = [str(y) for y in range(2019, 2026)]
PRODCOM = [("DS-059358", "20121975", "Antimony oxides"), ("DS-059367", "20121307", "Antimony oxides"),
           ("DS-059358", "24453045", "Unwrought antimony; powders"), ("DS-059367", "24453045", "Unwrought antimony; powders"),
           ("DS-059358", "07291945", "Antimony ores and concentrates"), ("DS-059367", "07290945", "Antimony ores and concentrates")]


def cells(path):
    """Yield (dimension values, value) from a JSON-stat response."""
    d = json.loads(path.read_text(encoding="utf-8"))
    ids, size = d["id"], d["size"]
    inverse = [{v: k for k, v in d["dimension"][i]["category"]["index"].items()} for i in ids]
    for key, value in d["value"].items():
        k, coords = int(key), []
        for s in reversed(size):
            coords.append(k % s)
            k //= s
        coords.reverse()
        yield {ids[j]: inverse[j][coords[j]] for j in range(len(ids))}, value


def updated(path):
    return json.loads(path.read_text(encoding="utf-8")).get("updated")


def is_origin(partner):
    return partner not in NOT_ORIGINS and partner not in EU and not partner.startswith(("EXT", "INT"))


def collect(path, out, time_key=lambda t: t):
    """Add a response into {(reporter, partner, flow, period): {"kg", "eur"}}."""
    for dims, value in cells(path):
        row = out.setdefault((dims["reporter"], dims["partner"], dims.get("flow", "1"), time_key(dims["time"])), {"kg": 0.0, "eur": 0.0})
        if dims["indicators"] == "QUANTITY_IN_100KG":
            row["kg"] += value * 100
        elif dims["indicators"] == "VALUE_IN_EUROS":
            row["eur"] += value


def rounded(row):
    return {"kg": round(row["kg"]), "eur": round(row["eur"])}


def line_tables(cache, code, last):
    annual, monthly = {}, {}
    collect(cache / f"{code}_annual_eu.json", annual)
    members = {}
    collect(cache / f"{code}_annual_members.json", members)
    files = sorted(cache.glob(f"{code}_monthly_eu_*.json"))
    for f in files:
        collect(f, monthly, lambda t: t.replace("-", ""))
    stamp = updated(cache / f"{code}_annual_eu.json")
    months = sorted({m for (_, _, _, m) in monthly})
    months = [m for m in months if m <= last]
    partial = [m for m in months if m.startswith(last[:4])]

    def eu_year(flow, year):
        if year in YEARS:
            tot = annual.get(("EU27_2020", "EXT_EU27_2020", flow, year), {"kg": 0.0, "eur": 0.0})
            origins = {p: v for (r, p, f, t), v in annual.items() if f == flow and t == year and is_origin(p) and (v["kg"] or v["eur"])}
        else:
            tot = {"kg": 0.0, "eur": 0.0}
            origins = {}
            for (r, p, f, m), v in monthly.items():
                if f != flow or m not in partial:
                    continue
                if p == "EXT_EU27_2020":
                    tot["kg"] += v["kg"]
                    tot["eur"] += v["eur"]
                elif is_origin(p) and (v["kg"] or v["eur"]):
                    o = origins.setdefault(p, {"kg": 0.0, "eur": 0.0})
                    o["kg"] += v["kg"]
                    o["eur"] += v["eur"]
        return tot, origins

    years_all = YEARS + ([last[:4]] if partial else [])
    imports, exports = {}, {}
    for year in years_all:
        tot, origins = eu_year("1", year)
        # Eurostat's extra-EU total and the sum of the named origins can differ slightly (2020 and 2021: 0.05%)
        if origins and abs(sum(v["kg"] for v in origins.values()) - tot["kg"]) > max(101, 0.002 * tot["kg"]):
            raise SystemExit(f"{code} {year}: the declared origins do not add to the extra-EU total")
        imports[year] = {**rounded(tot), "months": 12 if year in YEARS else len(partial),
                         "origins": {p: rounded(v) for p, v in sorted(origins.items(), key=lambda x: -x[1]["kg"])}}
        if year in YEARS:
            etot, edest = eu_year("2", year)
            exports[year] = {**rounded(etot), "destinations": {p: rounded(v) for p, v in sorted(edest.items(), key=lambda x: -x[1]["kg"])[:8]}}
    by_member = {}
    for (r, p, f, t), v in members.items():
        if r not in EU or not (v["kg"] or v["eur"]):
            continue
        if f == "1" and not is_origin(p):
            continue
        if f == "2" and p != "EXT_EU27_2020":
            continue
        rec = by_member.setdefault(r, {}).setdefault(t, {"imports": {"kg": 0.0, "eur": 0.0, "origins": {}}, "exports": {"kg": 0.0, "eur": 0.0}})
        if f == "1":
            rec["imports"]["kg"] += v["kg"]
            rec["imports"]["eur"] += v["eur"]
            rec["imports"]["origins"][p] = rec["imports"]["origins"].get(p, 0.0) + v["kg"]
        else:
            rec["exports"]["kg"] += v["kg"]
            rec["exports"]["eur"] += v["eur"]
    for r, years in by_member.items():
        for t, rec in years.items():
            rec["imports"] = {"kg": round(rec["imports"]["kg"]), "eur": round(rec["imports"]["eur"]),
                              "origins": {p: round(k) for p, k in sorted(rec["imports"]["origins"].items(), key=lambda x: -x[1]) if round(k)}}
            rec["exports"] = rounded(rec["exports"])
    rows = []
    for (r, p, f, m), v in sorted(monthly.items(), key=lambda x: (x[0][3], x[0][1])):
        if m <= last and is_origin(p) and (v["kg"] or v["eur"]):
            rows.append((code, f"{m[:4]}-{m[4:]}", p, round(v["kg"]), round(v["eur"])))
    totals = {m: rounded(v) for (r, p, f, m), v in monthly.items() if p == "EXT_EU27_2020" and m <= last}
    return {"text": LINES[code], "updated": stamp, "imports": imports, "exports": exports, "members": by_member,
            "monthly_totals": dict(sorted(totals.items()))}, rows


def member_monthly(cache, code, last):
    data = {}
    for f in sorted(cache.glob(f"{code}_monthly_members_*.json")):
        collect(f, data, lambda t: t.replace("-", ""))
    return [(code, f"{m[:4]}-{m[4:]}", r, p, round(v["kg"]), round(v["eur"]))
            for (r, p, fl, m), v in sorted(data.items(), key=lambda x: (x[0][3], x[0][0], x[0][1]))
            if m <= last and r in EU and is_origin(p) and (v["kg"] or v["eur"])]


def prodcom(cache):
    out = []
    for dataset, code, label in PRODCOM:
        path = cache / f"{dataset}_{code}.json"
        table = {}
        for dims, value in cells(path):
            table.setdefault((dims["reporter"], dims["time"]), {})[dims["indicators"]] = value
        years = {}
        for (rep, year), cell in sorted(table.items()):
            if rep not in EU and rep != "EU27_2020":
                continue
            entry = {"quantity": cell.get("PRODQNT"), "quantity_flag": cell.get("PQNTFLAG"), "quantity_base": cell.get("PQNTBASE"),
                     "unit": cell.get("QNTUNIT"), "value_eur": cell.get("PRODVAL"), "value_flag": cell.get("PVALFLAG"),
                     "value_base": cell.get("PVALBASE"), "exports_qnt": cell.get("EXPQNT"), "imports_qnt": cell.get("IMPQNT")}
            if all(v in (None, "") for k, v in entry.items() if k not in ("unit",)):
                continue
            years.setdefault(year, {})[rep] = entry
        out.append({"dataset": dataset, "code": code, "label": label, "updated": updated(path), "years": years})
    return out


def write(name, obj):
    (DATA / name).write_text(json.dumps(obj, indent=1, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--cache", required=True)
    parser.add_argument("--last", default="202609")
    args = parser.parse_args()
    cache = Path(args.cache).resolve()
    DATA.mkdir(exist_ok=True)
    lines, monthly_rows = {}, []
    for code in LINES:
        lines[code], rows = line_tables(cache, code, args.last)
        monthly_rows += rows
    write("eu_trade.json", {"source": "Eurostat Comext DS-045409 (annual and monthly)", "unit": "kg net mass; EUR statistical value",
                            "importer": "EU-27 as one market: imports from outside the EU; trade between member states left out",
                            "origin": "declared origin of the good, not of its inputs", "last_month": args.last,
                            "note_2026": "2026 is January to the last month only", "lines": lines})
    with (DATA / "eu_monthly.csv").open("w", encoding="utf-8", newline="") as handle:
        w = csv.writer(handle, lineterminator="\n")
        w.writerow(("cn8", "month", "origin", "kg", "eur"))
        w.writerows(monthly_rows)
    rows = []
    for code in MEMBER_MONTHLY:
        rows += member_monthly(cache, code, args.last)
    with (DATA / "members_monthly.csv").open("w", encoding="utf-8", newline="") as handle:
        w = csv.writer(handle, lineterminator="\n")
        w.writerow(("cn8", "month", "importer", "origin", "kg", "eur"))
        w.writerows(rows)
    write("prodcom.json", {"source": "Eurostat PRODCOM DS-059358 (to 2024) and DS-059367 (2025), sold production",
                           "flags": "Eurostat's own: C confidential; E estimate; R rounded, the figure lies within one rounding base of the value printed",
                           "products": prodcom(cache)})
    print("wrote eu_trade.json,", len(monthly_rows), "monthly rows,", len(rows), "member-state monthly rows, prodcom.json")


if __name__ == "__main__":
    main()
