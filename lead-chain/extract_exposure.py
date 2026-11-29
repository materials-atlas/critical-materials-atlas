"""Lead trade by weight, and where six importing markets buy it, from the local BACI extract.

out/lead_trade.json (written earlier by extract_baci.py) gives world exporter shares by value for the page's trade
table and is not rewritten here. This script gives, by customs weight, the world exporter and importer shares of five
traded forms (lead ores and concentrates; unwrought lead; refined lead, the part of unwrought lead that is at least
99.9% lead; lead waste and scrap; spent cells, batteries and accumulators of every chemistry) and the supplier shares
seen by six markets, so that a world share can be set beside each importer's own exposure. The EU is one market:
trade between member states is left out and its imports are those from outside the EU.

Ore and concentrate (2607) is recorded by gross weight, not by lead content. Spent batteries (8548.10) cover every
chemistry and are recorded by gross weight; the lead in them is not stated.

Flows whose unit value is implausible for the product are left out of every share and listed by year with their
tonnage: unwrought lead (7801) below US$800 a tonne, and lead scrap and spent batteries below US$200 a tonne. Ore and
concentrate flows are kept, as in the zinc study, because heading 2607 includes ore of low grade; the tonnage recorded
below US$600 a tonne is written out, and so is the largest such flow, Peru to China in 2022 to 2024, whose tonnage
matches Peru's mine output while its price does not. China's share of imports is also written without that flow. The
reasons are on the page and in README.md.

Reads BACI only through baci.py. No network access. Run from the repository root:
    python lead-chain/extract_exposure.py
"""
from __future__ import annotations

import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import baci  # noqa: E402  the one door for BACI

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "out", "lead_exposure.json")
YEARS = (2018, 2023, 2024)
SERIES = range(2017, 2025)
PRODUCTS = {
    "concentrate": {"label": "Lead ores and concentrates", "codes": ["260700"]},
    "unwrought": {"label": "Unwrought lead", "codes": ["780110", "780191", "780199"]},
    "refined": {"label": "Refined lead", "codes": ["780110"]},
    "scrap": {"label": "Lead waste and scrap", "codes": ["780200"]},
    "batteries": {"label": "Spent cells, batteries and accumulators", "codes": ["854810"]},
}
FLOORS = {"7801": 800.0, "7802": 200.0, "8548": 200.0}   # US dollars a tonne, by heading: below this a flow is left out
CONC_LOW = 600.0          # US dollars a tonne: ore and concentrate recorded below this is written out, not removed
EU27 = ["AT", "BE", "BG", "HR", "CY", "CZ", "DK", "EE", "FI", "FR", "DE", "GR", "HU", "IE", "IT", "LV", "LT", "LU", "MT", "NL", "PL",
        "PT", "RO", "SK", "SI", "ES", "SE"]
MARKETS = {"United States": ["US"], "European Union": EU27, "Japan": ["JP"], "South Korea": ["KR"], "India": ["IN"], "China": ["CN"]}
PLAIN = {"Russian Federation": "Russia", "USA": "United States", "Rep. of Korea": "South Korea", "Türkiye": "Turkey", "Viet Nam": "Vietnam",
         "China, Hong Kong SAR": "Hong Kong", "Dem. Rep. of the Congo": "DR Congo", "Dem. People's Rep. of Korea": "North Korea",
         "Bolivia (Plurinational State of)": "Bolivia", "Iran (Islamic Rep. of)": "Iran", "United Rep. of Tanzania": "Tanzania",
         "Lao People's Dem. Rep.": "Laos", "Côte d'Ivoire": "Cote d'Ivoire", "Bosnia Herzegovina": "Bosnia and Herzegovina"}
NAMED = ("Peru", "Australia", "United States", "Mexico", "Bolivia", "Turkey", "Sweden", "Kazakhstan", "Russia", "South Africa", "Canada",
         "India", "China", "South Korea", "Japan", "Spain", "Belgium", "Netherlands", "France", "Germany", "Italy", "Poland", "Bulgaria",
         "Czechia", "United Kingdom", "Ireland", "Portugal", "Greece", "Iran", "Brazil", "Malaysia", "Singapore", "Taiwan", "Vietnam",
         "Thailand", "Indonesia", "Philippines", "Myanmar", "Laos", "Cuba", "Mongolia", "Tajikistan", "Uzbekistan", "United Arab Emirates",
         "Saudi Arabia", "Yemen", "Nigeria", "Ghana", "Mozambique", "Papua New Guinea", "Mauritania", "Cote d'Ivoire", "Mali", "Morocco",
         "Eritrea", "Namibia", "Norway", "Switzerland", "Dominican Republic", "Chile", "Argentina", "Ecuador", "Colombia", "Pakistan",
         "Bangladesh", "Sri Lanka", "Kenya", "Tanzania", "Senegal", "Ukraine", "Lebanon", "Israel", "Egypt", "Algeria", "Tunisia")
DESTINATIONS = ("United States", "Peru", "Russia", "Australia", "Mexico", "India", "South Korea", "Canada", "Kazakhstan", "Malaysia",
                "United Kingdom", "France", "Netherlands")


def shares(series, n=8):
    total = float(series.sum())
    top = series.sort_values(ascending=False)
    return {"tonnes": round(total), "hhi": round(float(((top / total) ** 2).sum()) * 10000) if total else None,
            "top": [{"name": k, "share": round(float(v / total), 4)} for k, v in top.head(n).items()] if total else [],
            "named": {k: round(float(top.get(k, 0.0) / total), 4) if total else 0.0 for k in NAMED}}


def floor_of(code):
    return FLOORS.get(code[:4], 0.0)


def main():
    frame = baci.countries()
    # map by numeric code; former entities, whose names carry "(...", share ISO codes with their successors
    live = [r for r in frame.itertuples() if r.name and "(..." not in r.name]
    names = {int(r.code): PLAIN.get(r.name, r.name) for r in live}
    iso2 = {int(r.code): r.iso2 for r in live}
    codes = sorted({c for p in PRODUCTS.values() for c in p["codes"]})
    out = {"source": "CEPII BACI V202601, based on UN Comtrade",
           "unit": "tonnes (customs weight; gross weight of ore and concentrate and of spent batteries)",
           "years": list(YEARS), "products": {k: {"label": v["label"], "codes": v["codes"]} for k, v in PRODUCTS.items()},
           "markets": {k: ("EU27, imports from outside the EU" if k == "European Union" else "national imports") for k in MARKETS},
           "floors_usd_per_t": FLOORS, "concentrate_low_usd_per_t": CONC_LOW, "by_year": {}, "series": {}, "left_out": {},
           "concentrate_low": {}}
    for year in SERIES:
        df = baci.year(year, codes=codes)
        df = df[df["i"].isin(names) & df["j"].isin(names)]
        df = df.assign(exporter=df["i"].map(names), importer=df["j"].map(names), ei=df["i"].map(iso2), ji=df["j"].map(iso2),
                       uv=df["v"] * 1000 / df["q"])     # BACI value is thousand US dollars
        bad = df["uv"] < df["k"].map(floor_of)
        dropped = df[bad].sort_values("q", ascending=False)
        out["left_out"][str(year)] = {
            "tonnes_by_heading": {h: round(float(dropped.loc[dropped["k"].str.startswith(h), "q"].sum())) for h in FLOORS},
            "largest": [{"exporter": r.exporter, "importer": r.importer, "code": r.k, "tonnes": round(r.q), "usd_per_t": round(r.uv)}
                        for r in dropped.head(12).itertuples()]}
        conc_all = df[df["k"] == "260700"]
        low = conc_all[conc_all["uv"] < CONC_LOW].sort_values("q", ascending=False)
        out["concentrate_low"][str(year)] = {
            "tonnes": round(float(low["q"].sum())), "share_of_world": round(float(low["q"].sum()) / float(conc_all["q"].sum()), 4),
            "largest": [{"exporter": r.exporter, "importer": r.importer, "tonnes": round(r.q), "usd_per_t": round(r.uv)}
                        for r in low.head(6).itertuples()]}
        kept = df[~bad]
        row = {}
        for key, product in PRODUCTS.items():
            d = kept[kept["k"].isin(product["codes"])]
            q = float(d["q"].sum())
            row[key] = {"world_tonnes": round(q), "world_kusd": round(float(d["v"].sum())),
                        "china_import_share": round(float(d.loc[d["importer"] == "China", "q"].sum()) / q, 4) if q else None,
                        "china_export_share": round(float(d.loc[d["exporter"] == "China", "q"].sum()) / q, 4) if q else None,
                        "china_imports_t": round(float(d.loc[d["importer"] == "China", "q"].sum())),
                        "china_exports_t": round(float(d.loc[d["exporter"] == "China", "q"].sum())),
                        "us_imports_t": round(float(d.loc[d["importer"] == "United States", "q"].sum())),
                        "us_exports_t": round(float(d.loc[d["exporter"] == "United States", "q"].sum()))}
        qa = float(conc_all["q"].sum())
        pc = conc_all[(conc_all["exporter"] == "Peru") & (conc_all["importer"] == "China")]
        pq = float(pc["q"].sum())
        row["concentrate"].update({
            "world_unit_value": round(1000 * float(conc_all["v"].sum()) / qa),
            "china_import_share_without_peru_china": round((float(conc_all.loc[conc_all["importer"] == "China", "q"].sum()) - pq) / (qa - pq), 4),
            "peru_export_share_without_peru_china": round((float(conc_all.loc[conc_all["exporter"] == "Peru", "q"].sum()) - pq) / (qa - pq), 4),
            "peru_exports_t": round(float(conc_all.loc[conc_all["exporter"] == "Peru", "q"].sum())),
            "peru_to_china_t": round(pq),
            "peru_to_china_usd_t": round(1000 * float(pc["v"].sum()) / float(pc["q"].sum())) if float(pc["q"].sum()) else None,
            "peru_other_usd_t": round(1000 * float(conc_all.loc[(conc_all["exporter"] == "Peru") & (conc_all["importer"] != "China"), "v"].sum())
                                      / float(conc_all.loc[(conc_all["exporter"] == "Peru") & (conc_all["importer"] != "China"), "q"].sum()))})
        bt = kept[(kept["k"] == "854810") & (kept["exporter"] == "United States")]
        row["batteries"].update({"us_to": {m: round(float(bt.loc[bt["importer"] == m, "q"].sum())) for m in ("Mexico", "South Korea", "India", "Canada")}})
        ref = kept[(kept["k"] == "780110") & (kept["importer"] == "United States")]
        row["refined"].update({"us_from": {m: round(float(ref.loc[ref["exporter"] == m, "q"].sum()))
                                           for m in ("Canada", "South Korea", "Mexico", "Australia", "China")}})
        out["series"][str(year)] = row
        if year not in YEARS:
            continue
        res = {}
        for key, product in PRODUCTS.items():
            d = kept[kept["k"].isin(product["codes"])]
            world = shares(d.groupby("exporter")["q"].sum())
            world["flows_without_weight"] = round(float(d["q"].isna().mean()), 4)
            importers = shares(d.groupby("importer")["q"].sum())
            leader = world["top"][0]["name"] if world["top"] else None
            markets = {}
            for market, members in MARKETS.items():
                m = d[d["ji"].isin(members) & ~d["ei"].isin(members)]
                by = m.groupby("exporter")["q"].sum()
                rec = shares(by, n=5)
                rec["share_from_world_leader"] = round(float(by.get(leader, 0.0) / by.sum()), 4) if by.sum() else None
                markets[market] = rec
            destinations = {}
            for exporter in dict.fromkeys([t["name"] for t in world["top"][:5]] + list(DESTINATIONS)):
                e = d[d["exporter"] == exporter]
                if len(e):
                    destinations[exporter] = shares(e.groupby("importer")["q"].sum(), n=5)
            res[key] = {"world": world, "importers": importers, "world_leader": leader, "markets": markets, "destinations": destinations}
        out["by_year"][str(year)] = res
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w", encoding="utf-8", newline="\n") as handle:
        json.dump(out, handle, ensure_ascii=False, indent=1)
        handle.write("\n")
    last = out["by_year"][str(YEARS[-1])]
    print("wrote lead_exposure.json:", "; ".join(
        "%s %s %.0f%%" % (k, v["world_leader"], 100 * v["world"]["top"][0]["share"]) for k, v in last.items()))


if __name__ == "__main__":
    main()
