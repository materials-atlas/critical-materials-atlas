"""Build the static cobalt study and its evidence JSON.

Inputs: evidence_inputs.json (world source tables and quotations transcribed and checked against the saved sources on
29 November 2026), europe_inputs.json (European figures, rulings, projects and quotations, 13 December 2026), the
tables in data/ (Eurostat trade and PRODCOM written by pull_cobalt_tables.py; the plant register and the customs-line
table compiled by hand), article.html.in (the page text), out/cobalt_exposure.json (trade by weight and by value and
each market's suppliers, written by extract_exposure.py) and out/cobalt_trade.json (trade by value, written earlier by
extract_baci.py, unchanged). No network access. Run from the repository root:
    python cobalt-chain/record_cobalt.py
"""
from __future__ import annotations

import csv
from collections import defaultdict
from html import escape
import json
from pathlib import Path
from string import Template

HERE = Path(__file__).resolve().parent
DATA = HERE / "data"
EUROPE = HERE / "europe_inputs.json"
INPUTS = HERE / "evidence_inputs.json"
TEMPLATE = HERE / "article.html.in"
EXPOSURE = HERE / "out" / "cobalt_exposure.json"
TRADE = HERE / "out" / "cobalt_trade.json"
OUT = HERE / "out" / "cobalt_chain.json"
ARTICLE = HERE / "cobalt-chain.html"

TITLE = "Cobalt: the DR Congo mined an estimated 75% in 2024 and China refined an estimated 82% in 2023; in the EU, Finland made 94% of refined output"
DECK = ("Two mines majority-owned by CMOC Group of China reported cobalt output equal to half of the USGS estimate of Congolese output in 2024. By weight, in 2024, the DR Congo "
        "supplied 88% of world trade under HS 8105.20, the code for cobalt intermediates and unwrought cobalt, and China bought 90% "
        "of that trade; the United States, Japan and India bought none of their imports under the code from the DR Congo. In 2025 "
        "the DR Congo suspended exports and then capped them at 96,600 tonnes of cobalt a year for 2026 and 2027, 43% of the USGS estimate of its 2024 output.")
MARKETS = ("United States", "European Union", "Japan", "South Korea", "India", "China")
EU_MEMBERS = ("Austria", "Belgium", "Bulgaria", "Croatia", "Cyprus", "Czechia", "Denmark", "Estonia", "Finland", "France", "Germany", "Greece",
              "Hungary", "Ireland", "Italy", "Latvia", "Lithuania", "Luxembourg", "Malta", "Netherlands", "Poland", "Portugal", "Romania",
              "Slovakia", "Slovenia", "Spain", "Sweden")
FORMS = ("ore", "intermediates", "oxides", "scrap", "articles")   # rows of the code and exposure tables, in chain order
SMALL = 100           # a market importing less than this many tonnes of a form is shown as such, without shares
NAVY, TEAL, AMBER, GREY, INK, RULE = "#15323a", "#0e7c74", "#b7791f", "#aab5ba", "#1a1f24", "#e6e9e8"
FONT = "font-family:Inter,system-ui,Segoe UI,Arial,sans-serif"
SHORT = {"ore": "Ores and concentrates", "intermediates": "Intermediates, unwrought, powders", "oxides": "Oxides and hydroxides",
         "scrap": "Waste and scrap", "articles": "Wrought cobalt and articles"}
CODES = {  # what each customs category holds
    "ore": "Concentrate by gross weight. Congolese ore is now mostly turned into hydroxide before export.",
    "intermediates": "Crude hydroxide, matte and other intermediates, and also refined metal and powder: one code for two stages.",
    "oxides": "Refined oxides such as the tetroxide. The low unit value of Congolese shipments suggests cruder material as well.",
    "scrap": "Cobalt waste and scrap.",
    "articles": "Wrought cobalt and articles.",
}


def load(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def pct(x, places=0):
    return f"{100 * x:.{places}f}%"


def pct_cell(x):
    """A share in a table cell: one decimal below 1%, so that a small share is not printed as 0% or 1%."""
    if x == 0:
        return "0%"
    if 0 < x < 0.001:
        return "under 0.1%"
    return pct(x, 1) if 0 < x < 0.01 else pct(x)


def kt(x, places=0):
    return f"{x / 1000:,.{places}f}"


def num(x):
    return f"{x:,.0f}"


def row(label, cells, numeric=True):
    cls = ' class="n"' if numeric else ""
    return (f'<tr><th scope="row">{escape(str(label))}</th>'
            + "".join(f"<td{cls}>{escape(str(c))}</td>" for c in cells) + "</tr>")


def evaluate(inputs):
    mp, fe = inputs["mine_production"], inputs["first_estimates_mcs2025"]
    rows24, rows25 = mp["rows_2024"], mp["rows_2025"]
    sum24, sum25 = sum(rows24.values()), sum(rows25.values())
    if abs(sum24 / mp["world_2024"] - 1) > 0.01:
        raise SystemExit("cobalt: the 2024 country rows do not add to the published world total within 1%")
    if not 0.01 < sum25 / mp["world_2025"] - 1 < 0.02:
        raise SystemExit("cobalt: the gap between the 2025 country rows and the printed world total is no longer about 1.5%")
    drc = "Congo (Kinshasa)"
    ranked = sorted((k for k in rows24 if k != "Other countries"), key=rows24.get, reverse=True)
    mine = {"leader": ranked[0], "second": ranked[1],
            "drc_share_2024": rows24[drc] / mp["world_2024"], "indonesia_share_2024": rows24["Indonesia"] / mp["world_2024"],
            "drc_share_2025_printed_total": rows25[drc] / mp["world_2025"], "drc_share_2025_rows": rows25[drc] / sum25,
            "indonesia_share_2025_printed_total": rows25["Indonesia"] / mp["world_2025"], "indonesia_share_2025_rows": rows25["Indonesia"] / sum25,
            "rows_sum_2025": sum25, "rows_sum_2024": sum24,
            "drc_first_estimate_share_2024": fe["rows_2024"][drc] / fe["world_2024"],
            "world_revision_2024": mp["world_2024"] / fe["world_2024"] - 1,
            "indonesia_revision_2024": rows24["Indonesia"] / fe["rows_2024"]["Indonesia"] - 1,
            "drc_reserve_share": mp["reserves"][drc] / mp["reserves"]["World"]}

    hist = inputs["history"]
    mine_series = {int(y): {"drc": r["drc"] / r["world"], "indonesia": r["indonesia"] / r["world"], "russia": r["russia"] / r["world"],
                            "drc_t": r["drc"], "world_t": r["world"], "estimate": r.get("estimate", False)} for y, r in hist["mine"].items()}
    ref_series = {int(y): {"china": r["china"] / r["world"], "drc": r["drc"] / r["world"], "finland": r["finland"] / r["world"],
                           "china_t": r["china"], "world_t": r["world"]} for y, r in hist["refinery"].items()}

    rf, cap = inputs["refinery_2023"], inputs["refinery_capacity_2023"]
    if abs(sum(rf["rows"].values()) / rf["world"] - 1) > 0.01:
        raise SystemExit("cobalt: the 2023 refinery rows do not add to the published world total within 1%")
    refinery = {"china_share": rf["rows"]["China"] / rf["world"], "finland_share": rf["rows"]["Finland"] / rf["world"],
                "china_capacity_share": cap["rows"]["China"] / cap["world"],
                "china_utilisation": rf["rows"]["China"] / cap["rows"]["China"], "world_utilisation": rf["world"] / cap["world"],
                "china_refined_over_mined": rf["rows"]["China"] / rf["china_mine_t"]}

    ops = inputs["drc_operations_2024"]
    total = ops["drc_total_2024"]
    cmoc = next(r for r in ops["rows"] if r["company"] == "CMOC Group Ltd.")
    glencore = sum(r["cobalt_t"] for r in ops["rows"] if r["company"] == "Glencore plc")
    erg = next(r for r in ops["rows"] if r["company"].startswith("Eurasian"))
    chinese = sum(r["cobalt_t"] for r in ops["rows"] if r["majority_owner_described_as_chinese"])
    ownership = {"cmoc_t": cmoc["cobalt_t"], "cmoc_share": cmoc["cobalt_t"] / total, "glencore_t": glencore, "glencore_share": glencore / total,
                 "erg_share": erg["cobalt_t"] / total, "chinese_majority_t": chinese, "chinese_majority_share": chinese / total,
                 "listed_t": sum(r["cobalt_t"] for r in ops["rows"]), "listed_share": sum(r["cobalt_t"] for r in ops["rows"]) / total,
                 # Modelled: CMOC's equity in the two mines applied to their combined output; the split between them is not given for 2024
                 "cmoc_equity_share_range": [cmoc["equity_range"][0] * cmoc["cobalt_t"] / total, cmoc["equity_range"][1] * cmoc["cobalt_t"] / total],
                 "cmoc_growth_2023_2024": cmoc["cobalt_t"] / ops["cmoc_2023_t"] - 1}

    qt = inputs["quotas"]
    q4 = sum(qt["q4_2025_t"].values())
    if q4 != qt["usgs_remainder_2025_t"] or qt["base_2026_t"] + qt["strategic_2026_t"] != qt["total_2026_t"] or qt["base_monthly_t"] * 12 != qt["base_2026_t"]:
        raise SystemExit("cobalt: the quota figures of ARECOMS (as the IEA reports them) and of USGS no longer agree")
    quotas = {"q4_total": q4, "share_of_2024_output": qt["total_2026_t"] / rows24[drc], "share_of_2025_output": qt["total_2026_t"] / rows25[drc],
              "output_over_quota_2024": rows24[drc] / qt["total_2026_t"],
              "cmoc_quota_over_output": qt["cmoc_quota_2026_t"] / (qt["cmoc_output_2025_kt_iea"] * 1000),
              "glencore_quota_over_output": qt["glencore_quota_2026_t"] / (qt["glencore_output_2025_kt_iea"] * 1000),
              "cmoc_glencore_share_of_quota": (qt["cmoc_quota_2026_t"] + qt["glencore_quota_2026_t"]) / qt["total_2026_t"]}

    ex = load(EXPOSURE)
    year, base = str(ex["years"][-1]), str(ex["years"][0])
    trade = {}
    for key in ex["products"]:
        rec = {"label": ex["products"][key]["label"], "codes": ex["products"][key]["codes"]}
        for b in ("weight", "value"):
            now, then = ex["by_year"][year][key][b], ex["by_year"][base][key][b]
            leader = now["world_leader"]
            markets = {}
            for market in MARKETS:
                m, old = now["markets"][market], then["markets"][market]
                own = market == leader or (market == "European Union" and leader in EU_MEMBERS)
                markets[market] = {"total": m["total"], "total_base_year": old["total"], "from_world_leader": None if own else m["share_from_world_leader"],
                                   "largest_supplier": m["top"][0]["name"] if m["top"] else None,
                                   "largest_supplier_share": m["top"][0]["share"] if m["top"] else None,
                                   "from": m["share_from"], "from_base_year": old["share_from"]}
            rec[b] = {"world": now["world"]["total"], "world_base_year": then["world"]["total"], "leader": leader,
                      "leader_share": now["world"]["top"][0]["share"], "leader_base_year": then["world_leader"],
                      "leader_share_base_year": then["world"]["top"][0]["share"],
                      "exporters": now["world"]["named"], "exporters_base_year": then["world"]["named"],
                      "importers": now["importers"]["named"], "importers_base_year": then["importers"]["named"],
                      "top_exporters": [(t["name"], t["share"]) for t in now["world"]["top"]],
                      "top_importers": [(t["name"], t["share"]) for t in now["importers"]["top"]],
                      "destinations": {e: [(t["name"], t["share"]) for t in d["top"]] for e, d in now["destinations_of_leading_exporters"].items()},
                      "markets": markets}
        rec["unit_values"] = ex["by_year"][year][key]["usd_per_tonne_of_leading_exporters"]
        trade[key] = rec
    series = {int(y): r for y, r in ex["series"].items()}
    last = int(year)
    inter, oxides, ore = trade["intermediates"], trade["oxides"], trade["ore"]
    ci = inputs["other_estimates"]["cobalt_institute_2025"]
    lo, hi = ci["hydroxide_cobalt_content"]
    drc_flows = {"ore_peak_year": max((y for y in series), key=lambda y: series[y]["ore"]["drc_exports_tonnes"]),
                 "intermediates_to_china": dict(inter["weight"]["destinations"]["DR Congo"]).get("China", 0.0),
                 "intermediates_to_korea": dict(inter["weight"]["destinations"]["DR Congo"]).get("South Korea", 0.0),
                 "intermediates_t": series[last]["intermediates"]["drc_exports_tonnes"],
                 "intermediates_t_2012": series[2012]["intermediates"]["drc_exports_tonnes"],
                 "ore_t": series[last]["ore"]["drc_exports_tonnes"],
                 # Modelled: cobalt carried by the DR Congo's 8105.20 shipments if all of the tonnage were hydroxide at the stated contents
                 "modelled_cobalt_t": [lo * series[last]["intermediates"]["drc_exports_tonnes"], hi * series[last]["intermediates"]["drc_exports_tonnes"]],
                 "oxides_to": dict(oxides["weight"]["destinations"]["DR Congo"])}
    drc_flows["ore_peak_t"] = series[drc_flows["ore_peak_year"]]["ore"]["drc_exports_tonnes"]
    unit = {"drc_intermediates": inter["unit_values"]["DR Congo"], "canada_intermediates": inter["unit_values"]["Canada"],
            "china_intermediates": inter["unit_values"]["China"], "drc_oxides": oxides["unit_values"]["DR Congo"],
            "finland_oxides": oxides["unit_values"]["Finland"], "china_oxides": oxides["unit_values"]["China"]}

    us, oe = inputs["us"], inputs["other_estimates"]
    usd = {"imports_change": us["imports_2025_t"] / us["imports_2024_t"] - 1, "stocks_change": us["industry_stocks_2025_t"] / us["industry_stocks_2024_t"] - 1,
           "spot_change": us["price_us_spot_cathode_usd_lb"]["2025"] / us["price_us_spot_cathode_usd_lb"]["2024"] - 1,
           "lme_change": us["price_lme_cash_usd_lb"]["2025"] / us["price_lme_cash_usd_lb"]["2024"] - 1}
    demand = {"ev_share": ci["demand_ev_kt"] / ci["demand_kt"], "portables_share": ci["demand_portables_kt"] / ci["demand_kt"],
              "superalloys_share": ci["demand_superalloys_kt"] / ci["demand_kt"],
              "battery_share": (ci["demand_ev_kt"] + ci["demand_portables_kt"]) / ci["demand_kt"]}
    exports_2025 = {"ci_share_of_output": ci["drc_exports_before_ban_kt"] * 1000 / rows25[drc]}

    def to(rec, market, origin, b="weight"):
        return rec[b]["markets"][market]["from"][origin]

    us_none = all(to(inter, m, "DR Congo") == 0 for m in ("United States", "Japan", "India"))
    checks = [
        (mine["leader"] == drc and 0.745 <= mine["drc_share_2024"] < 0.755, "the DR Congo's share of 2024 mine output is no longer 75%"),
        (0.725 <= mine["drc_share_2025_rows"] < 0.735 and 0.735 <= mine["drc_share_2025_printed_total"] < 0.745
         and mp["text_shares_2025"][drc] == 0.73, "the two readings of the 2025 share are no longer 73% and 74%"),
        (0.755 <= mine["drc_first_estimate_share_2024"] < 0.765, "the first USGS estimate for 2024 no longer gives 76%"),
        (0.28 <= mine_series[2000]["drc"] < 0.295 and mine_series[2000]["drc"] < mine_series[2010]["drc"] < mine_series[2024]["drc"],
         "the DR Congo's mine share no longer rises from 29% in 2000"),
        (ref_series[2000]["china"] < 0.02 and ref_series[2000]["drc"] > 0.1 and ref_series[2000]["finland"] > 0.2,
         "the reading of refinery output in 2000 has changed"),
        (0.815 <= refinery["china_share"] < 0.825 and rf["text_china_share"] == 0.82, "China's share of 2023 refinery output is no longer 82%"),
        (0.665 <= refinery["china_capacity_share"] < 0.675, "China's share of refinery capacity is no longer 67%"),
        (all(ref_series[y]["china"] < ref_series[y + 5]["china"] for y in (2000, 2005, 2010, 2015)), "China's refinery share no longer rises in each five-year step"),
        (0.505 <= ownership["cmoc_share"] < 0.515, "the CMOC mines' share of Congolese output is no longer 51%, about half"),
        (0.54 <= ownership["chinese_majority_share"] < 0.55, "the share from operations with a majority owner described as Chinese is no longer 55%"),
        (0.355 <= ownership["cmoc_equity_share_range"][0] < 0.365 and 0.40 <= ownership["cmoc_equity_share_range"][1] < 0.41,
         "the modelled equity range for CMOC is no longer 36% to 40%"),
        (0.425 <= quotas["share_of_2024_output"] < 0.435 and quotas["output_over_quota_2024"] > 2, "the 2026 quota is no longer 43% of 2024 output"),
        (quotas["cmoc_quota_over_output"] < 0.3 < 0.6 < quotas["glencore_quota_over_output"], "the quota-to-output ratios of CMOC and Glencore have changed"),
        (inter["weight"]["leader"] == "DR Congo" and 0.875 <= inter["weight"]["leader_share"] < 0.885, "the DR Congo no longer has 88% of 8105.20 by weight"),
        (0.635 <= inter["value"]["leader_share"] < 0.645, "the DR Congo no longer has 64% of 8105.20 by value"),
        (0.895 <= inter["weight"]["importers"]["China"] < 0.905, "China no longer takes 90% of 8105.20 by weight"),
        (drc_flows["intermediates_to_china"] > 0.985, "China no longer takes 99% of the DR Congo's 8105.20 shipments"),
        (us_none, "the United States, Japan or India now buys under 8105.20 from the DR Congo"),
        (to(inter, "China", "DR Congo") > 0.97 and 0.68 < to(inter, "South Korea", "DR Congo") < 0.70 and 0.07 <= to(inter, "European Union", "DR Congo") < 0.08,
         "the 8105.20 readings for China, South Korea or the EU have changed"),
        (to(inter, "European Union", "DR Congo", "value") < 0.02, "the EU's 8105.20 purchases from the DR Congo are no longer small by value"),
        (unit["drc_intermediates"] < 0.2 * unit["canada_intermediates"], "the unit value of Congolese 8105.20 is no longer far below Canada's"),
        (oxides["weight"]["leader"] == "DR Congo" and dict(oxides["weight"]["top_importers"]).get("Namibia", 0) > 0.2
         and oxides["weight"]["markets"]["China"]["largest_supplier"] == "Namibia" and unit["drc_oxides"] < 0.6 * unit["finland_oxides"],
         "the 2822.00 reading (DR Congo, Namibia, unit values) has changed"),
        (all(oxides["weight"]["markets"][m]["largest_supplier"] == "Finland" for m in ("United States", "Japan", "India"))
         and oxides["weight"]["markets"]["South Korea"]["largest_supplier"] == "China", "the largest suppliers of oxides to the markets have changed"),
        (inter["weight"]["markets"]["United States"]["largest_supplier"] == "Norway" and inter["weight"]["markets"]["Japan"]["largest_supplier"] == "Finland",
         "the largest 8105.20 suppliers of the United States or Japan have changed"),
        (drc_flows["ore_t"] < 0.05 * drc_flows["ore_peak_t"] and drc_flows["ore_peak_year"] == 2015, "the fall in Congolese ore exports no longer reads as stated"),
        (drc_flows["modelled_cobalt_t"][0] < rows24[drc] < drc_flows["modelled_cobalt_t"][1], "the modelled cobalt range no longer brackets USGS output"),
        (abs(sum(us["end_use_2025"].values()) - 1) < 0.005 and abs(sum(us["import_sources_2021_24"].values()) - 1) < 0.005,
         "the US end-use or import-source shares do not add to 100%"),
        (0.29 < usd["imports_change"] < 0.31, "the rise in US imports is no longer 30%"),
        (oe["iea_2025"]["world_mined_kt"] * 1000 > mp["world_2025"] > ci["world_mined_kt"] * 1000, "the three 2025 world totals are no longer in the order the page gives"),
        (0.4 < demand["ev_share"] < 0.42 and 0.74 < demand["battery_share"] < 0.75, "the battery shares of 2025 demand have changed"),
        (0.17 < exports_2025["ci_share_of_output"] < 0.19, "the 2025 export reading against output has changed"),
    ]
    for ok, message in checks:
        if not ok:
            raise SystemExit("cobalt page text no longer matches the data: " + message)
    return {"trade_year": last, "base_year": int(base), "mine": mine, "mine_series": mine_series, "refinery_series": ref_series, "refinery": refinery,
            "ownership": ownership, "quotas": quotas, "trade": trade, "drc_flows": drc_flows, "unit_values": unit, "us": usd, "demand": demand,
            "exports_2025": exports_2025}


def table(name):
    with (DATA / name).open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


EU_LINES = ("81052000", "28220000", "28332930", "28273930", "81053000", "81059000", "26050000", "75012000")
LINE_LABEL = {"26050000": "Ores and concentrates", "28220000": "Oxides and hydroxides", "81052000": "Mattes, intermediates, unwrought, powders",
              "81053000": "Waste and scrap", "81059000": "Other articles", "28332930": "Sulphates of cobalt and of titanium",
              "28273930": "Cobalt chlorides", "75012000": "Nickel intermediates (incl. mixed hydroxide)", "28419040": "NMC cathode material"}
PRODCOM_ROWS = (("24453035", "24453035", "Intermediates, unwrought cobalt, powders"), ("20121930", "20121302", "Oxides and hydroxides"),
                ("20134162", "20134162", "Sulphates of cobalt and of titanium"), ("20133134", "20133134", "Cobalt chlorides"),
                ("38322901", "38212601", "Secondary raw materials of cobalt"))


def cn8(code):
    return f"{code[:4]} {code[4:6]} {code[6:]}"


def evaluate_europe(eu, world):
    """European imports, output, plants and the 2025 episode, from the tables in data/ and europe_inputs.json."""
    names = {r["code"]: r["name"] for r in table("country_names.csv")}
    short = {"CD": "DR Congo", "CG": "Republic of the Congo", "US": "United States", "CN": "China", "CA": "Canada", "TR": "Türkiye",
             "NO": "Norway", "GB": "United Kingdom", "JP": "Japan", "KR": "South Korea", "ID": "Indonesia", "CU": "Cuba", "MG": "Madagascar",
             "MY": "Malaysia", "BR": "Brazil", "IE": "Ireland", "BE": "Belgium", "NL": "Netherlands", "ES": "Spain", "FR": "France",
             "DE": "Germany", "FI": "Finland", "IT": "Italy", "SE": "Sweden", "PL": "Poland", "AT": "Austria", "ZA": "South Africa",
             "CH": "Switzerland", "TW": "Taiwan", "IN": "India", "KZ": "Kazakhstan", "MA": "Morocco", "ZM": "Zambia", "RU": "Russia"}

    def nm(code):
        return short.get(code, names.get(code, code))

    imp = defaultdict(dict)
    for r in table("eu_imports_annual.csv"):
        imp[(r["line"], r["year"])][r["origin"]] = (float(r["kg"]), float(r["eur"]))
    exp = defaultdict(dict)
    for r in table("eu_exports_annual.csv"):
        exp[(r["line"], r["year"])][r["destination"]] = (float(r["kg"]), float(r["eur"]))
    mem = defaultdict(dict)
    for r in table("eu_imports_by_member_state.csv"):
        mem[(r["line"], r["year"], r["importer"])][r["origin"]] = (float(r["kg"]), float(r["eur"]))
    mon = defaultdict(dict)
    for r in table("eu_imports_monthly.csv"):
        mon[(r["line"], r["month"])][r["origin"]] = (float(r["kg"]), float(r["eur"]))
    months = sorted({m for (l, m) in mon})
    last_month = months[-1]

    def total(d, key="EXTRA_EU"):
        return d.get(key, (0.0, 0.0))

    def tops(d, n=3):
        return sorted(((v[0], k, v[1]) for k, v in d.items() if k not in ("EXTRA_EU", "OTHER")), reverse=True)[:n]

    def period(line, first, last, origin="EXTRA_EU"):
        kg = sum(mon[(line, m)].get(origin, (0, 0))[0] for m in months if first <= m <= last)
        eur = sum(mon[(line, m)].get(origin, (0, 0))[1] for m in months if first <= m <= last)
        return kg, eur

    # every line: EU-27 imports from outside the EU, 2019, 2024, 2025, and exports
    lines = {}
    for line in EU_LINES:
        rec = {}
        for y in ("2019", "2024", "2025"):
            kg, eur = total(imp[(line, y)])
            named = sum(v[0] for k, v in imp[(line, y)].items() if k != "EXTRA_EU")
            if kg and abs(named / kg - 1) > 0.015:
                raise SystemExit(f"cobalt: named origins of {line} in {y} no longer add to the extra-EU total within 1.5%")
            rec[y] = {"kg": kg, "eur": eur, "unit": eur / kg if kg else None,
                      "top": [(nm(k), q, q / kg, e / q if q else None) for q, k, e in tops(imp[(line, y)])]}
            rec[y]["exports_kg"] = total(exp[(line, y)])[0]
        lines[line] = rec
    nmc_kg, nmc_eur = period("28419040", "2026-01", last_month)
    nmc_top = sorted(((mon[("28419040", m)].get(o, (0, 0))[0], o) for o in ("CN", "KR", "JP") for m in months), reverse=True)
    nmc_by = {o: sum(mon[("28419040", m)].get(o, (0, 0))[0] for m in months) for o in ("CN", "KR", "JP")}

    # NMC cobalt content: chemistry, then Modelled tonnes
    st = eu["nmc_stoichiometry"]
    a = st["atomic"]
    frac = {}
    for grade, (x, y, z) in st["grades"].items():
        mass = a["Li"] + x * a["Ni"] + y * a["Mn"] + z * a["Co"] + 2 * a["O"]
        frac[grade] = z * a["Co"] / mass
    nmc = {"kg": nmc_kg, "eur": nmc_eur, "shares": {o: nmc_by[o] / nmc_kg for o in nmc_by}, "frac": frac,
           "co_t": {g: nmc_kg * f / 1000 for g, f in frac.items()}}

    # 8105 20 00 by origin and by member state, 2025 (and 2024)
    L, Y = "81052000", "2025"
    tot25 = total(imp[(L, Y)])[0]
    origin_rows = []
    for q, k, e in tops(imp[(L, Y)], 8):
        imps = sorted(((mem[(L, Y, ms)].get(k, (0, 0))[0], ms) for ms in {m for (l, y, m) in mem if l == L and y == Y}), reverse=True)
        origin_rows.append({"origin": nm(k), "code": k, "kg": q, "share": q / tot25, "unit": e / q, "importer": nm(imps[0][1]), "importer_share": imps[0][0] / q})
    member_rows = []
    for ms in sorted({m for (l, y, m) in mem if l == L and y == Y}, key=lambda m: -total(mem[(L, Y, m)])[0])[:6]:
        d = mem[(L, Y, ms)]
        kg, eur = total(d)
        q, k, e = tops(d, 1)[0]
        member_rows.append({"importer": nm(ms), "kg": kg, "share": kg / tot25, "unit": eur / kg, "origin": nm(k), "origin_share": q / kg, "origin_unit": e / q})
    hydroxide_like = {k: v for k, v in imp[(L, Y)].items() if k != "EXTRA_EU" and v[0] and v[1] / v[0] < 8}
    low_kg = sum(v[0] for v in hydroxide_like.values())
    belgium_low = sum(mem[(L, Y, "BE")].get(k, (0, 0))[0] for k in hydroxide_like)
    cd24 = imp[(L, "2024")].get("CD", (0, 0))[0] / total(imp[(L, "2024")])[0]
    metal_units = [imp[(L, Y)][k][1] / imp[(L, Y)][k][0] for k in ("CA", "NO", "JP", "GB")]
    fi_81 = total(mem[(L, Y, "FI")])[0] / tot25

    # Finland's imports from the DR Congo: all goods, and what is published by chapter
    fi = {r["year"]: {k: float(v) for k, v in r.items() if k != "year"} for r in table("fi_imports_from_cd.csv")}
    cdm = defaultdict(dict)
    for r in table("all_products_from_cd_monthly.csv"):
        cdm[r["importer"]][r["month"]] = (float(r["kg"]), float(r["eur"]))
    fim = cdm["FI"]

    def fsum(first, last):
        kg = sum(v[0] for m, v in fim.items() if first <= m <= last)
        eur = sum(v[1] for m, v in fim.items() if first <= m <= last)
        return kg, eur

    k24, e24 = fsum("2024-01", "2024-12")
    kpost, epost = fsum("2025-09", last_month)
    n_post = len([m for m in months if "2025-09" <= m <= last_month])
    kjan, ejan = fsum("2025-01", "2025-01")
    kdec, edec = fsum("2025-12", "2025-12")
    kmid, emid = fsum("2026-03", "2026-08")
    kq125, eq125 = fsum("2025-01", "2025-08")
    quarters = []
    for y in range(2023, int(last_month[:4]) + 1):
        for q in range(1, 5):
            first, last = f"{y}-{3 * q - 2:02d}", f"{y}-{3 * q:02d}"
            if first > last_month:
                break
            kg, eur = fsum(first, last)
            quarters.append({"label": f"{y} Q{q}", "kg": kg, "eur": eur, "unit": eur / kg if kg else None})
    finland = {"years": fi, "conf_share_2024": 1 - fi["2024"]["published_chapters_kg"] / fi["2024"]["all_products_kg"],
               "kg_2024": fi["2024"]["all_products_kg"], "eur_2024": fi["2024"]["all_products_eur"], "pub_eur_2024": fi["2024"]["published_chapters_eur"],
               "kg_2025": fi["2025"]["all_products_kg"], "eur_2025": fi["2025"]["all_products_eur"],
               "monthly_2024": k24 / 12, "monthly_post": kpost / n_post, "n_post": n_post, "post_kg": kpost,
               "unit_2024": e24 / k24, "unit_jan25": ejan / kjan, "unit_dec25": edec / kdec, "unit_mid26": emid / kmid,
               "monthly_jan_aug_2025": kq125 / 8, "quarters": quarters, "eur_month_2024": e24 / 12, "eur_month_post": epost / n_post,
               "sep_2025_kg": fsum("2025-09", "2025-09")[0], "q4_2025_kg": fsum("2025-10", "2025-12")[0],
               "max_month_2025": max((v[0], m) for m, v in fim.items() if m.startswith("2025")),
               "ratio_to_cn8": fi["2024"]["all_products_kg"] / total(imp[(L, "2024")])[0]}

    # 8105 20 00 unit values by half-year (price record passing into EU imports)
    def half(first, last, origin="EXTRA_EU"):
        kg, eur = period(L, first, last, origin)
        return eur / kg
    uv = {"eu_h1_25": half("2025-01", "2025-06"), "eu_h1_26": half("2026-01", "2026-06"), "eu_h1_24": half("2024-01", "2024-06"),
          "ca_h1_25": half("2025-01", "2025-06", "CA"), "ca_h1_26": half("2026-01", "2026-06", "CA"),
          "cn_h1_25": half("2025-01", "2025-06", "CN"), "cn_h1_26": half("2026-01", "2026-06", "CN"),
          "ox_h1_25": period("28220000", "2025-01", "2025-06")[1] / period("28220000", "2025-01", "2025-06")[0],
          "ox_h1_26": period("28220000", "2026-01", "2026-06")[1] / period("28220000", "2026-01", "2026-06")[0]}
    vol = {"eu_2025_9m": period(L, "2025-01", "2025-09")[0], "eu_2026_9m": period(L, "2026-01", "2026-09")[0]}

    # the sulphate basket: Norway's shipments to Ireland
    no = {y: imp[("28332930", y)].get("NO", (0, 0)) for y in ("2019", "2020", "2021", "2022", "2023", "2024", "2025")}
    no_units = [v[1] / v[0] for v in no.values() if v[0]]
    ie_share = [mem[("28332930", y, "IE")].get("NO", (0, 0))[0] / no[y][0] for y in no if no[y][0]]
    cn_sulph_unit = imp[("28332930", "2025")].get("CN", (0, 1))[1] / imp[("28332930", "2025")].get("CN", (0, 1))[0]
    sulphate = {"no_max_t": max(v[0] for v in no.values()) / 1000, "no_unit_max": max(no_units), "ie_min_share": min(ie_share),
                "no_2025": no["2025"][0], "cn_unit_2025": cn_sulph_unit}

    # PRODCOM
    pc = {}
    for r in table("prodcom.csv"):
        pc[(r["code"], r["year"])] = r
    prodcom = []
    for old, new, label in PRODCOM_ROWS:
        row = {"label": label, "years": {}}
        for y in ("2019", "2022", "2024", "2025"):
            r = pc.get((new if y == "2025" else old, y))
            if r and r["eu27_quantity"]:
                row["years"][y] = {"t": float(r["eu27_quantity"]) / 1000, "eur_m": float(r["eu27_value_eur"]) / 1e6 if r["eu27_value_eur"] else None,
                                   "flag": r["quantity_flag"], "base_t": float(r["quantity_base"]) / 1000 if r["quantity_base"] else None,
                                   "published": r["members_published_value"], "confidential": r["members_confidential"]}
        prodcom.append(row)

    # output by country (USGS)
    co = eu["country_output"]
    i24 = co["years"].index(2024)
    refined_eu = sum(r["values"][i24] for r in co["rows"] if r["eu"] and not r.get("mine"))
    mined_fi = next(r["values"][i24] for r in co["rows"] if r.get("mine"))
    fi_ref = next(r for r in co["rows"] if r["country"] == "Finland" and not r.get("mine"))
    output = {"refined_eu_2024": refined_eu, "mined_fi_2024": mined_fi, "mine_over_refined": mined_fi / refined_eu,
              "fi_share_eu": fi_ref["values"][i24] / refined_eu, "fi_2020": fi_ref["values"][0], "fi_2024": fi_ref["values"][i24],
              "world_refined_2023": world["refinery_2023"]["world"],
              "eu_refined_2023": sum(r["values"][co["years"].index(2023)] for r in co["rows"] if r["eu"] and not r.get("mine"))}
    output["eu_share_world_2023"] = output["eu_refined_2023"] / output["world_refined_2023"]

    # scrap and recycling records
    scrap = {"imp_2025": lines["81053000"]["2025"]["kg"], "exp_2025": lines["81053000"]["2025"]["exports_kg"],
             "exp_top_2025": [(nm(k), q) for q, k, e in tops(exp[("81053000", "2025")], 2)]}

    # Indonesian mixed hydroxide route
    mhp = {"id_2025": imp[("75012000", "2025")].get("ID", (0, 0))[0], "cu_2025": imp[("75012000", "2025")].get("CU", (0, 0))[0],
           "id_2019": imp[("75012000", "2019")].get("ID", (0, 0))[0], "tot_2025": total(imp[("75012000", "2025")])[0]}

    plants = table("plants.csv")
    projects = eu["projects"]["rows"]
    proj = {"n_2025": sum(p["list"].endswith("2025") for p in projects), "n_2026": sum(p["list"].endswith("2026") for p in projects),
            "fi": sum(p["country"] == "Finland" for p in projects),
            "by_stage": {s: sum(p["stage"] == s for p in projects) for s in ("extraction", "processing", "recycling")}}

    res = {"lines": lines, "nmc": nmc, "origin_rows": origin_rows, "member_rows": member_rows, "low_kg_2025": low_kg,
           "belgium_low_2025": belgium_low, "cd_share_2024": cd24, "finland": finland, "metal_unit_range": [min(metal_units), max(metal_units)],
           "fi_share_81052000_2025": fi_81, "uv": uv, "vol": vol, "sulphate": sulphate,
           "prodcom": prodcom, "output": output, "scrap": scrap, "mhp": mhp, "plants": plants, "projects": proj,
           "last_month": last_month, "nmc_months": len([m for m in months if m >= "2026-01"])}

    l25 = lines[L]["2025"]
    checks = [
        (lines[L]["2019"]["kg"] > 18e6 and 10e6 < l25["kg"] < 10.5e6, "EU imports under 8105 20 00 no longer fell from over 18,000 t (2019) to about 10,300 t (2025)"),
        (l25["top"][0][0] == "United States" and l25["top"][1][0] == "China", "the largest origins of 8105 20 00 in 2025 are no longer the United States and China"),
        (imp[(L, "2025")].get("CD", (0, 0))[0] < 200e3 and 0.08 <= cd24 < 0.09, "the DR Congo's place in the published 8105 20 00 record has changed"),
        (0.999 < finland["conf_share_2024"] and finland["kg_2024"] > 3 * total(imp[(L, "2024")])[0], "Finland's imports from the DR Congo are no longer almost all unpublished by product, or no longer exceed three times the 8105 20 00 total"),
        (3e6 < finland["monthly_2024"] < 3.2e6 and finland["monthly_post"] < 0.4 * finland["monthly_2024"], "Finland's monthly imports from the DR Congo after August 2025 are no longer below 40% of the 2024 average"),
        (finland["unit_jan25"] < 4 and finland["unit_dec25"] > 11 and finland["unit_mid26"] > 15, "the value per kilogram of Finland's imports from the DR Congo no longer rises as stated"),
        (uv["eu_h1_26"] > 1.6 * uv["eu_h1_25"], "the unit value of EU imports under 8105 20 00 no longer rose by more than 60% from the first half of 2025 to the first half of 2026"),
        (0.04 < output["mine_over_refined"] < 0.1 and 0.9 < output["fi_share_eu"], "Finland's mine output is no longer under a tenth of EU refined output, or Finland no longer makes over 90% of it"),
        (sulphate["no_unit_max"] < 0.3 and sulphate["ie_min_share"] > 0.98 and sulphate["no_2025"] == 0 and sulphate["cn_unit_2025"] > 1, "the reading of Norway's shipments under 2833 29 30 has changed"),
        (0.055 < frac["NMC811"] < 0.065 and 0.115 < frac["NMC622"] < 0.125 and 0.2 < frac["NMC111"] < 0.21, "the cobalt fractions of NMC no longer compute as stated"),
        (53e6 < nmc_kg < 54e6 and nmc["shares"]["CN"] > 0.5, "EU imports of NMC cathode material from January to September 2026 have changed"),
        (scrap["exp_2025"] > 3 * scrap["imp_2025"], "the EU is no longer a net exporter of cobalt scrap by more than three to one"),
        (mhp["id_2025"] > 3e6 and mhp["id_2019"] < 1e6, "EU imports of nickel intermediates from Indonesia no longer read as stated"),
        (proj["n_2025"] == 9 and proj["n_2026"] == 10, "the count of strategic projects naming cobalt has changed"),
        (len(plants) == 12 and all(p["output"] for p in plants), "the plant register lost a row or an output cell"),
        (0.06 < output["eu_share_world_2023"] < 0.07, "the EU share of 2023 world refinery output is no longer about 6%"),
        (set(hydroxide_like) == {"CD", "CG"} and belgium_low == low_kg and min(metal_units) > 24, "the low-value and high-value origins of 8105 20 00 in 2025 no longer read as stated"),
        (fi_81 < 0.01, "Finland now appears among the importers of 8105 20 00 from outside the EU"),
        (3 < e24 / k24 < 4, "Finland's 2024 imports from the DR Congo no longer average EUR 3 to 4 a kilogram"),
    ]
    for ok, message in checks:
        if not ok:
            raise SystemExit("cobalt page text no longer matches the data: " + message)
    return res


def link(sources, key, label=None):
    s = sources[key]
    return f'<a href="{escape(s["url"], quote=True)}">{escape(label or s["title"])}</a>.'


def bar(x, y, w, h, fill, title):
    w = max(w, 1.0)
    r = min(3, w / 2)
    d = f"M{x} {y}h{w - r:.1f}a{r} {r} 0 0 1 {r} {r}v{h - 2 * r:.1f}a{r} {r} 0 0 1 -{r} {r}h-{w - r:.1f}z"
    return f'<path d="{d}" fill="{fill}"><title>{escape(title)}</title></path>'


def legend(items, left):
    out, x = [], left
    for fill, label, width in items:
        out.append(f'<rect x="{x}" y="4" width="10" height="10" rx="2" fill="{fill}"/><text x="{x + 15}" y="13" fill="{INK}">{escape(label)}</text>')
        x += width
    return "".join(out)


def chart_shares(mine, ref):
    """The DR Congo's share of mine output and China's share of refinery output, by year (USGS)."""
    left, plot, h = 62, 330, 11
    body, y = [], 28
    for year in sorted(set(mine) | set(ref)):
        y0 = y
        for value, fill, name in ((mine.get(year, {}).get("drc"), NAVY, "the DR Congo's share of world mine output"),
                                  (ref.get(year, {}).get("china"), TEAL, "China's share of world refinery output")):
            if value is None:
                continue
            w = value * plot
            est = " (estimate)" if name.startswith("the DR") and mine[year]["estimate"] else ""
            body.append(bar(left, y, w, h, fill, f"{year}{est}: {name}, {value:.0%}")
                        + f'<text x="{left + max(w, 1) + 6:.1f}" y="{y + 9.5}" fill="{INK}">{value:.0%}</text>')
            y += h + 1
        body.append(f'<text x="{left - 8}" y="{(y0 + y) / 2 + 4:.1f}" fill="{INK}" text-anchor="end">{year}{"e" if year in mine and mine[year]["estimate"] else ""}</text>')
        y += 7
    leg = legend(((NAVY, "DR Congo, share of mine output", 215), (TEAL, "China, share of refinery output", 200)), left)
    return (f'<svg viewBox="0 0 520 {y}" role="img" aria-label="The DR Congo\'s share of world cobalt mine output and China\'s share of world refinery output, by year" '
            f'style="{FONT};font-size:12px">' + leg + f'<line x1="{left}" x2="{left}" y1="24" y2="{y - 6}" stroke="{RULE}"/>' + "".join(body) + "</svg>")


def chart_exports(series):
    """The DR Congo's exports of cobalt ore and of HS 8105.20, thousand tonnes gross weight, by year (BACI)."""
    left, plot, h = 48, 330, 11
    top = max(max(r["ore"]["drc_exports_tonnes"], r["intermediates"]["drc_exports_tonnes"]) for r in series.values())
    body, y = [], 28
    for year in sorted(series):
        r = series[year]
        for value, fill, name in ((r["ore"]["drc_exports_tonnes"], AMBER, "ores and concentrates (2605.00)"),
                                  (r["intermediates"]["drc_exports_tonnes"], NAVY, "intermediates and unwrought cobalt (8105.20)")):
            w = value / top * plot
            body.append(bar(left, y, w, h, fill, f"{year}: {value / 1000:,.0f} thousand tonnes of {name} exported by the DR Congo")
                        + f'<text x="{left + max(w, 1) + 6:.1f}" y="{y + 9.5}" fill="{INK}">{value / 1000:,.0f}</text>')
            y += h + 1
        body.append(f'<text x="{left - 8}" y="{y - h + 2}" fill="{INK}" text-anchor="end">{year}</text>')
        y += 7
    leg = legend(((AMBER, "ores and concentrates, 2605.00", 215), (NAVY, "intermediates and unwrought, 8105.20", 230)), left)
    return (f'<svg viewBox="0 0 520 {y}" role="img" aria-label="Exports of cobalt ore and of HS 8105.20 by the DR Congo, thousand tonnes gross weight, by year" '
            f'style="{FONT};font-size:12px">' + leg + f'<line x1="{left}" x2="{left}" y1="24" y2="{y - 6}" stroke="{RULE}"/>' + "".join(body) + "</svg>")


def chart_finland(quarters):
    """Finland's imports of all goods from the DR Congo by quarter: tonnes (bars) and euros per kilogram (printed)."""
    left, plot, h = 70, 300, 13
    top = max(q["kg"] for q in quarters)
    body, y = [], 28
    for q in quarters:
        w = q["kg"] / top * plot
        unit = f'EUR {q["unit"]:.1f}/kg' if q["unit"] else ""
        body.append(bar(left, y, w, h, NAVY, f'{q["label"]}: {q["kg"] / 1e6:,.1f} thousand tonnes, {unit}')
                    + f'<text x="{left + max(w, 1) + 6:.1f}" y="{y + 10.5}" fill="{INK}">{q["kg"] / 1e6:,.1f} kt · {unit}</text>'
                    + f'<text x="{left - 8}" y="{y + 10.5}" fill="{INK}" text-anchor="end">{q["label"]}</text>')
        y += h + 5
    leg = legend(((NAVY, "thousand tonnes, all goods; value per kg printed", 300),), left)
    return (f'<svg viewBox="0 0 520 {y + 4}" role="img" aria-label="Finland\'s imports of all goods from the DR Congo by quarter, thousand tonnes and euros per kilogram" '
            f'style="{FONT};font-size:12px">' + leg + f'<line x1="{left}" x2="{left}" y1="24" y2="{y}" stroke="{RULE}"/>' + "".join(body) + "</svg>")


def month_name(ym):
    return "January February March April May June July August September October November December".split()[int(ym[5:]) - 1] + " " + ym[:4]


def render_europe(eu, e, world_inputs):
    """Values for the European sections of the template."""
    src = eu["sources"]
    q = eu["quotes"]
    o, f, uv, s, n = e["output"], e["finland"], e["uv"], e["sulphate"], e["nmc"]
    co = eu["country_output"]
    out_rows = []
    for r in co["rows"]:
        cells = [f'{v:,}{"e" if yr in r["estimated"] else ""}' for yr, v in zip(co["years"], r["values"])]
        cap = co["capacity_end_2023"].get(r["country"]) if not r.get("mine") else None
        cap_txt = "" if cap is None else f'{cap:,}{"e" if r["country"] in co["capacity_estimated"] else ""}'
        out_rows.append(row(f'{r["country"]}, {r["stage"]}', cells + [cap_txt or "–"]))
    line_rows = []
    for line in ("81052000", "28220000", "28332930", "28273930", "81053000", "81059000", "75012000", "26050000"):
        rec = e["lines"][line]
        t25 = rec["2025"]
        top = "; ".join(f'{name} {share:.0%}' for name, kg, share, unit in t25["top"][:2] if kg)
        line_rows.append(row(f'{cn8(line)} {LINE_LABEL[line]}', [f'{rec["2019"]["kg"] / 1000:,.0f}', f'{rec["2024"]["kg"] / 1000:,.0f}',
                                                                  f'{t25["kg"] / 1000:,.0f}', f'{t25["eur"] / 1e6:,.1f}',
                                                                  f'{t25["unit"]:,.1f}' if t25["unit"] else "–", top or "–",
                                                                  f'{t25["exports_kg"] / 1000:,.0f}']))
    line_rows.append(row(f'{cn8("28419040")} {LINE_LABEL["28419040"]} (January to September 2026)',
                         ["new line", "new line", f'{n["kg"] / 1000:,.0f}', f'{n["eur"] / 1e6:,.0f}', f'{n["eur"] / n["kg"]:,.1f}',
                          f'China {n["shares"]["CN"]:.0%}; South Korea {n["shares"]["KR"]:.0%}', "–"]))
    origin_rows = [row(r["origin"], [num(r["kg"] / 1000), pct(r["share"]), f'{r["unit"]:,.1f}', f'{r["importer"]} ({pct(r["importer_share"])})'])
                   for r in e["origin_rows"]]
    member_rows = [row(r["importer"], [num(r["kg"] / 1000), pct(r["share"]), f'{r["unit"]:,.1f}',
                                       f'{r["origin"]} ({pct(r["origin_share"])}, EUR {r["origin_unit"]:,.1f}/kg)']) for r in e["member_rows"]]
    fi_rows = [row(y, [num(v["all_products_kg"] / 1000), f'{v["all_products_eur"] / 1e6:,.1f}', num(v["published_chapters_kg"] / 1000),
                       f'{v["all_products_eur"] / v["all_products_kg"]:,.2f}']) for y, v in sorted(f["years"].items())]

    def pc_cell(v):
        if not v:
            return "–"
        t = f'{v["t"]:,.0f}'
        if v["flag"] == ":R" and v["base_t"]:
            t += f' (±{v["base_t"]:,.0f})'
        return t + (f'; EUR {v["eur_m"]:,.0f} m' if v["eur_m"] is not None else "")
    pc_rows = []
    for r in e["prodcom"]:
        pub = r["years"].get("2025", r["years"].get("2024", {}))
        members = ", ".join(x.split(":")[0] for x in pub.get("published", "").split(";") if x) or "none"
        pc_rows.append(row(r["label"], [pc_cell(r["years"].get(y)) for y in ("2019", "2022", "2024", "2025")] + [members, pub.get("confidential", "").replace(";", ", ") or "none"]))
    plant_rows = []
    for p in e["plants"]:
        cells = [p["place"] + ", " + p["country"], p["stage"], f'{p["status"]} ({p["status_date"]}; {p["status_class"]})',
                 p["capacity"] + (f' ({p["capacity_class"]})' if p["capacity_class"] else ""),
                 p["output"] + (f' ({p["output_class"]})' if p["output_class"] else ""), p["feed"] or "not stated"]
        plant_rows.append(f'<tr><th scope="row">{escape(p["operator"])}</th>' + "".join(f"<td>{escape(c)}</td>" for c in cells) + "</tr>")
    proj_rows = [f'<tr><th scope="row">{escape(p["name"])}</th><td>{escape(p["promoter"])}</td><td>{escape(p["country"])}</td><td>{escape(p["stage"])}</td><td>{escape(p["list"])}</td></tr>'
                 for p in eu["projects"]["rows"]]
    lines_tbl = table("customs_lines.csv")
    cl_rows = [f'<tr><th scope="row">{cn8(r["cn8"])}</th><td>{escape(r["legal_text_cn2026"])}</td><td>{escape(r["what_it_holds"])}</td><td>{escape(r["finer_lines_elsewhere"])}</td></tr>'
               for r in lines_tbl]
    ruling_rows = [f'<tr><th scope="row">{escape(r["reference"])}</th><td>{escape(r["issuer"])}</td><td class="n">{escape(r["code"])}</td><td>{escape(r["goods"])}</td><td>{escape(r["valid"])}</td></tr>'
                   for r in eu["rulings"]]
    l81 = e["lines"]["81052000"]
    vals = {
        "eu_out_rows": "\n".join(out_rows), "eu_line_rows": "\n".join(line_rows), "eu_origin_rows": "\n".join(origin_rows),
        "eu_member_rows": "\n".join(member_rows), "fi_rows": "\n".join(fi_rows), "pc_rows": "\n".join(pc_rows), "plant_rows": "\n".join(plant_rows),
        "proj_rows": "\n".join(proj_rows), "cl_rows": "\n".join(cl_rows), "ruling_rows": "\n".join(ruling_rows),
        "chart_finland": chart_finland(f["quarters"]),
        "last_month": month_name(e["last_month"]),
        "metal_lo": f'{e["metal_unit_range"][0]:.0f}', "metal_hi": f'{e["metal_unit_range"][1]:.0f}',
        "eu_ref_24": num(o["refined_eu_2024"]), "fi_ref_24": num(o["fi_2024"]), "fi_ref_20": num(o["fi_2020"]), "fi_mine_24": num(o["mined_fi_2024"]),
        "mine_ratio": pct(o["mine_over_refined"]), "fi_share_eu": pct(o["fi_share_eu"]), "eu_ref_23": num(o["eu_refined_2023"]),
        "eu_world_23": pct(o["eu_share_world_2023"]), "dep_ext": pct(eu["dependency_ec"]["extraction"]), "dep_proc": pct(eu["dependency_ec"]["processing"]),
        "l81_19": num(l81["2019"]["kg"] / 1000), "l81_24": num(l81["2024"]["kg"] / 1000), "l81_25": num(l81["2025"]["kg"] / 1000),
        "l81_eur_25": f'{l81["2025"]["eur"] / 1e6:,.0f}', "l81_cd_19": num(e["lines"]["81052000"]["2019"]["top"][0][1] / 1000),
        "l81_exp_25": num(l81["2025"]["exports_kg"] / 1000), "cd_share_24": pct(e["cd_share_2024"]), "low_kg_25": num(e["low_kg_2025"] / 1000),
        "us_81_25": num(e["origin_rows"][0]["kg"] / 1000), "us_81_share": pct(e["origin_rows"][0]["share"]), "us_81_unit": f'{e["origin_rows"][0]["unit"]:,.0f}',
        "be_us_unit": f'{e["member_rows"][0]["origin_unit"]:,.1f}', "be_us_share": pct(e["member_rows"][0]["origin_share"]),
        "fi_kg_24": num(f["kg_2024"] / 1000), "fi_eur_24": f'{f["eur_2024"] / 1e6:,.0f}', "fi_pub_eur_24": num(f["pub_eur_2024"]),
        "fi_kg_25": num(f["kg_2025"] / 1000), "fi_eur_25": f'{f["eur_2025"] / 1e6:,.0f}', "fi_unit_24": f'{f["unit_2024"]:.2f}',
        "fi_ratio": f'{f["ratio_to_cn8"]:.1f}', "fi_m24": num(f["monthly_2024"] / 1000), "fi_mpost": num(f["monthly_post"] / 1000),
        "fi_npost": f["n_post"], "fi_m_ja25": num(f["monthly_jan_aug_2025"] / 1000), "fi_sep25": num(f["sep_2025_kg"] / 1000),
        "fi_q4_25": num(f["q4_2025_kg"] / 1000), "fi_u_jan25": f'{f["unit_jan25"]:.1f}', "fi_u_dec25": f'{f["unit_dec25"]:.1f}',
        "fi_u_mid26": f'{f["unit_mid26"]:.1f}', "fi_eur_m24": f'{f["eur_month_2024"] / 1e6:,.1f}', "fi_eur_mpost": f'{f["eur_month_post"] / 1e6:,.1f}',
        "fi_max25_kg": num(f["max_month_2025"][0] / 1000), "fi_max25_m": month_name(f["max_month_2025"][1]),
        "uv_h1_24": f'{uv["eu_h1_24"]:.1f}', "uv_h1_25": f'{uv["eu_h1_25"]:.1f}', "uv_h1_26": f'{uv["eu_h1_26"]:.1f}',
        "uv_ca_25": f'{uv["ca_h1_25"]:.1f}', "uv_ca_26": f'{uv["ca_h1_26"]:.1f}', "uv_cn_25": f'{uv["cn_h1_25"]:.1f}', "uv_cn_26": f'{uv["cn_h1_26"]:.1f}',
        "uv_ox_25": f'{uv["ox_h1_25"]:.1f}', "uv_ox_26": f'{uv["ox_h1_26"]:.1f}', "uv_rise": pct(uv["eu_h1_26"] / uv["eu_h1_25"] - 1),
        "v9_25": num(e["vol"]["eu_2025_9m"] / 1000), "v9_26": num(e["vol"]["eu_2026_9m"] / 1000),
        "v9_change": pct(1 - e["vol"]["eu_2026_9m"] / e["vol"]["eu_2025_9m"]),
        "no_sulph_max": num(s["no_max_t"]), "no_sulph_unit": f'{s["no_unit_max"]:.2f}', "cn_sulph_unit": f'{s["cn_unit_2025"]:.1f}',
        "sulph_25": num(e["lines"]["28332930"]["2025"]["kg"] / 1000),
        "nmc_kt": num(n["kg"] / 1000), "nmc_eur": f'{n["eur"] / 1e6:,.0f}', "nmc_cn": pct(n["shares"]["CN"]), "nmc_kr": pct(n["shares"]["KR"]),
        "nmc_jp": pct(n["shares"]["JP"]), "f811": pct(n["frac"]["NMC811"], 1), "f622": pct(n["frac"]["NMC622"], 1), "f111": pct(n["frac"]["NMC111"], 1),
        "co811": num(n["co_t"]["NMC811"]), "co622": num(n["co_t"]["NMC622"]), "co111": num(n["co_t"]["NMC111"]), "nmc_months": e["nmc_months"],
        "scrap_imp": num(e["scrap"]["imp_2025"] / 1000), "scrap_exp": num(e["scrap"]["exp_2025"] / 1000),
        "scrap_us": num(e["scrap"]["exp_top_2025"][0][1] / 1000),
        "mhp_id_19": num(e["mhp"]["id_2019"] / 1000), "mhp_id_25": num(e["mhp"]["id_2025"] / 1000), "mhp_cu_25": num(e["mhp"]["cu_2025"] / 1000),
        "proj_25": e["projects"]["n_2025"], "proj_26": e["projects"]["n_2026"], "proj_fi": e["projects"]["fi"],
        "proj_ext": e["projects"]["by_stage"]["extraction"], "proj_rec": e["projects"]["by_stage"]["recycling"],
        "proj_tot_25": eu["projects"]["eu_2025_total"], "proj_tot_26": eu["projects"]["eu_2026_total"],
    }
    for k, v in q.items():
        vals["e_" + k] = escape(v["text"], quote=False)
        if "english" in v:
            vals["en_" + k] = escape(v["english"], quote=False)
    for k, v in src.items():
        vals["s_" + k] = f'<a href="{escape(v["url"], quote=True)}">{escape(v["title"])}</a>.'
    vals["eu_references"] = "\n".join(f'    <li><a href="{escape(v["url"], quote=True)}">{escape(v["title"])}</a> · {escape(v["vintage"])}</li>' for v in src.values())
    return vals


LABELS = {"mcs2026":"USGS, cobalt, 2026 edition", "mcs2025": "USGS, cobalt, 2025 edition", "myb2023": "USGS Minerals Yearbook 2023, cobalt",
          "myb2018": "USGS Minerals Yearbook 2018, cobalt", "myb2013": "USGS Minerals Yearbook 2013, cobalt", "myb2008": "USGS Minerals Yearbook 2008, cobalt",
          "myb2003": "USGS Minerals Yearbook 2003, cobalt", "myb_drc": "USGS Minerals Yearbook 2024, Congo (Kinshasa)",
          "myb_indonesia": "USGS Minerals Yearbook 2024, Indonesia", "iea2026": "IEA, Global Critical Minerals Outlook 2026",
          "iea_policy_ban": "IEA policies database, export suspension", "iea_policy_quota": "IEA policies database, Decision 004/ARECOMS/2025",
          "acp_2025": "ACP, 12 October 2025", "cobalt_institute": "Cobalt Institute, Cobalt Market Report 2025",
          "wco_ch81": "WCO, HS 2017, Chapter 81", "wco_ch81_2022": "WCO, HS 2022, Chapter 81", "wco_ch28": "WCO, HS 2017, Chapter 28",
          "wco_ch28_2022": "WCO, HS 2022, Chapter 28", "wco_ch26": "WCO, HS 2017, Chapter 26",
          "battery_study": "Battery input replacement, evidence release", "nickel_study": "Nickel, evidence review", "baci": "CEPII BACI V202601"}


def render(inputs, r, eu=None, e=None):
    src, quotes = inputs["sources"], inputs["quotes"]
    mine, ms, rs, rf, own, qt, trade, fl = (r[k] for k in ("mine", "mine_series", "refinery_series", "refinery", "ownership", "quotas", "trade", "drc_flows"))
    uv, usd, dem = r["unit_values"], r["us"], r["demand"]
    year, base = r["trade_year"], r["base_year"]
    mp, ci, iea = inputs["mine_production"], inputs["other_estimates"]["cobalt_institute_2025"], inputs["other_estimates"]["iea_2025"]
    us, q = inputs["us"], inputs["quotas"]
    inter, oxides, ore = trade["intermediates"], trade["oxides"], trade["ore"]

    def exposure_cell(t, market, b="weight"):
        m = t[b]["markets"][market]
        if b == "weight" and m["total"] < SMALL:
            return f"under {SMALL} t"
        text = "own exporter" if m["from_world_leader"] is None else pct_cell(m["from_world_leader"])
        if m["largest_supplier"] and m["largest_supplier"] != t[b]["leader"]:
            text += f' ({m["largest_supplier"]} {pct(m["largest_supplier_share"])})'
        return text

    exposure_rows = []
    for k in FORMS:
        t = trade[k]
        code = t["codes"][0]
        exposure_rows.append(row(f'{code[:4]}.{code[4:]} {SHORT[k]}', [f'{t["weight"]["world"]:,.0f}', f'{t["weight"]["leader"]} {pct(t["weight"]["leader_share"])}']
                                 + [exposure_cell(t, m) for m in MARKETS]))
        if k == "intermediates":
            exposure_rows.append(row("8105.20, the same trade by value", [f'USD {t["value"]["world"] / 1e3:,.0f} million', f'{t["value"]["leader"]} {pct(t["value"]["leader_share"])}']
                                     + [exposure_cell(t, m, "value") for m in MARKETS]))
    code_rows = []
    for k in FORMS:
        t = trade[k]
        code = t["codes"][0]
        code_rows.append("<tr>" + f'<th scope="row">{code[:4]}.{code[4:]}</th><td>{escape(inputs["codes"][code]["heading"])}</td>'
                         + f'<td class="n">{t["weight"]["world_base_year"]:,.0f}</td><td class="n">{t["weight"]["world"]:,.0f}</td>'
                         + f'<td class="n">{escape(t["weight"]["leader"])} {pct(t["weight"]["leader_share"])}</td>'
                         + f'<td class="n">{escape(t["value"]["leader"])} {pct(t["value"]["leader_share"])}</td><td>{escape(CODES[k])}</td></tr>')
    timeline_rows = ["<tr>" + f'<th scope="row">{escape(e["date"])}</th><td>{escape(e["event"])}</td><td>{link(src, e["source"], LABELS[e["source"]])}</td></tr>'
                     for e in inputs["timeline"]]
    ops = inputs["drc_operations_2024"]
    owner_rows = ["<tr>" + f'<th scope="row">{escape(o["operation"])}</th><td>{escape(o["owners"])}</td><td class="n">{o["cobalt_t"]:,}</td>'
                  + f'<td class="n">{pct_cell(o["cobalt_t"] / ops["drc_total_2024"])}</td><td>{escape(o["measure"])}</td></tr>' for o in ops["rows"]]
    rf_in, cap = inputs["refinery_2023"], inputs["refinery_capacity_2023"]
    refinery_rows = [row(c, [f'{rf_in["rows"].get(c, 0):,}', pct_cell(rf_in["rows"].get(c, 0) / rf_in["world"]),
                             f'{cap["rows"][c]:,}' if c in cap["rows"] else "not listed"])
                     for c in ("China", "Finland", "Canada", "Japan", "Norway", "Madagascar", "Australia", "Morocco")]
    refinery_rows.append(row("Congo (Kinshasa)", ["no row", "–", f'{cap["rows"]["Congo (Kinshasa)"]:,}']))
    refinery_rows.append(row("World", [f'{rf_in["world"]:,}', "100%", f'{cap["world"]:,}']))
    fe = inputs["first_estimates_mcs2025"]
    measure_rows = [
        ("Mine output", "2023", pct(ms[2023]["drc"]), "USGS Minerals Yearbook 2023, which states 74%. World total 238,000 t."),
        ("Mine output", "2024", pct(mine["drc_first_estimate_share_2024"]), f'USGS, 2025 edition, first estimate: {fe["rows_2024"]["Congo (Kinshasa)"]:,} of {fe["world_2024"]:,} t.'),
        ("Mine output", "2024", pct(mine["drc_share_2024"]), f'USGS, 2026 edition, revised: {mp["rows_2024"]["Congo (Kinshasa)"]:,} of {mp["world_2024"]:,} t.'),
        ("Mine output", "2025", pct(mine["drc_share_2025_rows"]) + " or " + pct(mine["drc_share_2025_printed_total"]),
         f'USGS estimate, {mp["rows_2025"]["Congo (Kinshasa)"]:,} t. The text gives {pct(mp["text_shares_2025"]["Congo (Kinshasa)"])}, the country rows add to '
         f'{mine["rows_sum_2025"]:,} t, and the printed total is {mp["world_2025"]:,} t.'),
        ("Mined output", "2025", "“two-thirds”", f'IEA, which puts world mined output at about {iea["world_mined_kt"]} thousand tonnes.'),
        ("Mined supply", "2025", pct(ci["drc_share"]), f'Cobalt Institute (industry association), world {ci["world_mined_kt"]} thousand tonnes; {pct(ci["drc_share_2024"])} in 2024.'),
        ("Refinery output, China", "2023", pct(rf["china_share"]), f'USGS Minerals Yearbook 2023, {rf_in["rows"]["China"]:,} of {rf_in["world"]:,} t, an estimate that USGS sources to Darton Commodities.'),
        ("Refining, China", "2025", "“more than 75%”", "IEA."),
        ("Refined output, China", "2025", pct(ci["china_refined_share"]), f'Cobalt Institute (industry association), world {ci["refined_kt"]} thousand tonnes.'),
    ]
    measure_rows = ["<tr>" + f'<th scope="row">{escape(a)}</th><td class="n">{b}</td><td class="n">{escape(c)}</td><td>{escape(d)}</td></tr>' for a, b, c, d in measure_rows]

    tr = load(TRADE)
    tyear = tr["years"][-1]
    trade_rows = []
    for code, info in tr["codes"].items():
        item = tr["years_data"][str(tyear)][code]
        top = next(iter(item["exporters"]), None)
        name = {"Dem. Rep. of the Congo": "DR Congo"}.get(top["name"], top["name"]) if top else None
        lead = f'{name} · {top["share"]:.0%}' if top else "not available"
        cells = (f'{info["title"]} ({code})', f'USD {item["world_usd"] / 1e6:,.0f} million', lead, inputs["trade_boundaries"][code])
        trade_rows.append(f'<tr data-trade-code="{escape(code)}">' + "".join(f"<td>{escape(c)}</td>" for c in cells) + "</tr>")
    value_leader = next(iter(tr["years_data"][str(tyear)]["810520"]["exporters"]))
    if value_leader["iso"] != "CD" or abs(value_leader["share"] - inter["value"]["leader_share"]) > 0.001:
        raise SystemExit("cobalt page text no longer matches the data: the frozen value extract and the value shares of extract_exposure.py differ for 8105.20")

    def mk(t, market, origin, b="weight"):
        return pct_cell(t[b]["markets"][market]["from"][origin])

    end = us["end_use_2025"]
    src_us = us["import_sources_2021_24"]
    values = {
        "title": escape(TITLE), "deck": escape(DECK), "date": (eu or {}).get("version", inputs["version"]), "trade_year": year, "base_year": base, "value_year": tyear,
        "chart_shares": chart_shares(ms, rs), "chart_exports": chart_exports({int(y): v for y, v in load(EXPOSURE)["series"].items()}),
        "code_rows": "\n".join(code_rows), "exposure_rows": "\n".join(exposure_rows), "timeline_rows": "\n".join(timeline_rows),
        "owner_rows": "\n".join(owner_rows), "refinery_rows": "\n".join(refinery_rows), "measure_rows": "\n".join(measure_rows), "trade_rows": "\n".join(trade_rows),
        # mine
        "drc_2024": pct(mine["drc_share_2024"]), "drc_2024_kt": kt(mp["rows_2024"]["Congo (Kinshasa)"]), "world_2024_kt": kt(mp["world_2024"]),
        "drc_2025_rows": pct(mine["drc_share_2025_rows"]), "drc_2025_total": pct(mine["drc_share_2025_printed_total"]),
        "drc_2025_kt": kt(mp["rows_2025"]["Congo (Kinshasa)"]), "world_2025_kt": kt(mp["world_2025"]), "rows_2025_kt": f'{mine["rows_sum_2025"] / 1000:,.1f}',
        "id_2025_rows": pct(mine["indonesia_share_2025_rows"]), "id_2025_kt": kt(mp["rows_2025"]["Indonesia"]), "id_2024_kt": kt(mp["rows_2024"]["Indonesia"]),
        "id_2024": pct(mine["indonesia_share_2024"]), "id_first_kt": kt(fe["rows_2024"]["Indonesia"]), "id_revision": pct(mine["indonesia_revision_2024"]),
        "drc_first": pct(mine["drc_first_estimate_share_2024"]), "world_revision": pct(mine["world_revision_2024"]), "drc_reserves": pct(mine["drc_reserve_share"]),
        "d2000": pct(ms[2000]["drc"]), "d2000_kt": kt(ms[2000]["drc_t"]), "d2005": pct(ms[2005]["drc"]), "d2010": pct(ms[2010]["drc"]), "d2015": pct(ms[2015]["drc"]),
        "d2020": pct(ms[2020]["drc"]), "d2023": pct(ms[2023]["drc"]), "id_2023": pct(ms[2023]["indonesia"]), "ru_2000": pct(ms[2000]["russia"]), "ru_2024": pct(ms[2024]["russia"]),
        "c2000": pct(rs[2000]["china"]), "c2005": pct(rs[2005]["china"]), "c2010": pct(rs[2010]["china"]), "c2015": pct(rs[2015]["china"]), "c2020": pct(rs[2020]["china"]),
        "c2023": pct(rs[2023]["china"]), "drcref2000": pct(rs[2000]["drc"]), "fi2000": pct(rs[2000]["finland"]), "fi2023": pct(rs[2023]["finland"], 0),
        "cn_ref_2023": pct(rf["china_share"]), "cn_ref_2023_kt": kt(rf_in["rows"]["China"]), "world_ref_2023_kt": kt(rf_in["world"]),
        "cn_cap_share": pct(rf["china_capacity_share"]), "cn_cap_kt": kt(cap["rows"]["China"]), "world_cap_kt": kt(cap["world"]),
        "cn_util": pct(rf["china_utilisation"]), "world_util": pct(rf["world_utilisation"]), "cn_mine_t": num(rf_in["china_mine_t"]),
        "cn_imports_kt": f'{rf_in["china_imports_of_intermediates_t"] / 1000:,.1f}', "drc_cap_t": num(cap["rows"]["Congo (Kinshasa)"]),
        "art_t": num(inputs["artisanal_2023"]["t"]), "art_ci": pct(ci["artisanal_share_of_drc_end_2024"], 1),
        # ownership
        "cmoc_t": num(own["cmoc_t"]), "cmoc_share": pct(own["cmoc_share"]), "glen_t": num(own["glencore_t"]), "glen_share": pct(own["glencore_share"]),
        "erg_share": pct(own["erg_share"]), "cn_own_t": num(own["chinese_majority_t"]), "cn_own_share": pct(own["chinese_majority_share"]),
        "listed_share": pct(own["listed_share"]), "eq_lo": pct(own["cmoc_equity_share_range"][0]), "eq_hi": pct(own["cmoc_equity_share_range"][1]),
        "cmoc_growth": pct(own["cmoc_growth_2023_2024"]), "cmoc_2023_t": num(ops["cmoc_2023_t"]), "drc_ops_total": num(ops["drc_total_2024"]),
        "ci_cmoc_kt": f'{ci["cmoc_kt"]:g}', "ci_cmoc_share": pct(ci["cmoc_global_share"], 1), "ci_total_kt": f'{ci["total_supply_kt"]:g}', "ci_cmoc_mined_share": pct(ci["cmoc_kt"] / ci["world_mined_kt"], 1), "ci_cmoc_total_share": pct(ci["cmoc_kt"] / ci["total_supply_kt"], 1), "nationality_basis": escape(ops["nationality_basis"]),
        # quotas
        "q_total": num(q["total_2026_t"]), "q_base": num(q["base_2026_t"]), "q_strat": num(q["strategic_2026_t"]), "q4": num(qt["q4_total"]),
        "q_share_2024": pct(qt["share_of_2024_output"]), "q_share_2025": pct(qt["share_of_2025_output"]), "q_iea_total": num(q["iea_total_quota_words_t"]),
        "q_cmoc": num(q["cmoc_quota_2026_t"]), "q_glen": num(q["glencore_quota_2026_t"]), "q_cmoc_out": f'{q["cmoc_output_2025_kt_iea"]}',
        "q_glen_out": f'{q["glencore_output_2025_kt_iea"]}', "q_cmoc_ratio": pct(qt["cmoc_quota_over_output"]), "q_glen_ratio": pct(qt["glencore_quota_over_output"]),
        "q_two_share": pct(qt["cmoc_glencore_share_of_quota"]), "ci_41": f'{ci["drc_exports_before_ban_kt"]}', "ci_41_share": pct(r["exports_2025"]["ci_share_of_output"]),
        "egc_quota": num(ci["egc_monthly_quota_t"]),
        # prices and the United States
        "spot_2024": f'{us["price_us_spot_cathode_usd_lb"]["2024"]:.2f}', "spot_2025": f'{us["price_us_spot_cathode_usd_lb"]["2025"]:g}',
        "spot_2022": f'{us["price_us_spot_cathode_usd_lb"]["2022"]:.2f}', "spot_change": pct(usd["spot_change"]),
        "lme_2024": f'{us["price_lme_cash_usd_lb"]["2024"]:.2f}', "lme_2025": f'{us["price_lme_cash_usd_lb"]["2025"]:g}', "lme_change": pct(usd["lme_change"]),
        "ci_sulphate_rise": pct(ci["price_rise_2025"]["sulphate"]), "ci_metal_rise": pct(ci["price_rise_2025"]["metal"]), "ci_hydroxide_rise": ci["price_rise_2025"]["hydroxide"],
        "us_imp_2024": num(us["imports_2024_t"]), "us_imp_2025": num(us["imports_2025_t"]), "us_imp_change": pct(usd["imports_change"]),
        "us_stk_2024": num(us["industry_stocks_2024_t"]), "us_stk_2025": num(us["industry_stocks_2025_t"]),
        "us_nir": pct(us["net_import_reliance_2025"]), "us_recycling": pct(us["recycling_share_2025"]), "us_mine": num(us["mine_2025_t"]),
        "us_super": pct(end["Superalloys"]), "us_chem": pct(end["Chemical applications"]), "us_othmet": pct(end["Other metallic applications"]), "us_carb": pct(end["Cemented carbides"]),
        "us_no": pct(src_us["Norway"]), "us_fi": pct(src_us["Finland"]), "us_ca": pct(src_us["Canada"]), "us_jp": pct(src_us["Japan"]),
        "us_stockpile_t": num(us["stockpile_solicitation_t"]),
        # other estimates and demand
        "iea_world": f'{iea["world_mined_kt"]}', "ci_world": f'{ci["world_mined_kt"]}', "ci_refined": f'{ci["refined_kt"]}', "ci_cn_ref": pct(ci["china_refined_share"]),
        "ci_id_kt": f'{ci["indonesia_kt"]:g}', "ci_id_ref": pct(ci["indonesia_refined_share"]), "ci_sulphate_kt": f'{ci["sulphate_production_kt"]}',
        "ci_recycling": pct(ci["recycling_share_of_supply"]), "ci_demand": f'{ci["demand_kt"]}', "ci_ev": f'{ci["demand_ev_kt"]}', "ci_port": f'{ci["demand_portables_kt"]}',
        "ci_super": f'{ci["demand_superalloys_kt"]}', "ci_ev_share": pct(dem["ev_share"]), "ci_batt_share": pct(dem["battery_share"]), "ci_super_share": pct(dem["superalloys_share"]),
        "ci_hyd_lo": pct(ci["hydroxide_cobalt_content"][0]), "ci_hyd_hi": pct(ci["hydroxide_cobalt_content"][1]),
        # trade
        "int_world_kt": kt(inter["weight"]["world"]), "int_world_base_kt": kt(inter["weight"]["world_base_year"]), "int_drc_w": pct(inter["weight"]["leader_share"]),
        "int_drc_w_base": pct(inter["weight"]["leader_share_base_year"]), "int_drc_v": pct(inter["value"]["leader_share"]),
        "int_cn_m": pct(inter["weight"]["importers"]["China"]), "int_cn_m_v": pct(inter["value"]["importers"]["China"]),
        "int_drc_to_cn": pct(fl["intermediates_to_china"]), "int_drc_to_kr": pct_cell(fl["intermediates_to_korea"]),
        "cn_int_drc": mk(inter, "China", "DR Congo"), "kr_int_drc": mk(inter, "South Korea", "DR Congo"), "eu_int_drc": mk(inter, "European Union", "DR Congo"),
        "eu_int_drc_v": mk(inter, "European Union", "DR Congo", "value"), "eu_int_drc_base": pct_cell(inter["weight"]["markets"]["European Union"]["from_base_year"]["DR Congo"]),
        "kr_int_drc_base": pct_cell(inter["weight"]["markets"]["South Korea"]["from_base_year"]["DR Congo"]),
        "kr_int_drc_v": mk(inter, "South Korea", "DR Congo", "value"),
        "us_int_top": inter["weight"]["markets"]["United States"]["largest_supplier"], "us_int_top_share": pct(inter["weight"]["markets"]["United States"]["largest_supplier_share"]),
        "jp_int_top": inter["weight"]["markets"]["Japan"]["largest_supplier"], "jp_int_top_share": pct(inter["weight"]["markets"]["Japan"]["largest_supplier_share"]),
        "eu_int_top": inter["weight"]["markets"]["European Union"]["largest_supplier"], "eu_int_top_share": pct(inter["weight"]["markets"]["European Union"]["largest_supplier_share"]),
        "drc_uv": num(uv["drc_intermediates"]), "ca_uv": num(uv["canada_intermediates"]), "cn_uv": num(uv["china_intermediates"]),
        "drc_int_kt": kt(fl["intermediates_t"]), "drc_int_2012_kt": kt(fl["intermediates_t_2012"]),
        "mod_lo": kt(fl["modelled_cobalt_t"][0]), "mod_hi": kt(fl["modelled_cobalt_t"][1]),
        "ore_peak_kt": kt(fl["ore_peak_t"]), "ore_peak_year": fl["ore_peak_year"], "ore_last_kt": f'{fl["ore_t"] / 1000:,.1f}', "ore_world_kt": f'{ore["weight"]["world"] / 1000:,.1f}',
        "ore_lead_imp": ore["weight"]["top_importers"][0][0], "ore_lead_imp_share": pct(ore["weight"]["top_importers"][0][1]),
        "ox_world_kt": f'{oxides["weight"]["world"] / 1000:,.1f}', "ox_drc": pct(oxides["weight"]["leader_share"]), "ox_drc_uv": num(uv["drc_oxides"]),
        "fi_ox_uv": num(uv["finland_oxides"]), "cn_ox_uv": num(uv["china_oxides"]), "ox_drc_na": pct(fl["oxides_to"].get("Namibia", 0)), "ox_drc_zm": pct(fl["oxides_to"].get("Zambia", 0)),
        "ox_na_m": pct(dict(oxides["weight"]["top_importers"])["Namibia"]), "ox_na_x": pct(oxides["weight"]["exporters"]["Namibia"]),
        "cn_ox_na": pct(oxides["weight"]["markets"]["China"]["largest_supplier_share"]),
        "us_ox_fi": mk(oxides, "United States", "Finland"), "jp_ox_fi": mk(oxides, "Japan", "Finland"), "in_ox_fi": mk(oxides, "India", "Finland"),
        "kr_ox_cn": mk(oxides, "South Korea", "China"), "eu_ox_cn": mk(oxides, "European Union", "China"),
        "ox_cn_x": pct(oxides["weight"]["exporters"]["China"]), "int_cn_x": pct_cell(inter["weight"]["exporters"]["China"]),
        "int_cn_x_v": pct(inter["value"]["exporters"]["China"], 1),
        "scrap_world_kt": f'{trade["scrap"]["weight"]["world"] / 1000:,.1f}',
        "references": "\n".join(f'    <li><a href="{escape(s["url"], quote=True)}">{escape(s["title"])}</a> · {escape(s["vintage"])}</li>' for s in src.values()),
    }
    values.update({"q_" + k: escape(v["text"], quote=False) for k, v in quotes.items()})
    values.update({"s_" + k: link(src, k, v) for k, v in LABELS.items()})
    if eu is not None:
        extra = render_europe(eu, e, inputs)
        clash = set(extra) & set(values)
        if clash:
            raise SystemExit("cobalt: template keys defined twice: " + ", ".join(sorted(clash)))
        values.update(extra)
    return Template(TEMPLATE.read_text(encoding="utf-8")).substitute(values)


def build():
    inputs = load(INPUTS)
    results = evaluate(inputs)
    eu = load(EUROPE)
    europe = evaluate_europe(eu, inputs)
    m, rf, own, t = results["mine"], results["refinery"], results["ownership"], results["trade"]
    data = {
        "title": "Cobalt chain", "h1": TITLE, "deck": DECK, "published": True, "version": eu["version"],
        "chokepoint": {
            "product": "Battery cobalt", "stage": "Mining (Congo) and refining (China)", "mechanism": "byproduct",
            "physics": ("Cobalt is recovered mostly as a by-product of copper in the DR Congo and of nickel in Indonesia. The DR Congo turns its ore into "
                        f'crude hydroxide, and {pct(results["drc_flows"]["intermediates_to_china"])} of its {results["trade_year"]} shipments under HS 8105.20 went to China, '
                        "which refines it into salts, oxides and metal. Since February 2025 Congolese exports have been suspended and then held to quotas set by ARECOMS"),
            "holder": "DR Congo (mine output) · China (refining) · CMOC Group of China (majority owner of the two largest Congolese mines)",
            "share": (f'{pct(m["drc_share_2024"])} of cobalt mine output (2024, USGS); {pct(rf["china_share"])} of refined cobalt (2023, USGS); '
                      f'{pct(t["intermediates"]["weight"]["leader_share"])} of world trade under HS 8105.20 by weight (2024, BACI); '
                      f'{pct(own["cmoc_share"])} of Congolese output from the two CMOC mines (2024, USGS)'),
            "control": "—", "conf": "estimate",
        },
        "sources": {**inputs["sources"], **eu["sources"]},
        "inputs": {k: inputs[k] for k in inputs if k not in ("sources", "version", "note")},
        "europe_inputs": {k: eu[k] for k in eu if k not in ("sources", "version", "note")},
        "results": results,
        "europe_results": {k: v for k, v in europe.items() if k != "plants"},
    }
    OUT.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
    ARTICLE.write_text(render(inputs, results, eu, europe), encoding="utf-8", newline="\n")
    print("wrote cobalt_chain.json and cobalt-chain.html: DR Congo %s of mine output (2024), China %s of refinery output (2023), "
          "DR Congo %s of 8105.20 by weight (%s), CMOC mines %s of Congolese output"
          % (pct(m["drc_share_2024"]), pct(rf["china_share"]), pct(t["intermediates"]["weight"]["leader_share"]), results["trade_year"], pct(own["cmoc_share"])))


if __name__ == "__main__":
    build()
