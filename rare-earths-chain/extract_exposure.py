"""Rare-earth trade by weight, by customs code, and where six importing markets buy, from the local BACI extract.

The page's trade-by-value table reads out/rare_earths_trade.json (written earlier by the shared extractor and
left as it is). This script gives, by customs net weight, for each six-digit code that holds rare earths: the
world exporter shares, the supplier shares seen by six importing markets, China's own exports by destination,
and where Myanmar's and other feed suppliers' shipments go. The EU is treated as one market: trade between
member states is left out and its imports are those from outside the EU.

The codes are mixed: 280530 holds all rare-earth metals with scandium and yttrium, alloyed or not; 284610
holds cerium compounds; 284690 holds every other rare-earth compound, from mixed carbonates to separated
oxides; 261220 is thorium ores and concentrates, the code under which monazite is traded. None of them
separates light from heavy rare earths. Weight is of the product, not of rare-earth oxide.

Reads BACI only through baci.py. No network access. Run from the repository root:
    python rare-earths-chain/extract_exposure.py
"""
from __future__ import annotations

import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import baci  # noqa: E402  the one door for BACI

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "out", "rare_earths_exposure.json")
YEARS = (2019, 2022, 2023, 2024)
PRODUCTS = {
    "metals": {"label": "Rare-earth metals, scandium and yttrium", "codes": ["280530"]},
    "cerium": {"label": "Cerium compounds", "codes": ["284610"]},
    "compounds": {"label": "Other rare-earth compounds", "codes": ["284690"]},
    "thorium_ores": {"label": "Thorium ores and concentrates (monazite)", "codes": ["261220"]},
}
EU27 = ["AT", "BE", "BG", "HR", "CY", "CZ", "DK", "EE", "FI", "FR", "DE", "GR", "HU", "IE", "IT", "LV", "LT", "LU", "MT", "NL", "PL",
        "PT", "RO", "SK", "SI", "ES", "SE"]
MARKETS = {"United States": ["US"], "European Union": EU27, "Japan": ["JP"], "South Korea": ["KR"], "India": ["IN"], "China": ["CN"]}
PLAIN = {"Russian Federation": "Russia", "USA": "United States", "Rep. of Korea": "South Korea", "Türkiye": "Turkey", "Viet Nam": "Vietnam",
         "China, Hong Kong SAR": "Hong Kong", "Lao People's Dem. Rep.": "Laos", "Dem. Rep. of the Congo": "DR Congo",
         "Iran (Islamic Rep. of)": "Iran"}
FEED = ("Myanmar", "Laos", "Malaysia", "Vietnam", "Madagascar", "Nigeria", "Thailand", "United States")


def shares(series, n=6):
    total = float(series.sum())
    top = series.sort_values(ascending=False)
    return {"tonnes": round(total), "hhi": round(float(((top / total) ** 2).sum()) * 10000) if total else None,
            "top": [{"name": k, "share": round(float(v / total), 4), "tonnes": round(float(v))} for k, v in top.head(n).items()] if total else []}


def main():
    frame = baci.countries()
    # former entities share ISO codes with their successors: keep the current ones only
    keep = {int(r.code) for r in frame.itertuples() if "(..." not in str(r.name)}
    names = {int(r.code): PLAIN.get(r.name, r.name) for r in frame.itertuples()}
    iso2 = {int(r.code): r.iso2 for r in frame.itertuples()}
    codes = [c for p in PRODUCTS.values() for c in p["codes"]]
    out = {"source": "CEPII BACI V202601 (HS17), based on UN Comtrade", "unit": "tonnes (customs net weight of the product, not rare-earth oxide)",
           "years": list(YEARS), "products": {k: {"label": v["label"], "codes": v["codes"]} for k, v in PRODUCTS.items()},
           "markets": {k: ("EU27, imports from outside the EU" if k == "European Union" else "national imports") for k in MARKETS},
           "by_year": {}}
    for year in YEARS:
        df = baci.year(year, codes=codes, nom="HS17")
        df = df[df["i"].isin(keep) & df["j"].isin(keep)]
        df = df.assign(exporter=df["i"].map(names), importer=df["j"].map(names), ei=df["i"].map(iso2), ji=df["j"].map(iso2))
        res = {}
        for key, product in PRODUCTS.items():
            d = df[df["k"].isin(product["codes"])]
            world = shares(d.groupby("exporter")["q"].sum(), n=8)
            world["usd"] = round(float(d["v"].sum()) * 1000)
            world["usd_by_exporter"] = {k: round(float(v) * 1000) for k, v in d.groupby("exporter")["v"].sum().sort_values(ascending=False).head(8).items()}
            world["flows_without_weight"] = round(float(d["q"].isna().mean()), 4) if len(d) else None
            world["importers"] = shares(d.groupby("importer")["q"].sum(), n=8)["top"]
            leader = world["top"][0]["name"] if world["top"] else None
            markets = {}
            for market, members in MARKETS.items():
                m = d[d["ji"].isin(members) & ~d["ei"].isin(members)]
                by = m.groupby("exporter")["q"].sum()
                rec = shares(by, n=4)
                rec["usd"] = round(float(m["v"].sum()) * 1000)
                rec["share_from_world_leader"] = round(float(by.get(leader, 0.0) / by.sum()), 4) if by.sum() else None
                rec["share_from_china"] = round(float(by.get("China", 0.0) / by.sum()), 4) if by.sum() else None
                markets[market] = rec
            cn = d[d["exporter"] == "China"].groupby("importer")["q"].sum()
            dest = {}
            for feeder in FEED:
                s = d[d["exporter"] == feeder].groupby("importer")["q"].sum()
                if s.sum() > 0:
                    dest[feeder] = {"tonnes": round(float(s.sum())), "share_to_china": round(float(s.get("China", 0.0) / s.sum()), 4),
                                    "top": shares(s, n=3)["top"]}
            res[key] = {"world": world, "world_leader": leader, "markets": markets, "china_exports": shares(cn, n=6), "feed_destinations": dest}
        out["by_year"][str(year)] = res
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w", encoding="utf-8", newline="\n") as handle:
        json.dump(out, handle, ensure_ascii=False, indent=1)
        handle.write("\n")
    last = out["by_year"][str(YEARS[-1])]
    print("wrote rare_earths_exposure.json:", "; ".join(
        "%s %s %.0f%% of %s t" % (k, last[k]["world_leader"], 100 * last[k]["world"]["top"][0]["share"], last[k]["world"]["tonnes"])
        for k in PRODUCTS if last[k]["world"]["top"]))


if __name__ == "__main__":
    main()
