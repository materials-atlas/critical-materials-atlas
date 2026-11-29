"""Lithium trade by weight, form by form, from the local BACI extract.

out/lithium_trade.json (written earlier by extract_baci.py) gives world exporter shares by value for the page's
trade table and is not rewritten here. This script gives, by customs net weight:
  - for lithium carbonate (HS 283691) and lithium oxide and hydroxide (HS 282520): the world exporter and
    importer shares in 2019 and 2024, the supplier shares seen by six importing markets (the EU treated as one
    market, trade between member states left out), and where the leading exporters ship;
  - for HS 253090, the customs basket "mineral substances not elsewhere specified" in which spodumene
    concentrate is declared together with other minerals: the same tables, read only as a basket;
  - a yearly series, 2017 to 2024, of world trade in each code and of selected flows (Australia's and
    Zimbabwe's basket exports and what share went to China, China's imports of each code).

Reads BACI only through baci.py, in the 2017 edition of the Harmonized System. No network access.
Run from the repository root:
    python lithium-chain/extract_trade.py
"""
from __future__ import annotations

import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import baci  # noqa: E402  the one door for BACI

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "out", "lithium_tonnage.json")
YEARS = (2019, 2024)
SERIES = tuple(range(2017, 2025))
PRODUCTS = {
    "carbonate": {"label": "Lithium carbonate", "codes": ["283691"]},
    "hydroxide": {"label": "Lithium oxide and hydroxide", "codes": ["282520"]},
    "basket": {"label": "Mineral substances not elsewhere specified (basket that holds spodumene concentrate)", "codes": ["253090"]},
}
EU27 = ["AT", "BE", "BG", "HR", "CY", "CZ", "DK", "EE", "FI", "FR", "DE", "GR", "HU", "IE", "IT", "LV", "LT", "LU", "MT", "NL", "PL",
        "PT", "RO", "SK", "SI", "ES", "SE"]
MARKETS = {"United States": ["US"], "European Union": EU27, "Japan": ["JP"], "South Korea": ["KR"], "India": ["IN"], "China": ["CN"]}
ORIGINS = ("Chile", "Argentina", "China", "Australia", "Zimbabwe", "United States")       # stored in every market, both years
WATCH = ("Chile", "Argentina", "China", "Australia", "Zimbabwe", "United States", "South Korea", "Japan", "Germany", "Belgium",
         "Netherlands", "Nigeria", "Brazil", "South Africa", "Canada", "Russia")             # world shares stored whatever the rank
SENDERS = ("Chile", "Argentina", "China", "Australia", "Zimbabwe")                         # destinations stored for these exporters
PLAIN = {"Russian Federation": "Russia", "USA": "United States", "Rep. of Korea": "South Korea", "Türkiye": "Turkey", "Viet Nam": "Vietnam",
         "China, Hong Kong SAR": "Hong Kong", "Dem. Rep. of the Congo": "DR Congo", "United Rep. of Tanzania": "Tanzania"}


def shares(series, n=6):
    total = float(series.sum())
    top = series.sort_values(ascending=False)
    return {"tonnes": round(total), "hhi": round(float(((top / total) ** 2).sum()) * 10000) if total else None,
            "top": [{"name": k, "share": round(float(v / total), 4), "tonnes": round(float(v))} for k, v in top.head(n).items()] if total else []}


def named(series, names):
    total = float(series.sum())
    return {n: (round(float(series.get(n, 0.0) / total), 4) if total else 0.0) for n in names}


def main():
    frame = baci.countries()
    # countries are mapped by numeric code; former entities, whose names carry "(...", share ISO codes with
    # their successors and are left out
    live = [r for r in frame.itertuples() if r.name and "(..." not in r.name]
    names = {int(r.code): PLAIN.get(r.name, r.name) for r in live}
    iso2 = {int(r.code): r.iso2 for r in live}
    codes = [c for p in PRODUCTS.values() for c in p["codes"]]
    out = {"source": "CEPII BACI V202601, based on UN Comtrade", "unit": "tonnes (customs net weight of the product, not lithium content)",
           "nomenclature": "HS17", "years": list(YEARS), "series_years": list(SERIES),
           "products": {k: {"label": v["label"], "codes": v["codes"]} for k, v in PRODUCTS.items()},
           "markets": {k: ("EU27, imports from outside the EU" if k == "European Union" else "national imports") for k in MARKETS},
           "by_year": {}, "series": {}}
    for year in SERIES:
        df = baci.year(year, codes=codes, nom="HS17")
        df = df[df["i"].isin(names) & df["j"].isin(names)]
        df = df.assign(exporter=df["i"].map(names), importer=df["j"].map(names), ei=df["i"].map(iso2), ji=df["j"].map(iso2))
        row = {}
        for key, product in PRODUCTS.items():
            d = df[df["k"].isin(product["codes"])]
            rec = {"world_tonnes": round(float(d["q"].sum())), "world_usd_thousand": round(float(d["v"].sum()))}
            for who in ("Australia", "Zimbabwe", "Chile", "Argentina", "China", "Nigeria"):
                x = d[d["exporter"] == who]
                rec[who] = {"exports_tonnes": round(float(x["q"].sum())), "exports_usd_thousand": round(float(x["v"].sum())),
                            "exports_to_china_tonnes": round(float(x.loc[x["importer"] == "China", "q"].sum())),
                            "imports_tonnes": round(float(d.loc[d["importer"] == who, "q"].sum()))}
            row[key] = rec
        out["series"][str(year)] = row
        if year not in YEARS:
            continue
        res = {}
        for key, product in PRODUCTS.items():
            d = df[df["k"].isin(product["codes"])]
            by_exporter = d.groupby("exporter")["q"].sum()
            by_importer = d.groupby("importer")["q"].sum()
            world = shares(by_exporter)
            world["named"] = named(by_exporter, WATCH)
            value = d.groupby("exporter")["v"].sum()
            world["usd_thousand"] = round(float(value.sum()))
            world["named_usd_thousand"] = {n: round(float(value.get(n, 0.0))) for n in WATCH}
            world["named_tonnes"] = {n: round(float(by_exporter.get(n, 0.0))) for n in WATCH}
            world["flows_without_weight"] = round(float(d["q"].isna().mean()), 4)
            importers = shares(by_importer)
            importers["named"] = named(by_importer, WATCH)
            leader = world["top"][0]["name"] if world["top"] else None
            markets = {}
            for market, members in MARKETS.items():
                m = d[d["ji"].isin(members) & ~d["ei"].isin(members)]
                by = m.groupby("exporter")["q"].sum()
                rec = shares(by, n=5)
                total = float(by.sum())
                rec["share_from_world_leader"] = round(float(by.get(leader, 0.0) / total), 4) if total else None
                rec["share_from"] = {o: (round(float(by.get(o, 0.0) / total), 4) if total else 0.0) for o in ORIGINS}
                markets[market] = rec
            dest = {}
            for sender in SENDERS:
                s = d[d["exporter"] == sender].groupby("importer")["q"].sum()
                dest[sender] = shares(s, n=5)
            res[key] = {"world": world, "importers": importers, "world_leader": leader, "markets": markets,
                        "destinations": dest}
        out["by_year"][str(year)] = res
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w", encoding="utf-8", newline="\n") as handle:
        json.dump(out, handle, ensure_ascii=False, indent=1)
        handle.write("\n")
    last = out["by_year"][str(YEARS[-1])]
    print("wrote lithium_tonnage.json:", "; ".join(
        "%s %s %.0f%%" % (k, v["world_leader"], 100 * v["world"]["top"][0]["share"]) for k, v in last.items()))


if __name__ == "__main__":
    main()
