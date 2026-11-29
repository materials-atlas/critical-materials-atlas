"""Trade in HS 280450 (boron and tellurium together) by value and by weight, and where six markets buy it, from the
local BACI extract.

out/tellurium_trade.json (written earlier by extract_baci.py) gives world exporter shares by value for the page's
trade table and is not rewritten here. HS 280450 is a basket: it holds elemental boron as well as tellurium, and BACI
cannot separate them. This script writes, for 2018, 2022 and 2024, the world exporter and importer shares of the
basket by value, the tonnage carried at unit values far below any tellurium or boron price (which is why weight is not
used for world shares), what six importing markets bought and from whom, and the partners of the countries that
process tellurium bought from others. The EU is one market: trade between member states is left out.

Reads BACI only through baci.py. No network access. Run from the repository root:
    python tellurium-chain/extract_exposure.py
"""
from __future__ import annotations

import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import baci  # noqa: E402  the one door for BACI

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "out", "tellurium_exposure.json")
CODE = "280450"
YEARS = (2018, 2022, 2024)
SERIES = range(2017, 2025)
LOW_UNIT_VALUE = 5.0     # US dollars a kilogram: far below any price of refined tellurium or elemental boron
EU27 = ["AT", "BE", "BG", "HR", "CY", "CZ", "DK", "EE", "FI", "FR", "DE", "GR", "HU", "IE", "IT", "LV", "LT", "LU", "MT", "NL", "PL",
        "PT", "RO", "SK", "SI", "ES", "SE"]
MARKETS = {"United States": ["US"], "European Union": EU27, "Japan": ["JP"], "South Korea": ["KR"], "India": ["IN"], "China": ["CN"]}
PLAIN = {"Russian Federation": "Russia", "USA": "United States", "Rep. of Korea": "South Korea", "Türkiye": "Turkey", "Viet Nam": "Vietnam",
         "China, Hong Kong SAR": "Hong Kong", "Lao People's Dem. Rep.": "Laos"}
NAMED = ("China", "Canada", "Singapore", "Philippines", "South Korea", "Germany", "United States", "Japan", "Russia", "Hong Kong",
         "Malaysia", "Belgium", "Sweden", "Australia", "Laos", "Thailand", "France", "Spain", "Luxembourg")
FOCUS = ("Canada", "China", "Germany", "Philippines", "Singapore", "Hong Kong")


def shares(series, n=8):
    total = float(series.sum())
    top = series.sort_values(ascending=False)
    return {"total": round(total, 1), "top": [{"name": k, "share": round(float(v / total), 4)} for k, v in top.head(n).items()] if total else [],
            "named": {k: round(float(top.get(k, 0.0) / total), 4) if total else 0.0 for k in NAMED}}


def main():
    frame = baci.countries()
    # map by numeric code; former entities, whose names carry "(...", share ISO codes with their successors
    live = [r for r in frame.itertuples() if r.name and "(..." not in r.name]
    names = {int(r.code): PLAIN.get(r.name, r.name) for r in live}
    iso2 = {int(r.code): r.iso2 for r in live}
    out = {"source": "CEPII BACI V202601, based on UN Comtrade", "code": CODE, "code_title": "Boron; tellurium (one six-digit line)",
           "units": "value in thousand US dollars; weight in tonnes (customs net weight)", "low_unit_value_usd_per_kg": LOW_UNIT_VALUE,
           "years": list(YEARS), "markets": {k: ("EU27, imports from outside the EU" if k == "European Union" else "national imports") for k in MARKETS},
           "series": {}, "by_year": {}}
    for year in SERIES:
        df = baci.year(year, codes=[CODE])
        df = df[df["i"].isin(names) & df["j"].isin(names)]
        df = df.assign(exporter=df["i"].map(names), importer=df["j"].map(names), ei=df["i"].map(iso2), ji=df["j"].map(iso2))
        uv = df["v"] / df["q"]          # thousand US dollars per tonne = US dollars per kilogram
        low = df[uv < LOW_UNIT_VALUE]
        out["series"][str(year)] = {"world_kusd": round(float(df["v"].sum())), "world_tonnes": round(float(df["q"].sum()), 1),
                                    "tonnes_below_low_unit_value": round(float(low["q"].sum()), 1),
                                    "kusd_below_low_unit_value": round(float(low["v"].sum()), 1)}
        if year not in YEARS:
            continue
        world_v = shares(df.groupby("exporter")["v"].sum())
        leader = world_v["top"][0]["name"]
        rec = {"world_exporters_by_value": world_v, "world_importers_by_value": shares(df.groupby("importer")["v"].sum()),
               "world_leader_by_value": leader, "flows_without_weight": int(df["q"].isna().sum()),
               "largest_low_value_flows": [{"exporter": r.exporter, "importer": r.importer, "tonnes": round(float(r.q), 1), "kusd": round(float(r.v), 1)}
                                           for r in low.sort_values("q", ascending=False).head(5).itertuples()],
               "markets": {}, "partners": {}}
        for market, members in MARKETS.items():
            m = df[df["ji"].isin(members) & ~df["ei"].isin(members)]
            by_v, by_q = m.groupby("exporter")["v"].sum(), m.groupby("exporter")["q"].sum()
            r = {"kusd": round(float(by_v.sum()), 1), "tonnes": round(float(by_q.sum()), 1),
                 "unit_value_usd_per_kg": round(float(by_v.sum() / by_q.sum()), 1) if by_q.sum() else None,
                 "suppliers_by_value": shares(by_v, n=5),
                 "share_from_world_leader_by_value": round(float(by_v.get(leader, 0.0) / by_v.sum()), 4) if by_v.sum() else None,
                 "own_exporter": leader in [names[c] for c in names if iso2.get(c) in members]}
            rec["markets"][market] = r
        for country in FOCUS:
            ex, im = df[df["exporter"] == country], df[df["importer"] == country]
            rec["partners"][country] = {
                "exports_kusd": round(float(ex["v"].sum()), 1), "exports_tonnes": round(float(ex["q"].sum()), 1),
                "imports_kusd": round(float(im["v"].sum()), 1), "imports_tonnes": round(float(im["q"].sum()), 1),
                "destinations_by_weight": {k: round(float(v), 1) for k, v in ex.groupby("importer")["q"].sum().sort_values(ascending=False).head(5).items()},
                "origins_by_weight": {k: round(float(v), 1) for k, v in im.groupby("exporter")["q"].sum().sort_values(ascending=False).head(5).items()},
                "origins_by_value": {k: round(float(v), 1) for k, v in im.groupby("exporter")["v"].sum().sort_values(ascending=False).head(5).items()}}
        out["by_year"][str(year)] = rec
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w", encoding="utf-8", newline="\n") as handle:
        json.dump(out, handle, ensure_ascii=False, indent=1)
        handle.write("\n")
    last = out["by_year"][str(YEARS[-1])]
    print("wrote tellurium_exposure.json: %s leads basket exports by value in %d with %.0f%%; %.0f t of %.0f t below $%g/kg"
          % (last["world_leader_by_value"], YEARS[-1], 100 * last["world_exporters_by_value"]["top"][0]["share"],
             out["series"][str(YEARS[-1])]["tonnes_below_low_unit_value"], out["series"][str(YEARS[-1])]["world_tonnes"], LOW_UNIT_VALUE))


if __name__ == "__main__":
    main()
