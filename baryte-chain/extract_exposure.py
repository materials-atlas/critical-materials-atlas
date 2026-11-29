"""Baryte trade by weight and by value, and where six importing markets buy it, from the local BACI extract.

Natural barium sulphate (HS 2511.10, baryte) is the line that matters; natural barium carbonate (HS 2511.20, witherite)
and other sulphates of barium (HS 2833.27, mostly the chemically precipitated form) are kept apart and reported for
scale. The six-digit code does not separate crude from ground baryte; national ten-digit lines do (the United States
uses 2511.10.5000 for crude and 2511.10.1000 for ground), so this extract cannot split the two.

out/baryte_trade.json (written earlier by extract_baci.py) gives world exporter shares by value for the page's trade
table and is not rewritten here. This script gives, for each line:
  - the world exporter and importer shares in 2019, 2023 and 2024, by customs net weight and by value;
  - the supplier shares seen by six markets, the EU treated as one market (trade between member states left out);
  - where the leading exporters' shipments went, by weight;
  - each exporter's value per tonne, on flows that carry a weight;
  - a yearly series, 2017 to 2024, of world tonnage and value and the main exporters' tonnage.

Weight screen. A few flows carry a tonnage far out of line with their value: in 2024 the United States to Canada
flow carries 901,782 tonnes for USD 5.5 million (USD 6 a tonne), against 65 thousand tonnes of all US barite exports
in the USGS summary of 2026. Shares by weight are therefore also given with flows priced below USD 15 a tonne left out
(about a sixth of India's average export unit value, the lowest of the large exporters, and below every exporter's
average); the flows left out are listed.
Shares by value use every flow.

Reads BACI only through baci.py (HS 2017 edition, the default for these years). No network access.
Run from the repository root:
    python baryte-chain/extract_exposure.py
"""
from __future__ import annotations

import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import baci  # noqa: E402  the one door for BACI

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "out", "baryte_exposure.json")
GROUPS = {
    "baryte": {"label": "Natural barium sulphate (baryte)", "codes": ["251110"]},
    "witherite": {"label": "Natural barium carbonate (witherite)", "codes": ["251120"]},
    "precipitated": {"label": "Other sulphates of barium (mostly precipitated)", "codes": ["283327"]},
}
YEARS = (2019, 2023, 2024)
LOW_PRICE = 15.0  # USD per tonne, see the weight screen above
SERIES = tuple(range(2017, 2025))
EU27 = ["AT", "BE", "BG", "HR", "CY", "CZ", "DK", "EE", "FI", "FR", "DE", "GR", "HU", "IE", "IT", "LV", "LT", "LU", "MT", "NL", "PL",
        "PT", "RO", "SK", "SI", "ES", "SE"]
MARKETS = {"United States": ["US"], "European Union": EU27, "Japan": ["JP"], "South Korea": ["KR"], "India": ["IN"], "China": ["CN"]}
PLAIN = {"Russian Federation": "Russia", "USA": "United States", "Rep. of Korea": "South Korea", "Türkiye": "Turkey", "Viet Nam": "Vietnam",
         "China, Hong Kong SAR": "Hong Kong", "Other Asia, nes": "Taiwan", "Lao People's Dem. Rep.": "Laos", "Iran (Islamic Rep. of)": "Iran",
         "United Rep. of Tanzania": "Tanzania", "Bolivia (Plurinational State of)": "Bolivia"}
# countries whose exact share is stored whatever their rank, for sentences on the page
NAMED = ("India", "China", "Morocco", "Laos", "Turkey", "Mexico", "Kazakhstan", "Iran", "Russia", "Pakistan", "Vietnam", "Thailand",
         "Netherlands", "Germany", "Bulgaria", "Slovakia", "United Kingdom", "United States", "Saudi Arabia", "United Arab Emirates",
         "Norway", "Canada", "Brazil", "Malaysia", "Indonesia", "Singapore", "Hong Kong", "Egypt", "Algeria", "Nigeria", "Oman", "Kuwait",
         "Iraq", "Qatar", "Japan", "South Korea", "Taiwan", "Italy", "Spain", "France", "Belgium", "Poland", "Argentina", "Colombia",
         "Australia", "Bolivia", "Peru", "Myanmar", "Tunisia", "Azerbaijan", "Turkmenistan", "Uzbekistan")
LEADERS = ("India", "China", "Morocco", "Laos", "Turkey", "Mexico", "Kazakhstan", "Vietnam", "Thailand", "Netherlands")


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
        df = df.assign(uv=df["v"] / df["q"] * 1000)
        df = df.assign(low=df["q"].notna() & (df["q"] > 0) & (df["uv"] < LOW_PRICE))
        ser = {}
        for g in GROUPS:
            d = df[df["g"] == g]
            ex = d[~d["low"]].groupby("exporter")["q"].sum()
            exv = d.groupby("exporter")["v"].sum()
            ser[g] = {"world_tonnes": round(float(d["q"].sum()), 1), "world_tonnes_screened": round(float(d[~d["low"]]["q"].sum()), 1),
                      "world_kusd": round(float(d["v"].sum()), 1),
                      "exporters_t_screened": {c: round(float(ex.get(c, 0.0)), 1) for c in LEADERS},
                      "exporters_kusd": {c: round(float(exv.get(c, 0.0)), 1) for c in LEADERS},
                      "us_imports_t": round(float(d[d["ji"] == "US"]["q"].sum()), 1)}
        out["series"][str(year)] = ser
        if year not in YEARS:
            continue
        res = {}
        for g in GROUPS:
            d = df[df["g"] == g]
            ds = d[~d["low"]]
            low = d[d["low"]].sort_values("q", ascending=False)
            world = {"by_weight": shares(d.groupby("exporter")["q"].sum()), "by_weight_screened": shares(ds.groupby("exporter")["q"].sum()),
                     "by_value": shares(d.groupby("exporter")["v"].sum()),
                     "flows": int(len(d)), "flows_without_weight": round(float(d["q"].isna().mean()), 4) if len(d) else 0.0,
                     "screen": {"usd_per_t_below": LOW_PRICE, "flows_left_out": int(len(low)),
                                "tonnes_share_left_out": round(float(low["q"].sum() / d["q"].sum()), 6) if len(d) else 0.0,
                                "value_share_left_out": round(float(low["v"].sum() / d["v"].sum()), 6) if len(d) else 0.0,
                                "largest": [{"exporter": r.exporter, "importer": r.importer, "tonnes": round(float(r.q), 1),
                                             "kusd": round(float(r.v), 1), "usd_per_t": round(float(r.uv), 1)} for r in low.head(5).itertuples()]}}
            w = d[d["q"].notna() & (d["q"] > 0)]
            gq = w.groupby("exporter")[["v", "q"]].sum()
            world["usd_per_t"] = {c: round(float(gq.loc[c, "v"] / gq.loc[c, "q"] * 1000), 1) for c in gq.index if c in NAMED}
            world["usd_per_t_all"] = round(float(w["v"].sum() / w["q"].sum() * 1000), 1) if len(w) else None
            importers = {"by_weight": shares(d.groupby("importer")["q"].sum()), "by_weight_screened": shares(ds.groupby("importer")["q"].sum()),
                         "by_value": shares(d.groupby("importer")["v"].sum())}
            markets = {}
            for market, members in MARKETS.items():
                m = d[d["ji"].isin(members) & ~d["ei"].isin(members)]
                ms = m[~m["low"]]
                markets[market] = {"by_weight": shares(ms.groupby("exporter")["q"].sum(), n=5),
                                   "by_value": shares(m.groupby("exporter")["v"].sum(), n=5)}
            destinations = {e: shares(ds[ds["exporter"] == e].groupby("importer")["q"].sum(), n=6) for e in LEADERS}
            res[g] = {"world": world, "importers": importers, "leader_by_value": world["by_value"]["top"][0]["name"] if world["by_value"]["top"] else None,
                      "leader_by_weight": world["by_weight"]["top"][0]["name"] if world["by_weight"]["top"] else None,
                      "markets": markets, "destinations": destinations}
        out["by_year"][str(year)] = res
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w", encoding="utf-8", newline="\n") as handle:
        json.dump(out, handle, ensure_ascii=False, indent=1)
        handle.write("\n")
    last = out["by_year"][str(YEARS[-1])]["baryte"]["world"]
    print("wrote baryte_exposure.json: baryte (HS 251110) %d, %s leads by screened weight with %.0f%%, %s by value with %.0f%%"
          % (YEARS[-1], last["by_weight_screened"]["top"][0]["name"], 100 * last["by_weight_screened"]["top"][0]["share"],
             last["by_value"]["top"][0]["name"], 100 * last["by_value"]["top"][0]["share"]))


if __name__ == "__main__":
    main()
