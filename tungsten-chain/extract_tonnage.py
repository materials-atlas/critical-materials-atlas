"""Tungsten trade by weight, and where six importing markets buy each form, from the local BACI extract.

out/tungsten_trade.json (written earlier by extract_baci.py) gives world exporter shares by value. This script gives,
by customs net weight and for each six-digit code separately, the world exporter and importer shares, China's share
of exports and imports in every year from 2017 to 2024, and the suppliers of six importing markets. The EU is one
market: trade between member states is left out and imports are those from outside the EU.

Each code is kept apart: a code is a customs line, not a stage of production, and two of the lines read here
(282590 and 284990) are baskets that also hold other metals' oxides and carbides.

Reads BACI only through baci.py. Countries are mapped by numeric code; former entities, whose names carry "(...",
are left out because they share ISO codes with their successors. No network access. Run from the repository root:
    python tungsten-chain/extract_tonnage.py
"""
from __future__ import annotations

import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import baci  # noqa: E402  the one door for BACI

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "out", "tungsten_tonnage.json")
YEARS = tuple(range(2017, 2025))          # HS 2017 nomenclature throughout, so no code changes underneath
MARKET_YEARS = (2019, 2024)
PRODUCTS = {
    "ore": {"label": "Tungsten ores and concentrates", "code": "261100"},
    "tungstates": {"label": "Tungstates, including APT", "code": "284180"},
    "oxides_basket": {"label": "Other metal oxides and hydroxides (basket)", "code": "282590", "basket": True},
    "carbides_basket": {"label": "Carbides other than calcium and silicon (basket)", "code": "284990", "basket": True},
    "ferrotungsten": {"label": "Ferrotungsten and ferro-silico-tungsten", "code": "720280"},
    "powder": {"label": "Tungsten powders", "code": "810110"},
    "unwrought": {"label": "Unwrought tungsten, incl. bars and rods simply sintered", "code": "810194"},
    "wire": {"label": "Tungsten wire", "code": "810196"},
    "scrap": {"label": "Tungsten waste and scrap", "code": "810197"},
    "other_wrought": {"label": "Other articles of tungsten", "code": "810199"},
    "tool_tips": {"label": "Tool plates, tips and the like of cermets", "code": "820900"},
}
EU27 = ["AT", "BE", "BG", "HR", "CY", "CZ", "DK", "EE", "FI", "FR", "DE", "GR", "HU", "IE", "IT", "LV", "LT", "LU", "MT", "NL", "PL",
        "PT", "RO", "SK", "SI", "ES", "SE"]
MARKETS = {"United States": ["US"], "European Union": EU27, "Japan": ["JP"], "South Korea": ["KR"], "India": ["IN"], "China": ["CN"]}
PLAIN = {"Russian Federation": "Russia", "USA": "United States", "Rep. of Korea": "South Korea", "Türkiye": "Turkey", "Viet Nam": "Vietnam",
         "China, Hong Kong SAR": "Hong Kong", "Bolivia (Plurinational State of)": "Bolivia", "Dem. People's Rep. of Korea": "North Korea",
         "Brunei Darussalam": "Brunei", "Lao People's Dem. Rep.": "Laos", "Dem. Rep. of the Congo": "DR Congo"}


def shares(series, n=6):
    total = float(series.sum())
    top = series.sort_values(ascending=False)
    return {"tonnes": round(total, 1), "hhi": round(float(((top / total) ** 2).sum()) * 10000) if total else None,
            "top": [{"name": k, "share": round(float(v / total), 4)} for k, v in top.head(n).items()] if total else []}


def main():
    frame = baci.countries()
    frame = frame[~frame["name"].str.contains(r"\(\.\.\.", regex=True)]
    names = {int(r.code): PLAIN.get(r.name, r.name) for r in frame.itertuples()}
    iso2 = {int(r.code): r.iso2 for r in frame.itertuples()}
    codes = [p["code"] for p in PRODUCTS.values()]
    out = {"source": "CEPII BACI V202601, based on UN Comtrade, HS 2017 nomenclature", "unit": "tonnes (customs net weight)",
           "years": list(YEARS), "market_years": list(MARKET_YEARS),
           "products": {k: dict(v) for k, v in PRODUCTS.items()},
           "markets": {k: ("EU27, imports from outside the EU" if k == "European Union" else "national imports") for k in MARKETS},
           "by_year": {}}
    for year in YEARS:
        df = baci.year(year, codes=codes, nom="HS17")
        df = df[df["i"].isin(names) & df["j"].isin(names)]
        df = df.assign(exporter=df["i"].map(names), importer=df["j"].map(names), ei=df["i"].map(iso2), ji=df["j"].map(iso2))
        res = {}
        for key, product in PRODUCTS.items():
            d = df[df["k"] == product["code"]]
            ex = d.groupby("exporter")["q"].sum()
            im = d.groupby("importer")["q"].sum()
            world = shares(ex, n=8)
            world["usd_thousand"] = round(float(d["v"].sum()), 1)
            world["flows_without_weight"] = round(float(d["q"].isna().mean()), 4)
            china_usd = float(d.loc[d["exporter"] == "China", "v"].sum())
            rec = {"world": world, "importers": shares(im, n=8)["top"],
                   "china_export_share": round(float(ex.get("China", 0.0) / ex.sum()), 4) if ex.sum() else None,
                   "china_export_share_value": round(china_usd / float(d["v"].sum()), 4) if d["v"].sum() else None,
                   "china_import_share": round(float(im.get("China", 0.0) / im.sum()), 4) if im.sum() else None,
                   "china_exports_t": round(float(ex.get("China", 0.0)), 1), "china_imports_t": round(float(im.get("China", 0.0)), 1)}
            if year in MARKET_YEARS:
                leader = world["top"][0]["name"] if world["top"] else None
                markets = {}
                for market, members in MARKETS.items():
                    m = d[d["ji"].isin(members) & ~d["ei"].isin(members)]
                    by = m.groupby("exporter")["q"].sum()
                    mrec = shares(by, n=5)
                    mrec["share_from_china"] = round(float(by.get("China", 0.0) / by.sum()), 4) if by.sum() else None
                    mrec["share_from_world_leader"] = round(float(by.get(leader, 0.0) / by.sum()), 4) if by.sum() else None
                    markets[market] = mrec
                rec["world_leader"] = leader
                rec["markets"] = markets
            if key == "ore":
                cn = d[d["ji"] == "CN"].groupby("exporter")["q"].sum()
                rec["china_ore_suppliers"] = shares(cn, n=8)
            res[key] = rec
        out["by_year"][str(year)] = res
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w", encoding="utf-8", newline="\n") as handle:
        json.dump(out, handle, ensure_ascii=False, indent=1)
        handle.write("\n")
    last = out["by_year"][str(YEARS[-1])]
    print("wrote tungsten_tonnage.json:", "; ".join(
        "%s %s %.0f%% (China %.0f%%)" % (k, v["world"]["top"][0]["name"], 100 * v["world"]["top"][0]["share"], 100 * (v["china_export_share"] or 0))
        for k, v in last.items()))


if __name__ == "__main__":
    main()
