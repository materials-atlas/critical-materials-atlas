"""Copper trade by weight, and where six importing markets buy it, from the local BACI extract.

out/copper_trade.json (written earlier by extract_baci.py) gives world exporter shares by value for the page's
trade table and is not rewritten here. This script gives, by customs net weight, the world exporter and importer
shares of five traded forms of copper (concentrate, blister and anodes, refined copper, scrap and wire rod) and the
supplier shares seen by six markets, so that a world share can be set beside each importer's own exposure. The EU
is one market: trade between member states is left out and its imports are those from outside the EU.

Concentrate is recorded by gross weight, not by copper content. In 2019 to 2022 the BACI concentrate line carries
flows from Papua New Guinea to the Philippines and North Korea of about 20 to 40 million tonnes a year at a few
dollars a tonne; their tonnage is written out separately so that the page can say why 2018 is the base year.

Reads BACI only through baci.py. No network access. Run from the repository root:
    python copper-chain/extract_exposure.py
"""
from __future__ import annotations

import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import baci  # noqa: E402  the one door for BACI

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "out", "copper_exposure.json")
YEARS = (2018, 2023, 2024)          # 2018 is the last year before the concentrate tonnage defect (see above)
SERIES = range(2017, 2025)
PRODUCTS = {
    "concentrate": {"label": "Copper ores and concentrates", "codes": ["260300"]},
    "blister": {"label": "Unrefined copper and anodes", "codes": ["740200"]},
    "refined": {"label": "Refined copper, unwrought", "codes": ["740311", "740312", "740313", "740319"]},
    "cathode": {"label": "Cathodes and sections of cathodes", "codes": ["740311"]},
    "scrap": {"label": "Copper waste and scrap", "codes": ["740400"]},
    "wire_rod": {"label": "Refined copper wire, over 6 mm", "codes": ["740811"]},
}
EU27 = ["AT", "BE", "BG", "HR", "CY", "CZ", "DK", "EE", "FI", "FR", "DE", "GR", "HU", "IE", "IT", "LV", "LT", "LU", "MT", "NL", "PL",
        "PT", "RO", "SK", "SI", "ES", "SE"]
MARKETS = {"United States": ["US"], "European Union": EU27, "Japan": ["JP"], "South Korea": ["KR"], "India": ["IN"], "China": ["CN"]}
PLAIN = {"Russian Federation": "Russia", "USA": "United States", "Rep. of Korea": "South Korea", "Türkiye": "Turkey", "Viet Nam": "Vietnam",
         "China, Hong Kong SAR": "Hong Kong", "Dem. Rep. of the Congo": "DR Congo", "Dem. People's Rep. of Korea": "North Korea",
         "United Rep. of Tanzania": "Tanzania", "Lao People's Dem. Rep.": "Laos"}
# countries whose exact share is stored whatever their rank, for sentences on the page
NAMED = ("Chile", "Peru", "DR Congo", "Zambia", "China", "Japan", "South Korea", "India", "United States", "Switzerland", "Germany",
         "Indonesia", "Australia", "Kazakhstan", "Russia", "Canada", "Mexico", "Brazil", "Mongolia", "Panama", "Sweden", "Bulgaria",
         "Finland", "Spain", "Belgium", "Netherlands", "Malaysia", "Thailand", "Hong Kong", "Namibia", "Poland", "Philippines",
         "United Kingdom", "France", "United Arab Emirates", "Singapore", "Vietnam", "Pakistan", "Turkey", "Italy", "Congo",
         "Nigeria", "Saudi Arabia", "Taiwan")
LOW_UNIT_VALUE = 300.0   # US dollars a tonne: far below any copper concentrate; flags tonnage that cannot be right


def shares(series, n=8):
    total = float(series.sum())
    top = series.sort_values(ascending=False)
    return {"tonnes": round(total), "hhi": round(float(((top / total) ** 2).sum()) * 10000) if total else None,
            "top": [{"name": k, "share": round(float(v / total), 4)} for k, v in top.head(n).items()] if total else [],
            "named": {k: round(float(top.get(k, 0.0) / total), 4) if total else 0.0 for k in NAMED}}


def main():
    frame = baci.countries()
    # map by numeric code; former entities, whose names carry "(...", share ISO codes with their successors
    live = [r for r in frame.itertuples() if r.name and "(..." not in r.name]
    names = {int(r.code): PLAIN.get(r.name, r.name) for r in live}
    iso2 = {int(r.code): r.iso2 for r in live}
    codes = sorted({c for p in PRODUCTS.values() for c in p["codes"]})
    out = {"source": "CEPII BACI V202601, based on UN Comtrade", "unit": "tonnes (customs net weight; gross weight of concentrate)",
           "years": list(YEARS), "products": {k: {"label": v["label"], "codes": v["codes"]} for k, v in PRODUCTS.items()},
           "markets": {k: ("EU27, imports from outside the EU" if k == "European Union" else "national imports") for k in MARKETS},
           "by_year": {}, "series": {}}
    for year in SERIES:
        df = baci.year(year, codes=codes)
        df = df[df["i"].isin(names) & df["j"].isin(names)]
        df = df.assign(exporter=df["i"].map(names), importer=df["j"].map(names), ei=df["i"].map(iso2), ji=df["j"].map(iso2))
        row = {}
        for key, product in PRODUCTS.items():
            d = df[df["k"].isin(product["codes"])]
            q = float(d["q"].sum())
            uv = d["v"] * 1000 / d["q"]       # BACI value is thousand US dollars
            png = d[(d["exporter"] == "Papua New Guinea") & d["importer"].isin(["Philippines", "North Korea"])]
            row[key] = {"world_tonnes": round(q), "world_kusd": round(float(d["v"].sum())),
                        "china_import_share": round(float(d.loc[d["importer"] == "China", "q"].sum()) / q, 4) if q else None,
                        "tonnes_below_low_unit_value": round(float(d.loc[uv < LOW_UNIT_VALUE, "q"].sum())),
                        "png_to_philippines_and_north_korea_t": round(float(png["q"].sum())),
                        "png_to_philippines_and_north_korea_kusd": round(float(png["v"].sum()))}
        out["series"][str(year)] = row
        if year not in YEARS:
            continue
        res = {}
        for key, product in PRODUCTS.items():
            d = df[df["k"].isin(product["codes"])]
            world = shares(d.groupby("exporter")["q"].sum())
            world["flows_without_weight"] = round(float(d["q"].isna().mean()), 4)
            world["value_share_without_weight"] = round(float(d.loc[d["q"].isna(), "v"].sum() / d["v"].sum()), 4) if d["v"].sum() else None
            importers = shares(d.groupby("importer")["q"].sum())
            leader = world["top"][0]["name"] if world["top"] else None
            markets = {}
            for market, members in MARKETS.items():
                m = d[d["ji"].isin(members) & ~d["ei"].isin(members)]
                by = m.groupby("exporter")["q"].sum()
                rec = shares(by, n=5)
                rec["share_from_world_leader"] = round(float(by.get(leader, 0.0) / by.sum()), 4) if by.sum() else None
                markets[market] = rec
            destinations = {}
            for exporter in [t["name"] for t in world["top"][:4]] + ["Chile", "Peru", "DR Congo", "Zambia", "United States"]:
                e = d[d["exporter"] == exporter]
                if len(e):
                    destinations[exporter] = shares(e.groupby("importer")["q"].sum(), n=5)
            res[key] = {"world": world, "importers": importers, "world_leader": leader, "markets": markets,
                        "destinations": destinations}
        out["by_year"][str(year)] = res
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w", encoding="utf-8", newline="\n") as handle:
        json.dump(out, handle, ensure_ascii=False, indent=1)
        handle.write("\n")
    last = out["by_year"][str(YEARS[-1])]
    print("wrote copper_exposure.json:", "; ".join(
        "%s %s %.0f%%" % (k, v["world_leader"], 100 * v["world"]["top"][0]["share"]) for k, v in last.items()))


if __name__ == "__main__":
    main()
