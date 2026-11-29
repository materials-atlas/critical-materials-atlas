"""Zinc trade by weight, and where six importing markets buy it, from the local BACI extract.

out/zinc_trade.json (written earlier by extract_baci.py) gives world exporter shares by value for the page's trade
table and is not rewritten here. This script gives, by customs weight, the world exporter and importer shares of four
traded forms of zinc (ores and concentrates, unwrought zinc not alloyed, unwrought zinc alloys, and waste and scrap)
and the supplier shares seen by six markets, so that a world share can be set beside each importer's own exposure.
The EU is one market: trade between member states is left out and its imports are those from outside the EU.

Concentrate (2608) is recorded by gross weight of ore and concentrate, not by zinc content.

Unwrought zinc carries flows whose tonnage cannot be right. The largest is Spain to Mexico in 2024 under 7901.11:
about 5.0 million tonnes at about US$10 a tonne, more than ten times Spain's whole smelter output. Flows of unwrought
zinc (7901) recorded at less than US$1,000 a tonne, under half the lowest annual average LME price of 2017 to 2024,
are left out of every share here and listed by year with their tonnage. Concentrate flows below US$300 a tonne are
kept but their tonnage is written out, because a persistent flow from Turkey to Iran is recorded at that level.

Reads BACI only through baci.py. No network access. Run from the repository root:
    python zinc-chain/extract_exposure.py
"""
from __future__ import annotations

import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import baci  # noqa: E402  the one door for BACI

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "out", "zinc_exposure.json")
YEARS = (2018, 2023, 2024)
SERIES = range(2017, 2025)
PRODUCTS = {
    "concentrate": {"label": "Zinc ores and concentrates", "codes": ["260800"]},
    "unwrought": {"label": "Unwrought zinc, not alloyed", "codes": ["790111", "790112"]},
    "high_grade": {"label": "Unwrought zinc, 99.99% or more", "codes": ["790111"]},
    "alloys": {"label": "Unwrought zinc alloys", "codes": ["790120"]},
    "scrap": {"label": "Zinc waste and scrap", "codes": ["790200"]},
}
EU27 = ["AT", "BE", "BG", "HR", "CY", "CZ", "DK", "EE", "FI", "FR", "DE", "GR", "HU", "IE", "IT", "LV", "LT", "LU", "MT", "NL", "PL",
        "PT", "RO", "SK", "SI", "ES", "SE"]
MARKETS = {"United States": ["US"], "European Union": EU27, "Japan": ["JP"], "South Korea": ["KR"], "India": ["IN"], "China": ["CN"]}
PLAIN = {"Russian Federation": "Russia", "USA": "United States", "Rep. of Korea": "South Korea", "Türkiye": "Turkey", "Viet Nam": "Vietnam",
         "China, Hong Kong SAR": "Hong Kong", "Dem. Rep. of the Congo": "DR Congo", "Dem. People's Rep. of Korea": "North Korea",
         "Bolivia (Plurinational State of)": "Bolivia", "Iran (Islamic Rep. of)": "Iran", "United Rep. of Tanzania": "Tanzania",
         "Lao People's Dem. Rep.": "Laos", "Côte d'Ivoire": "Cote d'Ivoire"}
NAMED = ("Peru", "Australia", "United States", "Mexico", "Bolivia", "Turkey", "Sweden", "Kazakhstan", "Russia", "South Africa", "Canada",
         "Eritrea", "India", "China", "South Korea", "Japan", "Spain", "Finland", "Belgium", "Netherlands", "Norway", "France", "Germany",
         "Iran", "Brazil", "Namibia", "Portugal", "Ireland", "Italy", "Poland", "Singapore", "Malaysia", "Taiwan", "Vietnam", "Thailand",
         "Hong Kong", "Saudi Arabia", "United Arab Emirates", "Indonesia", "Mongolia", "Cuba", "Burkina Faso", "Cote d'Ivoire",
         "Morocco", "Uzbekistan", "Bulgaria", "United Kingdom", "Pakistan", "Egypt", "Turkey", "Greece", "Argentina", "Chile")
METAL_FLOOR = 1000.0      # US dollars a tonne: unwrought zinc recorded below this is left out (see above)
CONC_LOW = 300.0          # US dollars a tonne: concentrate tonnage below this is written out, not removed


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
    out = {"source": "CEPII BACI V202601, based on UN Comtrade",
           "unit": "tonnes (customs weight; gross weight of ore and concentrate)",
           "years": list(YEARS), "products": {k: {"label": v["label"], "codes": v["codes"]} for k, v in PRODUCTS.items()},
           "markets": {k: ("EU27, imports from outside the EU" if k == "European Union" else "national imports") for k in MARKETS},
           "metal_floor_usd_per_t": METAL_FLOOR, "concentrate_low_usd_per_t": CONC_LOW,
           "by_year": {}, "series": {}, "left_out": {}}
    for year in SERIES:
        df = baci.year(year, codes=codes)
        df = df[df["i"].isin(names) & df["j"].isin(names)]
        df = df.assign(exporter=df["i"].map(names), importer=df["j"].map(names), ei=df["i"].map(iso2), ji=df["j"].map(iso2),
                       uv=df["v"] * 1000 / df["q"])     # BACI value is thousand US dollars
        bad = df["k"].str.startswith("7901") & (df["uv"] < METAL_FLOOR)
        dropped = df[bad].sort_values("q", ascending=False)
        out["left_out"][str(year)] = {
            "tonnes": round(float(dropped["q"].sum())), "kusd": round(float(dropped["v"].sum())),
            "largest": [{"exporter": r.exporter, "importer": r.importer, "code": r.k, "tonnes": round(r.q), "usd_per_t": round(r.uv)}
                        for r in dropped.head(5).itertuples()]}
        df = df[~bad]
        row = {}
        for key, product in PRODUCTS.items():
            d = df[df["k"].isin(product["codes"])]
            q = float(d["q"].sum())
            tr = d[(d["exporter"] == "Turkey") & (d["importer"] == "Iran")]
            row[key] = {"world_tonnes": round(q), "world_kusd": round(float(d["v"].sum())),
                        "china_import_share": round(float(d.loc[d["importer"] == "China", "q"].sum()) / q, 4) if q else None,
                        "china_export_share": round(float(d.loc[d["exporter"] == "China", "q"].sum()) / q, 4) if q else None,
                        "china_imports_t": round(float(d.loc[d["importer"] == "China", "q"].sum())),
                        "china_exports_t": round(float(d.loc[d["exporter"] == "China", "q"].sum())),
                        "tonnes_below_low_unit_value": round(float(d.loc[d["uv"] < CONC_LOW, "q"].sum())),
                        "turkey_to_iran_t": round(float(tr["q"].sum())), "turkey_to_iran_kusd": round(float(tr["v"].sum()))}
        out["series"][str(year)] = row
        if year not in YEARS:
            continue
        res = {}
        for key, product in PRODUCTS.items():
            d = df[df["k"].isin(product["codes"])]
            world = shares(d.groupby("exporter")["q"].sum())
            world["flows_without_weight"] = round(float(d["q"].isna().mean()), 4)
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
            for exporter in [t["name"] for t in world["top"][:5]] + ["Peru", "Australia", "United States", "Spain", "South Korea", "Canada"]:
                e = d[d["exporter"] == exporter]
                if len(e):
                    destinations[exporter] = shares(e.groupby("importer")["q"].sum(), n=5)
            res[key] = {"world": world, "importers": importers, "world_leader": leader, "markets": markets, "destinations": destinations}
        out["by_year"][str(year)] = res
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w", encoding="utf-8", newline="\n") as handle:
        json.dump(out, handle, ensure_ascii=False, indent=1)
        handle.write("\n")
    last = out["by_year"][str(YEARS[-1])]
    print("wrote zinc_exposure.json:", "; ".join(
        "%s %s %.0f%%" % (k, v["world_leader"], 100 * v["world"]["top"][0]["share"]) for k, v in last.items()))


if __name__ == "__main__":
    main()
