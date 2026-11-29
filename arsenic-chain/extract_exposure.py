"""Arsenic trade by weight and value, and where each large importer buys it, from the local BACI extract.

The page's trade-by-value table reads out/arsenic_trade.json (written earlier by the shared extractor and left as
it is). This script gives, for HS 280480 (arsenic, the element; HS 2017, the nomenclature of the extract): world
exporter shares by weight and by value, each exporter's average customs value, the supplier shares seen by six
importing markets, and where China's exports go. The EU is treated as one market: trade between member states is
left out and its imports are those from outside the EU.

For HS 281129 (other inorganic oxygen compounds of non-metals, the basket that holds arsenic trioxide) it gives
only the world total, the leading exporters and what the three largest arsenic trioxide producers recorded, to
show why the basket cannot be read as arsenic trioxide.

Reads BACI only through baci.py. No network access. Run from the repository root:
    python arsenic-chain/extract_exposure.py
"""
from __future__ import annotations

import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import baci  # noqa: E402  the one door for BACI

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "out", "arsenic_exposure.json")
YEARS = (2019, 2020, 2021, 2022, 2023, 2024)
CODE, BASKET = "280480", "281129"
EU27 = ["AT", "BE", "BG", "HR", "CY", "CZ", "DK", "EE", "FI", "FR", "DE", "GR", "HU", "IE", "IT", "LV", "LT", "LU", "MT", "NL", "PL",
        "PT", "RO", "SK", "SI", "ES", "SE"]
MARKETS = {"United States": ["US"], "European Union": EU27, "Japan": ["JP"], "South Korea": ["KR"], "India": ["IN"], "China": ["CN"]}
PLAIN = {"Russian Federation": "Russia", "USA": "United States", "Rep. of Korea": "South Korea", "Türkiye": "Turkey", "Viet Nam": "Vietnam",
         "China, Hong Kong SAR": "Hong Kong", "Bolivia (Plurinational State of)": "Bolivia", "Lao People's Dem. Rep.": "Laos",
         "Iran (Islamic Rep. of)": "Iran", "Other Asia, nes": "Taiwan"}
PRODUCERS = ("Peru", "China", "Morocco", "Belgium", "Russia", "Japan")


def shares(series, n=8):
    total = float(series.sum())
    top = series.sort_values(ascending=False)
    return {"tonnes": round(total, 1), "top": [{"name": k, "share": round(float(v / total), 4), "tonnes": round(float(v), 1)}
                                               for k, v in top.head(n).items()] if total else []}


def main():
    frame = baci.countries()
    # former entities share ISO codes with their successors: keep the current ones only
    keep = {int(r.code) for r in frame.itertuples() if "(..." not in str(r.name)}
    names = {int(r.code): PLAIN.get(r.name, r.name) for r in frame.itertuples()}
    iso2 = {int(r.code): r.iso2 for r in frame.itertuples()}
    out = {"source": "CEPII BACI V202601, based on UN Comtrade", "nomenclature": "HS 2017",
           "code": CODE, "label": "Arsenic", "basket_code": BASKET,
           "basket_label": "Other inorganic oxygen compounds of non-metals (holds arsenic trioxide with other compounds)",
           "unit": "tonnes (customs net weight of the product); US dollars", "years": list(YEARS),
           "markets": {k: ("EU27, imports from outside the EU" if k == "European Union" else "national imports") for k in MARKETS},
           "by_year": {}, "basket_by_year": {}}
    for year in YEARS:
        raw = baci.year(year, codes=[CODE, BASKET])
        raw = raw[raw["i"].isin(keep) & raw["j"].isin(keep)]
        raw = raw.assign(exporter=raw["i"].map(names), importer=raw["j"].map(names), ei=raw["i"].map(iso2), ji=raw["j"].map(iso2),
                         usd=raw["v"] * 1000)
        df = raw[raw["k"] == CODE]
        ex_t = df.groupby("exporter")["q"].sum()
        ex_v = df.groupby("exporter")["usd"].sum()
        world = shares(ex_t, n=10)
        world["usd"] = round(float(df["usd"].sum()))
        world["flows_without_weight"] = round(float(df["q"].isna().mean()), 4) if len(df) else None
        world["value_without_weight"] = round(float(df.loc[df["q"].isna(), "usd"].sum() / df["usd"].sum()), 4) if len(df) else None
        for x in world["top"]:
            x["usd"] = round(float(ex_v.get(x["name"], 0.0)))
            x["value_share"] = round(float(ex_v.get(x["name"], 0.0) / df["usd"].sum()), 4)
            x["usd_per_kg"] = round(x["usd"] / (x["tonnes"] * 1000), 2) if x["tonnes"] else None
        by_value = ex_v.sort_values(ascending=False)
        world["top_by_value"] = [{"name": k, "value_share": round(float(v / df["usd"].sum()), 4), "usd": round(float(v)),
                                  "tonnes": round(float(ex_t.get(k, 0.0)), 1),
                                  "usd_per_kg": round(float(v / (ex_t.get(k, 0.0) * 1000)), 2) if ex_t.get(k, 0.0) else None}
                                 for k, v in by_value.head(8).items()]
        world["importers"] = shares(df.groupby("importer")["q"].sum(), n=10)["top"]
        leader = world["top"][0]["name"] if world["top"] else None
        markets = {}
        for market, members in MARKETS.items():
            m = df[df["ji"].isin(members) & ~df["ei"].isin(members)]
            by = m.groupby("exporter")["q"].sum()
            byv = m.groupby("exporter")["usd"].sum()
            rec = shares(by, n=5)
            rec["usd"] = round(float(m["usd"].sum()))
            rec["share_from_world_leader"] = round(float(by.get(leader, 0.0) / by.sum()), 4) if by.sum() else None
            rec["share_from_china"] = round(float(by.get("China", 0.0) / by.sum()), 4) if by.sum() else None
            rec["value_share_from_china"] = round(float(byv.get("China", 0.0) / byv.sum()), 4) if byv.sum() else None
            rec["top_by_value"] = [{"name": k, "value_share": round(float(v / byv.sum()), 4)} for k, v in byv.sort_values(ascending=False).head(4).items()] if byv.sum() else []
            markets[market] = rec
        cn_x = df[df["exporter"] == "China"]
        eu_x = df[df["ei"].isin(EU27) & ~df["ji"].isin(EU27)]
        out["by_year"][str(year)] = {
            "world": world, "world_leader": leader, "markets": markets,
            "china_exports": dict(shares(cn_x.groupby("importer")["q"].sum(), n=8), usd=round(float(cn_x["usd"].sum()))),
            "eu27_exports_outside_eu": round(float(eu_x["q"].sum()), 1),
            "exporters_all": {k: round(float(v), 1) for k, v in ex_t.sort_values(ascending=False).items() if v >= 1},
        }
        b = raw[raw["k"] == BASKET]
        bx = b.groupby("exporter")["q"].sum()
        us_b = b[b["ji"] == "US"]
        out["basket_by_year"][str(year)] = {
            "world_t": round(float(b["q"].sum()), 1), "world_usd": round(float(b["usd"].sum())),
            "top": shares(bx, n=6)["top"],
            "producers_exports_t": {c: round(float(bx.get(c, 0.0)), 1) for c in PRODUCERS},
            "us_imports_t": round(float(us_b["q"].sum()), 1),
            "us_imports_from_china_t": round(float(us_b[us_b["exporter"] == "China"]["q"].sum()), 1),
        }
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w", encoding="utf-8", newline="\n") as handle:
        json.dump(out, handle, ensure_ascii=False, indent=1)
        handle.write("\n")
    last = out["by_year"][str(YEARS[-1])]
    print("wrote arsenic_exposure.json: %s %.0f%% of %s t of HS 280480 by weight in %d" % (
        last["world_leader"], 100 * last["world"]["top"][0]["share"], last["world"]["tonnes"], YEARS[-1]))


if __name__ == "__main__":
    main()
