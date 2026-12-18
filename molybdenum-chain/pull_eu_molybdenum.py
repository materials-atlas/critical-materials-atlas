"""Turn the Eurostat downloads behind the molybdenum note into the small tables in data/.

Reads files outside the repository, so the site build never runs it. Usage, from the repository root:

    python molybdenum-chain/pull_eu_molybdenum.py --cache <folder>

<folder> is the cache written by fetch_eu_molybdenum.py and fetch_comext_bulk_molybdenum.py:
  comext/a_eu_<cn8>.json, a_ms_imp_<cn8>.json, a_ms_exp_<cn8>.json   Comext DS-045409, annual, update of 16 Dec 2026
  comext_bulk/mo_YYYYMM.csv                                          Comext monthly bulk files, rows kept by prefix
  prodcom/DS-059358_<code>.json, DS-059367_<code>.json               PRODCOM sold production
Ferromolybdenum imports by origin and by member state are copied from the steel alloying metals study
(steel-alloys-chain/data/), so that the two notes print the same series (Comext update of 13 November 2026);
stainless-steel trade is read there by the builder. Writes CSV and JSON files in molybdenum-chain/data/ with
the columns importer, origin, kg, eur (no file has both a reporter and a partner column).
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
STEEL = HERE.parent / "steel-alloys-chain" / "data"
LINES = ["26131000", "26139000", "72027000", "28257000", "28417000", "81021000", "81029400", "81029500",
         "81029600", "81029700", "81029900"]
EU = ["AT", "BE", "BG", "CY", "CZ", "DE", "DK", "EE", "ES", "FI", "FR", "GR", "HR", "HU", "IE", "IT", "LT", "LU",
      "LV", "MT", "NL", "PL", "PT", "RO", "SE", "SI", "SK"]
MEMBER_NAMES = {"AT": "Austria", "BE": "Belgium", "BG": "Bulgaria", "HR": "Croatia", "CY": "Cyprus", "CZ": "Czechia",
                "DK": "Denmark", "EE": "Estonia", "FI": "Finland", "FR": "France", "DE": "Germany", "GR": "Greece",
                "HU": "Hungary", "IE": "Ireland", "IT": "Italy", "LV": "Latvia", "LT": "Lithuania", "LU": "Luxembourg",
                "MT": "Malta", "NL": "Netherlands", "PL": "Poland", "PT": "Portugal", "RO": "Romania", "SK": "Slovakia",
                "SI": "Slovenia", "ES": "Spain", "SE": "Sweden"}
SHORT = {"Korea, Republic of": "South Korea", "Iran, Islamic Republic of": "Iran", "Russian Federation": "Russia",
         "Venezuela, Bolivarian Republic of": "Venezuela", "Moldova, Republic of": "Moldova"}
UK_CODES = {"GB", "XU", "XI"}
# goods that carry molybdenum inside them (extra-EU trade, from the bulk files); stainless steel headings 7218 to
# 7223 are taken from the steel study instead
GOODS = {
    "high-speed steel": ["72249003", "72253030", "72254015", "72255020", "72262000", "72281020", "72281050", "72281090"],
    "stainless tubes and pipes": ["730411", "730422", "730424", "730441", "730449", "730611", "730621", "730640"],
    "nickel alloys": ["750220", "750512", "750522", "750620", "750712"],
    "supported catalysts n.e.s. and catalytic preparations": ["381519", "381590"],
    "slag, ash and residues containing metals n.e.s.": ["26209995"],
    "other alloy steel (excluding stainless, high-speed and electrical steel)": ["7224", "7225", "7226", "7227", "7228", "7229"],
}
EXCLUDE_FROM_ALLOY = ("722511", "722519", "722611", "722619")      # grain-oriented and other electrical steel
PRODCOM_CODES = ["07291925", "07291926", "20121973", "20135120", "24101275", "24453017"]


def origin_name(code, label):
    if code in ("EXT", "EXT_EU27_2020"):
        return "Extra-EU total"
    if code in UK_CODES:
        return "United Kingdom"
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


def write_csv(name, header, rows):
    with (DATA / name).open("w", encoding="utf-8", newline="\n") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(header)
        w.writerows(rows)
    print("wrote", name, len(rows), "rows")


def kg_of(v):
    return int(Decimal(str(v)) * 100)


def annual(cache):
    labels = {}
    eu, ms_imp, ms_exp = defaultdict(lambda: [0, 0]), defaultdict(lambda: [0, 0]), defaultdict(lambda: [0, 0])
    stamps = set()
    for code in LINES:
        if not (cache / "comext" / f"a_eu_{code}.json").exists():
            print("missing annual response for", code)
            continue
        cs, d = cells(cache / "comext" / f"a_eu_{code}.json")
        stamps.add(d["updated"])
        labels.update(d["dimension"]["partner"]["category"]["label"])
        for c, v in cs:
            p = c["partner"]
            if p in EU or (p.startswith(("EXT", "INT", "WORLD")) and p != "EXT_EU27_2020"):
                continue
            key = (code, c["time"], "imports" if c["flow"] == "1" else "exports", origin_name(p, labels.get(p, p)))
            eu[key][0 if c["indicators"] == "QUANTITY_IN_100KG" else 1] = kg_of(v) if c["indicators"] == "QUANTITY_IN_100KG" else int(v)
        path = cache / "comext" / f"a_ms_imp_{code}.json"
        if path.exists():
            cs, d = cells(path)
            stamps.add(d["updated"])
            lab = d["dimension"]["partner"]["category"]["label"]
            for c, v in cs:
                p = c["partner"]
                if c["reporter"] not in MEMBER_NAMES or p in EU or (p.startswith(("EXT", "INT", "WORLD")) and p != "EXT_EU27_2020"):
                    continue
                key = (code, c["time"], MEMBER_NAMES[c["reporter"]], origin_name(p, lab.get(p, p)))
                ms_imp[key][0 if c["indicators"] == "QUANTITY_IN_100KG" else 1] = kg_of(v) if c["indicators"] == "QUANTITY_IN_100KG" else int(v)
        path = cache / "comext" / f"a_ms_exp_{code}.json"
        if path.exists():
            cs, d = cells(path)
            for c, v in cs:
                if c["reporter"] not in MEMBER_NAMES:
                    continue
                key = (code, c["time"], MEMBER_NAMES[c["reporter"]])
                ms_exp[key][0 if c["indicators"] == "QUANTITY_IN_100KG" else 1] = kg_of(v) if c["indicators"] == "QUANTITY_IN_100KG" else int(v)
    # ferromolybdenum imports: the steel study's rows (same series, its update of 13 November 2026)
    steel_origin = [r for r in csv.DictReader((STEEL / "eu_imports_by_origin.csv").open(encoding="utf-8")) if r["cn8"] == "72027000"]
    steel_member = [r for r in csv.DictReader((STEEL / "eu_imports_by_member_state.csv").open(encoding="utf-8")) if r["cn8"] == "72027000"]
    for k in [k for k in eu if k[0] == "72027000" and k[2] == "imports"]:
        del eu[k]
    for r in steel_origin:
        eu[("72027000", r["year"], "imports", r["origin"])] = [int(r["kg"]), int(r["eur"])]
    for k in [k for k in ms_imp if k[0] == "72027000"]:
        del ms_imp[k]
    tot = defaultdict(lambda: [0, 0])
    for r in steel_member:
        ms_imp[("72027000", r["year"], r["importer"], r["origin"])] = [int(r["kg"]), int(r["eur"])]
        tot[("72027000", r["year"], r["importer"], "Extra-EU total")][0] += int(r["kg"])
        tot[("72027000", r["year"], r["importer"], "Extra-EU total")][1] += int(r["eur"])
    ms_imp.update(tot)
    write_csv("eu_trade_annual.csv", ["cn8", "year", "flow", "country", "kg", "eur"],
              [[*k, *v] for k, v in sorted(eu.items()) if v[0] or v[1]])
    write_csv("eu_imports_by_member_state.csv", ["cn8", "year", "importer", "origin", "kg", "eur"],
              [[*k, *v] for k, v in sorted(ms_imp.items()) if v[0] or v[1]])
    write_csv("eu_exports_by_member_state.csv", ["cn8", "year", "exporter", "kg", "eur"],
              [[*k, *v] for k, v in sorted(ms_exp.items()) if v[0] or v[1]])
    return labels, sorted(stamps)


def bulk(cache, labels):
    files = sorted((cache / "comext_bulk").glob("mo_*.csv"))
    monthly = defaultdict(lambda: [0, 0])
    processing = defaultdict(lambda: [0, 0])
    goods = defaultdict(lambda: [0, 0])
    months = []
    goods_codes = {c: g for g, cs in GOODS.items() for c in cs}
    for f in files:
        ym = f.stem[3:]
        months.append(ym)
        year = ym[:4]
        for r in csv.DictReader(f.open(encoding="utf-8")):
            rep, par, cn = r["REPORTER"], r["PARTNER"], r["PRODUCT_NC"]
            if rep not in EU or par in EU or not cn.isdigit():
                continue
            kg, eur = int(float(r["QUANTITY_KG"] or 0)), int(float(r["VALUE_EUR"] or 0))
            name = origin_name(par, labels.get(par, par))
            flow = "imports" if r["FLOW"] == "1" else "exports"
            if cn in LINES:
                if flow == "imports" and int(year) >= 2019 and ym <= "202609":
                    month = f"{ym[:4]}-{ym[4:]}"
                    for key in ((cn, month, "EU-27", name), (cn, month, "EU-27", "Extra-EU total"),
                                (cn, month, MEMBER_NAMES[rep], "Extra-EU total")):
                        monthly[key][0] += kg
                        monthly[key][1] += eur
                    if name == "China":
                        monthly[(cn, month, MEMBER_NAMES[rep], "China")][0] += kg
                        monthly[(cn, month, MEMBER_NAMES[rep], "China")][1] += eur
                if r["STAT_PROCEDURE"] in ("2", "3") and ym <= "202609":
                    proc = "inward processing" if r["STAT_PROCEDURE"] == "2" else "outward processing"
                    key = (cn, year, flow, proc, MEMBER_NAMES[rep], name)
                    processing[key][0] += kg
                    processing[key][1] += eur
            group = next((goods_codes[p] for p in (cn, cn[:6], cn[:4]) if p in goods_codes), None)
            if group and year in ("2024", "2025"):
                if group.startswith("other alloy") and (cn.startswith(EXCLUDE_FROM_ALLOY) or cn in GOODS["high-speed steel"]):
                    continue
                goods[(group, cn, year, flow)][0] += kg
                goods[(group, cn, year, flow)][1] += eur
    # EU-27 rows: origins with at least 1% of a line's mass over the window, and China, kept by name; the rest
    # summed as "Other origins". Member-state rows: the extra-EU total and China.
    window = defaultdict(int)
    for (cn, m, imp, o), v in monthly.items():
        if imp == "EU-27":
            window[(cn, o)] += v[0]
    keep = {(cn, o) for (cn, o), kg in window.items()
            if o in ("Extra-EU total", "China") or kg >= 0.01 * window[(cn, "Extra-EU total")]}
    trimmed = defaultdict(lambda: [0, 0])
    for (cn, m, imp, o), v in monthly.items():
        key = (cn, m, imp, o if imp != "EU-27" or (cn, o) in keep else "Other origins")
        trimmed[key][0] += v[0]
        trimmed[key][1] += v[1]
    write_csv("eu_monthly_imports.csv", ["cn8", "month", "importer", "origin", "kg", "eur"],
              [[*k, *v] for k, v in sorted(trimmed.items()) if v[0] or v[1]])
    write_csv("eu_processing_trade.csv", ["cn8", "year", "flow", "procedure", "member_state", "country", "kg", "eur"],
              [[*k, *v] for k, v in sorted(processing.items()) if v[0] or v[1]])
    write_csv("eu_goods_trade.csv", ["group", "cn8", "year", "flow", "kg", "eur"],
              [[*k, *v] for k, v in sorted(goods.items()) if v[0] or v[1]])
    return months


def prodcom(cache):
    out = {"note": "Eurostat PRODCOM sold production, EU-27 and every member state with a published figure; "
                   "'C' = confidential, ':R' = rounded by Eurostat to the base shown, ':E' = estimate. Quantities in kg "
                   "of product. DS-059358 (to 2024) and DS-059367 (2025).", "products": {}}
    for code in PRODCOM_CODES:
        entry = {"label": None, "years": {}}
        for ds in ("DS-059358", "DS-059367"):
            path = cache / "prodcom" / f"{ds}_{code}.json"
            if not path.exists():
                continue
            cs, d = cells(path)
            entry["label"] = d["dimension"]["product"]["category"]["label"][code]
            cell = defaultdict(dict)
            for c, v in cs:
                cell[(c["time"], c["reporter"])][c["indicators"]] = v
            for (year, rep), ind in cell.items():
                y = entry["years"].setdefault(year, {"eu27": None, "published": {}, "confidential": []})
                if rep == "EU27_2020":
                    y["eu27"] = {"kg": ind.get("PRODQNT"), "kg_flag": ind.get("PQNTFLAG"), "kg_base": ind.get("PQNTBASE"),
                                 "eur": ind.get("PRODVAL"), "eur_flag": ind.get("PVALFLAG")}
                elif rep in MEMBER_NAMES:
                    if ind.get("PQNTFLAG") == ":C":
                        y["confidential"].append(rep)
                    elif ind.get("PRODQNT"):
                        y["published"][rep] = {"kg": ind["PRODQNT"], "kg_flag": ind.get("PQNTFLAG"), "eur": ind.get("PRODVAL")}
        for y in entry["years"].values():
            y["confidential"].sort()
        entry["years"] = dict(sorted(entry["years"].items()))
        out["products"][code] = entry
    (DATA / "prodcom.json").write_text(json.dumps(out, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
    print("wrote prodcom.json")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--cache", required=True)
    args = ap.parse_args()
    cache = Path(args.cache).resolve()
    if HERE.parent in [cache, *cache.parents]:
        raise SystemExit("The cache folder must be outside the repository.")
    DATA.mkdir(exist_ok=True)
    labels, stamps = annual(cache)
    months = bulk(cache, labels)
    prodcom(cache)
    versions = {"comext_api_updated": stamps, "bulk_months": [months[0], months[-1]] if months else [],
                "bulk_month_count": len(months), "ferromolybdenum_imports": "steel-alloys-chain/data (Comext update of 13 November 2026)"}
    (DATA / "pull_versions.json").write_text(json.dumps(versions, indent=1) + "\n", encoding="utf-8", newline="\n")
    print(versions)


if __name__ == "__main__":
    main()
