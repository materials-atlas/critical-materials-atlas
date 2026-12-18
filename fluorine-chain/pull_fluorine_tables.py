"""Turn the monthly Comext bulk extracts and the PRODCOM responses into the small tables in data/.

Reads files outside the repository (the raw folder written by fetch_comext_bulk_fluorine.py and the PRODCOM
responses of the Eurostat API); the site build never runs it. Usage, from the repository root:

    python fluorine-chain/pull_fluorine_tables.py RAW_FOLDER

EU-27 imports from outside the EU are the rows whose declarant is one of the 27 member states of 2020 and whose
partner is not (nor one of the codes for unspecified countries within intra-EU trade, QV, QX and QY, which
the EU27_2020 extra-EU aggregate of DS-045409 leaves out). The bulk files record the United Kingdom as a member state until January 2020; because the
partner test uses the list of 27, goods from the United Kingdom count as extra-EU imports in 2019 as well, as in
the EU27_2020 series of dataset DS-045409. All statistical procedures are summed (normal trade, inward and
outward processing), as in that dataset. Mass is net mass in kilograms, value the statistical value in euros.
"""
import csv
import glob
import json
import os
import sys
from collections import defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, "data")
EU27 = set("AT BE BG CY CZ DE DK EE ES FI FR GR HR HU IE IT LT LU LV MT NL PL PT RO SE SI SK".split())
# partner codes Eurostat uses for unspecified countries WITHIN intra-EU trade; they are not extra-EU partners
INTRA_UNSPECIFIED = {"QV", "QX", "QY"}
LAST = "202609"  # last complete month used on the page
MAIN = ["25292100", "25292200", "28111100", "28261200", "28263000", "28269080", "39046100", "39046980"]
MONTHLY_ORIGINS = 6


def period(ym):
    y = ym[:4]
    return y if y < LAST[:4] else f"{y}-01..{LAST[4:]}"


def read_bulk(raw):
    imp = defaultdict(lambda: [0, 0])      # (line, period, origin) -> kg, eur
    exp = defaultdict(lambda: [0, 0])      # (line, period, destination)
    mem = defaultdict(lambda: [0, 0, 0])   # (line, period, importer) -> kg, eur, china kg
    mon = defaultdict(lambda: [0, 0])      # (line, month, origin)
    mon_mem = defaultdict(int)             # (month, importer) -> kg, acid grade
    files = sorted(glob.glob(os.path.join(raw, "comext_bulk", "fluorine_*.csv")))
    for f in files:
        ym = f[-10:-4]
        if ym > LAST:
            continue
        with open(f, encoding="utf-8", newline="") as h:
            for r in csv.DictReader(h):
                rep, par = r["REPORTER"], r["PARTNER"]
                if rep not in EU27 or par in EU27 or par in INTRA_UNSPECIFIED:
                    continue
                line, kg, eur = r["PRODUCT_NC"], round(float(r["QUANTITY_KG"] or 0)), round(float(r["VALUE_EUR"] or 0))
                p = period(ym)
                if r["FLOW"] == "1":
                    a = imp[(line, p, par)]; a[0] += kg; a[1] += eur
                    m = mem[(line, p, rep)]; m[0] += kg; m[1] += eur; m[2] += kg if par == "CN" else 0
                    if line in MAIN:
                        b = mon[(line, ym, par)]; b[0] += kg; b[1] += eur
                    if line == "25292200":
                        mon_mem[(ym, rep)] += kg
                elif r["FLOW"] == "2":
                    a = exp[(line, p, par)]; a[0] += kg; a[1] += eur
    return files, imp, exp, mem, mon, mon_mem


def write(name, header, rows):
    with open(os.path.join(DATA, name), "w", encoding="utf-8", newline="\n") as h:
        w = csv.writer(h, lineterminator="\n")
        w.writerow(header)
        w.writerows(rows)
    print("wrote", name, len(rows), "rows")


def prodcom(raw):
    rows = []
    for f in sorted(glob.glob(os.path.join(raw, "prodcom", "DS-0593*_*_members.json"))):
        d = json.load(open(f, encoding="utf-8"))
        dims, sizes = d["id"], d["size"]
        inv = {k: {i: c for c, i in d["dimension"][k]["category"]["index"].items()} for k in dims}
        cells = {}
        for pos, v in d["value"].items():
            p, key = int(pos), {}
            for k, s in reversed(list(zip(dims, sizes))):
                key[k] = inv[k][p % s]
                p //= s
            cells[(key["product"], key["reporter"], key["time"], key["indicators"])] = v
        ds = os.path.basename(f)[:9]
        for (prod, rep, year, ind), v in sorted(cells.items()):
            if ind != "PRODQNT":
                continue
            flag = cells.get((prod, rep, year, "PQNTFLAG")) or ""
            unit = cells.get((prod, rep, year, "QNTUNIT")) or ""
            rows.append([ds, prod, rep if rep != "EU27_2020" else "EU27", year, "" if v is None else int(v), unit,
                         str(flag).lstrip(":"), d.get("updated", "")])
        for (prod, rep, year, ind), v in sorted(cells.items()):  # confidential cells have a flag but no value
            if ind == "PQNTFLAG" and (prod, rep, year, "PRODQNT") not in cells:
                rows.append([ds, prod, rep if rep != "EU27_2020" else "EU27", year, "", cells.get((prod, rep, year, "QNTUNIT")) or "",
                             str(v).lstrip(":"), d.get("updated", "")])
    rows.sort(key=lambda r: (r[1], r[2] != "EU27", r[2], r[3]))
    return rows


def main(raw):
    if os.path.abspath(raw).startswith(os.path.dirname(HERE) + os.sep):
        raise SystemExit("The raw folder must be outside the repository.")
    os.makedirs(DATA, exist_ok=True)
    files, imp, exp, mem, mon, mon_mem = read_bulk(raw)
    write("eu_imports_by_origin.csv", ["line", "period", "origin", "kg", "eur"],
          [[l, p, o, v[0], v[1]] for (l, p, o), v in sorted(imp.items()) if v[0] or v[1]])
    tot = defaultdict(lambda: [0, 0, 0, 0, 0, 0])
    for (l, p, o), v in imp.items():
        t = tot[(l, p)]; t[0] += v[0]; t[1] += v[1]
        if o == "CN":
            t[2] += v[0]; t[3] += v[1]
    for (l, p, o), v in exp.items():
        t = tot[(l, p)]; t[4] += v[0]; t[5] += v[1]
    write("eu_totals.csv", ["line", "period", "import_kg", "import_eur", "china_kg", "china_eur", "export_kg", "export_eur"],
          [[l, p] + v for (l, p), v in sorted(tot.items())])
    write("eu_exports_by_destination.csv", ["line", "period", "destination", "kg", "eur"],
          [[l, p, o, v[0], v[1]] for (l, p, o), v in sorted(exp.items()) if l in MAIN and (v[0] or v[1])])
    write("eu_imports_by_importer.csv", ["line", "period", "importer", "kg", "eur", "china_kg"],
          [[l, p, i] + v for (l, p, i), v in sorted(mem.items()) if l in MAIN and (v[0] or v[1])])
    # monthly: the leading origins of each line over the whole period, the rest as 'other'
    lead = {}
    for line in MAIN:
        s = defaultdict(int)
        for (l, m, o), v in mon.items():
            if l == line:
                s[o] += v[0]
        lead[line] = [o for o, _ in sorted(s.items(), key=lambda x: -x[1])[:MONTHLY_ORIGINS]]
    agg = defaultdict(lambda: [0, 0])
    for (l, m, o), v in mon.items():
        k = (l, m, o if o in lead[l] else "other")
        agg[k][0] += v[0]; agg[k][1] += v[1]
    write("eu_monthly_by_origin.csv", ["line", "month", "origin", "kg", "eur"],
          [[l, m[:4] + "-" + m[4:], o, v[0], v[1]] for (l, m, o), v in sorted(agg.items())])
    write("eu_acidspar_monthly_by_importer.csv", ["month", "importer", "kg"],
          [[m[:4] + "-" + m[4:], i, v] for (m, i), v in sorted(mon_mem.items()) if v])
    write("prodcom.csv", ["dataset", "product", "area", "year", "quantity", "unit", "flag", "updated"], prodcom(raw))
    months = sorted(os.path.basename(f)[9:15] for f in files if os.path.basename(f)[9:15] <= LAST)
    with open(os.path.join(DATA, "pull_versions.json"), "w", encoding="utf-8", newline="\n") as h:
        json.dump({"comext_bulk": {"first_month": months[0], "last_month": months[-1], "months": len(months),
                                   "files": "comext/COMEXT_DATA/PRODUCTS/full_v2_YYYYMM.7z",
                                   "downloaded": "16 December 2026",
                                   "check": "EU-27 imports from outside the EU of 25292200, 28111100 and 28269080 equal the DS-045409 API responses stamped 2026-12-16T11:00 for 2019 to 2025 to the kilogram"},
                   "prodcom": {"datasets": ["DS-059358", "DS-059367"], "updated": "2026-12-15T11:00:00+0100"}},
                  h, indent=1)
        h.write("\n")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("usage: python fluorine-chain/pull_fluorine_tables.py RAW_FOLDER")
    main(sys.argv[1])
