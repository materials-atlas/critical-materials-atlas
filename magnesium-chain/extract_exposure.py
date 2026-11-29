"""Magnesium trade by weight, and where six importing markets buy it, from the local BACI extract.

out/magnesium_trade.json (written earlier by extract_baci.py) gives world exporter shares by value for the page's
trade table and is not rewritten here. This script gives, by customs net weight, the world exporter and importer
shares of five traded forms (natural magnesite; fused, dead-burned and other magnesia; unwrought magnesium of at
least 99.8%; other unwrought magnesium, mainly alloys; and magnesium powders and granules) and the supplier shares
seen by six markets, so that a world share can be set beside each importer's own exposure. The EU is one market:
trade between member states is left out and its imports are those from outside the EU.

Customs net weight is the weight of the goods, not of magnesium or MgO in them. Dolomite (2518), the main feed of
the metal plants in the sources read, is not covered.

Reads BACI only through baci.py. No network access. Run from the repository root:
    python magnesium-chain/extract_exposure.py
"""
from __future__ import annotations

import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import baci  # noqa: E402  the one door for BACI

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "out", "magnesium_exposure.json")
YEARS = (2019, 2020, 2021, 2022, 2023, 2024)
PRODUCTS = {
    "magnesite": {"label": "Natural magnesite", "codes": ["251910"]},
    "magnesia": {"label": "Fused, dead-burned and other magnesia", "codes": ["251990"]},
    "unwrought": {"label": "Unwrought magnesium, at least 99.8%", "codes": ["810411"]},
    "alloys": {"label": "Other unwrought magnesium (mainly alloys)", "codes": ["810419"]},
    "powders": {"label": "Magnesium powders, granules and turnings", "codes": ["810430"]},
}
OTHER_CODES = ["810420", "810490"]
METAL = ["810411", "810419", "810430"]
EU27 = ["AT", "BE", "BG", "HR", "CY", "CZ", "DK", "EE", "FI", "FR", "DE", "GR", "HU", "IE", "IT", "LV", "LT", "LU", "MT", "NL", "PL",
        "PT", "RO", "SK", "SI", "ES", "SE"]
MARKETS = {"United States": ["US"], "European Union": EU27, "Japan": ["JP"], "South Korea": ["KR"], "India": ["IN"], "China": ["CN"]}
PLAIN = {"Russian Federation": "Russia", "USA": "United States", "Rep. of Korea": "South Korea", "Türkiye": "Turkey", "Viet Nam": "Vietnam",
         "China, Hong Kong SAR": "Hong Kong", "United Rep. of Tanzania": "Tanzania", "Iran (Islamic Rep. of)": "Iran"}
# countries whose exact share is stored whatever their rank, for sentences on the page
NAMED = ("China", "Israel", "Turkey", "Russia", "Kazakhstan", "Brazil", "Netherlands", "Germany", "Austria", "Czechia", "Hungary",
         "South Korea", "Taiwan", "United States", "Canada", "Mexico", "Japan", "India", "Slovakia", "Spain", "Greece", "Australia",
         "United Kingdom", "United Arab Emirates", "Hong Kong", "Vietnam", "Malaysia", "Serbia", "Poland", "Romania", "Slovenia")


def shares(series, n=6):
    total = float(series.sum())
    top = series.sort_values(ascending=False)
    return {"tonnes": round(total), "hhi": round(float(((top / total) ** 2).sum()) * 10000) if total else None,
            "top": [{"name": k, "share": round(float(v / total), 4)} for k, v in top.head(n).items()] if total else [],
            "named": {k: round(float(top.get(k, 0.0) / total), 4) if total else 0.0 for k in NAMED}}


def main():
    frame = baci.countries()
    # map by numeric code; former entities, whose names carry "(...", share ISO codes with their successors
    live = [r for r in frame.itertuples() if r.name and "(..." not in r.name]
    names = {int(r.code): PLAIN.get(r.name, r.name) for r in live}
    iso2 = {int(r.code): r.iso2 for r in live}
    codes = [c for p in PRODUCTS.values() for c in p["codes"]] + OTHER_CODES
    out = {"source": "CEPII BACI V202601 (HS 2017 nomenclature), based on UN Comtrade", "unit": "tonnes (customs net weight)",
           "years": list(YEARS), "products": {k: {"label": v["label"], "codes": v["codes"]} for k, v in PRODUCTS.items()},
           "markets": {k: ("EU27, imports from outside the EU" if k == "European Union" else "national imports") for k in MARKETS},
           "by_year": {}, "exporters_by_code": {}, "metal": {}}
    for year in YEARS:
        df = baci.year(year, codes=codes)
        df = df[df["i"].isin(names) & df["j"].isin(names)]
        df = df.assign(exporter=df["i"].map(names), importer=df["j"].map(names), ei=df["i"].map(iso2), ji=df["j"].map(iso2))
        res = {}
        for key, product in PRODUCTS.items():
            d = df[df["k"].isin(product["codes"])]
            world = shares(d.groupby("exporter")["q"].sum(), n=8)
            world["flows_without_weight"] = round(float(d["q"].isna().mean()), 4)
            world["value_without_weight"] = round(float(d.loc[d["q"].isna(), "v"].sum() / d["v"].sum()), 4) if d["v"].sum() else None
            importers = shares(d.groupby("importer")["q"].sum(), n=8)
            leader = world["top"][0]["name"] if world["top"] else None
            markets = {}
            for market, members in MARKETS.items():
                m = d[d["ji"].isin(members) & ~d["ei"].isin(members)]
                by = m.groupby("exporter")["q"].sum()
                rec = shares(by, n=5)
                rec["share_from_world_leader"] = round(float(by.get(leader, 0.0) / by.sum()), 4) if by.sum() else None
                rec["share_from_china"] = round(float(by.get("China", 0.0) / by.sum()), 4) if by.sum() else None
                markets[market] = rec
            china_x = d[d["exporter"] == "China"]
            res[key] = {"world": world, "importers": importers, "world_leader": leader, "markets": markets,
                        "china_exports_t": round(float(china_x["q"].sum())),
                        "china_imports_t": round(float(d.loc[d["importer"] == "China", "q"].sum())),
                        "china_destinations": shares(china_x.groupby("importer")["q"].sum(), n=6)}
        out["by_year"][str(year)] = res
        # magnesium metal in the three primary forms together (810411, 810419, 810430)
        d = df[df["k"].isin(METAL)]
        eu = d[d["ji"].isin(EU27) & ~d["ei"].isin(EU27)]
        out["metal"][str(year)] = {
            "codes": METAL, "world_t": round(float(d["q"].sum())),
            "china_exports_t": round(float(d.loc[d["exporter"] == "China", "q"].sum())),
            "eu_imports_t": round(float(eu["q"].sum())),
            "eu_imports_from_china_t": round(float(eu.loc[eu["exporter"] == "China", "q"].sum())),
        }
        # tonnage by exporter for each six-digit code
        by_code = df.groupby(["k", "exporter"])["q"].sum()
        out["exporters_by_code"][str(year)] = {
            code: {name: round(float(t)) for name, t in by_code[code].sort_values(ascending=False).items() if t >= 1}
            for code in codes if code in by_code.index.get_level_values(0)}
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w", encoding="utf-8", newline="\n") as handle:
        json.dump(out, handle, ensure_ascii=False, indent=1)
        handle.write("\n")
    last = out["by_year"][str(YEARS[-1])]
    print("wrote magnesium_exposure.json:", "; ".join(
        "%s %s %.0f%%" % (k, v["world_leader"], 100 * v["world"]["top"][0]["share"]) for k, v in last.items()))


if __name__ == "__main__":
    main()
