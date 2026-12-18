"""Turn the saved Eurostat files into the small tables in data/.

Reads files kept OUTSIDE the repository (written by fetch_comext_bulk_zinc.py and fetch_prodcom_zinc.py), so the
site build never runs it. Usage, from the repository root:

    python zinc-chain/pull_eu_zinc.py RAW_FOLDER

RAW_FOLDER holds bulk/zinc_YYYYMM.csv (rows of Comext's monthly bulk files for the study's lines) and
eurostat/prodcom/*.json. Writes CSV files to zinc-chain/data/ (mass in kilograms, value in euros):

  eu_imports_annual.csv        EU-27 imports from outside the EU by year, CN8 line and declared origin
  eu_exports_annual.csv        EU-27 exports to outside the EU by year, CN8 line and destination
  eu_imports_by_importer.csv   imports from outside the EU by importing member state, line group and origin
                               (the ten largest origins of each group kept, the rest summed as 'other')
  eu_exports_by_exporter.csv   exports to outside the EU by exporting member state and line group
  eu_intra_arrivals.csv        arrivals from other member states, by importing member state and member state of
                               dispatch, for concentrate and zinc metal
  eu_imports_procedure.csv     imports from outside the EU by member state, line group and statistical procedure
                               (1 normal, 2 inward processing, 3 outward processing)
  eu_monthly_by_origin.csv     monthly EU-27 imports by origin, for concentrate, zinc metal and alloys
  eu_monthly_by_importer.csv   monthly imports from outside the EU by importing member state, same groups
  eu_goods_annual.csv          zinc-bearing goods: imports from outside the EU and from China, by CN8 line
                               (cars and primary cells summed to their six-digit heading), with supplementary units
  prodcom.csv                  PRODCOM sold production (2019 to 2025) and total production (2025), every reporting
                               country, with Eurostat's flags
  pull_versions.json           the date of each source file

Classification of partners: a partner is inside the EU when its code is one of the 27 member states; every other
partner code (the United Kingdom in 2019 included, which the bulk files of 2019 mark as intra-EU trade) is outside.
Rows reported by the United Kingdom (2019 and January 2020) are dropped: it is not one of the 27.
"""
from __future__ import annotations

from collections import defaultdict
import csv
import json
from pathlib import Path
import re
import sys

DATA = Path(__file__).resolve().parent / "data"
EU = {"AT", "BE", "BG", "CY", "CZ", "DE", "DK", "EE", "ES", "FI", "FR", "GR", "HR", "HU", "IE", "IT", "LT", "LU",
      "LV", "MT", "NL", "PL", "PT", "RO", "SE", "SI", "SK"}
GROUP = {"26080000": "concentrate", "79011100": "metal", "79011210": "metal", "79011230": "metal", "79011290": "metal",
         "79012000": "alloys", "79020000": "scrap", "79031000": "dust", "79039000": "powder", "28170000": "oxide",
         "26201100": "hard_zinc_spelter", "26201900": "zinc_ash_residues", "79040000": "bars_wire",
         "79050000": "sheet_foil", "79070000": "articles"}
MONTHLY = ("concentrate", "metal", "alloys")
INTRA = ("concentrate", "metal", "alloys")
GOODS_PREFIX = {"850610": "850610", "850660": "850660", "870380": "870380", "8703": "8703"}


def goods_key(code):
    if code.startswith("870380"):
        return "870380"
    for p in ("850610", "850660", "8703"):
        if code.startswith(p):
            return p
    return code


def add(table, key, kg, eur, units=0):
    rec = table[key]
    rec[0] += kg
    rec[1] += eur
    rec[2] += units


def num(x):
    """Kilograms and units as whole numbers; euros to the cent (the bulk files carry cents)."""
    if isinstance(x, float):
        return int(round(x)) if abs(x - round(x)) < 1e-9 or abs(x) >= 1000 else round(x, 2)
    return x


def write(name, header, rows):
    rows = [[num(c) for c in r] for r in rows]
    DATA.mkdir(exist_ok=True)
    with open(DATA / name, "w", encoding="utf-8", newline="\n") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(header)
        w.writerows(rows)
    print(f"wrote data/{name}: {len(rows)} rows")


def bulk(folder):
    imp, exp = defaultdict(lambda: [0, 0, 0]), defaultdict(lambda: [0, 0, 0])
    by_imp, by_exp = defaultdict(lambda: [0, 0, 0]), defaultdict(lambda: [0, 0, 0])
    intra, proc = defaultdict(lambda: [0, 0, 0]), defaultdict(lambda: [0, 0, 0])
    mon_o, mon_i = defaultdict(lambda: [0, 0, 0]), defaultdict(lambda: [0, 0, 0])
    goods = defaultdict(lambda: [0, 0, 0])
    months = defaultdict(set)
    files = sorted(folder.glob("zinc_*.csv"))
    if not files:
        raise SystemExit("no bulk files found in " + str(folder))
    for path in files:
        with open(path, encoding="utf-8") as f:
            for r in csv.DictReader(f):
                rep, par, code = r["REPORTER"], r["PARTNER"], r["PRODUCT_NC"]
                if rep not in EU:
                    continue
                period = r["PERIOD"]
                year = period[:4]
                months[year].add(period[4:])
                kg, eur = float(r["QUANTITY_KG"] or 0), float(r["VALUE_EUR"] or 0)
                units = float(r["QUANTITY_SUPPL_UNIT"] or 0)
                flow = r["FLOW"]          # 1 import, 2 export
                extra = par not in EU
                g = GROUP.get(code)
                if g is None:             # a zinc-bearing good
                    if flow == "1" and extra:
                        k = goods_key(code)
                        add(goods, (year, k, "extra"), kg, eur, units)
                        if par == "CN":
                            add(goods, (year, k, "CN"), kg, eur, units)
                    continue
                if flow == "1" and extra:
                    add(imp, (year, code, par), kg, eur)
                    add(by_imp, (year, g, rep, par), kg, eur)
                    add(proc, (year, g, rep, r["STAT_PROCEDURE"]), kg, eur)
                    if g in MONTHLY:
                        add(mon_o, (period, g, par), kg, eur)
                        add(mon_i, (period, g, rep), kg, eur)
                elif flow == "2" and extra:
                    add(exp, (year, code, par), kg, eur)
                    add(by_exp, (year, g, rep), kg, eur)
                elif flow == "1" and not extra and g in INTRA:
                    add(intra, (year, g, rep, par), kg, eur)
    mcount = {y: len(m) for y, m in months.items()}

    write("eu_imports_annual.csv", ["year", "months", "line", "group", "origin", "kg", "eur"],
          [[y, mcount[y], c, GROUP[c], p, v[0], v[1]] for (y, c, p), v in sorted(imp.items())])
    write("eu_exports_annual.csv", ["year", "months", "line", "group", "destination", "kg", "eur"],
          [[y, mcount[y], c, GROUP[c], p, v[0], v[1]] for (y, c, p), v in sorted(exp.items())])
    # by importer: ten largest origins of each group over all years kept by name
    tot = defaultdict(int)
    for (y, g, rep, par), v in by_imp.items():
        tot[(g, par)] += v[0]
    keep = {}
    for g in set(GROUP.values()):
        ranked = sorted((p for (gg, p) in tot if gg == g), key=lambda p: -tot[(g, p)])
        keep[g] = set(ranked[:10]) | {"CN", "RU"}
    col = defaultdict(lambda: [0, 0, 0])
    for (y, g, rep, par), v in by_imp.items():
        add(col, (y, g, rep, par if par in keep[g] else "other"), v[0], v[1])
    write("eu_imports_by_importer.csv", ["year", "months", "group", "importer", "origin", "kg", "eur"],
          [[y, mcount[y], g, rep, p, v[0], v[1]] for (y, g, rep, p), v in sorted(col.items())])
    write("eu_exports_by_exporter.csv", ["year", "months", "group", "exporter", "kg", "eur"],
          [[y, mcount[y], g, rep, v[0], v[1]] for (y, g, rep), v in sorted(by_exp.items())])
    write("eu_intra_arrivals.csv", ["year", "months", "group", "importer", "dispatched_from", "kg", "eur"],
          [[y, mcount[y], g, rep, p, v[0], v[1]] for (y, g, rep, p), v in sorted(intra.items())])
    write("eu_imports_procedure.csv", ["year", "months", "group", "importer", "procedure", "kg", "eur"],
          [[y, mcount[y], g, rep, pr, v[0], v[1]] for (y, g, rep, pr), v in sorted(proc.items())])
    write("eu_monthly_by_origin.csv", ["period", "group", "origin", "kg", "eur"],
          [[p, g, o, v[0], v[1]] for (p, g, o), v in sorted(mon_o.items())])
    write("eu_monthly_by_importer.csv", ["period", "group", "importer", "kg", "eur"],
          [[p, g, i, v[0], v[1]] for (p, g, i), v in sorted(mon_i.items())])
    write("eu_goods_annual.csv", ["year", "months", "line", "origin", "kg", "eur", "units"],
          [[y, mcount[y], k, o, v[0], v[1], v[2]] for (y, k, o), v in sorted(goods.items())])
    log = folder / "requests.log"
    dates = {}
    if log.exists():
        for line in log.read_text(encoding="utf-8").splitlines():
            d = json.loads(line)
            if d.get("result") == "ok":
                dates[d["key"]] = d["time"][:10]
    return {"bulk_months": sorted(p for y in months for p in (y + m for m in months[y])), "downloaded": dates}


def prodcom(folder):
    rows, versions = [], {}
    for path in sorted((folder / "prodcom").glob("*.json")):
        d = json.loads(path.read_text(encoding="utf-8"))
        ids, sizes = d["id"], d["size"]
        labels = [{i: c for c, i in d["dimension"][k]["category"]["index"].items()} for k in ids]
        ds = path.stem.split("_")[0]
        versions[path.stem] = d.get("updated")
        cells = {}
        for pos, v in d["value"].items():
            n, coords = int(pos), []
            for size, lab in reversed(list(zip(sizes, labels))):
                n, off = divmod(n, size)
                coords.append(lab[off])
            c = dict(zip(ids, reversed(coords)))
            cells[(c["reporter"], c["product"], c["time"], c["indicators"])] = v
        keys = {(r, p, t) for (r, p, t, i) in cells}
        for (rep, prod, t) in sorted(keys):
            get = lambda i: cells.get((rep, prod, t, i), "")
            if ds == "DS-059368":
                rows.append([ds, "total", t, prod, rep, get("APRODQNT"), get("QNTUNIT"), get("APQNTFLAG"),
                             get("APQNTBASE"), "", "", "", "", "", "", ""])
            else:
                rows.append([ds, "sold", t, prod, rep, get("PRODQNT"), get("QNTUNIT"), get("PQNTFLAG"),
                             get("PQNTBASE"), get("PRODVAL"), get("PVALFLAG"), get("PVALBASE"),
                             get("EXPQNT"), get("EXPVAL"), get("IMPQNT"), get("IMPVAL")])
    write("prodcom.csv", ["dataset", "measure", "year", "code", "country", "qty", "unit", "qty_flag", "qty_base",
                          "eur", "eur_flag", "eur_base", "exp_qty", "exp_eur", "imp_qty", "imp_eur"], rows)
    return versions


def main():
    if len(sys.argv) < 2:
        raise SystemExit(__doc__)
    raw = Path(sys.argv[1]).resolve()
    if Path(__file__).resolve().parent.parent in [raw, *raw.parents]:
        raise SystemExit("The raw folder must be outside the repository.")
    versions = {"bulk": bulk(raw / "bulk"), "prodcom": prodcom(raw / "eurostat")}
    versions["bulk"]["file_date_inside_archive"] = "14 December 2026"
    (DATA / "pull_versions.json").write_text(json.dumps(versions, indent=1) + "\n", encoding="utf-8", newline="\n")
    print("wrote data/pull_versions.json")


if __name__ == "__main__":
    main()
