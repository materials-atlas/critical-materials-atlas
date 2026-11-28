"""Chromium trade by weight, from the local BACI extract.

extract_baci.py gives world exporter shares by value for the page's trade table. This script gives, by weight:
world exporter and importer shares of chromium ore, the two customs classes of ferrochromium, chromium metal and
four chromium chemicals; the suppliers of six importing markets in 2019 and 2024; a yearly series for South Africa's
ore and ferrochromium exports by destination; and the tonnage recorded as shipped to Mozambique, which has no
ferrochromium industry and is the route to the port of Maputo. The EU is treated as one market: trade between member
states is left out and imports are those from outside the EU.

Reads BACI only through baci.py. No network access. Run from the repository root:
    python chromium-chain/extract_exposure.py
"""
from __future__ import annotations

import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import baci  # noqa: E402  the one door for BACI

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "out", "chromium_exposure.json")
SERIES = tuple(range(2017, 2025))
YEARS = (2019, 2024)
PRODUCTS = {
    "chromium_ore": {"label": "Chromium ores and concentrates", "codes": ["261000"]},
    "ferrochromium": {"label": "Ferrochromium, all grades", "codes": ["720241", "720249"]},
    "ferrochromium_high_carbon": {"label": "Ferrochromium, more than 4% carbon", "codes": ["720241"]},
    "ferrochromium_low_carbon": {"label": "Ferrochromium, 4% carbon or less", "codes": ["720249"]},
    "chromium_metal": {"label": "Chromium metal, unwrought, and powders", "codes": ["811221"]},
    "sodium_dichromate": {"label": "Sodium dichromate", "codes": ["284130"]},
    "chromium_trioxide": {"label": "Chromium trioxide", "codes": ["281910"]},
    "chromium_oxides": {"label": "Other chromium oxides and hydroxides", "codes": ["281990"]},
    "stainless_scrap": {"label": "Stainless-steel waste and scrap", "codes": ["720421"]},
}
EU27 = ["AT", "BE", "BG", "HR", "CY", "CZ", "DK", "EE", "FI", "FR", "DE", "GR", "HU", "IE", "IT", "LV", "LT", "LU", "MT", "NL", "PL",
        "PT", "RO", "SK", "SI", "ES", "SE"]
MARKETS = {"United States": ["US"], "European Union": EU27, "Japan": ["JP"], "South Korea": ["KR"], "India": ["IN"], "China": ["CN"]}
PLAIN = {"Russian Federation": "Russia", "USA": "United States", "Rep. of Korea": "South Korea", "Türkiye": "Turkey", "Viet Nam": "Vietnam",
         "China, Hong Kong SAR": "Hong Kong"}
TRANSIT = "Mozambique"


def shares(series, n=6):
    total = float(series.sum())
    top = series.sort_values(ascending=False)
    return {"tonnes": round(total), "hhi": round(float(((top / total) ** 2).sum()) * 10000) if total else None,
            "top": [{"name": k, "tonnes": round(float(v)), "share": round(float(v / total), 4)} for k, v in top.head(n).items()] if total else []}


def main():
    frame = baci.countries()
    # map by numeric code; former entities, written "(...1990)", share ISO codes with their successors and are skipped
    rows = [r for r in frame.itertuples() if "(..." not in r.name]
    names = {int(r.code): PLAIN.get(r.name, r.name) for r in rows}
    iso2 = {int(r.code): r.iso2 for r in rows}
    codes = sorted({c for p in PRODUCTS.values() for c in p["codes"]})
    out = {"source": "CEPII BACI V202601, based on UN Comtrade", "unit": "tonnes (customs net weight)", "years": list(YEARS),
           "series_years": list(SERIES),
           "products": {k: {"label": v["label"], "codes": v["codes"]} for k, v in PRODUCTS.items()},
           "markets": {k: ("EU27, imports from outside the EU" if k == "European Union" else "national imports") for k in MARKETS},
           "transit_country": TRANSIT, "by_year": {}, "series": {}}
    for year in SERIES:
        df = baci.year(year, codes=codes)
        df = df.assign(exporter=df["i"].map(names), importer=df["j"].map(names), ei=df["i"].map(iso2), ji=df["j"].map(iso2))
        df = df[df["exporter"].notna() & df["importer"].notna()]
        ser = {}
        for key in ("chromium_ore", "ferrochromium"):
            d = df[df["k"].isin(PRODUCTS[key]["codes"])]
            za = d[d["exporter"] == "South Africa"]
            ser[key] = {
                "world_tonnes": round(float(d["q"].sum())),
                "world_to_transit_country": round(float(d[d["importer"] == TRANSIT]["q"].sum())),
                "south_africa_exports": round(float(za["q"].sum())),
                "south_africa_to_china": round(float(za[za["importer"] == "China"]["q"].sum())),
                "south_africa_to_transit_country": round(float(za[za["importer"] == TRANSIT]["q"].sum())),
                "china_imports": round(float(d[d["importer"] == "China"]["q"].sum())),
                "china_exports": round(float(d[d["exporter"] == "China"]["q"].sum())),
                "transit_country_exports": round(float(d[d["exporter"] == TRANSIT]["q"].sum())),
            }
        out["series"][str(year)] = ser
        if year not in YEARS:
            continue
        res = {}
        for key, product in PRODUCTS.items():
            d = df[df["k"].isin(product["codes"])]
            world = shares(d.groupby("exporter")["q"].sum())
            world["value_usd"] = round(float(d["v"].sum()) * 1000)
            world["flows_without_weight"] = round(float(d["q"].isna().mean()), 4)
            world["importers"] = shares(d.groupby("importer")["q"].sum())["top"]
            leader = world["top"][0]["name"] if world["top"] else None
            # the same shares with the flows recorded as going to the transit country left out
            direct = d[d["importer"] != TRANSIT]
            world["without_transit_country"] = shares(direct.groupby("exporter")["q"].sum(), n=4)
            world["without_transit_country"]["importers"] = shares(direct.groupby("importer")["q"].sum(), n=4)["top"]
            markets = {}
            for market, members in MARKETS.items():
                m = d[d["ji"].isin(members) & ~d["ei"].isin(members)]
                by = m.groupby("exporter")["q"].sum()
                rec = shares(by, n=8)
                rec["share_from_world_leader"] = round(float(by.get(leader, 0.0) / by.sum()), 4) if by.sum() else None
                markets[market] = rec
            res[key] = {"world": world, "world_leader": leader, "markets": markets}
        out["by_year"][str(year)] = res
        if year == YEARS[-1]:
            # tonnage by exporter for the two ferrochromium codes, all destinations and without the transit country,
            # for converting gross weight to contained chromium
            fc = df[df["k"].isin(PRODUCTS["ferrochromium"]["codes"])]
            by_code = fc.groupby(["k", "exporter"])["q"].sum()
            direct = fc[fc["importer"] != TRANSIT].groupby(["k", "exporter"])["q"].sum()
            out["exporters_by_code"] = {"year": year, "codes": {
                code: {name: round(float(t)) for name, t in by_code[code].sort_values(ascending=False).items() if t >= 1}
                for code in PRODUCTS["ferrochromium"]["codes"]}, "codes_without_transit_country": {
                code: {name: round(float(t)) for name, t in direct[code].sort_values(ascending=False).items() if t >= 1}
                for code in PRODUCTS["ferrochromium"]["codes"]}}
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w", encoding="utf-8", newline="\n") as handle:
        json.dump(out, handle, ensure_ascii=False, indent=1)
        handle.write("\n")
    last = out["by_year"][str(YEARS[-1])]
    print("wrote chromium_exposure.json:", "; ".join(
        "%s %s %.0f%%" % (k, v["world_leader"], 100 * v["world"]["top"][0]["share"]) for k, v in last.items()))


if __name__ == "__main__":
    main()
