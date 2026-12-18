"""Turn the Eurostat downloads of the vanadium study into the small tables in data/.

Reads the JSON files written by fetch_comext_vanadium.py in <private>/downloads/comext/ and <private>/downloads/prodcom/
(kept outside the repository) and writes, in data/:

  eu_imports_by_origin.csv        EU-27 imports from outside the EU, by CN8 line, year and declared origin (kg, eur)
  eu_imports_by_member_state.csv  the same by importing member state, with the member state's intra-EU total
  eu_exports_by_destination.csv   EU-27 exports to outside the EU, by CN8 line, year and destination
  eu_imports_monthly.csv          monthly EU-27 and member-state imports of the oxide and ferrovanadium lines
  eu_goods_imports.csv            EU-27 imports from outside the EU of goods that carry vanadium, by origin
  prodcom.json                    sold production of the vanadium PRODCOM codes, with Eurostat's flags
  comext_vintage.json             the Eurostat update stamp of every file used

The site build never runs this file (its name starts with pull_). Usage, from the repository root:

    python vanadium-chain/pull_vanadium_tables.py --private <folder>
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
MEMBERS = {"AT": "Austria", "BE": "Belgium", "BG": "Bulgaria", "HR": "Croatia", "CY": "Cyprus", "CZ": "Czechia",
           "DK": "Denmark", "EE": "Estonia", "FI": "Finland", "FR": "France", "DE": "Germany", "GR": "Greece",
           "HU": "Hungary", "IE": "Ireland", "IT": "Italy", "LV": "Latvia", "LT": "Lithuania", "LU": "Luxembourg",
           "MT": "Malta", "NL": "Netherlands", "PL": "Poland", "PT": "Portugal", "RO": "Romania", "SK": "Slovakia",
           "SI": "Slovenia", "ES": "Spain", "SE": "Sweden", "EU27_2020": "EU-27"}
SHORT = {"Korea, Republic of": "South Korea", "Iran, Islamic Republic of": "Iran", "Russian Federation": "Russia",
         "Venezuela, Bolivarian Republic of": "Venezuela", "Moldova, Republic of": "Moldova", "Côte d’Ivoire": "Côte d'Ivoire"}
SKIP = {"EXT_EA", "EXT_EA21", "INT_EA", "INT_EA21", "EXT_EU", "INT_EU", "WORLD"}
MONTHLY_FOCUS = {"Russia", "China", "South Africa", "Brazil", "South Korea", "Türkiye", "United Kingdom", "Extra-EU total"}


def origin_name(code, label):
    if code == "EXT_EU27_2020":
        return "Extra-EU total"
    if code == "INT_EU27_2020":
        return "Intra-EU total"
    if label.startswith("Countries and territories not specified for commercial or military reasons"):
        return "Not specified (commercial or military reasons)"
    if label.startswith("Countries and territories not specified"):
        return "Not specified"
    base = label.split(" (")[0].strip()
    return SHORT.get(base, base)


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


def grid(path):
    """{(reporter, partner_name, period): [kg, eur]} for one Comext file."""
    cs, d = cells(path)
    labels = d["dimension"]["partner"]["category"]["label"]
    g = defaultdict(lambda: [0, 0])
    for c, v in cs:
        if c["partner"] in SKIP or c["partner"] in MEMBERS or v is None:
            continue
        key = (c["reporter"], origin_name(c["partner"], labels[c["partner"]]), c["time"])
        if c["indicators"] == "QUANTITY_IN_100KG":
            g[key][0] = int(Decimal(str(v)) * 100)
        else:
            g[key][1] = int(round(v))
    return g, d.get("updated")


def write_csv(name, header, rows):
    with (DATA / name).open("w", encoding="utf-8", newline="\n") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(header)
        w.writerows(rows)
    print("wrote", name, len(rows), "rows")


def annual(private, vintage):
    by_origin, by_member, exports = [], [], []
    for path in sorted((private / "downloads" / "comext").glob("A_*_f*.json")):
        _, cn8, flow = path.stem.split("_")
        g, upd = grid(path)
        vintage[path.name] = upd
        for (rep, o, year), (kg, eur) in sorted(g.items()):
            if not (kg or eur):
                continue
            if flow == "f1" and rep == "EU27_2020" and o != "Intra-EU total":
                by_origin.append([cn8, year, o, kg, eur])
            elif flow == "f1" and rep != "EU27_2020":
                by_member.append([cn8, year, MEMBERS[rep], o, kg, eur])
            elif flow == "f2" and rep == "EU27_2020" and o != "Intra-EU total":
                exports.append([cn8, year, o, kg, eur])
    write_csv("eu_imports_by_origin.csv", ["cn8", "year", "origin", "kg", "eur"], by_origin)
    write_csv("eu_imports_by_member_state.csv", ["cn8", "year", "importer", "origin", "kg", "eur"], by_member)
    write_csv("eu_exports_by_destination.csv", ["cn8", "year", "destination", "kg", "eur"], exports)


def monthly(private, vintage):
    rows = defaultdict(lambda: [0, 0])
    for path in sorted((private / "downloads" / "comext").glob("M_*_f1_*.json")):
        cn8 = path.stem.split("_")[1]
        g, upd = grid(path)
        vintage[path.name] = upd
        for (rep, o, month), v in g.items():
            if o in MONTHLY_FOCUS and (rep == "EU27_2020" or rep in ("CZ", "AT", "NL", "DE")):
                rows[(cn8, month, MEMBERS[rep], o)] = v
    out = [[*k, v[0], v[1]] for k, v in sorted(rows.items()) if v[0] or v[1]]
    if out:
        write_csv("eu_imports_monthly.csv", ["cn8", "month", "importer", "origin", "kg", "eur"], out)


def goods(private, vintage):
    out = []
    for path in sorted((private / "downloads" / "comext").glob("G_*_f1.json")):
        code = path.stem.split("_")[1]
        g, upd = grid(path)
        vintage[path.name] = upd
        by_year = defaultdict(dict)
        for (rep, o, year), v in g.items():
            if rep == "EU27_2020" and o != "Intra-EU total":
                by_year[year][o] = v
        for year, origins in sorted(by_year.items()):
            total = origins.get("Extra-EU total", [0, 0])
            other = [0, 0]
            for o, (kg, eur) in sorted(origins.items()):
                if o == "Extra-EU total" or o in ("China", "Russia") or kg >= 0.02 * max(total[0], 1):
                    if kg or eur:
                        out.append([code, year, o, kg, eur])
                else:
                    other[0] += kg
                    other[1] += eur
            if other[0] or other[1]:
                out.append([code, year, "Other origins", other[0], other[1]])
    if out:
        write_csv("eu_goods_imports.csv", ["code", "year", "origin", "kg", "eur"], out)


def prodcom(private, vintage):
    out = {"note": "Eurostat PRODCOM sold production, EU-27 and member states. Flags are Eurostat's: C confidential, "
                   "E estimate, R rounded with the rounding base given.", "products": {}}
    for path in sorted((private / "downloads" / "prodcom").glob("DS-*.json")):
        cs, d = cells(path)
        if not d["dimension"]["product"]["category"].get("label") or not d.get("value"):
            continue
        vintage[path.name] = d.get("updated")
        code = next(iter(d["dimension"]["product"]["category"]["label"]))
        label = d["dimension"]["product"]["category"]["label"][code]
        rec = out["products"].setdefault(code, {"label": label, "years": {}})
        g = defaultdict(dict)
        for c, v in cs:
            g[(c["reporter"] if "reporter" in c else c.get("decl"), c["time"])][c["indicators"]] = v
        for (rep, year), ind in sorted(g.items()):
            y = rec["years"].setdefault(year, {"eu27": None, "members_published": [], "members_confidential": []})
            q, flag = ind.get("PRODQNT"), ind.get("PQNTFLAG")
            if rep == "EU27_2020":
                y["eu27"] = {"quantity": q, "quantity_flag": flag, "quantity_rounding_base": ind.get("PQNTBASE"),
                             "unit": ind.get("QNTUNIT"), "value_eur": ind.get("PRODVAL"), "value_flag": ind.get("PVALFLAG")}
            elif rep in MEMBERS:
                if flag == ":C":
                    y["members_confidential"].append(rep)
                elif q:
                    y["members_published"].append({"country": rep, "name": MEMBERS[rep], "quantity": q, "value_eur": ind.get("PRODVAL")})
    (DATA / "prodcom.json").write_text(json.dumps(out, indent=1, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")
    print("wrote prodcom.json", len(out["products"]), "codes")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--private", required=True, type=Path)
    a = ap.parse_args()
    DATA.mkdir(exist_ok=True)
    vintage = {}
    annual(a.private, vintage)
    monthly(a.private, vintage)
    goods(a.private, vintage)
    if (a.private / "downloads" / "prodcom").exists():
        prodcom(a.private, vintage)
    (DATA / "comext_vintage.json").write_text(json.dumps(dict(sorted(vintage.items())), indent=1) + "\n", encoding="utf-8", newline="\n")
