"""Beryllium trade by value and by weight, and where six importing markets buy it, from the local BACI extract.

out/beryllium_trade.json (written earlier by extract_baci.py) gives world exporter shares by value for the page's
trade table and is not rewritten here. This script gives, for the three beryllium subheadings of the 2017
classification (8112.12 unwrought beryllium and powders, 8112.13 waste and scrap, 8112.19 other beryllium articles),
the world exporter and importer shares and the supplier shares seen by six markets, by value and by customs net
weight, so that a world share can be set beside each importer's own exposure. The EU is one market: trade between
member states is left out and its imports are those from outside the EU.

Value is the basis the page uses. The tonnage under these codes is small and carries flows priced like ore or
scrap, not metal: the script records the share of tonnes and of value in flows priced below USD 50,000 a tonne
(USD 50 a kilogram). That is below the value per kilogram of gross weight of beryllium-copper master alloy implied by
the USGS unit value for 2024 (USD 1,500 per kilogram of contained beryllium at an assumed 4% beryllium, about USD 60 a
kilogram), so a flow priced below it is unlikely to be beryllium metal.

Beryllium ores fall in 2617.90 and beryllium oxide in 2825.90, both shared with other materials; beryllium-copper
master alloy falls in 7405.00, shared with all other copper master alloys. None of these is read here.

Reads BACI only through baci.py. No network access. Run from the repository root:
    python beryllium-chain/extract_exposure.py
"""
from __future__ import annotations

import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import baci  # noqa: E402  the one door for BACI

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "out", "beryllium_exposure.json")
YEARS = (2019, 2021, 2023, 2024)
LOW_PRICE = 50000.0  # USD per tonne, see the module note
PRODUCTS = {
    "unwrought": {"label": "Unwrought beryllium and powders", "codes": ["811212"]},
    "scrap": {"label": "Beryllium waste and scrap", "codes": ["811213"]},
    "articles": {"label": "Other beryllium articles", "codes": ["811219"]},
}
EU27 = ["AT", "BE", "BG", "HR", "CY", "CZ", "DK", "EE", "FI", "FR", "DE", "GR", "HU", "IE", "IT", "LV", "LT", "LU", "MT", "NL", "PL",
        "PT", "RO", "SK", "SI", "ES", "SE"]
MARKETS = {"United States": ["US"], "European Union": EU27, "Japan": ["JP"], "South Korea": ["KR"], "India": ["IN"], "China": ["CN"]}
PLAIN = {"Russian Federation": "Russia", "USA": "United States", "Rep. of Korea": "South Korea", "Türkiye": "Turkey", "Viet Nam": "Vietnam",
         "China, Hong Kong SAR": "Hong Kong", "United Rep. of Tanzania": "Tanzania", "Dem. Rep. of the Congo": "DR Congo"}
# countries whose exact share is stored whatever their rank, for sentences on the page
NAMED = ("China", "Kazakhstan", "United States", "Russia", "Japan", "Germany", "France", "United Kingdom", "Latvia", "Madagascar",
         "Luxembourg", "Spain", "Nigeria", "Mozambique", "Brazil", "South Korea", "India", "Canada", "Netherlands", "Belgium",
         "Switzerland", "Italy", "Poland", "Malaysia", "Singapore", "Mexico", "Hungary", "Turkey")


def shares(series, n=6):
    total = float(series.sum())
    top = series.sort_values(ascending=False)
    return {"total": round(total, 1), "hhi": round(float(((top / total) ** 2).sum()) * 10000) if total else None,
            "top": [{"name": k, "share": round(float(v / total), 4)} for k, v in top.head(n).items()] if total else [],
            "named": {k: round(float(top.get(k, 0.0) / total), 4) if total else 0.0 for k in NAMED}}


def both(d, by, n=6):
    """Shares by weight (q, tonnes) and by value (v, thousand USD) of the same flows, grouped by `by`."""
    return {"weight": shares(d.groupby(by)["q"].sum(), n), "value": shares(d.groupby(by)["v"].sum(), n)}


def main():
    frame = baci.countries()
    # map by numeric code; former entities, whose names carry "(...", share ISO codes with their successors
    live = [r for r in frame.itertuples() if r.name and "(..." not in r.name]
    names = {int(r.code): PLAIN.get(r.name, r.name) for r in live}
    iso2 = {int(r.code): r.iso2 for r in live}
    codes = [c for p in PRODUCTS.values() for c in p["codes"]]
    out = {"source": "CEPII BACI V202601 (HS 2017 nomenclature), based on UN Comtrade",
           "unit": {"weight": "tonnes (customs net weight)", "value": "thousand US dollars"},
           "low_price_usd_per_tonne": LOW_PRICE,
           "years": list(YEARS), "products": {k: {"label": v["label"], "codes": v["codes"]} for k, v in PRODUCTS.items()},
           "markets": {k: ("EU27, imports from outside the EU" if k == "European Union" else "national imports") for k in MARKETS},
           "by_year": {}, "largest_flows": {}}
    for year in YEARS:
        df = baci.year(year, codes=codes)
        df = df[df["i"].isin(names) & df["j"].isin(names)]
        df = df.assign(exporter=df["i"].map(names), importer=df["j"].map(names), ei=df["i"].map(iso2), ji=df["j"].map(iso2))
        res, flows = {}, {}
        for key, product in PRODUCTS.items():
            d = df[df["k"].isin(product["codes"])]
            world = both(d, "exporter", n=8)
            world["flows"] = int(len(d))
            world["flows_without_weight"] = round(float(d["q"].isna().mean()), 4)
            priced = d[d["q"] > 0]
            low = priced[priced["v"] * 1000 / priced["q"] < LOW_PRICE]
            world["low_price_tonnes_share"] = round(float(low["q"].sum() / priced["q"].sum()), 4) if priced["q"].sum() else None
            world["low_price_value_share"] = round(float(low["v"].sum() / d["v"].sum()), 4) if d["v"].sum() else None
            unit = {}
            for name, g in priced.groupby("exporter"):
                if g["q"].sum() >= 0.1:
                    unit[name] = round(float(g["v"].sum() * 1000 / g["q"].sum()))
            importers = both(d, "importer", n=8)
            markets = {}
            for market, members in MARKETS.items():
                m = d[d["ji"].isin(members) & ~d["ei"].isin(members)]
                rec = both(m, "exporter", n=5)
                for basis, col in (("weight", "q"), ("value", "v")):
                    by = m.groupby("exporter")[col].sum()
                    leader = world[basis]["top"][0]["name"] if world[basis]["top"] else None
                    rec[basis]["world_leader"] = leader
                    rec[basis]["share_from_world_leader"] = round(float(by.get(leader, 0.0) / by.sum()), 4) if by.sum() else None
                    rec[basis]["share_from_china"] = round(float(by.get("China", 0.0) / by.sum()), 4) if by.sum() else None
                markets[market] = rec
            res[key] = {"world": world, "importers": importers, "markets": markets,
                        "unit_value_usd_per_t": dict(sorted(unit.items(), key=lambda kv: -float(priced.loc[priced["exporter"] == kv[0], "v"].sum()))[:12])}
            top = d.sort_values("v", ascending=False).head(8)
            heavy = d.sort_values("q", ascending=False).head(4)
            pick = top.index.union(heavy.index)
            flows[key] = [{"exporter": r.exporter, "importer": r.importer, "tonnes": round(float(r.q), 3) if r.q == r.q else None,
                           "kusd": round(float(r.v), 1), "usd_per_t": round(float(r.v * 1000 / r.q)) if r.q == r.q and r.q else None}
                          for r in d.loc[pick].sort_values("v", ascending=False).itertuples()]
        out["by_year"][str(year)] = res
        out["largest_flows"][str(year)] = flows
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w", encoding="utf-8", newline="\n") as handle:
        json.dump(out, handle, ensure_ascii=False, indent=1)
        handle.write("\n")
    last = out["by_year"][str(YEARS[-1])]
    print("wrote beryllium_exposure.json:", "; ".join(
        "%s %s %.0f%% by value of USD %.1f million" % (k, v["world"]["value"]["top"][0]["name"], 100 * v["world"]["value"]["top"][0]["share"],
                                                     v["world"]["value"]["total"] / 1000)
        for k, v in last.items()))


if __name__ == "__main__":
    main()
