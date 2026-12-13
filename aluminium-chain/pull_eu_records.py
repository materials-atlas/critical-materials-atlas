"""Turn the saved Eurostat and industry-association responses into the small tables in data/.

Reads files kept OUTSIDE the repository (the responses as received), so the site build never runs it.
Usage, from the repository root:

    python aluminium-chain/pull_eu_records.py --cache <folder>

<folder> holds comext/*.json (written by fetch_eu_trade.py), eurostat/nrg_pc_205.json (fetch_eu_trade.py
--power) and iai/primary-aluminium-production__01.json and iai/alumina-production__01.json (the association's
statistics pages as served on 25 November 2026). Writes CSV files to aluminium-chain/data/.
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
    "26060000": "bauxite", "28182000": "alumina",
    "76011000": "unwrought_not_alloyed", "76011010": "unwrought_not_alloyed", "76011090": "unwrought_not_alloyed",
    "76012020": "unwrought_alloys", "76012030": "unwrought_alloys", "76012040": "unwrought_alloys",
    "76012080": "unwrought_alloys",
    "76020011": "scrap", "76020019": "scrap", "76020090": "scrap",
    "7604": "semis", "7605": "semis", "7606": "semis", "7607": "semis", "7608": "semis",
}
INTRA_SPECIAL = {"QQ", "QV", "QY"}   # intra-EU stores, unspecified and secret partners
MASS, VALUE = "QUANTITY_IN_100KG", "VALUE_IN_EUROS"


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


def comext(path):
    """Yield (reporter, partner, product, flow, time, kg, eur) for one saved response, extra-EU partners only."""
    pos, c, d = cells(path)
    rows = defaultdict(lambda: [0, 0])
    totals = defaultdict(lambda: [0, 0])
    special = defaultdict(int)          # Comext's Q codes: stores, unspecified and secret partners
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
    sums = defaultdict(lambda: [0, 0])
    for (rep, par, prod, flow, t), (m, e) in rows.items():
        sums[rep, prod, flow, t][0] += m
        sums[rep, prod, flow, t][1] += e
    for k, (m, e) in totals.items():
        # Stores and provisions (QR, QS) are not always inside the aggregate: allow that much and no more.
        if k in sums and abs(sums[k][0] - m) > special[k]:
            raise SystemExit(f"{path.name}: named origins do not add to the extra-EU total for {k}")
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
    DATA.mkdir(exist_ok=True)
    updated = set()

    # 1. EU-27 annual imports by origin and exports by destination, by line
    imp, exp = [], []
    for code in GROUP:
        rows, totals, up = comext(cache / "comext" / f"a_eu_{code}.json")
        updated.add(up)
        for (rep, par, prod, flow, t), (m, e) in sorted(rows.items()):
            if m or e:
                (imp if flow == "1" else exp).append([t, prod, GROUP[prod], par, m, e])
    write("eu_imports_by_origin.csv", ["year", "line", "product", "origin", "kg", "eur"], imp)
    write("eu_exports_by_destination.csv", ["year", "line", "product", "destination", "kg", "eur"], exp)

    # 2. imports by importing member state and origin, annual, grouped by product; ten largest origins kept
    acc = defaultdict(lambda: [0, 0])
    for code in GROUP:
        rows, totals, up = comext(cache / "comext" / f"a_ms_imp_{code}.json")
        updated.add(up)
        for (rep, par, prod, flow, t), (m, e) in rows.items():
            acc[t, GROUP[prod], rep, par][0] += m
            acc[t, GROUP[prod], rep, par][1] += e
    by = defaultdict(list)
    for (t, g, rep, par), v in acc.items():
        by[t, g, rep].append((par, v))
    out = []
    for (t, g, rep), lst in sorted(by.items()):
        lst.sort(key=lambda x: -x[1][0])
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

    # 3. monthly EU-27 imports of unwrought metal by origin, and by importing member state
    mon, mon_ms = defaultdict(lambda: [0, 0]), defaultdict(lambda: [0, 0])
    for code in [c for c, g in GROUP.items() if g.startswith("unwrought")]:
        rows, totals, up = comext(cache / "comext" / f"m_eu_imp_{code}.json")
        updated.add(up)
        for (rep, par, prod, flow, t), (m, e) in rows.items():
            mon[t, GROUP[prod], par][0] += m
            mon[t, GROUP[prod], par][1] += e
        rows, totals, up = comext(cache / "comext" / f"m_ms_imp_{code}.json")
        for (rep, prod, flow, t), (m, e) in totals.items():
            mon_ms[t, GROUP[prod], rep][0] += m
            mon_ms[t, GROUP[prod], rep][1] += e
    write("eu_unwrought_monthly_by_origin.csv", ["month", "product", "origin", "kg", "eur"],
          [[t, g, p, m, e] for (t, g, p), (m, e) in sorted(mon.items()) if m or e])
    write("eu_unwrought_monthly_by_importer.csv", ["month", "product", "importer", "kg", "eur"],
          [[t, g, r, m, e] for (t, g, r), (m, e) in sorted(mon_ms.items()) if m or e])

    # 4. scrap exports to outside the EU by member state
    sx = []
    for code in [c for c, g in GROUP.items() if g == "scrap"]:
        rows, totals, up = comext(cache / "comext" / f"a_ms_exp_{code}.json")
        for (rep, prod, flow, t), (m, e) in sorted(totals.items()):
            sx.append([t, prod, rep, m, e])
    write("eu_scrap_exports_by_member_state.csv", ["year", "line", "exporter", "kg", "eur"], sx)

    # 5. electricity prices for non-household consumers, excluding taxes, half-yearly
    pos, c, d = cells(cache / "eurostat" / "nrg_pc_205.json")
    pw = []
    for key, (v, flag) in sorted(c.items()):
        k = {n: key[i] for n, i in pos.items()}
        if k["tax"] == "X_TAX" and k["nrg_cons"] in ("MWH_GE150000", "MWH70000-149999", "MWH20000-69999"):
            pw.append([k["time"], k["geo"], k["nrg_cons"], v, flag or ""])
    write("electricity_prices_non_household.csv", ["half_year", "geo", "band_mwh", "eur_per_kwh", "flag"], pw)
    updated.add("nrg_pc_205 " + d["updated"])

    # 6. the association's regional series
    ia = []
    for fname, label in (("primary-aluminium-production__01.json", "primary_aluminium"),
                         ("alumina-production__01.json", "alumina")):
        ch = json.loads((cache / "iai" / fname).read_text(encoding="utf-8"))["data"]["publication"]["charts"]
        cols = {str(x["id"]): x["name"] for x in ch["columns"]}
        rws = {str(x["id"]): x["name"] for x in ch["rows"]}
        for p in ch["data"]:
            month = p["period"]["from"][:7]
            if month < "2015-01":
                continue
            for rid, block in p["data"].items():
                for cid, cell in block.items():
                    if cell and cell.get("value") is not None and cols.get(cid, "").startswith(("Western", "Europe")):
                        ia.append([month, label, rws.get(rid, rid), cols[cid], cell["value"]])
    # Only the yearly totals the page uses are kept (alumina by grade, Western and Central Europe, 2019-2020);
    # the association's monthly record stays with the association.
    yearly = {}
    for month, label, grade, region, value in ia:
        if label == "alumina" and region.startswith("Western") and month[:4] in ("2019", "2020"):
            yearly[month[:4], grade, region] = yearly.get((month[:4], grade, region), 0.0) + float(value)
    write("industry_association_alumina_by_grade.csv", ["year", "grade", "region", "kt"],
          [[y, g, r, round(v, 1)] for (y, g, r), v in sorted(yearly.items())])
    (DATA / "pull_versions.json").write_text(json.dumps(sorted(updated), indent=1) + "\n", encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()
