"""Tantalum trade by weight and by value, form by form, from the local BACI extract.

extract_baci.py gave world exporter shares by value for the page's trade table (out/tantalum_trade.json, unchanged).
This script gives, for five customs categories (HS 2017 subheadings):
  - the world exporter and importer shares in 2019 and 2024, by customs net weight and by value;
  - the supplier shares seen by six importing markets, with the EU treated as one market
    (trade between member states left out, imports from outside the EU only);
  - where each leading exporter's shipments went, and the average value per tonne of each leading exporter;
  - a yearly series, 2012 to 2024, of world trade, of the exports of the DR Congo and Rwanda under 2615.90,
    and of the flows recorded between the two countries.

HS 2615.90 holds niobium, tantalum and vanadium ores together; nothing in BACI separates them.
Reads BACI only through baci.py. No network access. Run from the repository root:
    python tantalum-chain/extract_exposure.py
"""
from __future__ import annotations

import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import baci  # noqa: E402  the one door for BACI

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "out", "tantalum_exposure.json")
YEARS = (2019, 2024)
SERIES = tuple(range(2012, 2025))
PRODUCTS = {
    "ore": {"label": "Niobium, tantalum and vanadium ores and concentrates", "codes": ["261590"]},
    "unwrought": {"label": "Unwrought tantalum, including bars and rods obtained simply by sintering; powders", "codes": ["810320"]},
    "scrap": {"label": "Tantalum waste and scrap", "codes": ["810330"]},
    "wrought": {"label": "Other articles of tantalum", "codes": ["810390"]},
    "capacitors": {"label": "Fixed electrical capacitors, tantalum", "codes": ["853221"]},
}
EU27 = ["AT", "BE", "BG", "HR", "CY", "CZ", "DK", "EE", "FI", "FR", "DE", "GR", "HU", "IE", "IT", "LV", "LT", "LU", "MT", "NL", "PL",
        "PT", "RO", "SK", "SI", "ES", "SE"]
MARKETS = {"United States": ["US"], "European Union": EU27, "Japan": ["JP"], "South Korea": ["KR"], "India": ["IN"], "China": ["CN"]}
# origins whose share of each market's imports is stored for both years, by weight and by value
ORIGINS = ("Australia", "Rwanda", "DR Congo", "Brazil", "Mozambique", "Nigeria", "South Africa", "China", "United States", "Japan",
           "Germany", "Kazakhstan", "Thailand", "Indonesia", "Mexico", "El Salvador", "Czechia", "Hong Kong", "Malaysia")
# world exporter and importer shares stored whatever the rank
WATCH = ORIGINS + ("India", "South Korea", "Taiwan", "Singapore", "Philippines", "Israel")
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
    for item in world["top"][:6]:
        e = d[d["exporter"] == item["name"]]
        destinations[item["name"]] = shares(e.groupby("importer")[col].sum(), n=4)
    for name in ("Rwanda", "DR Congo"):
        if name not in destinations:
            e = d[d["exporter"] == name]
            if len(e):
                destinations[name] = shares(e.groupby("importer")[col].sum(), n=4)
    return {"world": world, "world_leader": leader, "importers": importers, "markets": markets, "destinations_of_leading_exporters": destinations}


def main():
    frame = baci.countries()
    # countries are mapped by numeric code; former entities, whose names carry "(...", share ISO codes with
    # their successors and are left out of the ISO map
    names = {int(r.code): PLAIN.get(r.name, r.name) for r in frame.itertuples()}
    iso2 = {int(r.code): r.iso2 for r in frame.itertuples() if r.name and "(..." not in r.name}
    codes = [c for p in PRODUCTS.values() for c in p["codes"]]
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
            rec = {"world_tonnes": round(float(d["q"].sum())), "world_usd_thousand": round(float(d["v"].sum()))}
            if key == "ore":
                for name, tag in (("DR Congo", "drc"), ("Rwanda", "rwanda")):
                    x = d[d["exporter"] == name]
                    rec[f"{tag}_exports_tonnes"] = round(float(x["q"].sum()))
                    rec[f"{tag}_exports_usd_thousand"] = round(float(x["v"].sum()))
                    rec[f"{tag}_exports_to_china_tonnes"] = round(float(x.loc[x["importer"] == "China", "q"].sum()))
                    m = d[d["importer"] == name]
                    rec[f"{tag}_imports_tonnes"] = round(float(m["q"].sum()))
                between = d[((d["exporter"] == "DR Congo") & (d["importer"] == "Rwanda")) | ((d["exporter"] == "Rwanda") & (d["importer"] == "DR Congo"))]
                rec["flows_between_drc_and_rwanda_tonnes"] = round(float(between["q"].sum()), 1)
                rec["flows_between_drc_and_rwanda_usd_thousand"] = round(float(between["v"].sum()), 1)
            row[key] = rec
        out["series"][str(year)] = row
        if year not in YEARS:
            continue
        res = {}
        for key, product in PRODUCTS.items():
            d = df[df["k"].isin(product["codes"])]
            rec = {"weight": basis(d, "q"), "value": basis(d, "v"), "flows_without_weight": round(float(d["q"].isna().mean()), 4)}
            # average value per tonne of the leading exporters by weight and by value (only flows that carry a weight)
            dw = d[d["q"].notna() & (d["q"] > 0)]
            unit = {}
            for item in rec["weight"]["world"]["top"][:6] + rec["value"]["world"]["top"][:6]:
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
    print("wrote tantalum_exposure.json:", "; ".join(
        "%s %s %.0f%% by weight, %s %.0f%% by value" % (k, v["weight"]["world_leader"], 100 * v["weight"]["world"]["top"][0]["share"],
                                                       v["value"]["world_leader"], 100 * v["value"]["world"]["top"][0]["share"]) for k, v in last.items()))


if __name__ == "__main__":
    main()
