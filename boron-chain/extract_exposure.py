"""Trade in borates by weight and by value, and where six importing markets buy them, from the local BACI extract.

Natural borates (HS 2528), boric acid and boron oxides (HS 2810) and refined borates (HS 2840) are kept apart. USGS
defines refined borax as HS 2840.11 and 2840.19 (disodium tetraborate, anhydrous and other); 2840.20 (other borates)
and 2840.30 (peroxoborates) are reported separately. out/boron_trade.json (written earlier by extract_baci.py) gives world
exporter shares by value for the page's trade table and is not rewritten here. This script gives, for each group:
  - the world exporter and importer shares in 2019 and 2024, by customs net weight and by value;
  - the supplier shares seen by six markets, with the EU treated as one market (trade between member states left out);
  - where the two leading exporters' shipments went;
  - a yearly series, 2017 to 2024, of world tonnage and value and the main exporters' tonnage.

Reads BACI only through baci.py. No network access. Run from the repository root:
    python boron-chain/extract_exposure.py
"""
from __future__ import annotations

import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import baci  # noqa: E402  the one door for BACI

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "out", "boron_exposure.json")
GROUPS = {
    "natural": {"label": "Natural borates and concentrates", "codes": ["252800"]},
    "boric": {"label": "Boron oxides and boric acids", "codes": ["281000"]},
    "borax": {"label": "Refined borax (disodium tetraborate)", "codes": ["284011", "284019"]},
    "other_borates": {"label": "Other borates", "codes": ["284020"]},
    "perborates": {"label": "Peroxoborates (perborates)", "codes": ["284030"]},
}
YEARS = (2019, 2024)
SERIES = tuple(range(2017, 2025))
EU27 = ["AT", "BE", "BG", "HR", "CY", "CZ", "DK", "EE", "FI", "FR", "DE", "GR", "HU", "IE", "IT", "LV", "LT", "LU", "MT", "NL", "PL",
        "PT", "RO", "SK", "SI", "ES", "SE"]
MARKETS = {"United States": ["US"], "European Union": EU27, "Japan": ["JP"], "South Korea": ["KR"], "India": ["IN"], "China": ["CN"]}
PLAIN = {"Russian Federation": "Russia", "USA": "United States", "Rep. of Korea": "South Korea", "Türkiye": "Turkey", "Viet Nam": "Vietnam",
         "China, Hong Kong SAR": "Hong Kong", "Other Asia, nes": "Taiwan", "Bolivia (Plurinational State of)": "Bolivia",
         "United Rep. of Tanzania": "Tanzania"}
# countries whose exact share is stored whatever their rank, for sentences on the page
NAMED = ("Turkey", "United States", "Bolivia", "Argentina", "Chile", "Peru", "Russia", "China", "Germany", "Netherlands", "Luxembourg",
         "Austria", "Italy", "Spain", "France", "Poland", "Belgium", "Malaysia", "Japan", "South Korea", "Taiwan", "India", "Indonesia",
         "Brazil", "Mexico", "Canada", "Kazakhstan", "Iran", "Serbia", "Slovenia", "Thailand", "Vietnam")
LEADERS = ("Turkey", "United States")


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
            ser[g] = {"world_tonnes": round(float(d["q"].sum()), 1), "world_kusd": round(float(d["v"].sum()), 1),
                      "exporters_t": {c: round(float(ex.get(c, 0.0)), 1) for c in ("Turkey", "United States", "Bolivia", "Chile", "Russia")}}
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
                rec = {"by_weight": shares(m.groupby("exporter")["q"].sum(), n=5), "by_value": shares(m.groupby("exporter")["v"].sum(), n=5)}
                markets[market] = rec
            destinations = {e: shares(d[d["exporter"] == e].groupby("importer")["q"].sum(), n=8) for e in LEADERS}
            res[g] = {"world": world, "importers": importers, "leader_by_value": leader, "markets": markets, "destinations": destinations}
        out["by_year"][str(year)] = res
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w", encoding="utf-8", newline="\n") as handle:
        json.dump(out, handle, ensure_ascii=False, indent=1)
        handle.write("\n")
    last = out["by_year"][str(YEARS[-1])]["borax"]["world"]["by_value"]
    print("wrote boron_exposure.json: refined borax %d, %s leads by value with %.0f%%"
          % (YEARS[-1], last["top"][0]["name"], 100 * last["top"][0]["share"]))


if __name__ == "__main__":
    main()
