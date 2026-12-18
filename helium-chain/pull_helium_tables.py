"""Derive the study's EU trade, production and installed-base tables from saved Eurostat responses.

Reads the raw JSON-stat files written by fetch_comext_helium.py (a folder outside the repository, given on the
command line) and writes data/eu_trade.json, data/prodcom.json and data/mri_units.json. No network.
Usage, from the repository root:

    python helium-chain/pull_helium_tables.py RAW_FOLDER

RAW_FOLDER holds comext/<code>_<kind>.json, prodcom/<dataset>_<code>.json and E_goods/hlth_rs_medim_mri.json.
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
HELIUM, OTHER_RARE = "28042910", "28042990"
GOODS = ["90181300", "84717050", "85437090"]
MONTHLY_ORIGINS = ["QA", "DZ", "US", "CN", "RU", "AE", "GB", "CH"]
IND = {"VALUE_IN_EUROS": "eur", "QUANTITY_IN_100KG": "kg", "SUPPLEMENTARY_QUANTITY": "sup"}


def cells(path):
    with open(path, encoding="utf-8") as f:
        d = json.load(f)
    ids, sizes = d["id"], d["size"]
    cats = [{i: c for c, i in d["dimension"][k]["category"]["index"].items()} for k in ids]
    strides = [1] * len(ids)
    for i in range(len(ids) - 2, -1, -1):
        strides[i] = strides[i + 1] * sizes[i + 1]
    out = []
    for key, v in d["value"].items():
        n, coord = int(key), {}
        for dim, s, cat in zip(ids, strides, cats):
            coord[dim] = cat[n // s]
            n %= s
        out.append((coord, v))
    labels = {k: d["dimension"][k]["category"].get("label", {}) for k in ids}
    return out, labels, d.get("updated")


def trade_rows(path):
    """{(period, flow, reporter, partner): {eur, kg, sup}} for extra-EU partners and the extra-EU total."""
    values, labels, updated = cells(path)
    out = {}
    for c, v in values:
        p = c["partner"]
        if p != EXTRA and (len(p) != 2 or p in EU or p in INTRA_SPECIAL):
            continue
        r = out.setdefault((c["time"], c["flow"], c["reporter"], p), {"eur": 0, "kg": 0, "sup": 0})
        name = IND[c["indicators"]]
        r[name] = int(round(v * 100)) if name == "kg" else int(round(v))
    return out, labels.get("partner", {}), updated


def block(rows, period, flow, reporter, keep=None):
    total = rows.get((period, flow, reporter, EXTRA), {"eur": 0, "kg": 0, "sup": 0})
    named = {p: r for (t, f, d, p), r in rows.items()
             if t == period and f == flow and d == reporter and p != EXTRA and p not in UNNAMED and any(r.values())}
    unnamed = [r for (t, f, d, p), r in rows.items() if t == period and f == flow and d == reporter and p in UNNAMED]
    ranked = sorted(named.items(), key=lambda x: -x[1]["eur"])
    if keep:
        ranked = ranked[:keep]
    return {"eur": total["eur"], "kg": total["kg"], "sup": total["sup"],
            "by_partner": dict(ranked),
            "unnamed": {k: sum(r[k] for r in unnamed) for k in ("eur", "kg", "sup")}}


def main(raw):
    names, stamps = {}, {}
    trade = {"dataset": "Eurostat Comext DS-045409", "declarant": "EU27_2020 (extra-EU trade)",
             "units": {"eur": "statistical value, nominal euros", "kg": "net mass in kilograms (published in units of 100 kg)",
                       "sup": "supplementary quantity: cubic metres for CN 2804 29 10 and 2804 29 90; number of items for 8471 70 50; none for the other goods lines"},
             "annual": {}, "members": {}, "monthly": {}, "monthly_members": {}, "goods": {}}
    for code in (HELIUM, OTHER_RARE):
        rows, nm, up = trade_rows(os.path.join(raw, "comext", f"{code}_annual_eu.json"))
        names.update(nm)
        stamps[code] = up
        trade["annual"][code] = {y: {"imports": block(rows, y, "1", "EU27_2020"), "exports": block(rows, y, "2", "EU27_2020", keep=12)}
                                 for y in sorted({t for (t, _, _, _) in rows})}
    for y in [str(x) for x in range(2019, 2026)]:
        rows, nm, up = trade_rows(os.path.join(raw, "comext", f"{HELIUM}_annual_members_{y}.json"))
        names.update(nm)
        out = {}
        for m in sorted({d for (t, f, d, p) in rows}):
            imp = block(rows, y, "1", m, keep=6)
            exp = block(rows, y, "2", m, keep=4)
            if imp["eur"] or imp["kg"] or exp["eur"]:
                out[m] = {"imports": imp, "exports": exp}
        trade["members"][y] = out
    rows, nm, up = trade_rows(os.path.join(raw, "comext", f"{HELIUM}_monthly_eu.json"))
    names.update(nm)
    months = sorted({t for (t, f, d, p) in rows if f == "1" and p == EXTRA})
    series = {"months": months, "total": {k: [] for k in ("eur", "kg", "sup")}, "by_origin": {}}
    for o in MONTHLY_ORIGINS:
        series["by_origin"][o] = {k: [] for k in ("eur", "kg", "sup")}
    for m in months:
        b = block(rows, m, "1", "EU27_2020")
        for k in ("eur", "kg", "sup"):
            series["total"][k].append(b[k])
            for o in MONTHLY_ORIGINS:
                series["by_origin"][o][k].append(b["by_partner"].get(o, {k: 0})[k])
    trade["monthly"][HELIUM] = series
    for y in ("2024", "2025", "2026"):
        rows, nm, up = trade_rows(os.path.join(raw, "comext", f"{HELIUM}_monthly_members_{y}.json"))
        names.update(nm)
        for (t, f, d, p), r in rows.items():
            if p not in (EXTRA, "QA") or f != "1":
                continue
            mm = trade["monthly_members"].setdefault(d, {})
            mm.setdefault(t, {})["total" if p == EXTRA else "QA"] = r
    trade["monthly_members"] = {d: dict(sorted(v.items())) for d, v in sorted(trade["monthly_members"].items())}
    for code in GOODS:
        rows, nm, up = trade_rows(os.path.join(raw, "comext", f"{code}_annual_eu.json"))
        names.update(nm)
        stamps[code] = up
        trade["goods"][code] = {y: block(rows, y, "1", "EU27_2020", keep=6) for y in ("2019", "2023", "2024", "2025")}
    trade["updated"] = stamps
    trade["partner_names"] = {k: v for k, v in sorted(names.items()) if len(k) == 2}

    prod = {"dataset": "Eurostat PRODCOM DS-059358 (2019-2024) and DS-059367 (2025)", "product": "20.11.11.40 Helium",
            "unit": "cubic metres; values in euros", "rows": []}
    for ds in ("DS-059358", "DS-059367"):
        values, _, up = cells(os.path.join(raw, "prodcom", f"{ds}_20111140.json"))
        got = {}
        for c, v in values:
            got.setdefault((c["time"], c["reporter"]), {})[c["indicators"]] = v
        for (year, country), ind in sorted(got.items()):
            if country in ("EU15", "EU28") or (len(country) == 2 and country not in EU and country != "EU"):
                continue
            prod["rows"].append({"dataset": ds, "year": year, "country": country,
                                 "m3": ind.get("PRODQNT"), "m3_flag": ind.get("PQNTFLAG"), "m3_rounding_base": ind.get("PQNTBASE"),
                                 "eur": ind.get("PRODVAL"), "eur_flag": ind.get("PVALFLAG"), "updated": up})

    values, labels, up = cells(os.path.join(raw, "E_goods", "hlth_rs_medim_mri.json"))
    units = {}
    for c, v in values:
        if c["facility"] == "MRI" and c["icha_hp"] == "HP1_3" and c["unit"] == "NR":
            units.setdefault(c["time"], {})[c["geo"]] = v
    mri = {"dataset": "Eurostat hlth_rs_medim", "what": "magnetic resonance imaging units in hospitals and providers of ambulatory health care, number",
           "updated": up, "by_year": {y: dict(sorted(v.items())) for y, v in sorted(units.items())}}

    os.makedirs(DATA, exist_ok=True)
    for name, obj in (("eu_trade.json", trade), ("prodcom.json", prod), ("mri_units.json", mri)):
        with open(os.path.join(DATA, name), "w", encoding="utf-8", newline="\n") as f:
            json.dump(obj, f, ensure_ascii=False, indent=1)
            f.write("\n")
        print("wrote", name)


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("usage: python helium-chain/pull_helium_tables.py RAW_FOLDER")
    main(sys.argv[1])
