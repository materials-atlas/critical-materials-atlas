"""Molybdenum trade by weight at each stage, and where six large importers buy, from the local BACI extract.

extract_baci.py gives world exporter shares by value for the page's trade table (out/molybdenum_trade.json, left as
it is). This script gives, by customs net weight, the exporter and importer shares of each molybdenum product, the
supplier shares seen by six importing markets, and the tonnes each named country exported and imported, so that the
mine, roasting, alloy and chemical stages can be kept apart. The EU is treated as one market: trade between member
states is left out and imports are those from outside the EU.

Reads BACI only through baci.py. Countries are mapped by numeric code; former entities, whose names contain "(...",
are skipped because they share ISO codes with their successors. No network access. Run from the repository root:
    python molybdenum-chain/extract_trade.py
"""
from __future__ import annotations

import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import baci  # noqa: E402  the one door for BACI

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "out", "molybdenum_tonnage.json")
YEARS = (2019, 2022, 2023, 2024)
PRODUCTS = {
    "concentrate": {"label": "Molybdenum concentrate, unroasted", "codes": ["261390"], "stage": "mine output"},
    "roasted": {"label": "Roasted concentrate (technical molybdic oxide)", "codes": ["261310"], "stage": "roasting"},
    "ferromolybdenum": {"label": "Ferromolybdenum", "codes": ["720270"], "stage": "alloy"},
    "oxides": {"label": "Molybdenum oxides and hydroxides", "codes": ["282570"], "stage": "chemicals"},
    "molybdates": {"label": "Molybdates", "codes": ["284170"], "stage": "chemicals"},
    "powder": {"label": "Molybdenum powder", "codes": ["810210"], "stage": "metal"},
    "unwrought": {"label": "Unwrought molybdenum, bars and rods by sintering", "codes": ["810294"], "stage": "metal"},
    "scrap": {"label": "Molybdenum waste and scrap", "codes": ["810297"], "stage": "scrap"},
}
EU27 = ["AT", "BE", "BG", "HR", "CY", "CZ", "DK", "EE", "FI", "FR", "DE", "GR", "HU", "IE", "IT", "LV", "LT", "LU", "MT", "NL", "PL",
        "PT", "RO", "SK", "SI", "ES", "SE"]
MARKETS = {"United States": ["US"], "European Union": EU27, "Japan": ["JP"], "South Korea": ["KR"], "India": ["IN"], "China": ["CN"]}
NAMED = ["China", "Chile", "Peru", "United States", "Mexico", "Armenia", "Mongolia", "Canada", "South Korea", "Netherlands", "Belgium",
         "United Kingdom", "Germany", "Japan", "India", "Thailand", "Kazakhstan", "Iran", "Uzbekistan", "Russia"]
PLAIN = {"Russian Federation": "Russia", "USA": "United States", "Rep. of Korea": "South Korea", "Türkiye": "Turkey", "Viet Nam": "Vietnam",
         "China, Hong Kong SAR": "Hong Kong", "Iran (Islamic Rep. of)": "Iran"}


def shares(series, n=6):
    total = float(series.sum())
    top = series.sort_values(ascending=False)
    return {"tonnes": round(total), "hhi": round(float(((top / total) ** 2).sum()) * 10000) if total else None,
            "top": [{"name": k, "share": round(float(v / total), 4), "tonnes": round(float(v))} for k, v in top.head(n).items()] if total else []}


def main():
    frame = baci.countries()
    keep = {int(r.code): r for r in frame.itertuples() if "(..." not in str(r.name)}
    names = {c: PLAIN.get(r.name, r.name) for c, r in keep.items()}
    iso2 = {c: r.iso2 for c, r in keep.items()}
    codes = [c for p in PRODUCTS.values() for c in p["codes"]]
    out = {"source": "CEPII BACI V202601, based on UN Comtrade", "unit": "tonnes (customs net weight)", "years": list(YEARS),
           "products": PRODUCTS,
           "markets": {k: ("EU27, imports from outside the EU" if k == "European Union" else "national imports") for k in MARKETS},
           "by_year": {}, "named_countries": {}}
    for year in YEARS:
        df = baci.year(year, codes=codes)
        df = df[df["i"].isin(names) & df["j"].isin(names)]
        df = df.assign(exporter=df["i"].map(names), importer=df["j"].map(names), ei=df["i"].map(iso2), ji=df["j"].map(iso2))
        res, named = {}, {}
        for key, product in PRODUCTS.items():
            d = df[df["k"].isin(product["codes"])]
            world = shares(d.groupby("exporter")["q"].sum(), n=8)
            world["flows_without_weight"] = round(float(d["q"].isna().mean()), 4) if len(d) else None
            world["usd"] = round(float(d["v"].sum()) * 1000)
            importers = shares(d.groupby("importer")["q"].sum(), n=8)
            leader = world["top"][0]["name"] if world["top"] else None
            markets = {}
            for market, members in MARKETS.items():
                m = d[d["ji"].isin(members) & ~d["ei"].isin(members)]
                by = m.groupby("exporter")["q"].sum()
                rec = shares(by)
                rec["share_from_world_leader"] = round(float(by.get(leader, 0.0) / by.sum()), 4) if by.sum() else None
                markets[market] = rec
            res[key] = {"world": world, "importers": importers, "world_leader": leader, "markets": markets}
            ex, im = d.groupby("exporter")["q"].sum(), d.groupby("importer")["q"].sum()
            for c in NAMED:
                named.setdefault(c, {})[key] = {"exports_t": round(float(ex.get(c, 0.0))), "imports_t": round(float(im.get(c, 0.0)))}
        out["by_year"][str(year)] = res
        out["named_countries"][str(year)] = named
        if year == YEARS[-1]:
            # who supplied the roasting and alloy hubs: suppliers of concentrate and roasted concentrate to named importers
            sup = {}
            for c in ("South Korea", "Netherlands", "Belgium", "United Kingdom", "China", "Chile", "Armenia", "Thailand"):
                sup[c] = {}
                for key in ("concentrate", "roasted"):
                    d = df[df["k"].isin(PRODUCTS[key]["codes"]) & (df["importer"] == c)]
                    sup[c][key] = shares(d.groupby("exporter")["q"].sum(), n=5)
            out["suppliers_of_named_importers"] = {"year": year, "countries": sup}
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w", encoding="utf-8", newline="\n") as handle:
        json.dump(out, handle, ensure_ascii=False, indent=1)
        handle.write("\n")
    last = out["by_year"][str(YEARS[-1])]
    print("wrote molybdenum_tonnage.json:", "; ".join(
        "%s %s %.0f%% of %s t" % (k, v["world_leader"], 100 * v["world"]["top"][0]["share"], f'{v["world"]["tonnes"]:,}')
        for k, v in last.items() if v["world"]["top"]))


if __name__ == "__main__":
    main()
