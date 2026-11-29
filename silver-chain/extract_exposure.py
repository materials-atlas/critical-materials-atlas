"""Silver trade by weight and by value, and where six importing markets buy it, from the local BACI extract.

out/silver_trade.json (written earlier by extract_baci.py) gives world exporter shares by value for the page's trade
table and is not rewritten here. This script gives, for four customs lines (silver ores and concentrates, silver
powder, unwrought silver and semi-manufactured silver), world exporter and importer shares by customs weight and by
value, and the supplier shares seen by six markets, so that a world share can be set beside each importer's own
exposure. The EU is one market: trade between member states is left out and its imports are those from outside the EU.

Weights are customs net weights of the goods: for concentrate the weight of the concentrate, for the metal lines the
weight of the metal or alloy, whatever its fineness. Silver bars bought for investment are recorded on the same line
as metal for industry (7106.91). A flow of unwrought silver whose unit value is under a third of the year's average
silver price cannot be fine silver at its recorded weight; such tonnage is counted separately so that the page can
leave it out of shares by weight and say so.

Reads BACI only through baci.py. No network access. Run from the repository root:
    python silver-chain/extract_exposure.py
"""
from __future__ import annotations

import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import baci  # noqa: E402  the one door for BACI

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "out", "silver_exposure.json")
YEARS = (2018, 2023, 2024)
SERIES = range(2018, 2025)
PRODUCTS = {
    "concentrate": {"label": "Silver ores and concentrates", "codes": ["261610"]},
    "powder": {"label": "Silver powder", "codes": ["710610"]},
    "unwrought": {"label": "Unwrought silver", "codes": ["710691"]},
    "semi": {"label": "Semi-manufactured silver", "codes": ["710692"]},
}
# USGS average silver price, US dollars per troy ounce (Minerals Yearbook 2022 table 1 for 2018-22; Mineral Commodity
# Summaries 2026 for 2023-24). One troy ounce is 31.1035 grams.
PRICE_USD_OZ = {2018: 15.73, 2019: 16.24, 2020: 20.58, 2021: 25.23, 2022: 21.88, 2023: 23.54, 2024: 28.37}
OZ_PER_KG = 32.1507
FLOORED = ("unwrought",)   # the price floor applies to unwrought silver only: concentrate, powder and semi-manufactures carry other
                           # metals or alloys, so their unit value is not a test of their recorded weight
EU27 = ["AT", "BE", "BG", "HR", "CY", "CZ", "DK", "EE", "FI", "FR", "DE", "GR", "HU", "IE", "IT", "LV", "LT", "LU", "MT", "NL", "PL",
        "PT", "RO", "SK", "SI", "ES", "SE"]
MARKETS = {"United States": ["US"], "European Union": EU27, "Japan": ["JP"], "South Korea": ["KR"], "India": ["IN"], "China": ["CN"]}
PLAIN = {"Russian Federation": "Russia", "USA": "United States", "Rep. of Korea": "South Korea", "Türkiye": "Turkey", "Viet Nam": "Vietnam",
         "China, Hong Kong SAR": "Hong Kong", "Dem. Rep. of the Congo": "DR Congo", "Bolivia (Plurinational State of)": "Bolivia",
         "United Rep. of Tanzania": "Tanzania", "Lao People's Dem. Rep.": "Laos", "Rep. of Moldova": "Moldova"}
# countries whose exact share is stored whatever their rank, for sentences on the page
NAMED = ("Mexico", "Peru", "Bolivia", "China", "Russia", "Australia", "Argentina", "Chile", "Mongolia", "United States", "Canada",
         "Spain", "Cuba", "Kazakhstan", "Poland", "Japan", "South Korea", "India", "Hong Kong", "United Kingdom", "Switzerland",
         "United Arab Emirates", "Germany", "Belgium", "Italy", "Turkey", "Taiwan", "Singapore", "Armenia", "Thailand", "Czechia",
         "Malaysia", "Bulgaria", "Sweden", "Namibia", "Uzbekistan", "Austria", "France", "Netherlands")


def shares(series, n=8):
    total = float(series.sum())
    top = series.sort_values(ascending=False)
    return {"total": round(total, 1), "hhi": round(float(((top / total) ** 2).sum()) * 10000) if total else None,
            "top": [{"name": k, "share": round(float(v / total), 4)} for k, v in top.head(n).items()] if total else [],
            "named": {k: round(float(top.get(k, 0.0) / total), 4) if total else 0.0 for k in NAMED}}


def side(d, col):
    """World exporters and importers, each market's suppliers and the leaders' destinations, on one measure."""
    world = shares(d.groupby("exporter")[col].sum())
    importers = shares(d.groupby("importer")[col].sum())
    leader = world["top"][0]["name"] if world["top"] else None
    markets = {}
    for market, members in MARKETS.items():
        m = d[d["ji"].isin(members) & ~d["ei"].isin(members)]
        by = m.groupby("exporter")[col].sum()
        rec = shares(by, n=5)
        rec["share_from_world_leader"] = round(float(by.get(leader, 0.0) / by.sum()), 4) if by.sum() else None
        markets[market] = rec
    destinations = {}
    for exporter in [t["name"] for t in world["top"][:5]] + ["Mexico", "Peru", "China", "Russia", "United Kingdom", "Switzerland"]:
        e = d[d["exporter"] == exporter]
        if len(e) and exporter not in destinations:
            destinations[exporter] = shares(e.groupby("importer")[col].sum(), n=5)
    return {"world": world, "importers": importers, "world_leader": leader, "markets": markets, "destinations": destinations}


def main():
    frame = baci.countries()
    # map by numeric code; former entities, whose names carry "(...", share ISO codes with their successors
    live = [r for r in frame.itertuples() if r.name and "(..." not in r.name]
    names = {int(r.code): PLAIN.get(r.name, r.name) for r in live}
    iso2 = {int(r.code): r.iso2 for r in live}
    codes = sorted({c for p in PRODUCTS.values() for c in p["codes"]})
    out = {"source": "CEPII BACI V202601, based on UN Comtrade",
           "unit": "tonnes (customs net weight of the goods, not silver content) and thousand US dollars",
           "years": list(YEARS), "products": {k: {"label": v["label"], "codes": v["codes"]} for k, v in PRODUCTS.items()},
           "markets": {k: ("EU27, imports from outside the EU" if k == "European Union" else "national imports") for k in MARKETS},
           "price_usd_per_troy_ounce": PRICE_USD_OZ,
           "low_unit_value_rule": "unwrought silver flows priced under one third of the year's average silver price per kilogram",
           "by_year": {}, "series": {}}
    for year in SERIES:
        df = baci.year(year, codes=codes)
        df = df[df["i"].isin(names) & df["j"].isin(names)]
        df = df.assign(exporter=df["i"].map(names), importer=df["j"].map(names), ei=df["i"].map(iso2), ji=df["j"].map(iso2))
        floor = PRICE_USD_OZ[year] * OZ_PER_KG / 3          # US dollars a kilogram
        row = {}
        for key, product in PRODUCTS.items():
            d = df[df["k"].isin(product["codes"])]
            q, v = float(d["q"].sum()), float(d["v"].sum())
            uv = d["v"] / d["q"]                              # thousand dollars per tonne = dollars per kilogram
            low = d[uv < (floor if key in FLOORED else -1.0)]     # a negative floor selects nothing
            biggest_low = low.sort_values("q", ascending=False).head(3)
            row[key] = {"world_tonnes": round(q, 1), "world_kusd": round(v), "unit_value_usd_per_kg": round(v / q, 1) if q else None,
                        "china_import_share_tonnes": round(float(d.loc[d["importer"] == "China", "q"].sum()) / q, 4) if q else None,
                        "china_import_share_value": round(float(d.loc[d["importer"] == "China", "v"].sum()) / v, 4) if v else None,
                        "low_unit_value_floor_usd_per_kg": round(floor, 1),
                        "tonnes_below_floor": round(float(low["q"].sum()), 1), "kusd_below_floor": round(float(low["v"].sum())),
                        "largest_flows_below_floor": [{"exporter": r.exporter, "importer": r.importer, "tonnes": round(float(r.q), 1),
                                                       "kusd": round(float(r.v)), "usd_per_kg": round(float(r.v / r.q), 1)}
                                                      for r in biggest_low.itertuples()]}
        out["series"][str(year)] = row
        if year not in YEARS:
            continue
        res = {}
        for key, product in PRODUCTS.items():
            d = df[df["k"].isin(product["codes"])]
            uv = d["v"] / d["q"]
            cut = uv < (floor if key in FLOORED else -1.0)
            clean = d[~cut].copy()                             # rows without weight stay in; they add nothing to tonnage
            res[key] = {"by_weight": side(clean, "q"), "by_value": side(d, "v"),
                        "flows_without_weight": round(float(d["q"].isna().mean()), 4),
                        "value_share_without_weight": round(float(d.loc[d["q"].isna(), "v"].sum() / d["v"].sum()), 4) if d["v"].sum() else None,
                        "tonnes_left_out_below_floor": round(float(d.loc[cut, "q"].sum()), 1)}
        out["by_year"][str(year)] = res
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w", encoding="utf-8", newline="\n") as handle:
        json.dump(out, handle, ensure_ascii=False, indent=1)
        handle.write("\n")
    last = out["by_year"][str(YEARS[-1])]
    print("wrote silver_exposure.json:", "; ".join(
        "%s %s %.0f%% by weight, %s %.0f%% by value" % (k, v["by_weight"]["world_leader"], 100 * v["by_weight"]["world"]["top"][0]["share"],
                                                         v["by_value"]["world_leader"], 100 * v["by_value"]["world"]["top"][0]["share"])
        for k, v in last.items()))


if __name__ == "__main__":
    main()
