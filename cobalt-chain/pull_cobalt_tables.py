"""Turn the cached Eurostat responses into the small tables in cobalt-chain/data/.

Reads files outside the repository (the cache written by fetch_cobalt_eu.py); the site build never runs it.

    python cobalt-chain/pull_cobalt_tables.py --cache DIR

Writes (all with `importer`, `origin` or `destination` and `kg`, `eur` columns; kg = net mass, Comext publishes 100 kg):
    data/eu_imports_annual.csv      EU-27 imports from outside the EU by line, year and declared origin, 2019 to 2025,
                                    with Eurostat's extra-EU total as origin `EXTRA_EU`
    data/eu_exports_annual.csv      EU-27 exports to outside the EU by line, year and destination
    data/eu_imports_by_member_state.csv  imports from outside the EU by declaring member state, line, year and origin
    data/eu_imports_monthly.csv     EU-27 imports by line, month and origin, January 2019 to September 2026
                                    (origins under 1% of a line's mass over the window summed as `OTHER`)
    data/fi_imports_from_cd.csv     Finland's imports of all goods from the DR Congo by year, against the part published
                                    under a product chapter
    data/all_products_from_cd_monthly.csv  imports of all goods from the DR Congo by month: EU-27, Finland, Belgium
    data/country_names.csv          Eurostat's names for the partner codes used
    data/prodcom.csv                EU-27 sold production with Eurostat's flags and rounding bases, and the member
                                    states that published or withheld a value
"""
from __future__ import annotations

import argparse
import csv
import json
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
DATA = HERE / "data"
MEMBERS = set("AT BE BG CY CZ DE DK EE ES FI FR GR HR HU IE IT LT LU LV MT NL PL PT RO SE SI SK".split())
LINES = ("26050000", "28220000", "81052000", "81053000", "81059000", "28332930", "28273930", "75011000", "75012000",
         "28419040")
MONTHLY_MEMBERS = ("81052000", "28220000", "81053000", "28332930")


def cells(path):
    d = json.loads(Path(path).read_text(encoding="utf-8"))
    ids, sizes = d["id"], d["size"]
    cats = []
    for dim in ids:
        idx = d["dimension"][dim]["category"]["index"]
        cats.append(sorted(idx, key=idx.get) if isinstance(idx, dict) else list(idx))
    labels = {dim: d["dimension"][dim]["category"].get("label", {}) for dim in ids}
    out = []
    for k, v in d["value"].items():
        k, rec = int(k), {}
        for dim, size, cat in reversed(list(zip(ids, sizes, cats))):
            rec[dim] = cat[k % size]
            k //= size
        rec["value"] = v
        out.append(rec)
    return out, labels, d.get("updated")


def trade(records):
    """{(reporter, partner, flow, time): [kg, eur]} for partners outside the EU, and the extra-EU total."""
    agg = defaultdict(lambda: [0.0, 0.0])
    for r in records:
        p = r["partner"]
        if p == "EXT_EU27_2020":
            p = "EXTRA_EU"
        elif len(p) != 2 or p in MEMBERS:
            continue
        key = (r["reporter"], p, r["flow"], r["time"])
        if r["indicators"] == "QUANTITY_IN_100KG":
            agg[key][0] += (r["value"] or 0) * 100
        elif r["indicators"] == "VALUE_IN_EUROS":
            agg[key][1] += r["value"] or 0
    return agg


def write(name, header, rows):
    DATA.mkdir(exist_ok=True)
    with (DATA / name).open("w", encoding="utf-8", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(header)
        w.writerows(rows)
    print(f"wrote data/{name}: {len(rows)} rows")


def fmt(x):
    return f"{x:.0f}"


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--cache", required=True)
    args = ap.parse_args(argv)
    comext = Path(args.cache) / "comext"
    names, stamps = {}, set()
    imp, exp, mem, mon, monm = [], [], [], [], []
    for line in LINES:
        annual = comext / f"{line}_annual_eu.json"
        if annual.exists():
            recs, labels, upd = cells(annual)
            stamps.add(upd)
            names.update(labels["partner"])
            for (rep, p, flow, t), (kg, eur) in sorted(trade(recs).items()):
                if kg or eur:
                    (imp if flow == "1" else exp).append([line, t, p, fmt(kg), fmt(eur)])
            recs, labels, upd = cells(comext / f"{line}_annual_members.json")
            stamps.add(upd)
            for (rep, p, flow, t), (kg, eur) in sorted(trade(recs).items()):
                if kg or eur:
                    mem.append([line, t, rep, p, fmt(kg), fmt(eur)])
        monthly = defaultdict(lambda: [0.0, 0.0])
        for f in sorted(comext.glob(f"{line}_monthly_eu_*.json")):
            recs, labels, upd = cells(f)
            stamps.add(upd)
            names.update(labels["partner"])
            for (rep, p, flow, t), v in trade(recs).items():
                monthly[(p, t)][0] += v[0]
                monthly[(p, t)][1] += v[1]
        total = sum(v[0] for (p, t), v in monthly.items() if p == "EXTRA_EU")
        keep = {p for (p, t), v in monthly.items() if p != "EXTRA_EU"
                and sum(w[0] for (q, s), w in monthly.items() if q == p) >= 0.01 * total}
        folded = defaultdict(lambda: [0.0, 0.0])
        for (p, t), v in monthly.items():
            q = p if p == "EXTRA_EU" or p in keep else "OTHER"
            folded[(q, t)][0] += v[0]
            folded[(q, t)][1] += v[1]
        for (p, t), (kg, eur) in sorted(folded.items(), key=lambda x: (x[0][1], x[0][0])):
            if kg or eur:
                mon.append([line, t, p, fmt(kg), fmt(eur)])
        if line in MONTHLY_MEMBERS:
            for f in sorted(comext.glob(f"{line}_monthly_members_*.json")):
                recs, labels, upd = cells(f)
                stamps.add(upd)
                for (rep, p, flow, t), (kg, eur) in sorted(trade(recs).items()):
                    if p in ("EXTRA_EU", "CD", "CN") and (kg or eur):
                        monm.append([line, t, rep, p, fmt(kg), fmt(eur)])
    write("eu_imports_annual.csv", ["line", "year", "origin", "kg", "eur"], imp)
    write("eu_exports_annual.csv", ["line", "year", "destination", "kg", "eur"], exp)
    write("eu_imports_by_member_state.csv", ["line", "year", "importer", "origin", "kg", "eur"], mem)
    write("eu_imports_monthly.csv", ["line", "month", "origin", "kg", "eur"], mon)
    used = {r[2] for r in imp + mem + mon + monm} | {r[2] for r in exp}
    write("country_names.csv", ["code", "name"],
          sorted([c, names.get(c, {"EXTRA_EU": "Outside the EU (all origins)", "OTHER": "Other origins"}.get(c, c))]
                 for c in used))

    # Finland's imports from the DR Congo: all-products total against the sum of the published chapters
    fi = []
    for f in sorted(comext.glob("all_products_FI_from_CD_*.json")):
        recs, labels, upd = cells(f)
        stamps.add(upd)
        tot, pub = [0.0, 0.0], [0.0, 0.0]
        for r in recs:
            i = 0 if r["indicators"] == "QUANTITY_IN_100KG" else 1
            v = (r["value"] or 0) * (100 if i == 0 else 1)
            if r["product"] == "TOTAL":
                tot[i] += v
            elif len(r["product"]) == 2 and r["product"].isdigit():
                pub[i] += v
        fi.append([f.stem.rsplit("_", 1)[1], fmt(tot[0]), fmt(tot[1]), fmt(pub[0]), fmt(pub[1])])
    write("fi_imports_from_cd.csv", ["year", "all_products_kg", "all_products_eur", "published_chapters_kg",
                                     "published_chapters_eur"], fi)
    cdm = []
    for f in sorted(comext.glob("TOTAL_from_CD_monthly_*.json")):
        recs, labels, upd = cells(f)
        stamps.add(upd)
        agg = defaultdict(lambda: [0.0, 0.0])
        for r in recs:
            key = ("EU27" if r["reporter"] == "EU27_2020" else r["reporter"], r["time"])
            if r["indicators"] == "QUANTITY_IN_100KG":
                agg[key][0] += (r["value"] or 0) * 100
            else:
                agg[key][1] += r["value"] or 0
        for (rep, t), (kg, eur) in sorted(agg.items(), key=lambda x: (x[0][1], x[0][0])):
            if (kg or eur) and rep in ("EU27", "FI", "BE"):
                cdm.append([t, rep, fmt(kg), fmt(eur)])
    write("all_products_from_cd_monthly.csv", ["month", "importer", "kg", "eur"], cdm)

    rows = []
    for f in sorted((Path(args.cache) / "prodcom").glob("*.json")):
        recs, labels, upd = cells(f)
        stamps.add(upd)
        by = defaultdict(dict)
        for r in recs:
            by[(r["decl"] if "decl" in r else r.get("reporter", "?"), r["product"], r["time"])][r["indicators"]] = r["value"]
        dataset = f.stem.split("_")[0]
        for (decl, product, t) in sorted({(d, p, t) for (d, p, t) in by if d == "EU27_2020"}):
            e = by[(decl, product, t)]
            pub = [f"{d}:{by[(d, p, tt)].get('PRODVAL', '')}" for (d, p, tt) in sorted(by) if p == product and tt == t
                   and d in MEMBERS and isinstance(by[(d, p, tt)].get("PRODVAL"), (int, float)) and by[(d, p, tt)]["PRODVAL"] > 0]
            conf = [d for (d, p, tt) in sorted(by) if p == product and tt == t and d in MEMBERS
                    and by[(d, p, tt)].get("PVALFLAG") == ":C"]
            rows.append([dataset, product, labels["product"].get(product, ""), t, e.get("PRODQNT", ""), e.get("QNTUNIT", ""),
                         e.get("PQNTFLAG", ""), e.get("PQNTBASE", ""), e.get("PRODVAL", ""), e.get("PVALFLAG", ""),
                         e.get("PVALBASE", ""), e.get("EXPQNT", ""), e.get("IMPQNT", ""), ";".join(pub), ";".join(conf)])
    write("prodcom.csv", ["dataset", "code", "label", "year", "eu27_quantity", "unit", "quantity_flag", "quantity_base",
                          "eu27_value_eur", "value_flag", "value_base", "eu27_exports_quantity", "eu27_imports_quantity",
                          "members_published_value", "members_confidential"], rows)
    (DATA / "eurostat_stamps.json").write_text(json.dumps(sorted(s for s in stamps if s), indent=1) + "\n",
                                               encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()
