"""Copy the steel study's European trade and production tables into data/ from a private source folder.

Reads files outside the repository, so the site build never runs it. Usage, from the repository root:

    python steel-alloys-chain/pull_europe_steel.py --private <folder>

<folder> holds the Eurostat downloads made for this study (Comext DS-045409 cells already parsed to
data/comext_annual.csv and data/comext_monthly.csv; raw responses for stainless steel in
downloads/comext/S_stainless_flow*.json; PRODCOM responses in downloads/prodcom/). The PRODCOM
tables for the other alloys are copied from the shared layer europe-own/data/steel-alloys-chain.json.
Writes small CSV and JSON files in steel-alloys-chain/data/ with the columns importer, origin, kg, eur.
"""
from __future__ import annotations

import argparse
import csv
import json
from collections import defaultdict
from decimal import Decimal
from pathlib import Path

HERE = Path(__file__).resolve().parent
DATA = HERE / "data"
SHARED = HERE.parent / "europe-own" / "data" / "steel-alloys-chain.json"
GROUPS = {
    "ferrochromium_hc": ["72024110", "72024190"], "ferrochromium_lc": ["72024910", "72024950", "72024990"],
    "ferronickel": ["72026000"], "ferromanganese": ["72021120", "72021180", "72021900"],
    "silicomanganese": ["72023000"], "ferrosilicon": ["72022100", "72022910", "72022990"],
    "ferrovanadium": ["72029200"], "ferroniobium": ["72029300"], "ferromolybdenum": ["72027000"],
    "chromium_ore": ["26100000"], "manganese_ore": ["26020000"],
}
MEMBER_NAMES = {"AT": "Austria", "BE": "Belgium", "BG": "Bulgaria", "HR": "Croatia", "CY": "Cyprus", "CZ": "Czechia",
                "DK": "Denmark", "EE": "Estonia", "FI": "Finland", "FR": "France", "DE": "Germany", "GR": "Greece",
                "HU": "Hungary", "IE": "Ireland", "IT": "Italy", "LV": "Latvia", "LT": "Lithuania", "LU": "Luxembourg",
                "MT": "Malta", "NL": "Netherlands", "PL": "Poland", "PT": "Portugal", "RO": "Romania", "SK": "Slovakia",
                "SI": "Slovenia", "ES": "Spain", "SE": "Sweden", "EU27_2020": "EU-27", "NO": "Norway", "IS": "Iceland"}
SHORT = {"Korea, Republic of": "South Korea", "Iran, Islamic Republic of": "Iran", "Russian Federation": "Russia",
         "Venezuela, Bolivarian Republic of": "Venezuela", "Viet Nam": "Viet Nam", "Côte d’Ivoire": "Côte d'Ivoire",
         "Taiwan": "Taiwan", "United States": "United States", "Moldova, Republic of": "Moldova"}
CODE2GROUP = {c: g for g, cs in GROUPS.items() for c in cs}
FOCUS = {"Russia", "Indonesia", "Norway", "Iceland", "South Africa", "Zimbabwe", "Extra-EU total"}


def origin_name(code, label):
    if code == "EXT":
        return "Extra-EU total"
    if label.startswith("Countries and territories not specified for commercial or military reasons"):
        return "Not specified (commercial or military reasons)"
    if label.startswith("Countries and territories not specified"):
        return "Not specified"
    base = label.split(" (")[0].strip()
    return SHORT.get(base, base)


def write_csv(name, header, rows):
    with (DATA / name).open("w", encoding="utf-8", newline="\n") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(header)
        w.writerows(rows)
    print("wrote", name, len(rows), "rows")


def trade(private):
    annual = list(csv.DictReader((private / "data" / "comext_annual.csv").open(encoding="utf-8")))
    by_origin, by_member = [], []
    for r in annual:
        o = origin_name(r["origin"], r["origin_name"])
        kg, eur = int(r["kg"]), int(r["eur"])
        if r["importer"] == "EU27_2020":
            by_origin.append([r["cn8"], r["period"], o, kg, eur])
        elif r["origin"] != "EXT" and int(r["period"]) >= 2021 and (kg or eur):
            by_member.append([r["cn8"], r["period"], MEMBER_NAMES[r["importer"]], o, kg, eur])
    write_csv("eu_imports_by_origin.csv", ["cn8", "year", "origin", "kg", "eur"], sorted(by_origin))
    write_csv("eu_imports_by_member_state.csv", ["cn8", "year", "importer", "origin", "kg", "eur"], sorted(by_member))
    monthly = defaultdict(lambda: [0, 0])
    for r in csv.DictReader((private / "data" / "comext_monthly.csv").open(encoding="utf-8")):
        o = origin_name(r["origin"], r["origin_name"])
        key = (CODE2GROUP[r["cn8"]], r["period"], MEMBER_NAMES[r["importer"]], o)
        monthly[key][0] += int(r["kg"])
        monthly[key][1] += int(r["eur"])
    # EU-27 rows: origins with at least 1% of the product's mass over the window, the rest summed as
    # "Other origins"; member-state rows only for the origins the episodes follow.
    window = defaultdict(int)
    for (g, m, imp, o), v in monthly.items():
        if imp == "EU-27":
            window[(g, o)] += v[0]
    kept = {(g, o) for (g, o), kg in window.items() if o == "Extra-EU total" or kg >= 0.01 * window[(g, "Extra-EU total")]}
    lumped = defaultdict(lambda: [0, 0])
    for (g, m, imp, o), v in monthly.items():
        if imp == "EU-27" and (g, o) not in kept:
            lumped[(g, m, imp, "Other origins")][0] += v[0]
            lumped[(g, m, imp, "Other origins")][1] += v[1]
    rows = [[*k, v[0], v[1]] for k, v in sorted(list(monthly.items()) + list(lumped.items()))
            if (v[0] or v[1]) and ((k[2] == "EU-27" and (k[0], k[3]) in kept) or k[3] == "Other origins"
                                    or (k[2] != "EU-27" and k[3] in FOCUS and k[3] != "Extra-EU total"))]
    write_csv("eu_imports_monthly.csv", ["product", "month", "importer", "origin", "kg", "eur"], rows)


def cells(path):
    d = json.loads(path.read_text(encoding="utf-8"))
    sizes, ids = d["size"], d["id"]
    dims = [{i: c for c, i in d["dimension"][k]["category"]["index"].items()} for k in ids]
    out = []
    for pos, val in d["value"].items():
        idx, coords = int(pos), []
        for size, lab in reversed(list(zip(sizes, dims))):
            idx, off = divmod(idx, size)
            coords.append(lab[off])
        out.append((dict(zip(ids, reversed(coords))), val))
    return out, d


def stainless(private):
    rows = defaultdict(lambda: [0, 0])
    for flow in ("1", "2"):
        cs, d = cells(private / "downloads" / "comext" / f"S_stainless_flow{flow}.json")
        labels = d["dimension"]["partner"]["category"]["label"]
        for c, v in cs:
            key = (c["product"], c["time"], "imports" if flow == "1" else "exports",
                   origin_name("EXT" if c["partner"] == "EXT_EU27_2020" else c["partner"], labels[c["partner"]]))
            if c["indicators"] == "QUANTITY_IN_100KG":
                rows[key][0] = int(Decimal(str(v)) * 100)
            else:
                rows[key][1] = int(v)
    write_csv("eu_stainless_trade.csv", ["hs4", "year", "flow", "origin", "kg", "eur"], [[*k, *v] for k, v in sorted(rows.items())])


def prodcom(private):
    shared = json.loads(SHARED.read_text(encoding="utf-8"))
    out = {"note": "Eurostat PRODCOM sold production. Copied from europe-own/data/steel-alloys-chain.json except "
                   "the ferro-silicon codes, fetched for this study. Flags are Eurostat's: C confidential, E estimate, "
                   "R rounded with the rounding base given.",
           "sources": shared["sources"]["production"], "products": {}}
    for p in shared["products"]:
        for pr in p["production"]:
            if pr["years"]:
                out["products"].setdefault(pr["code"], {"label": pr["label"], "key": p["key"], "years": {}})["years"].update(pr["years"])
    for path in sorted((private / "downloads" / "prodcom").glob("DS-*_2410123*.json")):
        cs, d = cells(path)
        label = next(iter(d["dimension"]["product"]["category"]["label"].values()))
        code = next(iter(d["dimension"]["product"]["category"]["label"]))
        rec = out["products"].setdefault(code, {"label": label, "key": "ferrosilicon", "years": {}, "dataset_updated": d.get("updated")})
        grid = defaultdict(dict)
        for c, v in cs:
            grid[(c["reporter"], c["time"])][c["indicators"]] = v
        for (rep, year), ind in grid.items():
            y = rec["years"].setdefault(year, {"eu27": None, "members_published": [], "members_confidential": []})
            q, flag = ind.get("PRODQNT"), ind.get("PQNTFLAG")
            if rep == "EU27_2020":
                y["eu27"] = {"quantity": q, "quantity_flag": flag, "quantity_rounding_base": ind.get("PQNTBASE"),
                             "value_eur": ind.get("PRODVAL"), "value_flag": ind.get("PVALFLAG")}
            elif rep in MEMBER_NAMES and rep != "EU27_2020":
                if flag == ":C":
                    y["members_confidential"].append(rep)
                elif q:
                    y["members_published"].append({"country": rep, "name": MEMBER_NAMES[rep], "quantity": q,
                                                   "value_eur": ind.get("PRODVAL"), "value_flag": ind.get("PVALFLAG")})
    (DATA / "prodcom.json").write_text(json.dumps(out, indent=1, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")
    print("wrote prodcom.json", len(out["products"]), "codes")


def exports():
    shared = json.loads(SHARED.read_text(encoding="utf-8"))
    rows = []
    for p in shared["products"]:
        for year, v in p["exports"]["years"].items():
            rows.append([p["key"], year, v.get("kg"), v.get("eur")])
    write_csv("eu_exports.csv", ["product", "year", "kg", "eur"], sorted(rows))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--private", required=True, type=Path)
    a = ap.parse_args()
    DATA.mkdir(exist_ok=True)
    trade(a.private)
    stainless(a.private)
    prodcom(a.private)
    exports()
