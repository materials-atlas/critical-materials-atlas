"""Turn the cached Eurostat responses into the small tables in data/.

Reads files outside the repository (the cache written by fetch_gallium_comext.py). Run by hand from the
repository root; the site build never calls it:

    python gallium-chain/pull_gallium_tables.py --cache DIR

Writes, in gallium-chain/data/:
  eu_monthly_origin.csv   EU-27 imports from outside the EU, CN 8112 92 89, by month and declared origin
                          (columns month, origin, kg, eur), January 2019 to the last cached month;
  eu_monthly_exports.csv EU-27 exports to outside the EU, by month and destination (month, destination, kg, eur);
  eu_monthly_member.csv   the same imports by importing member state (month, importer, origin, kg, eur);
  eu_annual.json          annual EU-27 imports by origin and exports by destination, 2019 to 2025, and
                          each member state's annual imports and exports, for the gallium line;
  related_lines.json      annual EU-27 imports of three lines that hold gallium with other goods
                          (CN 8112 92 21, 3818 00 90, 8505 11 10) with China and the leading origins, and
                          the leading importing member states for the first two;
  prodcom.json            PRODCOM sold production, codes 24.45.30.73 and 24.45.30.79, by reporting country;
  names.json              Eurostat's names for the partner and reporter codes used.
Quantities are kilograms of net mass (Eurostat publishes 100 kg units; multiplied by 100 and rounded).
"""
from __future__ import annotations

import argparse
import csv
import itertools
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
DATA = HERE / "data"
EU27 = set("AT BE BG CY CZ DE DK EE ES FI FR GR HR HU IE IT LT LU LV MT NL PL PT RO SE SI SK".split())
AGGREGATES = ("EXT_", "INT_", "EU", "EA", "WORLD", "EXTRA", "INTRA")
YEARS = [str(y) for y in range(2019, 2026)]


def cells(path):
    """Yield (dimension values dict, value) for every published cell of a JSON-stat response."""
    d = json.loads(Path(path).read_text(encoding="utf-8"))
    ids, sizes = d["id"], d["size"]
    cats = [sorted(d["dimension"][k]["category"]["index"].items(), key=lambda kv: kv[1]) for k in ids]
    labels = {k: d["dimension"][k]["category"].get("label", {}) for k in ids}
    strides = [1] * len(sizes)
    for i in range(len(sizes) - 2, -1, -1):
        strides[i] = strides[i + 1] * sizes[i + 1]
    for key, value in d["value"].items():
        n, pos = int(key), {}
        for i, k in enumerate(ids):
            pos[k] = cats[i][(n // strides[i]) % sizes[i]][0]
        yield pos, value, labels


def is_country(code):
    return not code.startswith(AGGREGATES) and code not in EU27 and len(code) == 2


def trade_table(path, names):
    """{(reporter, flow, time, partner): {'kg':, 'eur':, 'su':}} for one response."""
    out = {}
    for pos, value, labels in cells(path):
        key = (pos["reporter"], pos.get("flow", "1"), pos["time"], pos["partner"])
        rec = out.setdefault(key, {})
        ind = pos["indicators"]
        if ind == "QUANTITY_IN_100KG":
            rec["kg"] = round(value * 100)
        elif ind == "VALUE_IN_EUROS":
            rec["eur"] = round(value)
        elif ind == "SUPPLEMENTARY_QUANTITY":
            rec["su"] = value
        names.setdefault(pos["partner"], labels["partner"].get(pos["partner"], pos["partner"]))
        names.setdefault(pos["reporter"], labels["reporter"].get(pos["reporter"], pos["reporter"]))
    return out


def by_partner(table, reporter, flow, time):
    rows = {p: r for (rp, f, t, p), r in table.items() if rp == reporter and f == flow and t == time and is_country(p)}
    extra = table.get((reporter, flow, time, "EXT_EU27_2020"), {})
    return rows, extra


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--cache", required=True)
    args = parser.parse_args()
    cache = Path(args.cache).resolve()
    if HERE.parent == cache or HERE.parent in cache.parents:
        raise SystemExit("The cache folder must be outside the repository.")
    DATA.mkdir(exist_ok=True)
    names = {}

    # Monthly, EU-27 and member states
    eu_rows, export_rows, member_rows, months = [], [], [], set()
    for f in sorted(cache.glob("m_81129289_EU_*.json")):
        t = trade_table(f, names)
        for (rp, flow, time, p), r in t.items():
            if is_country(p) and (r.get("kg", 0) or r.get("eur", 0)):
                if flow == "1":
                    eu_rows.append((time, p, r.get("kg", 0), r.get("eur", 0)))
                    months.add(time)
                else:
                    export_rows.append((time, p, r.get("kg", 0), r.get("eur", 0)))
    for f in sorted(cache.glob("m_81129289_MEMBERS_*.json")):
        t = trade_table(f, names)
        for (rp, flow, time, p), r in t.items():
            if flow == "1" and rp in EU27 and is_country(p) and (r.get("kg", 0) or r.get("eur", 0)):
                member_rows.append((time, rp, p, r.get("kg", 0), r.get("eur", 0)))
    eu_rows.sort()
    member_rows.sort()
    with (DATA / "eu_monthly_origin.csv").open("w", encoding="utf-8", newline="\n") as fh:
        w = csv.writer(fh, lineterminator="\n")
        w.writerow(["month", "origin", "kg", "eur"])
        w.writerows(eu_rows)
    export_rows.sort()
    with (DATA / "eu_monthly_exports.csv").open("w", encoding="utf-8", newline="\n") as fh:
        w = csv.writer(fh, lineterminator="\n")
        w.writerow(["month", "destination", "kg", "eur"])
        w.writerows(export_rows)
    with (DATA / "eu_monthly_member.csv").open("w", encoding="utf-8", newline="\n") as fh:
        w = csv.writer(fh, lineterminator="\n")
        w.writerow(["month", "importer", "origin", "kg", "eur"])
        w.writerows(member_rows)

    # Annual, gallium line
    t = trade_table(cache / "a_81129289_EU.json", names)
    tm = trade_table(cache / "a_81129289_MEMBERS.json", names)
    tx = trade_table(cache / "a_81129289_MEMBERS_exports.json", names)
    annual = {"line": "81129289", "years": {}}
    for y in YEARS:
        imp, imp_x = by_partner(t, "EU27_2020", "1", y)
        exp, exp_x = by_partner(t, "EU27_2020", "2", y)
        members = {}
        for m in sorted(EU27):
            rows, x = by_partner(tm, m, "1", y)
            xrows, xx = by_partner(tx, m, "2", y)
            if x or rows or xx:
                members[m] = {"imports_kg": x.get("kg", 0), "imports_eur": x.get("eur", 0),
                              "imports_china_kg": rows.get("CN", {}).get("kg", 0), "imports_china_eur": rows.get("CN", {}).get("eur", 0),
                              "exports_kg": xx.get("kg", 0), "exports_eur": xx.get("eur", 0)}
        annual["years"][y] = {
            "imports_extra_eu": {"kg": imp_x.get("kg", 0), "eur": imp_x.get("eur", 0)},
            "imports_by_origin": {p: {"kg": r.get("kg", 0), "eur": r.get("eur", 0)} for p, r in sorted(imp.items()) if r.get("kg") or r.get("eur")},
            "exports_extra_eu": {"kg": exp_x.get("kg", 0), "eur": exp_x.get("eur", 0)},
            "exports_by_destination": {p: {"kg": r.get("kg", 0), "eur": r.get("eur", 0)} for p, r in sorted(exp.items()) if r.get("kg") or r.get("eur")},
            "members": members,
        }
    (DATA / "eu_annual.json").write_text(json.dumps(annual, indent=1, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")

    # Related lines
    related = {}
    texts = {"81129221": "Niobium, rhenium, gallium, indium, vanadium and germanium waste and scrap (excl. ashes and residues)",
             "38180090": "Chemical elements and compounds doped for use in electronics, in discs, wafers or similar forms (excl. doped silicon)",
             "85051110": "Permanent magnets of metal containing neodymium, praseodymium, dysprosium or samarium"}
    for code, text in texts.items():
        t = trade_table(cache / f"a_{code}_EU.json", names)
        tmem = trade_table(cache / f"a_{code}_MEMBERS.json", names) if (cache / f"a_{code}_MEMBERS.json").exists() else {}
        entry = {"text": text, "years": {}}
        for y in YEARS:
            imp, x = by_partner(t, "EU27_2020", "1", y)
            exp, xx = by_partner(t, "EU27_2020", "2", y)
            top = sorted(((p, r.get("kg", 0), r.get("eur", 0)) for p, r in imp.items()), key=lambda r: -r[2])[:6]
            rec = {"imports_kg": x.get("kg", 0), "imports_eur": x.get("eur", 0), "imports_su": x.get("su"),
                   "china_kg": imp.get("CN", {}).get("kg", 0), "china_eur": imp.get("CN", {}).get("eur", 0),
                   "exports_kg": xx.get("kg", 0), "exports_eur": xx.get("eur", 0),
                   "top_origins_by_value": [{"origin": p, "kg": kg, "eur": eur} for p, kg, eur in top]}
            if tmem:
                mem = []
                for m in sorted(EU27):
                    _, mx = by_partner(tmem, m, "1", y)
                    if mx.get("eur"):
                        mem.append({"importer": m, "kg": mx.get("kg", 0), "eur": mx.get("eur", 0)})
                rec["top_importers_by_value"] = sorted(mem, key=lambda r: -r["eur"])[:5]
            entry["years"][y] = rec
        related[code] = entry
    (DATA / "related_lines.json").write_text(json.dumps(related, indent=1, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")

    # PRODCOM
    prodcom = {}
    for f in sorted(cache.glob("p_DS-*.json")):
        dataset, code = f.stem.split("_")[1], f.stem.split("_")[2]
        for pos, value, labels in cells(f):
            rec = prodcom.setdefault(code, {}).setdefault(pos["reporter"], {}).setdefault(pos["time"], {"dataset": dataset})
            rec[pos["indicators"]] = value
            names.setdefault(pos["reporter"], labels["reporter"].get(pos["reporter"], pos["reporter"]))
    (DATA / "prodcom.json").write_text(json.dumps(prodcom, indent=1, ensure_ascii=False, sort_keys=True) + "\n", encoding="utf-8", newline="\n")
    (DATA / "names.json").write_text(json.dumps(dict(sorted(names.items())), indent=1, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")
    print(f"monthly rows {len(eu_rows)} (EU), {len(member_rows)} (member states); months {min(months)} to {max(months)}")


if __name__ == "__main__":
    main()
