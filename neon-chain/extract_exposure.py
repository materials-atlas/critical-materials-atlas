"""Trade in rare gases other than argon (HS 2804.29) from and to the countries that matter for neon, from the local BACI
extract.

HS 2804.29 is a basket: helium, neon, krypton and xenon share one six-digit line, and by value it is mostly helium in
the markets that publish a split (see the helium study). Nothing here is a neon series. out/neon_trade.json (written
earlier by extract_baci.py) gives world exporter shares by value for the page's trade table and is not rewritten here.
This script gives, by value and by customs net weight, for each year from 2017 to 2024:
  - world trade in the line;
  - the exports of Ukraine, Russia and China, with their largest destinations;
  - the imports of six markets (the EU as one market, trade between member states left out), with the shares bought
    from Ukraine, Russia, China, the United States and Qatar, and the largest supplier.

Reads BACI only through baci.py. No network access. Run from the repository root:
    python neon-chain/extract_exposure.py
"""
from __future__ import annotations

import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import baci  # noqa: E402  the one door for BACI

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "out", "neon_exposure.json")
CODE = "280429"
SERIES = tuple(range(2017, 2025))
EU27 = ["AT", "BE", "BG", "HR", "CY", "CZ", "DK", "EE", "FI", "FR", "DE", "GR", "HU", "IE", "IT", "LV", "LT", "LU", "MT", "NL", "PL",
        "PT", "RO", "SK", "SI", "ES", "SE"]
MARKETS = {"United States": ["US"], "European Union": EU27, "Japan": ["JP"], "South Korea": ["KR"], "India": ["IN"], "China": ["CN"]}
PLAIN = {"Russian Federation": "Russia", "USA": "United States", "Rep. of Korea": "South Korea", "Türkiye": "Turkey", "Viet Nam": "Vietnam",
         "China, Hong Kong SAR": "Hong Kong", "Other Asia, nes": "Taiwan", "Rep. of Moldova": "Moldova"}
SELLERS = ("Ukraine", "Russia", "China")
NAMED = ("Ukraine", "Russia", "China", "United States", "Qatar", "Algeria", "Germany", "France", "South Korea", "Japan", "Taiwan")


def top(series, n=6):
    total = float(series.sum())
    s = series.sort_values(ascending=False)
    return [{"name": k, "share": round(float(v / total), 4)} for k, v in s.head(n).items()] if total else []


def main():
    frame = baci.countries()
    # map by numeric code; former entities, whose names carry "(...", share ISO codes with their successors
    live = [r for r in frame.itertuples() if r.name and "(..." not in r.name]
    names = {int(r.code): PLAIN.get(r.name, r.name) for r in live}
    iso2 = {int(r.code): r.iso2 for r in live}
    out = {"source": "CEPII BACI V202601, based on UN Comtrade", "code": CODE,
           "label": "Rare gases other than argon (helium, neon, krypton, xenon), HS 2804.29",
           "unit": "value in thousand US dollars; tonnes (customs net weight)", "years": list(SERIES),
           "markets": {k: ("EU27, imports from outside the EU" if k == "European Union" else "national imports") for k in MARKETS},
           "by_year": {}}
    for year in SERIES:
        df = baci.year(year, codes=[CODE])
        df = df[df["i"].isin(names) & df["j"].isin(names)]
        df = df.assign(exporter=df["i"].map(names), importer=df["j"].map(names), ei=df["i"].map(iso2), ji=df["j"].map(iso2))
        ex_v = df.groupby("exporter")["v"].sum()
        rec = {"world_kusd": round(float(df["v"].sum())), "world_tonnes": round(float(df["q"].sum()), 1),
               "exporter_share_value": {c: round(float(ex_v.get(c, 0.0) / ex_v.sum()), 4) for c in NAMED},
               "exporter_rank_value": {c: int((ex_v > ex_v.get(c, 0.0)).sum()) + 1 if c in ex_v else None for c in SELLERS},
               "sellers": {}, "markets": {}}
        for c in SELLERS:
            s = df[df["exporter"] == c]
            rec["sellers"][c] = {"kusd": round(float(s["v"].sum())), "tonnes": round(float(s["q"].sum()), 1),
                                 "destinations_value": top(s.groupby("importer")["v"].sum())}
        for market, members in MARKETS.items():
            m = df[df["ji"].isin(members) & ~df["ei"].isin(members)]
            by = m.groupby("exporter")["v"].sum()
            total = float(by.sum())
            rec["markets"][market] = {"kusd": round(total),
                                      "share_value": {c: round(float(by.get(c, 0.0) / total), 4) if total else 0.0 for c in NAMED},
                                      "largest": top(by, 3)}
        out["by_year"][str(year)] = rec
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w", encoding="utf-8", newline="\n") as handle:
        json.dump(out, handle, ensure_ascii=False, indent=1)
        handle.write("\n")
    a, b = out["by_year"]["2021"]["sellers"]["Ukraine"], out["by_year"]["2024"]["sellers"]["Ukraine"]
    print("wrote neon_exposure.json: Ukraine's 2804.29 exports US$%.1f million in 2021, US$%.1f million in 2024"
          % (a["kusd"] / 1000, b["kusd"] / 1000))


if __name__ == "__main__":
    main()
