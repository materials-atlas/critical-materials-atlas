"""Trade in elemental sulphur (HS 2503) and sulphuric acid (HS 2807) by weight, and where six importing markets buy
them, from the local BACI extract.

out/sulfur_trade.json (written earlier by extract_baci.py) gives world exporter shares by value for the page's trade
table and is not rewritten here. This script gives, by customs net weight:
  - the world exporter and importer shares of each code in 2019 and 2024, with value shares beside them;
  - the supplier shares seen by six markets, with the EU treated as one market (trade between member states left out),
    the share each bought from the leading exporter, and, for HS 2503, the share bought from the five Gulf producers
    that USGS lists by name (Iran, Kuwait, Qatar, Saudi Arabia, United Arab Emirates);
  - the origins of the imports of a few large importers, and the destinations of a few large exporters;
  - a yearly series, 2017 to 2024, of world tonnage, the Gulf five's share of HS 2503 exports and China's HS 2807 exports.

HS 2503 is sulphur of all kinds other than sublimed, precipitated and colloidal sulphur (those are HS 2802). HS 2807 is
sulphuric acid and oleum, recorded by the weight declared, whatever the strength. The two are never added here.

Reads BACI only through baci.py. No network access. Run from the repository root:
    python sulfur-chain/extract_exposure.py
"""
from __future__ import annotations

import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import baci  # noqa: E402  the one door for BACI

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "out", "sulfur_exposure.json")
CODES = {"250300": "Sulphur of all kinds, other than sublimed, precipitated and colloidal sulphur (HS 2503)",
         "280700": "Sulphuric acid; oleum (HS 2807)"}
YEARS = (2019, 2024)
SERIES = tuple(range(2017, 2025))
EU27 = ["AT", "BE", "BG", "HR", "CY", "CZ", "DK", "EE", "FI", "FR", "DE", "GR", "HU", "IE", "IT", "LV", "LT", "LU", "MT", "NL", "PL",
        "PT", "RO", "SK", "SI", "ES", "SE"]
MARKETS = {"United States": ["US"], "European Union": EU27, "Japan": ["JP"], "South Korea": ["KR"], "India": ["IN"], "China": ["CN"]}
GULF5 = ("Iran", "Kuwait", "Qatar", "Saudi Arabia", "United Arab Emirates")
PLAIN = {"Russian Federation": "Russia", "USA": "United States", "Rep. of Korea": "South Korea", "Türkiye": "Turkey", "Viet Nam": "Vietnam",
         "China, Hong Kong SAR": "Hong Kong", "Other Asia, nes": "Taiwan", "Dem. Rep. of the Congo": "DR Congo",
         "Dem. People's Rep. of Korea": "North Korea", "Lao People's Dem. Rep.": "Laos", "United Rep. of Tanzania": "Tanzania"}
# countries whose exact share is stored whatever their rank, for sentences on the page
NAMED = ("United Arab Emirates", "Qatar", "Saudi Arabia", "Kuwait", "Iran", "Oman", "Bahrain", "Iraq", "Kazakhstan", "Canada",
         "United States", "Russia", "Turkmenistan", "China", "Japan", "South Korea", "Taiwan", "India", "Singapore", "Switzerland",
         "Netherlands", "Belgium", "Germany", "Spain", "Bulgaria", "Poland", "Finland", "Sweden", "Italy", "Turkey", "Peru", "Chile",
         "Mexico", "Philippines", "Indonesia", "Morocco", "Brazil", "Tunisia", "Senegal", "Australia", "Zambia", "DR Congo",
         "Malaysia", "Thailand", "Vietnam", "Namibia", "Jordan", "Egypt", "Israel")
IMPORTERS = ("China", "Indonesia", "Morocco", "India", "Chile", "Brazil", "United States")
EXPORTERS = ("China", "Japan", "South Korea", "United Arab Emirates", "Kazakhstan", "Canada", "Qatar", "Saudi Arabia")


def shares(series, n=8):
    total = float(series.sum())
    top = series.sort_values(ascending=False)
    return {"tonnes": round(total, 1), "hhi": round(float(((top / total) ** 2).sum()) * 10000) if total else None,
            "top": [{"name": k, "share": round(float(v / total), 4)} for k, v in top.head(n).items()] if total else [],
            "named": {k: round(float(top.get(k, 0.0) / total), 4) if total else 0.0 for k in NAMED},
            "gulf5": round(float(sum(top.get(k, 0.0) for k in GULF5) / total), 4) if total else 0.0}


def main():
    frame = baci.countries()
    # map by numeric code; former entities, whose names carry "(...", share ISO codes with their successors
    live = [r for r in frame.itertuples() if r.name and "(..." not in r.name]
    names = {int(r.code): PLAIN.get(r.name, r.name) for r in live}
    iso2 = {int(r.code): r.iso2 for r in live}
    out = {"source": "CEPII BACI V202601, based on UN Comtrade", "codes": CODES,
           "unit": "tonnes (customs net weight); value in thousand US dollars", "years": list(YEARS),
           "gulf5": list(GULF5),
           "markets": {k: ("EU27, imports from outside the EU" if k == "European Union" else "national imports") for k in MARKETS},
           "by_year": {}, "series": {}}
    for year in SERIES:
        df = baci.year(year, codes=list(CODES))
        df = df[df["i"].isin(names) & df["j"].isin(names)]
        df = df.assign(exporter=df["i"].map(names), importer=df["j"].map(names), ei=df["i"].map(iso2), ji=df["j"].map(iso2))
        rec = {}
        for code in CODES:
            d = df[df["k"] == code]
            ex = d.groupby("exporter")["q"].sum()
            rec[code] = {"world_tonnes": round(float(d["q"].sum()), 1), "world_kusd": round(float(d["v"].sum())),
                         "gulf5_share": round(float(sum(ex.get(k, 0.0) for k in GULF5) / ex.sum()), 4),
                         "exporters_t": {c: round(float(ex.get(c, 0.0)), 1) for c in ("United Arab Emirates", "Qatar", "Saudi Arabia",
                                                                                      "Kazakhstan", "Canada", "China", "Japan", "South Korea")}}
        out["series"][str(year)] = rec
        if year not in YEARS:
            continue
        by_code = {}
        for code in CODES:
            d = df[df["k"] == code]
            world = shares(d.groupby("exporter")["q"].sum())
            world["by_value"] = shares(d.groupby("exporter")["v"].sum())
            world["flows_without_weight"] = round(float(d["q"].isna().mean()), 4)
            w = d[d["q"].notna() & (d["q"] > 0)]
            g = w.groupby("exporter")[["v", "q"]].sum()
            world["usd_per_t_all"] = round(float(g["v"].sum() / g["q"].sum() * 1000), 1)
            importers = shares(d.groupby("importer")["q"].sum())
            leader = world["top"][0]["name"]
            markets = {}
            for market, members in MARKETS.items():
                m = d[d["ji"].isin(members) & ~d["ei"].isin(members)]
                by = m.groupby("exporter")["q"].sum()
                r = shares(by, n=5)
                r["share_from_world_leader"] = round(float(by.get(leader, 0.0) / by.sum()), 4) if by.sum() else None
                r["own_exporter"] = (market == leader) or (market == "European Union" and iso2_of(leader, names, iso2) in EU27)
                markets[market] = r
            origins = {c: shares(d[d["importer"] == c].groupby("exporter")["q"].sum(), n=6) for c in IMPORTERS}
            destinations = {c: shares(d[d["exporter"] == c].groupby("importer")["q"].sum(), n=6) for c in EXPORTERS}
            by_code[code] = {"world": world, "importers": importers, "world_leader": leader, "markets": markets,
                             "origins": origins, "destinations": destinations}
        out["by_year"][str(year)] = by_code
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w", encoding="utf-8", newline="\n") as handle:
        json.dump(out, handle, ensure_ascii=False, indent=1)
        handle.write("\n")
    last = out["by_year"][str(YEARS[-1])]
    print("wrote sulfur_exposure.json: %s leads HS 2503 exports by weight with %.0f%% of %.1f Mt; %s leads HS 2807 with %.0f%% of %.1f Mt"
          % (last["250300"]["world_leader"], 100 * last["250300"]["world"]["top"][0]["share"], last["250300"]["world"]["tonnes"] / 1e6,
             last["280700"]["world_leader"], 100 * last["280700"]["world"]["top"][0]["share"], last["280700"]["world"]["tonnes"] / 1e6))


def iso2_of(name, names, iso2):
    for code, n in names.items():
        if n == name:
            return iso2[code]
    return None


if __name__ == "__main__":
    main()
