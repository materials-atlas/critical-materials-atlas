"""Derive the study's EU trade and production tables from saved Eurostat responses.

Reads the raw JSON-stat files written by fetch_comext_silicon.py (a folder outside the repository,
given on the command line) and writes data/eu_trade.json and data/prodcom.json. No network.
Usage, from the repository root:

    python silicon-chip/pull_comext_tables.py RAW_FOLDER

RAW_FOLDER holds comext/<code>_<kind>.json and prodcom/<dataset>_<code>.json.
"""
from __future__ import annotations

import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, "data")
EU = set("AT BE BG HR CY CZ DK EE FI FR DE GR HU IE IT LV LT LU MT NL PL PT RO SK SI ES SE".split())
INTRA_SPECIAL = {"QR", "QV", "QY"}
UNNAMED = {"QP", "QQ", "QS", "QU", "QW", "QX", "QZ"}
EXTRA = "EXT_EU27_2020"

LINES = ["28046900", "28046100", "38180010", "38180090", "28042990", "81129289", "81129295",
         "28111100", "28129000", "28256000"]
MEMBER_LINES = ["28046900", "28046100", "38180010", "38180090", "28042990", "81129289", "81129295"]
MONTHLY_LINES = ["28046100", "38180010", "28042990", "81129289", "81129295"]
WAFER_2026 = ["38180011", "38180019"]
PRODCOM = {"DS-059358": ["20132170", "20132160", "20595300"],
           "DS-059367": ["20132170", "20132160", "20595310", "20595320"]}


def cells(path):
    with open(path, encoding="utf-8") as f:
        d = json.load(f)
    ids, sizes = d["id"], d["size"]
    cats = [{i: c for c, i in d["dimension"][k]["category"]["index"].items()} for k in ids]
    strides = [1] * len(ids)
    for i in range(len(ids) - 2, -1, -1):
        strides[i] = strides[i + 1] * sizes[i + 1]

    def decode(key):
        n, coord = int(key), {}
        for dim, s, cat in zip(ids, strides, cats):
            coord[dim] = cat[n // s]
            n %= s
        return coord

    values = [(decode(k), v) for k, v in d["value"].items()]
    status = [(decode(k), v) for k, v in (d.get("status") or {}).items()]
    names = d["dimension"].get("partner", {}).get("category", {}).get("label", {})
    return values, status, names, d.get("updated")


def trade_cells(path):
    """{(period, flow, declarant, partner): {kg, eur}} for extra-EU partners and the extra-EU total."""
    values, _, names, updated = cells(path)
    out = {}
    for c, v in values:
        p = c["partner"]
        if p != EXTRA and (len(p) != 2 or p in EU or p in INTRA_SPECIAL):
            continue
        row = out.setdefault((c["time"], c["flow"], c["reporter"], p), {"kg": 0, "eur": 0})
        if c["indicators"] == "QUANTITY_IN_100KG":
            row["kg"] = int(round(v * 100))
        elif c["indicators"] == "VALUE_IN_EUROS":
            row["eur"] = int(round(v))
    return out, names, updated


def split(rows, period, flow, declarant):
    total = rows.get((period, flow, declarant, EXTRA), {"kg": 0, "eur": 0})
    named = {p: r for (t, f, d, p), r in rows.items()
             if t == period and f == flow and d == declarant and p != EXTRA and p not in UNNAMED and (r["kg"] or r["eur"])}
    unnamed = {p: r for (t, f, d, p), r in rows.items()
               if t == period and f == flow and d == declarant and p in UNNAMED and (r["kg"] or r["eur"])}
    return total, named, unnamed


def main(raw):
    names, stamps = {}, {}
    trade = {"dataset": "Eurostat Comext DS-045409", "declarant": "EU27_2020 (extra-EU trade)",
             "units": {"kg": "net mass in kilograms (published in units of 100 kg)", "eur": "statistical value, nominal euros"},
             "annual": {}, "members": {}, "monthly": {}, "wafer_2026": {}}
    for code in LINES:
        rows, nm, up = trade_cells(os.path.join(raw, "comext", f"{code}_annual_eu.json"))
        names.update(nm)
        stamps[code] = up
        years = sorted({t for (t, _, _, _) in rows})
        entry = {}
        for y in years:
            entry[y] = {}
            for flow, label in (("1", "imports"), ("2", "exports")):
                total, named, unnamed = split(rows, y, flow, "EU27_2020")
                entry[y][label] = {
                    "kg": total["kg"], "eur": total["eur"],
                    "by_partner": {p: r for p, r in sorted(named.items(), key=lambda x: -x[1]["kg"])[:15]},
                    "named_total": {"kg": sum(r["kg"] for r in named.values()), "eur": sum(r["eur"] for r in named.values())},
                    "unnamed": {"kg": sum(r["kg"] for r in unnamed.values()), "eur": sum(r["eur"] for r in unnamed.values())},
                }
        trade["annual"][code] = entry
    for code in MEMBER_LINES:
        rows, nm, up = trade_cells(os.path.join(raw, "comext", f"{code}_annual_members.json"))
        names.update(nm)
        out = {}
        for y in ("2024", "2025"):
            members = sorted({d for (t, f, d, p) in rows if t == y})
            out[y] = {}
            for m in members:
                total, named, _ = split(rows, y, "1", m)
                if not (total["kg"] or total["eur"]):
                    continue
                out[y][m] = {"kg": total["kg"], "eur": total["eur"],
                             "by_origin": {p: r for p, r in sorted(named.items(), key=lambda x: -x[1]["kg"])[:6]}}
        trade["members"][code] = out
    for code in MONTHLY_LINES:
        rows, nm, up = trade_cells(os.path.join(raw, "comext", f"{code}_monthly_eu.json"))
        names.update(nm)
        months = sorted({t for (t, f, d, p) in rows if f == "1" and p == EXTRA})
        series = {"months": months, "kg": [], "eur": [], "cn_kg": [], "cn_eur": []}
        for m in months:
            total, named, _ = split(rows, m, "1", "EU27_2020")
            series["kg"].append(total["kg"])
            series["eur"].append(total["eur"])
            series["cn_kg"].append(named.get("CN", {"kg": 0})["kg"])
            series["cn_eur"].append(named.get("CN", {"eur": 0})["eur"])
        trade["monthly"][code] = series
    for code in WAFER_2026:
        rows, nm, up = trade_cells(os.path.join(raw, "comext", f"{code}_monthly_eu.json"))
        names.update(nm)
        stamps[code] = up
        months = sorted({t for (t, f, d, p) in rows if f == "1" and p == EXTRA})
        imp = {"kg": 0, "eur": 0}
        exp = {"kg": 0, "eur": 0}
        origins = {}
        for m in months:
            total, named, unnamed = split(rows, m, "1", "EU27_2020")
            imp["kg"] += total["kg"]
            imp["eur"] += total["eur"]
            for p, r in named.items():
                o = origins.setdefault(p, {"kg": 0, "eur": 0})
                o["kg"] += r["kg"]
                o["eur"] += r["eur"]
            etotal, _, _ = split(rows, m, "2", "EU27_2020")
            exp["kg"] += etotal["kg"]
            exp["eur"] += etotal["eur"]
        mrows, nm, _ = trade_cells(os.path.join(raw, "comext", f"{code}_2026_members.json"))
        names.update(nm)
        members = {}
        for (t, f, d, p), r in mrows.items():
            if p == EXTRA:
                mm = members.setdefault(d, {"kg": 0, "eur": 0, "by_origin": {}})
                mm["kg"] += r["kg"]
                mm["eur"] += r["eur"]
        for (t, f, d, p), r in mrows.items():
            if p != EXTRA and p not in UNNAMED and d in members:
                o = members[d]["by_origin"].setdefault(p, {"kg": 0, "eur": 0})
                o["kg"] += r["kg"]
                o["eur"] += r["eur"]
        for d in members:
            members[d]["by_origin"] = dict(sorted(members[d]["by_origin"].items(), key=lambda x: -x[1]["kg"])[:4])
        trade["wafer_2026"][code] = {
            "first_month": months[0], "last_month": months[-1], "months": len(months),
            "imports": imp, "exports": exp,
            "by_origin": dict(sorted(origins.items(), key=lambda x: -x[1]["kg"])),
            "members": dict(sorted(((d, v) for d, v in members.items() if v["kg"] or v["eur"]), key=lambda x: -x[1]["kg"])),
        }
    ic = os.path.join(raw, "comext", "8542_annual_eu.json")
    if os.path.exists(ic):
        rows, nm, up = trade_cells(ic)
        names.update(nm)
        stamps["8542"] = up
        trade["ic_8542"] = {}
        for y in sorted({t for (t, _, _, _) in rows}):
            total, named, _ = split(rows, y, "1", "EU27_2020")
            trade["ic_8542"][y] = {"kg": total["kg"], "eur": total["eur"],
                                   "by_partner": {p: r for p, r in sorted(named.items(), key=lambda x: -x[1]["eur"])[:10]}}
    trade["updated"] = stamps
    trade["partner_names"] = {k: v for k, v in sorted(names.items()) if len(k) == 2}

    prod = {"datasets": PRODCOM, "rows": []}
    for ds, codes in PRODCOM.items():
        for code in codes:
            values, status, _, up = cells(os.path.join(raw, "prodcom", f"{ds}_{code}.json"))
            got = {}
            for c, v in values:
                got.setdefault((c["time"], c["reporter"]), {})[c["indicators"]] = v
            for (year, country), ind in sorted(got.items()):
                if country in ("EU15", "EU28"):
                    continue
                if not any(ind.get(k) not in (None, 0, "0") for k in ("PRODQNT", "PRODVAL", "PQNTFLAG", "PVALFLAG")):
                    continue
                prod["rows"].append({
                    "dataset": ds, "code": code, "year": year, "country": country,
                    "kg": ind.get("PRODQNT"), "kg_flag": ind.get("PQNTFLAG"), "kg_rounding_base": ind.get("PQNTBASE"),
                    "eur": ind.get("PRODVAL"), "eur_flag": ind.get("PVALFLAG"), "eur_rounding_base": ind.get("PVALBASE"),
                    "updated": up,
                })
    os.makedirs(DATA, exist_ok=True)
    for name, obj in (("eu_trade.json", trade), ("prodcom.json", prod)):
        with open(os.path.join(DATA, name), "w", encoding="utf-8", newline="\n") as f:
            json.dump(obj, f, ensure_ascii=False, indent=1)
            f.write("\n")
    print("wrote data/eu_trade.json and data/prodcom.json")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("usage: python silicon-chip/pull_comext_tables.py RAW_FOLDER")
    main(sys.argv[1])
