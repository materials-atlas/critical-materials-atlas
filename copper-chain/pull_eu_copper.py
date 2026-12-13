"""Turn the saved Eurostat responses into the small tables in data/.

Reads files kept OUTSIDE the repository (the responses as received, written by fetch_eu_copper.py), so the site
build never runs it. Usage, from the repository root:

    python copper-chain/pull_eu_copper.py --cache <folder>

Writes CSV files to copper-chain/data/ (mass in kilograms, value in euros, partners outside the EU-27 only):
  eu_imports_by_origin.csv, eu_exports_by_destination.csv      annual, EU-27 as one market, by CN8 line
  eu_imports_by_importer_origin.csv                            annual, by importing member state, ten largest origins
  eu_exports_by_member_state.csv                               annual, exports to outside the EU, by member state
  eu_monthly_imports_by_origin.csv                             monthly, EU-27 imports by origin and product
  eu_monthly_imports_by_importer.csv                           monthly, by member state, from outside the EU and from Russia
  prodcom_production.csv                                       PRODCOM sold production (and, for 2025, total production) with flags
  pull_versions.json                                           the data dates of the responses
"""
from __future__ import annotations

import argparse
import csv
from collections import defaultdict
from decimal import Decimal
import json
from pathlib import Path

DATA = Path(__file__).resolve().parent / "data"
EU = {"AT", "BE", "BG", "CY", "CZ", "DE", "DK", "EE", "ES", "FI", "FR", "GR", "HR", "HU", "IE", "IT", "LT", "LU",
      "LV", "MT", "NL", "PL", "PT", "RO", "SE", "SI", "SK"}
GROUP = {
    "26030000": "concentrate", "74010000": "mattes",
    "74020000": "blister_anodes",
    "74031100": "cathode", "74031200": "refined_other", "74031300": "refined_other", "74031900": "refined_other",
    "74032100": "alloys_unwrought", "74032200": "alloys_unwrought", "74032900": "alloys_unwrought",
    "74050000": "master_alloys",
    "74040010": "scrap_refined", "74040091": "scrap_brass", "74040099": "scrap_other_alloys",
    "74081100": "wire_rod", "74081910": "wire_fine", "74081990": "wire_fine",
    "74101100": "foil",
}
MONTHLY = ["26030000", "74020000", "74031100", "74040010", "74040091", "74040099", "74081100"]
BY_MEMBER_MONTHLY = ["26030000", "74031100", "74020000"]
INTRA_SPECIAL = {"QQ", "QV", "QY"}   # intra-EU stores, unspecified and secret partners
MASS = "QUANTITY_IN_100KG"


def cells(path):
    d = json.loads(Path(path).read_text(encoding="utf-8"))
    ids, sizes = d["id"], d["size"]
    labels = [{i: c for c, i in d["dimension"][k]["category"]["index"].items()} for k in ids]
    status = d.get("status", {})
    out = {}
    for pos, v in d["value"].items():
        n, coords = int(pos), []
        for size, lab in reversed(list(zip(sizes, labels))):
            n, off = divmod(n, size)
            coords.append(lab[off])
        out[tuple(reversed(coords))] = (v, status.get(pos))
    return dict(zip(ids, range(len(ids)))), out, d


def kg(v):
    x = Decimal(str(v)) * 100
    if x != x.to_integral_value() or x < 0:
        raise SystemExit(f"net mass is not a whole number of kilograms: {v}")
    return int(x)


def comext(path, check=True):
    """(rows, totals, updated): rows keyed (reporter, partner, product, flow, time) for named extra-EU partners and
    Comext's non-EU Q codes; totals keyed (reporter, product, flow, time) from the extra-EU aggregate."""
    pos, c, d = cells(path)
    rows, totals = defaultdict(lambda: [0, 0]), defaultdict(lambda: [0, 0])
    special = defaultdict(int)
    for key, (v, _) in c.items():
        rep, par, prod, flow, ind, t = (key[pos[k]] for k in ("reporter", "partner", "product", "flow", "indicators", "time"))
        slot = 0 if ind == MASS else 1
        val = kg(v) if ind == MASS else int(round(v))
        if par == "EXT_EU27_2020":
            totals[rep, prod, flow, t][slot] += val
        elif len(par) == 2 and par.startswith("Q"):
            if slot == 0:
                special[rep, prod, flow, t] += val
            if par not in INTRA_SPECIAL:
                rows[rep, par, prod, flow, t][slot] += val
        elif len(par) == 2 and par not in EU:
            rows[rep, par, prod, flow, t][slot] += val
    if check:
        sums = defaultdict(int)
        for (rep, par, prod, flow, t), (m, e) in rows.items():
            sums[rep, prod, flow, t] += m
        for k, (m, e) in totals.items():
            if k in sums and abs(sums[k] - m) > special[k]:
                raise SystemExit(f"{Path(path).name}: named origins do not add to the extra-EU total for {k}")
    return rows, totals, d["updated"]


def write(name, header, rows):
    with (DATA / name).open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(header)
        w.writerows(rows)
    print("wrote", name, len(rows), "rows")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--cache", required=True)
    cache = Path(ap.parse_args().cache)
    cx = cache / "comext"
    DATA.mkdir(exist_ok=True)
    updated = set()

    imp, exp = [], []
    for code in GROUP:
        rows, totals, up = comext(cx / f"a_eu_{code}.json")
        updated.add("comext " + up)
        for (rep, par, prod, flow, t), (m, e) in sorted(rows.items()):
            if m or e:
                (imp if flow == "1" else exp).append([t, prod, GROUP[prod], par, m, e])
    write("eu_imports_by_origin.csv", ["year", "line", "product", "origin", "kg", "eur"], imp)
    write("eu_exports_by_destination.csv", ["year", "line", "product", "destination", "kg", "eur"], exp)

    acc = defaultdict(lambda: [0, 0])
    for code in GROUP:
        rows, totals, up = comext(cx / f"a_ms_imp_{code}.json")
        for (rep, par, prod, flow, t), (m, e) in rows.items():
            acc[t, GROUP[prod], rep, par][0] += m
            acc[t, GROUP[prod], rep, par][1] += e
    by = defaultdict(list)
    for (t, g, rep, par), v in acc.items():
        by[t, g, rep].append((par, v))
    out = []
    for (t, g, rep), lst in sorted(by.items()):
        lst.sort(key=lambda x: (-x[1][0], x[0]))
        rest = [0, 0]
        for i, (par, (m, e)) in enumerate(lst):
            if i < 10:
                if m or e:
                    out.append([t, g, rep, par, m, e])
            else:
                rest[0] += m
                rest[1] += e
        if rest[0] or rest[1]:
            out.append([t, g, rep, "other", rest[0], rest[1]])
    write("eu_imports_by_importer_origin.csv", ["year", "product", "importer", "origin", "kg", "eur"], out)

    sx = []
    for code in GROUP:
        rows, totals, up = comext(cx / f"a_ms_exp_{code}.json", check=False)
        for (rep, prod, flow, t), (m, e) in sorted(totals.items()):
            if m or e:
                sx.append([t, prod, GROUP[prod], rep, m, e])
    write("eu_exports_by_member_state.csv", ["year", "line", "product", "exporter", "kg", "eur"], sx)

    mi, me = defaultdict(lambda: [0, 0]), defaultdict(lambda: [0, 0])
    for code in MONTHLY:
        rows, totals, up = comext(cx / f"m_eu_{code}.json")
        for (rep, par, prod, flow, t), (m, e) in rows.items():
            tgt = mi if flow == "1" else me
            tgt[t, GROUP[prod], par][0] += m
            tgt[t, GROUP[prod], par][1] += e
    write("eu_monthly_imports_by_origin.csv", ["month", "product", "origin", "kg", "eur"],
          [[t, g, p, m, e] for (t, g, p), (m, e) in sorted(mi.items()) if m or e])

    mm = defaultdict(lambda: [0, 0])
    for code in BY_MEMBER_MONTHLY:
        pos, c, d = cells(cx / f"m_ms_imp_{code}.json")
        for key, (v, _) in c.items():
            rep, par, prod, ind, t = (key[pos[k]] for k in ("reporter", "partner", "product", "indicators", "time"))
            scope = "extra_eu" if par == "EXT_EU27_2020" else par
            if ind == MASS:
                mm[t, GROUP[prod], rep, scope][0] += kg(v)
            else:
                mm[t, GROUP[prod], rep, scope][1] += int(round(v))
    write("eu_monthly_imports_by_importer.csv", ["month", "product", "importer", "from", "kg", "eur"],
          [[t, g, r, s, m, e] for (t, g, r, s), (m, e) in sorted(mm.items()) if m or e])

    pc = []
    for path in sorted((cache / "prodcom").glob("*.json")):
        pos, c, d = cells(path)
        updated.add(f"prodcom {path.stem.split('_')[0]} " + d["updated"])
        rec = defaultdict(dict)
        for key, (v, flag) in c.items():
            k = {n: key[i] for n, i in pos.items()}
            rec[k["reporter"], k["product"], k["time"]][k["indicators"]] = v
        for (rep, prod, t), r in sorted(rec.items()):
            total = "APRODQNT" in r or "APQNTFLAG" in r          # DS-059368 carries total production, not sold production
            pc.append([t, path.stem.split("_")[0], "total" if total else "sold", prod, rep, r.get("APRODQNT" if total else "PRODQNT", ""),
                       r.get("QNTUNIT", ""), r.get("APQNTFLAG" if total else "PQNTFLAG", ""), r.get("APQNTBASE" if total else "PQNTBASE", ""),
                       r.get("PRODVAL", ""), r.get("PVALFLAG", ""), r.get("PVALBASE", "")])
    write("prodcom_production.csv", ["year", "dataset", "measure", "code", "country", "quantity", "unit", "quantity_flag",
                                          "quantity_base", "value_eur", "value_flag", "value_base"], pc)
    (DATA / "pull_versions.json").write_text(json.dumps(sorted(updated), indent=1) + "\n", encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()
