"""Trade in strontium carbonate and in the two customs baskets that hold other strontium goods, by weight and by value,
and where six importing markets buy them, from the local BACI extract.

Three HS 2017 lines are kept apart:
  - 283692 strontium carbonate: the one six-digit line that holds a strontium product alone;
  - 253090 mineral substances not elsewhere specified: a basket. Celestite (strontium sulphate ore) is classified here
    and has no six-digit line of its own, so every figure for this line is for the whole basket, not for celestite;
  - 281640 oxides, hydroxides and peroxides of strontium or barium: strontium and barium together.
out/strontium_trade.json (written earlier by extract_baci.py) gives world exporter shares by value for the page's trade
table and is not rewritten here. This script gives, for each line:
  - the world exporter and importer shares in 2019 and 2024, by customs net weight and by value;
  - value per tonne by exporter;
  - the supplier shares seen by six markets, with the EU treated as one market (trade between member states left out);
  - where the main exporters' shipments went;
  - a yearly series, 2017 to 2024, of world tonnage and value and selected exporters' tonnage.

Reads BACI only through baci.py. No network access. Run from the repository root:
    python strontium-chain/extract_exposure.py
"""
from __future__ import annotations

import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import baci  # noqa: E402  the one door for BACI

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "out", "strontium_exposure.json")
GROUPS = {
    "carbonate": {"label": "Strontium carbonate", "codes": ["283692"]},
    "basket": {"label": "Mineral substances not elsewhere specified (basket that holds celestite)", "codes": ["253090"]},
    "oxides": {"label": "Oxides, hydroxides and peroxides of strontium or barium", "codes": ["281640"]},
}
YEARS = (2019, 2024)
SERIES = tuple(range(2017, 2025))
EU27 = ["AT", "BE", "BG", "HR", "CY", "CZ", "DK", "EE", "FI", "FR", "DE", "GR", "HU", "IE", "IT", "LV", "LT", "LU", "MT", "NL", "PL",
        "PT", "RO", "SK", "SI", "ES", "SE"]
MARKETS = {"United States": ["US"], "European Union": EU27, "Japan": ["JP"], "South Korea": ["KR"], "India": ["IN"], "China": ["CN"]}
PLAIN = {"Russian Federation": "Russia", "USA": "United States", "Rep. of Korea": "South Korea", "Türkiye": "Turkey", "Viet Nam": "Vietnam",
         "China, Hong Kong SAR": "Hong Kong", "Other Asia, nes": "Taiwan", "Iran (Islamic Rep. of)": "Iran",
         "United Rep. of Tanzania": "Tanzania", "Bolivia (Plurinational State of)": "Bolivia"}
# countries whose exact share is stored whatever their rank, for sentences on the page
NAMED = ("Iran", "China", "Spain", "Mexico", "Argentina", "Turkey", "Germany", "Italy", "Netherlands", "Belgium", "France", "Poland",
         "United States", "Japan", "South Korea", "India", "Taiwan", "Russia", "United Kingdom", "Canada", "Brazil", "Malaysia",
         "Thailand", "Vietnam", "Indonesia", "United Arab Emirates", "Pakistan", "Tajikistan", "Morocco", "Austria", "Czechia",
         "Australia", "Zimbabwe", "Switzerland", "Nigeria", "South Africa")
LEADERS = ("Germany", "Mexico", "China", "Spain", "Iran")


def shares(series, n=8):
    total = float(series.sum())
    top = series.sort_values(ascending=False)
    return {"total": round(total, 1), "hhi": round(float(((top / total) ** 2).sum()) * 10000) if total else None,
            "top": [{"name": k, "share": round(float(v / total), 6)} for k, v in top.head(n).items()] if total else [],
            "named": {k: round(float(top.get(k, 0.0) / total), 6) if total else 0.0 for k in NAMED}}


def main():
    frame = baci.countries()
    # map by numeric code; former entities, whose names carry "(...", share ISO codes with their successors
    live = [r for r in frame.itertuples() if r.name and "(..." not in r.name]
    names = {int(r.code): PLAIN.get(r.name, r.name) for r in live}
    iso2 = {int(r.code): r.iso2 for r in live}
    group_of = {c: g for g, spec in GROUPS.items() for c in spec["codes"]}
    out = {"source": "CEPII BACI V202601 (HS 2017 edition), based on UN Comtrade",
           "unit": "tonnes (customs net weight); value in thousand US dollars",
           "groups": {k: {"label": v["label"], "codes": v["codes"]} for k, v in GROUPS.items()}, "years": list(YEARS),
           "markets": {k: ("EU27, imports from outside the EU" if k == "European Union" else "national imports") for k in MARKETS},
           "by_year": {}, "series": {}}
    for year in SERIES:
        df = baci.year(year, codes=list(group_of))
        df = df[df["i"].isin(names) & df["j"].isin(names)]
        df = df.assign(g=df["k"].map(group_of), exporter=df["i"].map(names), importer=df["j"].map(names),
                       ei=df["i"].map(iso2), ji=df["j"].map(iso2))
        ser = {}
        for g in GROUPS:
            d = df[df["g"] == g]
            ex = d.groupby("exporter")["q"].sum()
            exv = d.groupby("exporter")["v"].sum()
            ser[g] = {"world_tonnes": round(float(d["q"].sum()), 1), "world_kusd": round(float(d["v"].sum()), 1),
                      "exporters_t": {c: round(float(ex.get(c, 0.0)), 1) for c in LEADERS},
                      "exporters_kusd": {c: round(float(exv.get(c, 0.0)), 1) for c in LEADERS},
                      "iran_to_china_t": round(float(d[(d["exporter"] == "Iran") & (d["importer"] == "China")]["q"].sum()), 1),
                      "iran_to_china_kusd": round(float(d[(d["exporter"] == "Iran") & (d["importer"] == "China")]["v"].sum()), 1)}
        out["series"][str(year)] = ser
        if year not in YEARS:
            continue
        res = {}
        for g in GROUPS:
            d = df[df["g"] == g]
            world = {"by_weight": shares(d.groupby("exporter")["q"].sum()), "by_value": shares(d.groupby("exporter")["v"].sum()),
                     "flows_without_weight": round(float(d["q"].isna().mean()), 4)}
            w = d[d["q"].notna() & (d["q"] > 0)]
            gq = w.groupby("exporter")[["v", "q"]].sum()
            world["usd_per_t"] = {c: round(float(gq.loc[c, "v"] / gq.loc[c, "q"] * 1000), 1) for c in gq.index if c in NAMED}
            importers = {"by_weight": shares(d.groupby("importer")["q"].sum()), "by_value": shares(d.groupby("importer")["v"].sum())}
            leader = world["by_value"]["top"][0]["name"]
            markets = {}
            for market, members in MARKETS.items():
                m = d[d["ji"].isin(members) & ~d["ei"].isin(members)]
                markets[market] = {"by_weight": shares(m.groupby("exporter")["q"].sum(), n=5),
                                   "by_value": shares(m.groupby("exporter")["v"].sum(), n=5)}
            destinations = {e: {"by_weight": shares(d[d["exporter"] == e].groupby("importer")["q"].sum(), n=8),
                                "by_value": shares(d[d["exporter"] == e].groupby("importer")["v"].sum(), n=8)} for e in LEADERS}
            res[g] = {"world": world, "importers": importers, "leader_by_value": leader, "markets": markets, "destinations": destinations}
        out["by_year"][str(year)] = res
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w", encoding="utf-8", newline="\n") as handle:
        json.dump(out, handle, ensure_ascii=False, indent=1)
        handle.write("\n")
    last = out["by_year"][str(YEARS[-1])]["carbonate"]["world"]["by_value"]
    print("wrote strontium_exposure.json: strontium carbonate %d, %s leads by value with %.0f%%"
          % (YEARS[-1], last["top"][0]["name"], 100 * last["top"][0]["share"]))


if __name__ == "__main__":
    main()
