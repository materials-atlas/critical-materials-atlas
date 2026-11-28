"""Nickel trade by weight, stage by stage, from the local BACI extract.

extract_baci.py gives world exporter shares by value for the page's trade table (out/nickel_trade.json).
This script gives, by customs net weight and for nine customs categories of nickel:
  - the world exporter and importer shares in 2019 and 2024;
  - the supplier shares seen by six importing markets, with the EU treated as one market
    (trade between member states left out, imports from outside the EU only);
  - where each leading exporter's shipments went;
  - a yearly series, 2012 to 2024, of world trade and of Indonesia's exports and imports.

Reads BACI only through baci.py. No network access. Run from the repository root:
    python nickel-chain/extract_trade.py
"""
from __future__ import annotations

import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import baci  # noqa: E402  the one door for BACI

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "out", "nickel_tonnage.json")
YEARS = (2019, 2024)
SERIES = tuple(range(2012, 2025))
PRODUCTS = {
    "ore": {"label": "Nickel ores and concentrates", "codes": ["260400"]},
    "ferronickel": {"label": "Ferronickel, including nickel pig iron", "codes": ["720260"]},
    "matte": {"label": "Nickel mattes", "codes": ["750110"]},
    "intermediates": {"label": "Nickel oxide sinters and other intermediate products", "codes": ["750120"]},
    "sulphate": {"label": "Nickel sulphates", "codes": ["283324"]},
    "metal": {"label": "Unwrought nickel, not alloyed", "codes": ["750210"]},
    "alloy": {"label": "Unwrought nickel alloys", "codes": ["750220"]},
    "oxides": {"label": "Nickel oxides and hydroxides", "codes": ["282540"]},
    "scrap": {"label": "Nickel waste and scrap", "codes": ["750300"]},
}
EU27 = ["AT", "BE", "BG", "HR", "CY", "CZ", "DK", "EE", "FI", "FR", "DE", "GR", "HU", "IE", "IT", "LV", "LT", "LU", "MT", "NL", "PL",
        "PT", "RO", "SK", "SI", "ES", "SE"]
MARKETS = {"United States": ["US"], "European Union": EU27, "Japan": ["JP"], "South Korea": ["KR"], "India": ["IN"], "China": ["CN"]}
ORIGINS = ("Indonesia", "Russia", "Philippines")   # origins whose share of each market's imports is stored for both years
WATCH = ("Indonesia", "Russia", "Philippines", "China", "Netherlands", "Norway")   # world shares stored whatever the rank
PLAIN = {"Russian Federation": "Russia", "USA": "United States", "Rep. of Korea": "South Korea", "Türkiye": "Turkey", "Viet Nam": "Vietnam",
         "China, Hong Kong SAR": "Hong Kong", "Solomon Isds": "Solomon Islands", "Dominican Rep.": "Dominican Republic",
         "Dem. Rep. of the Congo": "DR Congo", "United Rep. of Tanzania": "Tanzania"}


def nomenclature(year):
    """The classification each year is read in: the 2017 edition where it exists, the 2002 edition before."""
    return "HS17" if year >= 2017 else "HS02"


def shares(series, n=6):
    total = float(series.sum())
    top = series.sort_values(ascending=False)
    return {"tonnes": round(total), "hhi": round(float(((top / total) ** 2).sum()) * 10000) if total else None,
            "top": [{"name": k, "share": round(float(v / total), 4), "tonnes": round(float(v))} for k, v in top.head(n).items()] if total else []}


def main():
    frame = baci.countries()
    # countries are mapped by numeric code; former entities, whose names carry "(...", share ISO codes with
    # their successors and are left out of the ISO map
    names = {int(r.code): PLAIN.get(r.name, r.name) for r in frame.itertuples()}
    iso2 = {int(r.code): r.iso2 for r in frame.itertuples() if r.name and "(..." not in r.name}
    codes = [c for p in PRODUCTS.values() for c in p["codes"]]
    indonesia = next(code for code, name in names.items() if name == "Indonesia")
    out = {"source": "CEPII BACI V202601, based on UN Comtrade", "unit": "tonnes (customs net weight)", "years": list(YEARS),
           "series_years": list(SERIES), "nomenclature": {str(y): nomenclature(y) for y in SERIES},
           "products": {k: {"label": v["label"], "codes": v["codes"]} for k, v in PRODUCTS.items()},
           "markets": {k: ("EU27, imports from outside the EU" if k == "European Union" else "national imports") for k in MARKETS},
           "by_year": {}, "series": {}}
    for year in SERIES:
        df = baci.year(year, codes=codes, nom=nomenclature(year))
        df = df.assign(exporter=df["i"].map(names), importer=df["j"].map(names), ei=df["i"].map(iso2), ji=df["j"].map(iso2))
        row = {}
        for key, product in PRODUCTS.items():
            d = df[df["k"].isin(product["codes"])]
            row[key] = {"world_tonnes": round(float(d["q"].sum())), "world_usd_thousand": round(float(d["v"].sum())),
                        "indonesia_exports_tonnes": round(float(d.loc[d["i"] == indonesia, "q"].sum())),
                        "indonesia_imports_tonnes": round(float(d.loc[d["j"] == indonesia, "q"].sum()))}
        out["series"][str(year)] = row
        if year not in YEARS:
            continue
        res = {}
        for key, product in PRODUCTS.items():
            d = df[df["k"].isin(product["codes"])]
            by_exporter = d.groupby("exporter")["q"].sum()
            world = shares(by_exporter)
            world["flows_without_weight"] = round(float(d["q"].isna().mean()), 4)
            leader = world["top"][0]["name"] if world["top"] else None
            by_importer = d.groupby("importer")["q"].sum()
            importers = shares(by_importer)
            total = float(by_exporter.sum())
            world["named"] = {name: (round(float(by_exporter.get(name, 0.0) / total), 4) if total else None) for name in WATCH}
            importers["named"] = {name: (round(float(by_importer.get(name, 0.0) / total), 4) if total else None) for name in WATCH}
            markets = {}
            for market, members in MARKETS.items():
                m = d[d["ji"].isin(members) & ~d["ei"].isin(members)]
                by = m.groupby("exporter")["q"].sum()
                rec = shares(by, n=5)
                rec["share_of_world_trade"] = round(float(by.sum() / world["tonnes"]), 4) if world["tonnes"] else None
                rec["share_from_world_leader"] = round(float(by.get(leader, 0.0) / by.sum()), 4) if by.sum() else None
                rec["share_from"] = {origin: (round(float(by.get(origin, 0.0) / by.sum()), 4) if by.sum() else None) for origin in ORIGINS}
                markets[market] = rec
            destinations = {}
            for item in world["top"][:5]:
                e = d[d["exporter"] == item["name"]]
                destinations[item["name"]] = shares(e.groupby("importer")["q"].sum(), n=4)
            res[key] = {"world": world, "world_leader": leader, "importers": importers, "markets": markets,
                        "destinations_of_leading_exporters": destinations}
        out["by_year"][str(year)] = res
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w", encoding="utf-8", newline="\n") as handle:
        json.dump(out, handle, ensure_ascii=False, indent=1)
        handle.write("\n")
    last = out["by_year"][str(YEARS[-1])]
    print("wrote nickel_tonnage.json:", "; ".join(
        "%s %s %.0f%%" % (k, v["world_leader"], 100 * v["world"]["top"][0]["share"]) for k, v in last.items()))


if __name__ == "__main__":
    main()
