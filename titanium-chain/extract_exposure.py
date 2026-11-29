"""Titanium trade by weight, and where six importing markets buy it, from the local BACI extract.

out/titanium_trade.json (written earlier by extract_baci.py) gives world exporter shares by value for the page's
trade table and is not rewritten here. This script gives, by customs net weight, the world exporter and importer
shares of four traded forms of titanium (mineral concentrates, titanium dioxide pigment and oxides, unwrought
titanium and powders, and other titanium articles, which include wrought mill products) and the supplier shares
seen by six markets, so that a world share can be set beside each importer's own exposure. The EU is one market:
trade between member states is left out and its imports are those from outside the EU.

Customs net weight is the gross weight of the goods, not titanium or TiO2 content. Titanium slag is not recorded
under 2614.00 in the US schedule (USGS lists it under 2620.99.50), so it is not in these figures.

Reads BACI only through baci.py. No network access. Run from the repository root:
    python titanium-chain/extract_exposure.py
"""
from __future__ import annotations

import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import baci  # noqa: E402  the one door for BACI

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "out", "titanium_exposure.json")
YEARS = (2019, 2023, 2024)
PRODUCTS = {
    "concentrates": {"label": "Titanium ores and concentrates", "codes": ["261400"]},
    "pigment": {"label": "Titanium dioxide pigment and titanium oxides", "codes": ["320611", "282300"]},
    "unwrought": {"label": "Unwrought titanium and powders", "codes": ["810820"]},
    "wrought": {"label": "Other titanium articles, including mill products", "codes": ["810890"]},
}
EU27 = ["AT", "BE", "BG", "HR", "CY", "CZ", "DK", "EE", "FI", "FR", "DE", "GR", "HU", "IE", "IT", "LV", "LT", "LU", "MT", "NL", "PL",
        "PT", "RO", "SK", "SI", "ES", "SE"]
MARKETS = {"United States": ["US"], "European Union": EU27, "Japan": ["JP"], "South Korea": ["KR"], "India": ["IN"], "China": ["CN"]}
PLAIN = {"Russian Federation": "Russia", "USA": "United States", "Rep. of Korea": "South Korea", "Türkiye": "Turkey", "Viet Nam": "Vietnam",
         "China, Hong Kong SAR": "Hong Kong", "United Rep. of Tanzania": "Tanzania"}
# countries whose exact share is stored whatever their rank, for sentences on the page
NAMED = ("China", "Japan", "Kazakhstan", "Saudi Arabia", "Russia", "Ukraine", "United States", "Mozambique", "South Africa",
         "Australia", "Norway", "Senegal", "Madagascar", "Kenya", "Sierra Leone", "Canada", "India", "Germany", "United Kingdom",
         "France", "Belgium", "Netherlands", "Mexico", "South Korea", "Italy", "Vietnam")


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
    codes = [c for p in PRODUCTS.values() for c in p["codes"]]
    out = {"source": "CEPII BACI V202601 (HS 2017 nomenclature), based on UN Comtrade", "unit": "tonnes (customs net weight)",
           "years": list(YEARS), "products": {k: {"label": v["label"], "codes": v["codes"]} for k, v in PRODUCTS.items()},
           "markets": {k: ("EU27, imports from outside the EU" if k == "European Union" else "national imports") for k in MARKETS},
           "by_year": {}, "exporters_by_code": {}}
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
            china_x = float(d.loc[d["exporter"] == "China", "q"].sum())
            china_m = float(d.loc[d["importer"] == "China", "q"].sum())
            res[key] = {"world": world, "importers": importers, "world_leader": leader, "markets": markets,
                        "china_exports_t": round(china_x), "china_imports_t": round(china_m)}
        out["by_year"][str(year)] = res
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
    print("wrote titanium_exposure.json:", "; ".join(
        "%s %s %.0f%%" % (k, v["world_leader"], 100 * v["world"]["top"][0]["share"]) for k, v in last.items()))


if __name__ == "__main__":
    main()
