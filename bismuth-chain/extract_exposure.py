"""Bismuth trade by weight and where each large importer buys it, from the local BACI extract.

The page's trade-by-value table reads out/bismuth_trade.json (written earlier by the shared extractor and
left as it is). This script gives, by customs net weight, for HS 810600 (bismuth and articles thereof,
including waste and scrap; HS 2017, the nomenclature of the extract): the world exporter shares by year, the
supplier shares seen by six importing markets, where China's exports go and where China's imports come from.
The EU is treated as one market: trade between member states is left out and its imports are those from
outside the EU.

Reads BACI only through baci.py. No network access. Run from the repository root:
    python bismuth-chain/extract_exposure.py
"""
from __future__ import annotations

import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import baci  # noqa: E402  the one door for BACI

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "out", "bismuth_exposure.json")
YEARS = (2019, 2020, 2021, 2022, 2023, 2024)
CODE = "810600"
EU27 = ["AT", "BE", "BG", "HR", "CY", "CZ", "DK", "EE", "FI", "FR", "DE", "GR", "HU", "IE", "IT", "LV", "LT", "LU", "MT", "NL", "PL",
        "PT", "RO", "SK", "SI", "ES", "SE"]
MARKETS = {"United States": ["US"], "European Union": EU27, "Japan": ["JP"], "South Korea": ["KR"], "India": ["IN"], "China": ["CN"]}
PLAIN = {"Russian Federation": "Russia", "USA": "United States", "Rep. of Korea": "South Korea", "Türkiye": "Turkey", "Viet Nam": "Vietnam",
         "China, Hong Kong SAR": "Hong Kong", "Bolivia (Plurinational State of)": "Bolivia", "Lao People's Dem. Rep.": "Laos",
         "Iran (Islamic Rep. of)": "Iran"}
WATCH = ("Laos", "Vietnam", "South Korea", "Japan", "Bolivia", "Belgium", "Kazakhstan", "Peru", "Mexico", "Hong Kong")


def shares(series, n=8):
    total = float(series.sum())
    top = series.sort_values(ascending=False)
    return {"tonnes": round(total, 1), "hhi": round(float(((top / total) ** 2).sum()) * 10000) if total else None,
            "top": [{"name": k, "share": round(float(v / total), 4), "tonnes": round(float(v), 1)} for k, v in top.head(n).items()] if total else []}


def main():
    frame = baci.countries()
    # former entities share ISO codes with their successors: keep the current ones only
    keep = {int(r.code) for r in frame.itertuples() if "(..." not in str(r.name)}
    names = {int(r.code): PLAIN.get(r.name, r.name) for r in frame.itertuples()}
    iso2 = {int(r.code): r.iso2 for r in frame.itertuples()}
    out = {"source": "CEPII BACI V202601, based on UN Comtrade", "nomenclature": "HS 2017",
           "code": CODE, "label": "Bismuth and articles thereof, including waste and scrap",
           "unit": "tonnes (customs net weight of the product)", "years": list(YEARS),
           "markets": {k: ("EU27, imports from outside the EU" if k == "European Union" else "national imports") for k in MARKETS},
           "by_year": {}}
    for year in YEARS:
        df = baci.year(year, codes=[CODE])
        df = df[df["i"].isin(keep) & df["j"].isin(keep)]
        df = df.assign(exporter=df["i"].map(names), importer=df["j"].map(names), ei=df["i"].map(iso2), ji=df["j"].map(iso2))
        world = shares(df.groupby("exporter")["q"].sum(), n=12)
        world["usd"] = round(float(df["v"].sum()) * 1000)
        world["flows_without_weight"] = round(float(df["q"].isna().mean()), 4) if len(df) else None
        world["importers"] = shares(df.groupby("importer")["q"].sum(), n=10)["top"]
        leader = world["top"][0]["name"] if world["top"] else None
        markets = {}
        for market, members in MARKETS.items():
            m = df[df["ji"].isin(members) & ~df["ei"].isin(members)]
            by = m.groupby("exporter")["q"].sum()
            rec = shares(by, n=5)
            rec["usd"] = round(float(m["v"].sum()) * 1000)
            rec["share_from_world_leader"] = round(float(by.get(leader, 0.0) / by.sum()), 4) if by.sum() else None
            rec["share_from_china"] = round(float(by.get("China", 0.0) / by.sum()), 4) if by.sum() else None
            markets[market] = rec
        cn_x = df[df["exporter"] == "China"]
        cn_m = df[df["importer"] == "China"]
        exporters = df.groupby("exporter")["q"].sum()
        watch = {}
        for c in WATCH:
            s = df[df["exporter"] == c].groupby("importer")["q"].sum()
            if s.sum() > 0:
                watch[c] = {"tonnes": round(float(s.sum()), 1), "share_to_china": round(float(s.get("China", 0.0) / s.sum()), 4),
                            "top": shares(s, n=3)["top"]}
        eu_x = df[df["ei"].isin(EU27) & ~df["ji"].isin(EU27)]
        out["by_year"][str(year)] = {
            "world": world, "world_leader": leader, "markets": markets,
            "china_exports": dict(shares(cn_x.groupby("importer")["q"].sum(), n=8), usd=round(float(cn_x["v"].sum()) * 1000)),
            "china_imports": dict(shares(cn_m.groupby("exporter")["q"].sum(), n=8), usd=round(float(cn_m["v"].sum()) * 1000)),
            "eu27_exports_outside_eu": round(float(eu_x["q"].sum()), 1),
            "exporters_all": {k: round(float(v), 1) for k, v in exporters.sort_values(ascending=False).items() if v >= 1},
            "watch": watch,
        }
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w", encoding="utf-8", newline="\n") as handle:
        json.dump(out, handle, ensure_ascii=False, indent=1)
        handle.write("\n")
    last = out["by_year"][str(YEARS[-1])]
    print("wrote bismuth_exposure.json: %s %.0f%% of %s t of HS 810600 in %d" % (
        last["world_leader"], 100 * last["world"]["top"][0]["share"], last["world"]["tonnes"], YEARS[-1]))


if __name__ == "__main__":
    main()
