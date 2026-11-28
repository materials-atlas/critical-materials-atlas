"""Vanadium in trade by weight, and where six importing markets buy it, from the local BACI extract.

extract_baci.py gives world exporter shares by value for the page's trade table (out/vanadium_trade.json).
This script gives, by customs net weight, the exporters and importers of ferrovanadium (HS 720292) and of
vanadium oxides and hydroxides (HS 282530), the suppliers seen by six importing markets, and the destinations
of the exports of the countries the page discusses. The EU is treated as one market: trade between member
states is left out and imports are those from outside the EU. A second world view leaves trade between EU
members out and counts the EU as one exporter.

Reads BACI only through baci.py. No network access. Run from the repository root:
    python vanadium-chain/extract_exposure.py
"""
from __future__ import annotations

import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import baci  # noqa: E402  the one door for BACI

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "out", "vanadium_exposure.json")
YEARS = (2019, 2020, 2021, 2022, 2023, 2024)
PRODUCTS = {
    "ferrovanadium": {"label": "Ferrovanadium", "codes": ["720292"]},
    "oxides": {"label": "Vanadium oxides and hydroxides", "codes": ["282530"]},
}
# Codes that carry vanadium together with other things. World totals only, to show why they are not used.
MIXED = {
    "261590": "Niobium, tantalum and vanadium ores and concentrates",
    "262099": "Slag, ash and residues containing metals, other than those named in earlier subheadings",
    "811292": "Gallium, germanium, hafnium, indium, niobium, rhenium and vanadium, unwrought, waste, scrap and powders",
}
EU27 = ["AT", "BE", "BG", "HR", "CY", "CZ", "DK", "EE", "FI", "FR", "DE", "GR", "HU", "IE", "IT", "LV", "LT", "LU", "MT", "NL", "PL",
        "PT", "RO", "SK", "SI", "ES", "SE"]
MARKETS = {"United States": ["US"], "European Union": EU27, "Japan": ["JP"], "South Korea": ["KR"], "India": ["IN"], "China": ["CN"]}
WATCH = ("Russia", "China", "Brazil", "South Africa", "Austria", "Czechia", "South Korea", "Netherlands", "New Zealand", "Canada")
PLAIN = {"Russian Federation": "Russia", "USA": "United States", "Rep. of Korea": "South Korea", "Türkiye": "Turkey", "Viet Nam": "Vietnam",
         "China, Hong Kong SAR": "Hong Kong", "Other Asia, nes": "Taiwan"}


def ranked(series, n):
    total = float(series.sum())
    top = series.sort_values(ascending=False)
    return [{"name": k, "tonnes": round(float(v)), "share": round(float(v / total), 4)} for k, v in top.head(n).items()] if total else []


def hhi(series):
    total = float(series.sum())
    return round(float(((series / total) ** 2).sum()) * 10000) if total else None


def main():
    frame = baci.countries()
    # former entities share ISO codes with their successors and carry "(..." in the name: leave them out
    rows = [r for r in frame.itertuples() if "(..." not in r.name]
    names = {int(r.code): PLAIN.get(r.name, r.name) for r in rows}
    iso2 = {int(r.code): r.iso2 for r in rows}
    codes = [c for p in PRODUCTS.values() for c in p["codes"]]
    out = {"source": "CEPII BACI V202601, based on UN Comtrade", "unit": "tonnes (customs net weight); values in US dollars",
           "years": list(YEARS), "nomenclature": {str(y): baci.nomenclature(y) for y in YEARS},
           "products": {k: {"label": v["label"], "codes": v["codes"]} for k, v in PRODUCTS.items()},
           "markets": {k: ("EU27, imports from outside the EU" if k == "European Union" else "national imports") for k in MARKETS},
           "by_year": {}, "mixed_codes": {}}
    for year in YEARS:
        df = baci.year(year, codes=codes + (list(MIXED) if year == YEARS[-1] else []))
        df = df.assign(exporter=df["i"].map(names), importer=df["j"].map(names), ei=df["i"].map(iso2), ji=df["j"].map(iso2))
        if df["exporter"].isna().any() or df["importer"].isna().any():
            raise SystemExit("a trade row has a country code with no current name in %d" % year)
        res = {}
        for key, product in PRODUCTS.items():
            d = df[df["k"].isin(product["codes"])]
            ex, im = d.groupby("exporter")["q"].sum(), d.groupby("importer")["q"].sum()
            exv = d.groupby("exporter")["v"].sum()          # BACI values are in thousand US dollars
            tonnes, usd = float(d["q"].sum()), float(d["v"].sum()) * 1000
            exporters = ranked(ex, 10)
            for e in exporters:
                e["value_share"] = round(float(exv[e["name"]] * 1000 / usd), 4)
                e["usd_per_tonne"] = round(float(exv[e["name"]] * 1000 / ex[e["name"]])) if ex[e["name"]] else None
            world = {"tonnes": round(tonnes), "usd": round(usd), "usd_per_tonne": round(usd / tonnes), "export_hhi": hhi(ex),
                     "exporters": exporters, "importers": ranked(im, 10),
                     "flows_without_weight": round(float(d["q"].isna().mean()), 4)}
            leader = exporters[0]["name"]
            # the same trade with the EU as one exporter and one importer, trade between members left out
            x = d[~(d["ei"].isin(EU27) & d["ji"].isin(EU27))]
            x = x.assign(exporter=x["exporter"].where(~x["ei"].isin(EU27), "European Union"),
                         importer=x["importer"].where(~x["ji"].isin(EU27), "European Union"))
            outside = {"tonnes": round(float(x["q"].sum())), "exporters": ranked(x.groupby("exporter")["q"].sum(), 8),
                       "importers": ranked(x.groupby("importer")["q"].sum(), 8),
                       "trade_between_eu_members_tonnes": round(tonnes - float(x["q"].sum()))}
            markets = {}
            for market, members in MARKETS.items():
                m = d[d["ji"].isin(members) & ~d["ei"].isin(members)]
                by = m.groupby("exporter")["q"].sum()
                total = float(by.sum())
                markets[market] = {"tonnes": round(total), "supplier_hhi": hhi(by), "suppliers": ranked(by, 6),
                                   "share_from_world_leader": round(float(by.get(leader, 0.0) / total), 4) if total else None,
                                   "share_from": {c: round(float(by.get(c, 0.0) / total), 4) if total else None
                                                  for c in ("China", "Russia", "Brazil", "South Africa")}}
            destinations = {}
            for country in WATCH:
                s = d[d["exporter"] == country].groupby("importer")["q"].sum()
                e = d[(d["exporter"] == country) & d["ji"].isin(EU27)]["q"].sum()
                destinations[country] = {"tonnes": round(float(s.sum())), "to_eu_members_tonnes": round(float(e)), "top": ranked(s, 6)}
            origins = {}
            for country in ("Austria", "Czechia", "Netherlands", "South Korea", "China", "Japan", "Canada"):
                s = d[d["importer"] == country].groupby("exporter")["q"].sum()
                origins[country] = {"tonnes": round(float(s.sum())), "top": ranked(s, 6)}
            res[key] = {"world": world, "world_leader": leader, "world_with_eu_as_one": outside, "markets": markets,
                        "exports_of": destinations, "imports_of": origins}
        out["by_year"][str(year)] = res
        if year == YEARS[-1]:
            for code, title in MIXED.items():
                d = df[df["k"] == code]
                out["mixed_codes"][code] = {"title": title, "year": year, "tonnes": round(float(d["q"].sum())),
                                            "usd": round(float(d["v"].sum()) * 1000), "exporters": ranked(d.groupby("exporter")["q"].sum(), 4)}
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w", encoding="utf-8", newline="\n") as handle:
        json.dump(out, handle, ensure_ascii=False, indent=1)
        handle.write("\n")
    last = out["by_year"][str(YEARS[-1])]
    print("wrote vanadium_exposure.json:", "; ".join(
        "%s %s t, %s %.0f%%" % (k, format(v["world"]["tonnes"], ","), v["world_leader"], 100 * v["world"]["exporters"][0]["share"])
        for k, v in last.items()))


if __name__ == "__main__":
    main()
