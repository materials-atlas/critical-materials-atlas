"""Cobalt trade by weight and by value, form by form, from the local BACI extract.

extract_baci.py gives world exporter shares by value for the page's trade table (out/cobalt_trade.json).
This script gives, for five customs categories of cobalt (HS 2017 subheadings):
  - the world exporter and importer shares in 2019 and 2024, by customs net weight and by value;
  - the supplier shares seen by six importing markets, with the EU treated as one market
    (trade between member states left out, imports from outside the EU only);
  - where each leading exporter's shipments went, and the average value per tonne of each leading exporter;
  - a yearly series, 2012 to 2024, of world trade and of the DR Congo's exports.

Reads BACI only through baci.py. No network access. Run from the repository root:
    python cobalt-chain/extract_exposure.py
"""
from __future__ import annotations

import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import baci  # noqa: E402  the one door for BACI

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "out", "cobalt_exposure.json")
YEARS = (2019, 2024)
SERIES = tuple(range(2012, 2025))
PRODUCTS = {
    "ore": {"label": "Cobalt ores and concentrates", "codes": ["260500"]},
    "intermediates": {"label": "Cobalt mattes and other intermediate products; unwrought cobalt; powders", "codes": ["810520"]},
    "oxides": {"label": "Cobalt oxides and hydroxides", "codes": ["282200"]},
    "scrap": {"label": "Cobalt waste and scrap", "codes": ["810530"]},
    "articles": {"label": "Wrought cobalt and articles of cobalt", "codes": ["810590"]},
}
EU27 = ["AT", "BE", "BG", "HR", "CY", "CZ", "DK", "EE", "FI", "FR", "DE", "GR", "HU", "IE", "IT", "LV", "LT", "LU", "MT", "NL", "PL",
        "PT", "RO", "SK", "SI", "ES", "SE"]
MARKETS = {"United States": ["US"], "European Union": EU27, "Japan": ["JP"], "South Korea": ["KR"], "India": ["IN"], "China": ["CN"]}
# origins whose share of each market's imports is stored for both years, by weight and by value
ORIGINS = ("DR Congo", "China", "Finland", "Canada", "Norway", "Japan", "Belgium", "Zambia", "Namibia", "Madagascar", "Morocco")
# world exporter and importer shares stored whatever the rank
WATCH = ("DR Congo", "China", "Finland", "Belgium", "Zambia", "Namibia", "Canada", "Norway", "Japan", "United States", "Indonesia",
         "Malaysia", "Morocco", "South Korea", "Netherlands")
PLAIN = {"Russian Federation": "Russia", "USA": "United States", "Rep. of Korea": "South Korea", "Türkiye": "Turkey", "Viet Nam": "Vietnam",
         "China, Hong Kong SAR": "Hong Kong", "Dem. Rep. of the Congo": "DR Congo", "Congo": "Republic of the Congo",
         "United Rep. of Tanzania": "Tanzania", "Lao People's Dem. Rep.": "Laos"}


def nomenclature(year):
    """The classification each year is read in: the 2017 edition where it exists, the 2002 edition before."""
    return "HS17" if year >= 2017 else "HS02"


def shares(series, n=6):
    total = float(series.sum())
    top = series.sort_values(ascending=False)
    return {"total": round(total), "hhi": round(float(((top / total) ** 2).sum()) * 10000) if total else None,
            "top": [{"name": k, "share": round(float(v / total), 4), "amount": round(float(v))} for k, v in top.head(n).items()] if total else []}


def basis(d, col):
    """World exporter, importer, market and destination shares on one basis: 'q' (tonnes) or 'v' (thousand USD)."""
    by_exporter = d.groupby("exporter")[col].sum()
    world = shares(by_exporter)
    leader = world["top"][0]["name"] if world["top"] else None
    total = float(by_exporter.sum())
    world["named"] = {name: (round(float(by_exporter.get(name, 0.0) / total), 4) if total else None) for name in WATCH}
    by_importer = d.groupby("importer")[col].sum()
    importers = shares(by_importer)
    importers["named"] = {name: (round(float(by_importer.get(name, 0.0) / total), 4) if total else None) for name in WATCH}
    markets = {}
    for market, members in MARKETS.items():
        m = d[d["ji"].isin(members) & ~d["ei"].isin(members)]
        by = m.groupby("exporter")[col].sum()
        rec = shares(by, n=5)
        rec["share_of_world_trade"] = round(float(by.sum() / total), 4) if total else None
        rec["share_from_world_leader"] = round(float(by.get(leader, 0.0) / by.sum()), 4) if by.sum() else None
        rec["share_from"] = {origin: (round(float(by.get(origin, 0.0) / by.sum()), 4) if by.sum() else None) for origin in ORIGINS}
        markets[market] = rec
    destinations = {}
    for item in world["top"][:5]:
        e = d[d["exporter"] == item["name"]]
        destinations[item["name"]] = shares(e.groupby("importer")[col].sum(), n=4)
    return {"world": world, "world_leader": leader, "importers": importers, "markets": markets, "destinations_of_leading_exporters": destinations}


def main():
    frame = baci.countries()
    # countries are mapped by numeric code; former entities, whose names carry "(...", share ISO codes with
    # their successors and are left out of the ISO map
    names = {int(r.code): PLAIN.get(r.name, r.name) for r in frame.itertuples()}
    iso2 = {int(r.code): r.iso2 for r in frame.itertuples() if r.name and "(..." not in r.name}
    codes = [c for p in PRODUCTS.values() for c in p["codes"]]
    drc = next(code for code, name in names.items() if name == "DR Congo")
    out = {"source": "CEPII BACI V202601, based on UN Comtrade", "units": {"q": "tonnes (customs net weight)", "v": "thousand US dollars"},
           "years": list(YEARS), "series_years": list(SERIES), "nomenclature": {str(y): nomenclature(y) for y in SERIES},
           "products": {k: {"label": v["label"], "codes": v["codes"]} for k, v in PRODUCTS.items()},
           "markets": {k: ("EU27, imports from outside the EU" if k == "European Union" else "national imports") for k in MARKETS},
           "by_year": {}, "series": {}}
    for year in SERIES:
        df = baci.year(year, codes=codes, nom=nomenclature(year))
        df = df.assign(exporter=df["i"].map(names), importer=df["j"].map(names), ei=df["i"].map(iso2), ji=df["j"].map(iso2))
        row = {}
        for key, product in PRODUCTS.items():
            d = df[df["k"].isin(product["codes"])]
            x = d[d["i"] == drc]
            row[key] = {"world_tonnes": round(float(d["q"].sum())), "world_usd_thousand": round(float(d["v"].sum())),
                        "drc_exports_tonnes": round(float(x["q"].sum())), "drc_exports_usd_thousand": round(float(x["v"].sum())),
                        "drc_exports_to_china_tonnes": round(float(x.loc[x["importer"] == "China", "q"].sum()))}
        out["series"][str(year)] = row
        if year not in YEARS:
            continue
        res = {}
        for key, product in PRODUCTS.items():
            d = df[df["k"].isin(product["codes"])]
            rec = {"weight": basis(d, "q"), "value": basis(d, "v"), "flows_without_weight": round(float(d["q"].isna().mean()), 4)}
            # average value per tonne of the leading exporters by weight (only flows that carry a weight)
            dw = d[d["q"].notna() & (d["q"] > 0)]
            unit = {}
            for item in rec["weight"]["world"]["top"][:6]:
                e = dw[dw["exporter"] == item["name"]]
                unit[item["name"]] = round(float(1000 * e["v"].sum() / e["q"].sum())) if e["q"].sum() else None
            rec["usd_per_tonne_of_leading_exporters"] = unit
            res[key] = rec
        out["by_year"][str(year)] = res
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w", encoding="utf-8", newline="\n") as handle:
        json.dump(out, handle, ensure_ascii=False, indent=1)
        handle.write("\n")
    last = out["by_year"][str(YEARS[-1])]
    print("wrote cobalt_exposure.json:", "; ".join(
        "%s %s %.0f%% by weight" % (k, v["weight"]["world_leader"], 100 * v["weight"]["world"]["top"][0]["share"]) for k, v in last.items()))


if __name__ == "__main__":
    main()
