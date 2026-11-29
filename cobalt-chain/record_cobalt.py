"""Build the static cobalt study and its evidence JSON.

Inputs: evidence_inputs.json (source tables and quotations transcribed and checked against the saved sources on
29 November 2026), article.html.in (the page text), out/cobalt_exposure.json (trade by weight and by value and each
market's suppliers, written by extract_exposure.py) and out/cobalt_trade.json (trade by value, written earlier by
extract_baci.py, unchanged). No network access. Run from the repository root:
    python cobalt-chain/record_cobalt.py
"""
from __future__ import annotations

from html import escape
import json
from pathlib import Path
from string import Template

HERE = Path(__file__).resolve().parent
INPUTS = HERE / "evidence_inputs.json"
TEMPLATE = HERE / "article.html.in"
EXPOSURE = HERE / "out" / "cobalt_exposure.json"
TRADE = HERE / "out" / "cobalt_trade.json"
OUT = HERE / "out" / "cobalt_chain.json"
ARTICLE = HERE / "cobalt-chain.html"

TITLE = ("The DR Congo mined 75% of cobalt in 2024 and shipped it as hydroxide, almost all to China, "
         "which made 82% of refined cobalt in 2023")
DECK = ("Two mines majority-owned by CMOC Group of China produced half of the Congolese output in 2024. By weight, the DR Congo "
        "supplied 88% of world trade under HS 8105.20, the code for cobalt intermediates and unwrought cobalt, and China bought 90% "
        "of that trade; the United States, Japan and India bought none of their imports under the code from the DR Congo. In 2025 "
        "the DR Congo suspended exports and then capped them at 96,600 tonnes of cobalt a year for 2026 and 2027, 43% of its 2024 output.")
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


LABELS = {"mcs2026": "USGS, cobalt, 2026 edition", "mcs2025": "USGS, cobalt, 2025 edition", "myb2023": "USGS Minerals Yearbook 2023, cobalt",
          "myb2018": "USGS Minerals Yearbook 2018, cobalt", "myb2013": "USGS Minerals Yearbook 2013, cobalt", "myb2008": "USGS Minerals Yearbook 2008, cobalt",
          "myb2003": "USGS Minerals Yearbook 2003, cobalt", "myb_drc": "USGS Minerals Yearbook 2024, Congo (Kinshasa)",
          "myb_indonesia": "USGS Minerals Yearbook 2024, Indonesia", "iea2026": "IEA, Global Critical Minerals Outlook 2026",
          "iea_policy_ban": "IEA policies database, export suspension", "iea_policy_quota": "IEA policies database, Decision 004/ARECOMS/2025",
          "acp_2025": "ACP, 12 October 2025", "cobalt_institute": "Cobalt Institute, Cobalt Market Report 2025",
          "wco_ch81": "WCO, HS 2017, Chapter 81", "wco_ch81_2022": "WCO, HS 2022, Chapter 81", "wco_ch28": "WCO, HS 2017, Chapter 28",
          "wco_ch28_2022": "WCO, HS 2022, Chapter 28", "wco_ch26": "WCO, HS 2017, Chapter 26",
          "battery_study": "Battery input replacement, evidence release", "nickel_study": "Nickel, evidence review", "baci": "CEPII BACI V202601"}


def render(inputs, r):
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
        "title": escape(TITLE), "deck": escape(DECK), "date": inputs["version"], "trade_year": year, "base_year": base, "value_year": tyear,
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
        "ci_cmoc_kt": f'{ci["cmoc_kt"]:g}', "ci_cmoc_share": pct(ci["cmoc_global_share"], 1), "nationality_basis": escape(ops["nationality_basis"]),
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
    return Template(TEMPLATE.read_text(encoding="utf-8")).substitute(values)


def build():
    inputs = load(INPUTS)
    results = evaluate(inputs)
    m, rf, own, t = results["mine"], results["refinery"], results["ownership"], results["trade"]
    data = {
        "title": "Cobalt chain", "h1": TITLE, "deck": DECK, "published": True, "version": inputs["version"],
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
        "sources": inputs["sources"],
        "inputs": {k: inputs[k] for k in inputs if k not in ("sources", "version", "note")},
        "results": results,
    }
    OUT.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
    ARTICLE.write_text(render(inputs, results), encoding="utf-8", newline="\n")
    print("wrote cobalt_chain.json and cobalt-chain.html: DR Congo %s of mine output (2024), China %s of refinery output (2023), "
          "DR Congo %s of 8105.20 by weight (%s), CMOC mines %s of Congolese output"
          % (pct(m["drc_share_2024"]), pct(rf["china_share"]), pct(t["intermediates"]["weight"]["leader_share"]), results["trade_year"], pct(own["cmoc_share"])))


if __name__ == "__main__":
    build()
