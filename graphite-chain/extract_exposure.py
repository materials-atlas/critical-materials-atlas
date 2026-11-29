"""Graphite trade by weight, by form, and where each large importer buys, from the local BACI extract.

The page's trade-by-value table reads out/graphite_trade.json (written earlier by the shared extractor and
left as it is). This script gives, by customs net weight, for each traded form of graphite and for graphite
electrodes: the world exporter shares, the supplier shares seen by six importing markets, and, for natural
graphite in powder or flakes, where the main producing countries send it. The EU is treated as one market:
trade between member states is left out and its imports are those from outside the EU.

Reads BACI only through baci.py (HS 2017 tables). No network access. Run from the repository root:
    python graphite-chain/extract_exposure.py
"""
from __future__ import annotations

import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import baci  # noqa: E402  the one door for BACI

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "out", "graphite_exposure.json")
YEARS = (2019, 2022, 2023, 2024)
PRODUCTS = {
    "flake": {"label": "Natural graphite, powder or flakes", "codes": ["250410"]},
    "natural_other": {"label": "Natural graphite, other", "codes": ["250490"]},
    "synthetic": {"label": "Artificial graphite", "codes": ["380110"]},
    "preparations": {"label": "Graphite or carbon preparations and semi-manufactures, other", "codes": ["380190"]},
    "electrodes": {"label": "Carbon or graphite electrodes for furnaces", "codes": ["854511"]},
}
EU27 = ["AT", "BE", "BG", "HR", "CY", "CZ", "DK", "EE", "FI", "FR", "DE", "GR", "HU", "IE", "IT", "LV", "LT", "LU", "MT", "NL", "PL",
        "PT", "RO", "SK", "SI", "ES", "SE"]
MARKETS = {"United States": ["US"], "European Union": EU27, "Japan": ["JP"], "South Korea": ["KR"], "India": ["IN"], "China": ["CN"]}
PLAIN = {"Russian Federation": "Russia", "USA": "United States", "Rep. of Korea": "South Korea", "Türkiye": "Turkey", "Viet Nam": "Vietnam",
         "China, Hong Kong SAR": "Hong Kong", "United Rep. of Tanzania": "Tanzania", "Dem. People's Rep. of Korea": "North Korea"}
PRODUCERS = ("Mozambique", "Madagascar", "Tanzania", "Brazil", "Canada", "Norway", "India", "Sri Lanka")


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
    out = {"source": "CEPII BACI V202601 (HS 2017 tables), based on UN Comtrade",
           "unit": "tonnes (customs net weight, gross weight of the product)",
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
            world = shares(d.groupby("exporter")["q"].sum())
            world["usd"] = round(float(d["v"].sum()) * 1000)
            world["flows_without_weight"] = round(float(d["q"].isna().mean()), 4) if len(d) else None
            world["importers"] = shares(d.groupby("importer")["q"].sum(), n=8)["top"]
            leader = world["top"][0]["name"] if world["top"] else None
            markets = {}
            for market, members in MARKETS.items():
                m = d[d["ji"].isin(members) & ~d["ei"].isin(members)]
                by = m.groupby("exporter")["q"].sum()
                rec = shares(by, n=4)
                rec["share_from_world_leader"] = round(float(by.get(leader, 0.0) / by.sum()), 4) if by.sum() else None
                rec["share_from_china"] = round(float(by.get("China", 0.0) / by.sum()), 4) if by.sum() else None
                markets[market] = rec
            res[key] = {"world": world, "world_leader": leader, "markets": markets}
        # where the producing countries send natural graphite in powder or flakes
        fl = df[df["k"] == "250410"]
        dest = {}
        for producer in PRODUCERS:
            s = fl[fl["exporter"] == producer].groupby("importer")["q"].sum()
            if s.sum() > 0:
                dest[producer] = {"tonnes": round(float(s.sum())), "share_to_china": round(float(s.get("China", 0.0) / s.sum()), 4),
                                  "top": shares(s, n=3)["top"]}
        res["flake_destinations"] = dest
        res["china_flake_suppliers"] = shares(fl[fl["importer"] == "China"].groupby("exporter")["q"].sum(), n=6)
        res["china_flake_destinations"] = shares(fl[fl["exporter"] == "China"].groupby("importer")["q"].sum(), n=6)
        sy = df[df["k"] == "380110"]
        res["china_synthetic_destinations"] = shares(sy[sy["exporter"] == "China"].groupby("importer")["q"].sum(), n=6)
        out["by_year"][str(year)] = res
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w", encoding="utf-8", newline="\n") as handle:
        json.dump(out, handle, ensure_ascii=False, indent=1)
        handle.write("\n")
    last = out["by_year"][str(YEARS[-1])]
    print("wrote graphite_exposure.json:", "; ".join(
        "%s %s %.0f%% of %s t" % (k, last[k]["world_leader"], 100 * last[k]["world"]["top"][0]["share"], last[k]["world"]["tonnes"])
        for k in PRODUCTS if last[k]["world"]["top"]))


if __name__ == "__main__":
    main()
