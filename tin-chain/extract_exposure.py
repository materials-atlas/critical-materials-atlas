"""Tin trade by weight, and where six importing markets buy it, from the local BACI extract.

out/tin_trade.json (written earlier by extract_baci.py) gives world exporter shares by value for the page's trade table
and is not rewritten here. This script gives, by customs weight, the world exporter and importer shares of tin ores and
concentrates (2609, gross weight of concentrate), unwrought tin not alloyed (8001.10) and unwrought tin alloys
(8001.20), and the supplier shares seen by six markets, so that a world share can be set beside each importer's own
exposure. The EU is one market: trade between member states is left out and its imports are those from outside the EU.

BACI's concentrate line carries almost none of the concentrate that China reports importing from Myanmar (see the page);
the series below writes out, for each year, what BACI records from Myanmar to China so that the page can say so.

Reads BACI only through baci.py. No network access. Run from the repository root:
    python tin-chain/extract_exposure.py
"""
from __future__ import annotations

import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import baci  # noqa: E402  the one door for BACI

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "out", "tin_exposure.json")
YEARS = (2018, 2023, 2024)
SERIES = range(2015, 2025)
PRODUCTS = {
    "concentrate": {"label": "Tin ores and concentrates", "codes": ["260900"]},
    "unalloyed": {"label": "Unwrought tin, not alloyed", "codes": ["800110"]},
    "alloys": {"label": "Unwrought tin alloys", "codes": ["800120"]},
    "unwrought": {"label": "Unwrought tin, all (8001)", "codes": ["800110", "800120"]},
}
EU27 = ["AT", "BE", "BG", "HR", "CY", "CZ", "DK", "EE", "FI", "FR", "DE", "GR", "HU", "IE", "IT", "LV", "LT", "LU", "MT", "NL", "PL",
        "PT", "RO", "SK", "SI", "ES", "SE"]
MARKETS = {"United States": ["US"], "European Union": EU27, "Japan": ["JP"], "South Korea": ["KR"], "India": ["IN"], "China": ["CN"]}
PLAIN = {"Russian Federation": "Russia", "USA": "United States", "Rep. of Korea": "South Korea", "Türkiye": "Turkey", "Viet Nam": "Vietnam",
         "China, Hong Kong SAR": "Hong Kong", "Dem. Rep. of the Congo": "DR Congo", "Bolivia (Plurinational State of)": "Bolivia",
         "Lao People's Dem. Rep.": "Laos", "United Rep. of Tanzania": "Tanzania"}
# countries whose exact share is stored whatever their rank, for sentences on the page
NAMED = ("Indonesia", "Peru", "Bolivia", "Malaysia", "Thailand", "Brazil", "China", "Myanmar", "DR Congo", "Congo", "Rwanda", "Nigeria",
         "Australia", "Singapore", "Belgium", "Spain", "Netherlands", "Germany", "United States", "Japan", "South Korea", "India", "Vietnam",
         "Laos", "Russia", "Hong Kong", "Taiwan", "Poland", "United Kingdom", "Mexico", "Canada", "Hungary", "Italy", "France",
         "United Arab Emirates", "Switzerland")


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
    out = {"source": "CEPII BACI V202601, based on UN Comtrade", "unit": "tonnes (customs weight; gross weight of concentrate)",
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
            mm_cn = d[(d["exporter"] == "Myanmar") & (d["importer"] == "China")]
            row[key] = {"world_tonnes": round(q), "world_kusd": round(float(d["v"].sum())),
                        "china_import_tonnes": round(float(d.loc[d["importer"] == "China", "q"].sum())),
                        "china_import_share": round(float(d.loc[d["importer"] == "China", "q"].sum()) / q, 4) if q else None,
                        "indonesia_export_share": round(float(d.loc[d["exporter"] == "Indonesia", "q"].sum()) / q, 4) if q else None,
                        "myanmar_to_china_tonnes": round(float(mm_cn["q"].sum())),
                        "myanmar_to_china_kusd": round(float(mm_cn["v"].sum()))}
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
            for exporter in [t["name"] for t in world["top"][:4]] + ["Indonesia", "Peru", "Bolivia", "Malaysia", "Myanmar", "DR Congo"]:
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
    print("wrote tin_exposure.json:", "; ".join(
        "%s %s %.0f%%" % (k, v["world_leader"], 100 * v["world"]["top"][0]["share"]) for k, v in last.items()))


if __name__ == "__main__":
    main()
