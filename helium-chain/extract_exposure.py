"""Trade in rare gases other than argon (HS 2804.29) by weight, and where six importing markets buy it, from the
local BACI extract.

HS 2804.29 is a basket: helium, neon, krypton and xenon share one six-digit line, so nothing here is a helium series.
out/helium_trade.json (written earlier by extract_baci.py) gives world exporter shares by value for the page's trade
table and is not rewritten here. This script gives, by customs net weight and by value:
  - the world exporter and importer shares in 2019 and 2024;
  - the supplier shares seen by six markets, with the EU treated as one market (trade between member states left out);
  - where the leading exporters' shipments went, and each leading exporter's average value per kilogram;
  - a yearly series, 2017 to 2024, of world tonnage, the four largest exporters' tonnage, and China's imports by origin.

Reads BACI only through baci.py. No network access. Run from the repository root:
    python helium-chain/extract_exposure.py
"""
from __future__ import annotations

import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import baci  # noqa: E402  the one door for BACI

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "out", "helium_exposure.json")
CODE = "280429"
YEARS = (2019, 2024)
SERIES = tuple(range(2017, 2025))
EU27 = ["AT", "BE", "BG", "HR", "CY", "CZ", "DK", "EE", "FI", "FR", "DE", "GR", "HU", "IE", "IT", "LV", "LT", "LU", "MT", "NL", "PL",
        "PT", "RO", "SK", "SI", "ES", "SE"]
MARKETS = {"United States": ["US"], "European Union": EU27, "Japan": ["JP"], "South Korea": ["KR"], "India": ["IN"], "China": ["CN"]}
PLAIN = {"Russian Federation": "Russia", "USA": "United States", "Rep. of Korea": "South Korea", "Türkiye": "Turkey", "Viet Nam": "Vietnam",
         "China, Hong Kong SAR": "Hong Kong", "Other Asia, nes": "Taiwan", "United Rep. of Tanzania": "Tanzania"}
# countries whose exact share is stored whatever their rank, for sentences on the page
NAMED = ("Qatar", "United States", "Algeria", "Russia", "Canada", "Poland", "China", "Ukraine", "Germany", "France", "Netherlands",
         "Belgium", "United Kingdom", "Japan", "South Korea", "Taiwan", "India", "Singapore", "Hong Kong", "Australia", "Italy", "Spain",
         "United Arab Emirates", "Thailand", "Malaysia", "Brazil", "Mexico", "Turkey", "Vietnam")
DESTINATIONS = ("Qatar", "United States", "Algeria", "Russia", "Canada")


def shares(tonnes, n=8):
    total = float(tonnes.sum())
    top = tonnes.sort_values(ascending=False)
    return {"tonnes": round(total, 1), "hhi": round(float(((top / total) ** 2).sum()) * 10000) if total else None,
            "top": [{"name": k, "share": round(float(v / total), 4)} for k, v in top.head(n).items()] if total else [],
            "named": {k: round(float(top.get(k, 0.0) / total), 4) if total else 0.0 for k in NAMED}}


def main():
    frame = baci.countries()
    # map by numeric code; former entities, whose names carry "(...", share ISO codes with their successors
    live = [r for r in frame.itertuples() if r.name and "(..." not in r.name]
    names = {int(r.code): PLAIN.get(r.name, r.name) for r in live}
    iso2 = {int(r.code): r.iso2 for r in live}
    out = {"source": "CEPII BACI V202601, based on UN Comtrade", "code": CODE,
           "label": "Rare gases other than argon (helium, neon, krypton, xenon), HS 2804.29",
           "unit": "tonnes (customs net weight); value in thousand US dollars", "years": list(YEARS),
           "markets": {k: ("EU27, imports from outside the EU" if k == "European Union" else "national imports") for k in MARKETS},
           "by_year": {}, "series": {}}
    for year in SERIES:
        df = baci.year(year, codes=[CODE])
        df = df[df["i"].isin(names) & df["j"].isin(names)]
        df = df.assign(exporter=df["i"].map(names), importer=df["j"].map(names), ei=df["i"].map(iso2), ji=df["j"].map(iso2))
        ex = df.groupby("exporter")["q"].sum()
        cn = df[df["importer"] == "China"].groupby("exporter")["q"].sum()
        out["series"][str(year)] = {
            "world_tonnes": round(float(df["q"].sum()), 1), "world_kusd": round(float(df["v"].sum())),
            "exporters_t": {c: round(float(ex.get(c, 0.0)), 1) for c in ("Qatar", "United States", "Algeria", "Russia", "Canada", "Poland")},
            "china_imports_t": round(float(cn.sum()), 1),
            "china_imports_from_t": {c: round(float(cn.get(c, 0.0)), 1) for c in ("Qatar", "United States", "Russia", "Algeria", "Australia")},
            "flows_without_weight": round(float(df["q"].isna().mean()), 4)}
        if year not in YEARS:
            continue
        world = shares(ex)
        world["by_value"] = shares(df.groupby("exporter")["v"].sum())
        world["flows_without_weight"] = round(float(df["q"].isna().mean()), 4)
        w = df[df["q"].notna() & (df["q"] > 0)]
        g = w.groupby("exporter")[["v", "q"]].sum()
        world["usd_per_kg"] = {c: round(float(g.loc[c, "v"] / g.loc[c, "q"]), 2) for c in g.index if c in NAMED and g.loc[c, "q"] > 0}
        world["usd_per_kg_all"] = round(float(g["v"].sum() / g["q"].sum()), 2)
        importers = shares(df.groupby("importer")["q"].sum())
        leader = world["top"][0]["name"]
        markets = {}
        for market, members in MARKETS.items():
            m = df[df["ji"].isin(members) & ~df["ei"].isin(members)]
            by = m.groupby("exporter")["q"].sum()
            rec = shares(by, n=5)
            rec["share_from_world_leader"] = round(float(by.get(leader, 0.0) / by.sum()), 4) if by.sum() else None
            rec["by_value"] = shares(m.groupby("exporter")["v"].sum(), n=5)
            markets[market] = rec
        destinations = {e: shares(df[df["exporter"] == e].groupby("importer")["q"].sum(), n=6) for e in DESTINATIONS}
        out["by_year"][str(year)] = {"world": world, "importers": importers, "world_leader": leader, "markets": markets,
                                     "destinations": destinations}
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w", encoding="utf-8", newline="\n") as handle:
        json.dump(out, handle, ensure_ascii=False, indent=1)
        handle.write("\n")
    last = out["by_year"][str(YEARS[-1])]
    print("wrote helium_exposure.json: %s leads 2804.29 exports by weight with %.0f%% of %.0f t"
          % (last["world_leader"], 100 * last["world"]["top"][0]["share"], last["world"]["tonnes"]))


if __name__ == "__main__":
    main()
