"""Build the static copper study and its evidence JSON.

Inputs: evidence_inputs.json (source tables and quotations transcribed and checked on 29 Nov 2026), article.html.in,
out/copper_exposure.json (trade by weight and each market's suppliers, written by extract_exposure.py) and
out/copper_trade.json (trade by value, written earlier by extract_baci.py and not rewritten). No network access.
Run from the repository root:
    python copper-chain/record_copper.py
"""
from __future__ import annotations

from html import escape
import json
from pathlib import Path
import re
from string import Template

HERE = Path(__file__).resolve().parent
INPUTS = HERE / "evidence_inputs.json"
TEMPLATE = HERE / "article.html.in"
EXPOSURE = HERE / "out" / "copper_exposure.json"
TRADE = HERE / "out" / "copper_trade.json"
OUT = HERE / "out" / "copper_chain.json"
ARTICLE = HERE / "copper-chain.html"

TITLE = "China made 45% of refined copper in 2024, mostly from imported feed; Chile led mining with 24%"
DECK = ("Chile mined 24% of copper in 2024 and the five largest producers 61%. China made 45% of refined copper, its primary refinery "
        "output in 2022 was 4.5 times its own mine output, and in 2024 it took 66% of traded concentrate by gross weight. "
        "The IEA projects mined supply 25% short of requirements in 2035; the ICSG forecasts small refined surpluses for 2026 and 2027.")
MARKETS = ("United States", "European Union", "Japan", "South Korea", "India", "China")
STAGES = ("concentrate", "blister", "refined", "scrap", "wire_rod")       # rows of the exposure table, in the order of the chain
CODES = {  # what each customs category holds
    "concentrate": "Ore concentrated before smelting. Recorded by gross weight of concentrate, not copper content.",
    "blister": "Smelter output not yet refined, including anodes cast for electrolytic refining.",
    "refined": "Cathodes (7403.11, most of the tonnage), wire-bars, billets and other refined copper, unwrought.",
    "scrap": "Copper and copper-alloy waste and scrap of every grade.",
    "wire_rod": "Refined copper wire over 6 mm across, mostly wire rod for drawing into cable.",
}
EU_MEMBERS = ("Austria", "Belgium", "Bulgaria", "Croatia", "Cyprus", "Czechia", "Denmark", "Estonia", "Finland", "France", "Germany", "Greece",
              "Hungary", "Ireland", "Italy", "Latvia", "Lithuania", "Luxembourg", "Malta", "Netherlands", "Poland", "Portugal", "Romania",
              "Slovakia", "Slovenia", "Spain", "Sweden")
SMALL = 10000          # a market importing less than this many tonnes of a form is shown as such, without shares
TOP_MINER, TOP_MINER_SHARE = "Chile", 24   # the atlas store's top miner for copper (out/data.json), read by the site-wide check
NAVY, TEAL, AMBER, GREY, INK, RULE = "#15323a", "#0e7c74", "#b7791f", "#aab5ba", "#1a1f24", "#e6e9e8"
FONT = "font-family:Inter,system-ui,Segoe UI,Arial,sans-serif"


def load(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def pct(x, places=0):
    return f"{100 * x:.{places}f}%"


def pct_cell(x):
    """A share in a table cell: one decimal below 1%, so that a small share is not printed as 0% or 1%."""
    if 0 < x < 0.001:
        return "under 0.1%"
    return pct(x, 1) if 0 < x < 0.01 else pct(x)


def mt(x, places=1):
    return f"{x / 1e6:.{places}f}"


def kt(x):
    return f"{x / 1000:,.0f}"


def row(label, cells, numeric=True):
    cls = ' class="n"' if numeric else ""
    return (f'<tr><th scope="row">{escape(str(label))}</th>'
            + "".join(f"<td{cls}>{escape(str(c))}</td>" for c in cells) + "</tr>")


def table_shares(rows, world, name, tolerance=0.01):
    """Shares of a published world total. The tolerance allows for the rounding of that total (USGS rounds it to two or three
    significant figures, so a total printed as 23,000 may stand for anything from 22,500 to 23,499)."""
    if abs(sum(rows.values()) / world - 1) > tolerance:
        raise SystemExit(f"copper: the {name} country rows do not add to the published world total")
    ranked = sorted((k for k in rows if k != "Other countries"), key=rows.get, reverse=True)
    return {"world": world, "ranked": ranked, "share": {k: v / world for k, v in rows.items()}}


def evaluate(inputs):
    mp, rp, m25 = inputs["mine_production"], inputs["refinery_production"], inputs["mcs2025_tables"]
    mine24 = table_shares(mp["rows_2024"], mp["world_2024"], "2024 mine")
    mine25 = table_shares(mp["rows_2025"], mp["world_2025"], "2025 mine")
    mine23 = table_shares(m25["mine_2023"], m25["mine_world_2023"], "2023 mine")
    first24 = table_shares(m25["mine_2024_first"], m25["mine_world_2024"], "2024 first-estimate mine", tolerance=500 / 23000)
    ref24 = table_shares(rp["rows_2024"], rp["world_2024"], "2024 refinery")
    ref25 = table_shares(rp["rows_2025"], rp["world_2025"], "2025 refinery")
    s24, s25 = mine24["share"], mine25["share"]
    mine = {"2024": mine24, "2025e": mine25, "2023": mine23, "first_estimate_2024": first24,
            "top_five_2024": sum(s24[k] for k in mine24["ranked"][:5]), "top_five_2025": sum(s25[k] for k in mine25["ranked"][:5]),
            "top_three_2024": sum(s24[k] for k in mine24["ranked"][:3])}
    t00 = inputs["history"]["top_five_2000"]
    mine["top_five_2000"] = sum(t00["rows"].values()) / t00["world"]

    hist = inputs["history"]
    history = {y: {c: rec[c] / rec["world"] for c in ("Chile", "Peru", "DR Congo", "China")} for y, rec in hist["years"].items()}
    history["2024"] = {c: s24[c] for c in ("Chile", "Peru", "DR Congo", "China")}
    for y in history:
        history[y]["top_three_of_2024"] = sum(history[y][c] for c in ("Chile", "Peru", "DR Congo"))
    old = hist["old_page_percent"]
    old_gap = max(abs(100 * history[y][c] - old[c][y]) for c in old for y in old[c])

    routes = inputs["routes_2022"]
    sx = {c: v[1] / v[0] for c, v in routes["mine"].items()}
    sx["world"] = routes["mine_sxew_t"] / routes["mine_world_t"]

    sm, rf, y00 = inputs["smelter_2022"], inputs["refinery_2022"], inputs["year_2000"]
    midstream = {"smelter_china_2022": sm["rows"]["China"] / sm["world"], "smelter_china_2018": sm["china_2018"] / sm["world_2018"],
                 "smelter_china_primary_2022": sm["china_primary"] / sm["world_primary"],
                 "smelter_shares_2022": {k: v / sm["world"] for k, v in sm["rows"].items()},
                 "refinery_china_2022": rf["rows"]["China"] / rf["world"], "refinery_china_2018": rf["china_2018"] / rf["world_2018"],
                 "refinery_china_2024": ref24["share"]["China"], "refinery_china_2025": ref25["share"]["China"],
                 "refinery_china_2024_first": m25["refinery_china_2024_first"] / m25["refinery_world_2024_first"],
                 "smelter_china_2000_gross": y00["smelter_china_gross_t"] / y00["smelter_world_gross_t"],
                 "refinery_china_2000": y00["refinery_china_t"] / y00["refinery_world_t"],
                 "china_primary_refined_over_mine_2022": rf["china_primary"] / routes["mine"]["China"][0],
                 "china_secondary_share_2022": rf["china_secondary"] / rf["rows"]["China"],
                 "smelter_over_refinery_world_2022": sm["world"] / rf["world"]}

    exposure = load(EXPOSURE)
    years = [str(y) for y in exposure["years"]]
    year, base = years[-1], years[0]
    trade = {}
    for key in exposure["products"]:
        now, then = exposure["by_year"][year][key], exposure["by_year"][base][key]
        leader = now["world_leader"]
        markets = {}
        for market in MARKETS:
            rec, old_rec = now["markets"][market], then["markets"][market]
            own = market == leader or (market == "European Union" and leader in EU_MEMBERS)
            markets[market] = {"tonnes": rec["tonnes"], "tonnes_base_year": old_rec["tonnes"],
                               "from_world_leader": None if own else rec["share_from_world_leader"],
                               "largest_supplier": rec["top"][0]["name"] if rec["top"] else None,
                               "largest_supplier_share": rec["top"][0]["share"] if rec["top"] else None,
                               "suppliers": [(t["name"], t["share"]) for t in rec["top"]],
                               "named": rec["named"], "named_base_year": old_rec["named"]}
        trade[key] = {"label": exposure["products"][key]["label"], "codes": exposure["products"][key]["codes"],
                      "world_tonnes": now["world"]["tonnes"], "world_tonnes_base_year": then["world"]["tonnes"], "hhi": now["world"]["hhi"],
                      "leader": leader, "leader_share": now["world"]["top"][0]["share"],
                      "leader_base_year": then["world_leader"], "leader_share_base_year": then["world"]["top"][0]["share"],
                      "top_exporters": [(t["name"], t["share"]) for t in now["world"]["top"]],
                      "top_importers": [(t["name"], t["share"]) for t in now["importers"]["top"]],
                      "exporter_shares": now["world"]["named"], "exporter_shares_base_year": then["world"]["named"],
                      "importer_shares": now["importers"]["named"], "importer_shares_base_year": then["importers"]["named"],
                      "destinations": {e: dict((t["name"], t["share"]) for t in d["top"]) for e, d in now["destinations"].items()},
                      "destinations_base_year": {e: dict((t["name"], t["share"]) for t in d["top"]) for e, d in then["destinations"].items()},
                      "flows_without_weight": now["world"]["flows_without_weight"], "markets": markets}
    series = exposure["series"]
    defect_years = [y for y in sorted(series) if series[y]["concentrate"]["png_to_philippines_and_north_korea_t"] > 1e6]
    defect = {"years": [int(y) for y in defect_years],
              "png_tonnes_min": min(series[y]["concentrate"]["png_to_philippines_and_north_korea_t"] for y in defect_years),
              "png_tonnes_max": max(series[y]["concentrate"]["png_to_philippines_and_north_korea_t"] for y in defect_years),
              "png_unit_value_max": max(1000 * series[y]["concentrate"]["png_to_philippines_and_north_korea_kusd"]
                                        / series[y]["concentrate"]["png_to_philippines_and_north_korea_t"] for y in defect_years),
              "low_value_share_last_year": series[year]["concentrate"]["tonnes_below_low_unit_value"] / series[year]["concentrate"]["world_tonnes"]}

    c, b, r_, s, w = (trade[k] for k in ("concentrate", "blister", "refined", "scrap", "wire_rod"))
    cath = trade["cathode"]
    congo_t = r_["exporter_shares"]["Congo"] * r_["world_tonnes"]

    iea, ic, rq, us = inputs["iea"], inputs["icsg"], inputs["req"], inputs["united_states"]
    dem = iea["demand_kt"]
    d25 = dem["2025"]
    demand = {"growth_2040": {k: dem[f"2040_{k}"]["total"] / d25["total"] - 1 for k in ("cps", "steps", "hds")},
              "shares_2025": {k: v / d25["total"] for k, v in d25.items() if k != "total"},
              "additions_2040": {sc: {k: dem[f"2040_{sc}"][k] - d25[k] for k in d25 if k != "total"} for sc in ("cps", "steps", "hds")}}
    for sc in ("cps", "steps", "hds"):
        add = demand["additions_2040"][sc]
        demand[f"largest_addition_{sc}"] = max(add, key=add.get)
    sup = iea["supply_kt"]
    outlook = {"iea_mining_2030_over_2025": sup["mining"]["2030"] / sup["mining"]["2025"] - 1,
               "iea_mining_2040_over_2025": sup["mining"]["2040"] / sup["mining"]["2025"] - 1,
               "iea_refining_china_2025": sup["refining_china"]["2025"] / sup["refining"]["2025"],
               "iea_refining_china_2040": sup["refining_china"]["2040"] / sup["refining"]["2040"],
               "req_mine_growth_2025_2031": rq["mine_kt"]["2031"] / rq["mine_kt"]["2025"] - 1,
               "req_2030_over_iea_2030": rq["mine_kt"]["2030"] / sup["mining"]["2030"] - 1,
               "req_balance_2031_kt": rq["refined_kt"]["2031"] - rq["consumption_kt"]["2031"],
               "icsg_utilisation_2025": ic["monthly"]["mine_2025"] / ic["monthly"]["mine_capacity_2025"],
               "icsg_secondary_share_2025": ic["monthly"]["secondary_refined_2025"] / ic["monthly"]["refined_2025"]}

    stages = [
        ("Mine output, 2024", s24["China"], "USGS", NAVY),
        ("Smelter output, 2022", midstream["smelter_china_2022"], "USGS", NAVY),
        ("Refinery output, 2024", ref24["share"]["China"], "USGS", NAVY),
        ("Refinery output, 2025 estimate", ref25["share"]["China"], "USGS", NAVY),
        ("Concentrate imports by gross weight, 2024 (HS 2603)", c["importer_shares"]["China"], "BACI", TEAL),
        ("Blister and anode imports by weight, 2024 (HS 7402)", b["importer_shares"]["China"], "BACI", TEAL),
        ("Refined copper imports by weight, 2024 (HS 7403.11 to .19)", r_["importer_shares"]["China"], "BACI", TEAL),
        ("Scrap imports by weight, 2024 (HS 7404)", s["importer_shares"]["China"], "BACI", TEAL),
        ("Use of refined copper, 2022", inputs["refinery_2022"]["china_usage_share_2022"], "ICSG, via USGS", AMBER),
    ]

    others = [m for m in MARKETS if m != "China"]
    checks = [
        (mine24["ranked"][0] == "Chile" and round(100 * s24["Chile"]) == 24 == TOP_MINER_SHARE, "Chile's 2024 share of mine output is no longer 24%"),
        (mine24["ranked"][:5] == ["Chile", "DR Congo", "Peru", "China", "United States"] and round(100 * mine["top_five_2024"]) == 61,
         "the five largest producers of 2024 or their 61% have changed"),
        (mine25["ranked"][:5] == ["Chile", "DR Congo", "Peru", "China", "Russia"] and round(100 * mine["top_five_2025"]) == 62,
         "the 2025 top five no longer reproduces the old page's 62%"),
        (round(100 * mine["top_five_2000"]) == 65 and mine["top_five_2000"] > mine["top_five_2024"], "the top-five share of 2000 has changed"),
        (round(100 * history["2000"]["Chile"]) == 35 and history["2000"]["DR Congo"] < 0.01 and round(100 * history["2000"]["Peru"]) == 4,
         "the 2000 shares no longer read 35%, under 1% and 4%"),
        (history["2000"]["top_three_of_2024"] < 0.4 < 0.48 < history["2024"]["top_three_of_2024"], "the combined share of Chile, the DR Congo and Peru has changed"),
        (old_gap < 1.5, "the old page's history series no longer matches the USGS tables within 1.5 points"),
        (round(100 * s24["China"]) == 8 and round(100 * s24["DR Congo"]) == 13 and round(100 * s24["Peru"]) == 12, "the 2024 mine shares have changed"),
        (round(100 * ref24["share"]["China"]) == 45 and round(100 * ref25["share"]["China"]) == 48, "China's refinery shares are no longer 45% and 48%"),
        (ref24["ranked"][:4] == ["China", "DR Congo", "Chile", "Japan"], "the order of the leading refiners has changed"),
        (round(100 * midstream["smelter_china_2022"]) == 48 and round(100 * midstream["refinery_china_2022"]) == 43,
         "China's 2022 smelter and refinery shares no longer read 48% and 43%"),
        (midstream["refinery_china_2000"] < 0.1 and round(100 * midstream["smelter_china_2000_gross"]) == 10, "the 2000 midstream shares have changed"),
        (round(midstream["china_primary_refined_over_mine_2022"], 1) == 4.5, "China's primary refined output is no longer 4.5 times its mine output"),
        (round(100 * sx["world"]) == 20 and round(100 * sx["DR Congo"]) == 75 and round(100 * sx["Chile"]) == 27 and sx["Peru"] < 0.05,
         "the electrowon shares of 2022 have changed"),
        (c["leader"] == "Chile" and round(100 * c["leader_share"]) == 31 and round(100 * c["exporter_shares"]["Peru"]) == 22,
         "the concentrate exporters no longer read Chile 31% and Peru 22%"),
        (round(100 * c["importer_shares"]["China"]) == 66 and round(100 * c["importer_shares_base_year"]["China"]) == 53,
         "China's share of concentrate imports is no longer 66% (53% in 2018)"),
        (all(c["markets"][m]["largest_supplier"] == "Chile" for m in ("Japan", "South Korea", "India", "China"))
         and c["markets"]["European Union"]["largest_supplier"] == "Brazil" and c["markets"]["United States"]["tonnes"] < 1000,
         "the concentrate suppliers of the six markets have changed"),
        (c["destinations"]["Chile"]["China"] > 0.65 and c["destinations"]["Peru"]["China"] > 0.7, "Chile's or Peru's concentrate no longer goes mostly to China"),
        (defect["years"] == [2019, 2020, 2021, 2022] and defect["png_tonnes_min"] > 50 * inputs["routes_2022"]["png_mine_t"] and defect["png_unit_value_max"] < 20 and defect["low_value_share_last_year"] < 0.005,
         "the concentrate tonnage defect no longer reads as the page states"),
        (r_["leader"] == "DR Congo" and round(100 * r_["leader_share"]) == 21 and round(100 * r_["exporter_shares"]["Chile"]) == 19
         and r_["leader_base_year"] == "Chile", "the refined copper exporters no longer read as the page states"),
        (round(100 * r_["importer_shares"]["China"]) == 39 and r_["destinations"]["DR Congo"]["China"] > 0.7 > 0.3 > r_["destinations_base_year"]["DR Congo"]["China"],
         "China's refined imports or the DR Congo's destinations have changed"),
        (r_["markets"]["United States"]["largest_supplier"] == "Chile" and r_["markets"]["European Union"]["largest_supplier"] == "Chile"
         and r_["markets"]["South Korea"]["largest_supplier"] == "Chile" and r_["markets"]["India"]["largest_supplier"] == "Japan"
         and r_["markets"]["China"]["largest_supplier"] == "DR Congo" and r_["markets"]["Japan"]["tonnes"] < SMALL,
         "the refined copper suppliers of the six markets have changed"),
        (r_["markets"]["European Union"]["named_base_year"]["Russia"] > 0.35 and r_["markets"]["European Union"]["named"]["Russia"] < 0.05
         and r_["exporter_shares"]["Russia"] < r_["exporter_shares_base_year"]["Russia"], "the reading for Russian refined copper has changed"),
        (congo_t > 10 * inputs["refinery_2022"]["congo_brazzaville_t"] and r_["markets"]["India"]["named"]["Congo"] > 0.1,
         "the Republic of the Congo no longer appears as stated"),
        (b["leader"] == "Zambia" and round(100 * b["leader_share"]) == 39 and b["destinations"]["Zambia"]["Switzerland"] > 0.45
         and round(100 * b["importer_shares"]["China"]) == 32 and round(100 * b["importer_shares"]["Switzerland"]) == 19,
         "the blister trade no longer reads as the page states"),
        (s["leader"] == "United States" and round(100 * s["leader_share"]) == 14 and s["top_exporters"][1][1] < 0.08
         and round(100 * s["importer_shares"]["China"]) == 37 and s["destinations"]["United States"]["China"] > 0.5,
         "the scrap trade no longer reads as the page states"),
        (w["leader"] == "Germany" and w["leader_share"] < 0.15, "the wire rod exporters have changed"),
        (cath["world_tonnes"] / r_["world_tonnes"] > 0.9, "cathode is no longer most of refined copper trade"),
        (round(100 * demand["growth_2040"]["steps"]) == 26 and round(100 * demand["growth_2040"]["cps"]) == 21 and round(100 * demand["growth_2040"]["hds"]) == 29,
         "the IEA demand growth to 2040 has changed"),
        (demand["largest_addition_steps"] == "electric_vehicles" and demand["largest_addition_cps"] == "electricity_networks",
         "the largest IEA demand additions to 2040 have changed"),
        (round(100 * demand["shares_2025"]["electricity_networks"]) == 16 and round(100 * demand["shares_2025"]["other_uses"]) == 71,
         "the IEA 2025 demand shares have changed"),
        (iea["gap_2035"] == 0.25 and iea["gap_2035_previous_outlook"] == 0.30 == inputs["iea2025"]["gap_2035"], "the IEA gap figures were changed"),
        (outlook["iea_mining_2040_over_2025"] < -0.2 and outlook["iea_mining_2030_over_2025"] > 0, "the IEA base-case supply path has changed"),
        (0.05 < outlook["req_2030_over_iea_2030"] < 0.1 and abs(outlook["req_balance_2031_kt"]) < 50, "the Australian projection no longer reads as the page states"),
        (ic["forecast"]["balance_kt"]["2026"] > 0 and ic["forecast"]["balance_kt"]["2027"] > 0 and ic["forecast"]["balance_kt"]["2025"] > 0,
         "the ICSG no longer forecasts surpluses"),
        (round(100 * outlook["icsg_utilisation_2025"]) == 80, "the ICSG mine utilisation rate is no longer 80%"),
        (round(100 * us["net_import_reliance"]["2024"]) == 45 and round(100 * us["net_import_reliance"]["2025"]) == 57, "US net import reliance has changed"),
        (abs(r_["markets"]["United States"]["named"]["Chile"] - us["refined_import_sources_2021_24"]["Chile"]) < 0.05,
         "the BACI and USGS figures for US refined imports from Chile no longer agree within 5 points"),
        (round(100 * mine["first_estimate_2024"]["share"]["Chile"]) == 23, "the first estimate of Chile's 2024 share is no longer 23%"),
    ]
    for ok, message in checks:
        if not ok:
            raise SystemExit("copper page text no longer matches the data: " + message)
    return {"trade_year": int(year), "base_year": int(base), "mine": mine, "history": history, "old_series_largest_gap_points": old_gap,
            "electrowon_share_2022": sx, "midstream": midstream, "trade_by_weight": trade, "concentrate_tonnage_defect": defect,
            "congo_brazzaville_refined_exports_t": congo_t, "demand": demand, "outlook": outlook,
            "china_by_stage": [{"stage": a, "share": v, "source": src} for a, v, src, _ in stages], "_stage_colours": [col for *_, col in stages]}


def link(sources, key, label=None):
    s = sources[key]
    return f'<a href="{escape(s["url"], quote=True)}">{escape(label or s["title"])}</a>.'


def bar(x, y, w, h, fill, title):
    w = max(w, 1.0)
    r = min(3, w / 2)
    d = f"M{x} {y}h{w - r:.1f}a{r} {r} 0 0 1 {r} {r}v{h - 2 * r:.1f}a{r} {r} 0 0 1 -{r} {r}h-{w - r:.1f}z"
    return f'<path d="{d}" fill="{fill}"><title>{escape(title)}</title></path>'


def chart_stages(stages, colours):
    """China's share at each stage, one bar per stage, label above the bar."""
    left, plot, h, y = 6, 420, 14, 6
    body = []
    for s, colour in zip(stages, colours):
        body.append(f'<text x="{left}" y="{y + 11}" fill="{INK}">{escape(s["stage"])} ({escape(s["source"])})</text>')
        y += 16
        w = s["share"] * plot
        body.append(bar(left, y, w, h, colour, f'China, {s["stage"][0].lower() + s["stage"][1:]}: {s["share"]:.0%} ({s["source"]})'))
        body.append(f'<text x="{left + max(w, 1) + 6:.1f}" y="{y + 11}" fill="{INK}" font-weight="600">{s["share"]:.0%}</text>')
        y += h + 12
    return (f'<svg viewBox="0 0 520 {y}" role="img" aria-label="China\'s share at each stage of the copper chain" style="{FONT};font-size:12.5px">'
            + "".join(body) + "</svg>")


def chart_markets(trade):
    """Share of each market's imports, by weight, from the leading world exporter of two products."""
    left, plot, h, step, head = 118, 300, 14, 19, 26
    body, y = [], 4
    for key in ("concentrate", "refined"):
        t = trade[key]
        body.append(f'<text x="4" y="{y + 14}" fill="{INK}" font-weight="600">{escape(t["label"])}: share bought from {escape(t["leader"])}</text>')
        y += head
        for market in MARKETS:
            m = t["markets"][market]
            v = m["from_world_leader"]
            body.append(f'<text x="{left - 8}" y="{y + 11}" fill="{INK}" text-anchor="end">{escape(market)}</text>')
            if m["tonnes"] < SMALL:
                body.append(f'<text x="{left + 6}" y="{y + 11}" fill="{INK}" font-style="italic">under 10,000 t imported</text>')
            elif v is None:
                body.append(f'<text x="{left + 6}" y="{y + 11}" fill="{INK}" font-style="italic">own exporter</text>')
            else:
                w = max(v * plot, 1.0)
                body.append(bar(left, y, w, h, TEAL, f'{market}: {v:.0%} of its {t["label"].lower()} imports came from {t["leader"]}'))
                body.append(f'<text x="{left + w + 6:.1f}" y="{y + 11}" fill="{INK}">{v:.0%}</text>')
            y += step
        y += 10
    return (f'<svg viewBox="0 0 520 {y}" role="img" aria-label="Share of imports from the leading world exporter, by market, 2024" style="{FONT};font-size:12.5px">'
            f'<line x1="{left}" x2="{left}" y1="24" y2="{y - 8}" stroke="{RULE}"/>' + "".join(body) + "</svg>")


LABELS = {"mcs2026": "USGS, copper, 2026 edition", "mcs2025": "USGS, copper, 2025 edition", "myb2022": "USGS Minerals Yearbook 2022, copper",
          "myb2017": "USGS Minerals Yearbook 2017", "myb2012": "USGS Minerals Yearbook 2012", "myb2007": "USGS Minerals Yearbook 2007",
          "myb2003": "USGS Minerals Yearbook 2003", "iea2026": "IEA, Global Critical Minerals Outlook 2026",
          "iea2025": "IEA, Global Critical Minerals Outlook 2025", "icsg_forecast": "ICSG, forecast of 14 October 2026",
          "icsg_monthly": "ICSG, release of 23 November 2026", "req": "Australian Government, Resources and Energy Quarterly, September 2026",
          "wco_ch74": "WCO, HS 2017, Chapter 74", "wco_ch26": "WCO, HS 2017, Chapter 26", "baci": "CEPII BACI V202601"}


def render(inputs, r):
    src, quotes = inputs["sources"], inputs["quotes"]
    mine, hist, trade, mid = r["mine"], r["history"], r["trade_by_weight"], r["midstream"]
    dem, out, sx, defect = r["demand"], r["outlook"], r["electrowon_share_2022"], r["concentrate_tonnage_defect"]
    mp, m25 = inputs["mine_production"], inputs["mcs2025_tables"]
    iea, ic, rq, us = inputs["iea"], inputs["icsg"], inputs["req"], inputs["united_states"]
    year, base = r["trade_year"], r["base_year"]
    s24, s25 = mine["2024"]["share"], mine["2025e"]["share"]

    def q(key):
        return escape(quotes[key]["text"], quote=False)

    order = mine["2024"]["ranked"] + ["Other countries"]
    mine_rows = [row(c, [f'{mp["rows_2024"][c]:,}', f'{mp["rows_2025"][c]:,}', pct(s24[c]), f'{m25["mine_2024_first"][c]:,}']) for c in order]
    mine_rows.append(row("World (rounded)", [f'{mp["world_2024"]:,}', f'{mp["world_2025"]:,}', "100%", f'{m25["mine_world_2024"]:,}']))

    hy = inputs["history"]["years"]
    history_rows = []
    for y in sorted(hist):
        world = hy[y]["world"] if y in hy else mp["world_2024"]
        source = LABELS[hy[y]["source"]] if y in hy else LABELS["mcs2026"]
        history_rows.append(row(y, [pct_cell(hist[y][c]) for c in ("Chile", "Peru", "DR Congo", "China")] + [f"{world / 1000:.1f}", source]))

    def exposure_cell(t, market):
        m = t["markets"][market]
        if m["tonnes"] < SMALL:
            return "under 10,000 t"
        text = "own exporter" if m["from_world_leader"] is None else pct_cell(m["from_world_leader"])
        if m["largest_supplier"] != t["leader"]:
            text += f' ({m["largest_supplier"]} {pct(m["largest_supplier_share"])})'
        return text

    exposure_rows = [row(f'{trade[k]["label"]} ({", ".join(c[:4] + "." + c[4:] for c in trade[k]["codes"])})',
                         [kt(trade[k]["world_tonnes"]), f'{trade[k]["leader"]} {pct(trade[k]["leader_share"])}']
                         + [exposure_cell(trade[k], m) for m in MARKETS]) for k in STAGES]
    code_rows = []
    for k, text in CODES.items():
        t = trade[k]
        codes = ", ".join(c[:4] + "." + c[4:] for c in t["codes"])
        code_rows.append("<tr>" + f'<th scope="row">{codes}</th><td>{escape(t["label"])}</td>'
                         + f'<td class="n">{kt(t["world_tonnes_base_year"])}</td><td class="n">{kt(t["world_tonnes"])}</td>'
                         + f'<td class="n">{escape(t["leader"])} {pct(t["leader_share"])}</td><td>{escape(text)}</td></tr>')
    forecast_rows = [
        ("IEA, Global Critical Minerals Outlook 2026", "Mined supply in the base case against primary requirements, Stated Policies Scenario", "2035",
         "Supply about 25% short (30% in the 2025 edition)"),
        ("IEA, same", "Mined supply in the base case", "2025 to 2040",
         f'{mt(iea["supply_kt"]["mining"]["2025"] * 1000)} Mt to {mt(iea["supply_kt"]["mining"]["2030"] * 1000)} Mt (2030) and {mt(iea["supply_kt"]["mining"]["2040"] * 1000)} Mt (2040)'),
        ("IEA, same", "Refined copper demand, three scenarios", "2025 to 2040",
         f'+{pct(dem["growth_2040"]["cps"])} to +{pct(dem["growth_2040"]["hds"])} ({mt(iea["demand_kt"]["2025"]["total"] * 1000)} Mt in 2025)'),
        ("ICSG, 14 October 2026", "Refined copper balance", "2026 and 2027",
         f'Surplus of {ic["forecast"]["balance_kt"]["2026"]} kt and {ic["forecast"]["balance_kt"]["2027"]} kt'),
        ("ICSG, same", "Mine output growth", "2026 and 2027",
         f'+{pct(ic["forecast"]["mine_growth"]["2026"], 1)} and +{pct(ic["forecast"]["mine_growth"]["2027"], 1)}'),
        ("Australian Government, Resources and Energy Quarterly, September 2026", "Mine output", "2025 to 2031",
         f'{mt(rq["mine_kt"]["2025"] * 1000)} Mt to {mt(rq["mine_kt"]["2031"] * 1000)} Mt'),
        ("Australian Government, same", "Refined output against consumption", "2031",
         f'{mt(rq["refined_kt"]["2031"] * 1000)} Mt against {mt(rq["consumption_kt"]["2031"] * 1000)} Mt'),
    ]
    forecast_rows = ["<tr>" + f'<th scope="row">{escape(a)}</th><td>{escape(b_)}</td><td class="n">{escape(c_)}</td><td>{escape(d)}</td></tr>'
                     for a, b_, c_, d in forecast_rows]

    tr = load(TRADE)
    tyear = tr["years"][-1]
    trade_rows = []
    for code, info in tr["codes"].items():
        item = tr["years_data"][str(tyear)][code]
        top = next(iter(item["exporters"]), None)
        name = {"Dem. Rep. of the Congo": "DR Congo", "USA": "United States"}.get(top["name"], top["name"]) if top else None
        lead = f'{name} · {top["share"]:.0%}' if top else "not available"
        cells = (f'{info["title"]} ({code})', f'USD {item["world_usd"] / 1e6:,.0f} million', lead, inputs["trade_boundaries"][code])
        trade_rows.append(f'<tr data-trade-code="{escape(code)}">' + "".join(f"<td>{escape(c)}</td>" for c in cells) + "</tr>")

    c, b, rf, s, w = (trade[k] for k in ("concentrate", "blister", "refined", "scrap", "wire_rod"))
    cm, rm, sm = c["markets"], rf["markets"], s["markets"]
    d25 = iea["demand_kt"]["2025"]
    add = dem["additions_2040"]
    first = m25["mine_2024_first"]
    values = {
        "title": escape(TITLE), "deck": escape(DECK), "date": inputs["version"], "trade_year": year, "base_year": base,
        "chart_stages": chart_stages(r["china_by_stage"], r["_stage_colours"]), "chart_markets": chart_markets(trade),
        "mine_rows": "\n".join(mine_rows), "history_rows": "\n".join(history_rows), "exposure_rows": "\n".join(exposure_rows),
        "code_rows": "\n".join(code_rows), "forecast_rows": "\n".join(forecast_rows), "trade_rows": "\n".join(trade_rows), "value_year": tyear,
        # mine output
        "world_24": f'{mp["world_2024"] / 1000:.0f}', "cl": pct(s24["Chile"]), "cd": pct(s24["DR Congo"]), "pe": pct(s24["Peru"]),
        "cn": pct(s24["China"]), "us_m": pct(s24["United States"]), "ru_m": pct(s24["Russia"]), "top5_24": pct(mine["top_five_2024"]),
        "top5_25": pct(mine["top_five_2025"]), "top5_00": pct(mine["top_five_2000"]), "cl_25": pct(s25["Chile"]), "cd_25": pct(s25["DR Congo"]),
        "cl_first": f'{first["Chile"] / 1000:.2f}', "cd_first": f'{first["DR Congo"] / 1000:.2f}', "cl_now": f'{mp["rows_2024"]["Chile"] / 1000:.2f}',
        "cd_now": f'{mp["rows_2024"]["DR Congo"] / 1000:.2f}', "cl_first_share": pct(mine["first_estimate_2024"]["share"]["Chile"]),
        "h00_cl": pct(hist["2000"]["Chile"]), "h00_pe": pct(hist["2000"]["Peru"]), "h00_cn": pct(hist["2000"]["China"]),
        "h15_cl": pct(hist["2015"]["Chile"]), "h00_t3": pct(hist["2000"]["top_three_of_2024"]), "h24_t3": pct(hist["2024"]["top_three_of_2024"]),
        "world_00": f'{inputs["history"]["years"]["2000"]["world"] / 1000:.1f}', "old_gap": f'{-(-r["old_series_largest_gap_points"] * 10 // 1) / 10:.1f}',  # rounded up
        # routes
        "sx_world": pct(sx["world"]), "sx_cd": pct(sx["DR Congo"]), "sx_cl": pct(sx["Chile"]), "sx_pe": pct(sx["Peru"]),
        "sx_us": pct(sx["United States"]), "mine_22": f'{inputs["routes_2022"]["mine_world_t"] / 1e6:.1f}',
        "sx_22": f'{inputs["routes_2022"]["mine_sxew_t"] / 1e6:.2f}',
        "cd_ref_x": pct(rf["exporter_shares"]["DR Congo"]), "cd_conc_x": pct(c["exporter_shares"]["DR Congo"], 1),
        "cl_conc_x": pct(c["exporter_shares"]["Chile"]), "cl_ref_x": pct(rf["exporter_shares"]["Chile"]), "pe_conc_x": pct(c["exporter_shares"]["Peru"]),
        "pe_ref_x": pct(rf["exporter_shares"]["Peru"], 1),
        # midstream
        "sm_world": mt(inputs["smelter_2022"]["world"]), "rf_world": mt(inputs["refinery_2022"]["world"]),
        "cn_sm22": pct(mid["smelter_china_2022"]), "cn_rf22": pct(mid["refinery_china_2022"]), "cn_sm00": pct(mid["smelter_china_2000_gross"]),
        "cn_rf00": pct(mid["refinery_china_2000"]), "cn_rf24": pct(mid["refinery_china_2024"]), "cn_rf25": pct(mid["refinery_china_2025"]),
        "cn_rf24_first": pct(mid["refinery_china_2024_first"]), "cn_sm18": pct(mid["smelter_china_2018"]), "cn_rf18": pct(mid["refinery_china_2018"]),
        "jp_sm22": pct(mid["smelter_shares_2022"]["Japan"]), "cl_sm22": pct(mid["smelter_shares_2022"]["Chile"]),
        "ru_sm22": pct(mid["smelter_shares_2022"]["Russia"]), "zm_sm22": pct(mid["smelter_shares_2022"]["Zambia"]),
        "kr_sm22": pct(mid["smelter_shares_2022"]["South Korea"]), "in_sm22": pct(mid["smelter_shares_2022"]["India"]),
        "cd_rf24": pct(inputs["refinery_production"]["rows_2024"]["DR Congo"] / inputs["refinery_production"]["world_2024"]),
        "cl_rf24": pct(inputs["refinery_production"]["rows_2024"]["Chile"] / inputs["refinery_production"]["world_2024"]),
        "jp_rf24": pct(inputs["refinery_production"]["rows_2024"]["Japan"] / inputs["refinery_production"]["world_2024"]),
        "cn_mine_22": f'{inputs["routes_2022"]["mine"]["China"][0] / 1e6:.2f}', "cn_prim_22": f'{inputs["refinery_2022"]["china_primary"] / 1e6:.2f}',
        "cn_ratio": f'{mid["china_primary_refined_over_mine_2022"]:.1f}', "cn_sec22": pct(mid["china_secondary_share_2022"]),
        "iea_cn_ref25": pct(out["iea_refining_china_2025"]), "iea_cn_ref40": pct(out["iea_refining_china_2040"]),
        # concentrate
        "c_world": mt(c["world_tonnes"]), "c_world_base": mt(c["world_tonnes_base_year"]), "cn_c": pct(c["importer_shares"]["China"]),
        "cn_c_base": pct(c["importer_shares_base_year"]["China"]), "jp_c": pct(c["importer_shares"]["Japan"]), "kr_c": pct(c["importer_shares"]["South Korea"]),
        "in_c": pct(c["importer_shares"]["India"]), "cl_c_base": pct(c["exporter_shares_base_year"]["Chile"]),
        "cl_to_cn": pct(c["destinations"]["Chile"]["China"]), "pe_to_cn": pct(c["destinations"]["Peru"]["China"]),
        "cl_to_cn_base": pct(c["destinations_base_year"]["Chile"]["China"]),
        "jp_cl": pct(cm["Japan"]["named"]["Chile"]), "kr_cl": pct(cm["South Korea"]["named"]["Chile"]), "in_cl": pct(cm["India"]["named"]["Chile"]),
        "cn_cl": pct(cm["China"]["named"]["Chile"]), "cn_pe": pct(cm["China"]["named"]["Peru"]), "eu_br": pct(cm["European Union"]["named"]["Brazil"]),
        "eu_pe": pct(cm["European Union"]["named"]["Peru"]), "eu_cl": pct(cm["European Union"]["named"]["Chile"]),
        "us_c_t": f'{cm["United States"]["tonnes"]:,}', "us_c_x": us["concentrate_exports_kt"]["2024"],
        "png_lo": f'{defect["png_tonnes_min"] / 1e6:.0f}', "png_hi": f'{defect["png_tonnes_max"] / 1e6:.0f}',
        "png_uv": f'{defect["png_unit_value_max"]:.0f}', "png_mine": f'{inputs["routes_2022"]["png_mine_t"]:,}',
        # refined
        "r_world": mt(rf["world_tonnes"]), "cath_share": pct(trade["cathode"]["world_tonnes"] / rf["world_tonnes"]),
        "cd_r": pct(rf["leader_share"]), "cl_r": pct(rf["exporter_shares"]["Chile"]), "jp_r": pct(rf["exporter_shares"]["Japan"]),
        "kz_r": pct(rf["exporter_shares"]["Kazakhstan"]), "cl_r_base": pct(rf["exporter_shares_base_year"]["Chile"]),
        "cn_r": pct(rf["importer_shares"]["China"]), "cn_r_base": pct(rf["importer_shares_base_year"]["China"]),
        "us_r_imp": pct(rf["importer_shares"]["United States"]),
        "cd_to_cn": pct(rf["destinations"]["DR Congo"]["China"]), "cd_to_cn_base": pct(rf["destinations_base_year"]["DR Congo"]["China"]),
        "cn_cd": pct(rm["China"]["named"]["DR Congo"]), "us_cl": pct(rm["United States"]["named"]["Chile"]), "us_ca": pct(rm["United States"]["named"]["Canada"]),
        "eu_cl_r": pct(rm["European Union"]["named"]["Chile"]), "eu_cd_r": pct(rm["European Union"]["named"]["DR Congo"]),
        "kr_cl_r": pct(rm["South Korea"]["named"]["Chile"]), "kr_cd_r": pct(rm["South Korea"]["named"]["DR Congo"]), "in_jp_r": pct(rm["India"]["named"]["Japan"]),
        "jp_r_t": f'{rm["Japan"]["tonnes"]:,}',
        "eu_ru_base": pct(rm["European Union"]["named_base_year"]["Russia"]), "eu_ru": pct(rm["European Union"]["named"]["Russia"]),
        "ru_x_base": pct(rf["exporter_shares_base_year"]["Russia"], 1), "ru_x": pct(rf["exporter_shares"]["Russia"], 1),
        "cn_ru_r": pct(rm["China"]["named"]["Russia"]), "cn_ru_r_base": pct(rm["China"]["named_base_year"]["Russia"]),
        "cg_x": pct(rf["exporter_shares"]["Congo"]), "cg_kt": kt(r["congo_brazzaville_refined_exports_t"]),
        "cg_in": pct(rm["India"]["named"]["Congo"]), "cg_eu": pct(rm["European Union"]["named"]["Congo"]),
        "cg_usgs": f'{inputs["refinery_2022"]["congo_brazzaville_t"]:,}',
        # blister and scrap
        "b_world": mt(b["world_tonnes"]), "zm_b": pct(b["leader_share"]), "cl_b": pct(b["exporter_shares"]["Chile"]), "se_b": pct(b["exporter_shares"]["Sweden"]),
        "zm_ch": pct(b["destinations"]["Zambia"]["Switzerland"]), "zm_cn": pct(b["destinations"]["Zambia"]["China"]), "zm_in": pct(b["destinations"]["Zambia"]["India"]),
        "cn_b": pct(b["importer_shares"]["China"]), "ch_b": pct(b["importer_shares"]["Switzerland"]), "in_b": pct(b["importer_shares"]["India"]),
        "s_world": mt(s["world_tonnes"]), "us_s": pct(s["leader_share"]), "s_second": pct(s["top_exporters"][1][1]),
        "s_second_name": s["top_exporters"][1][0], "cn_s": pct(s["importer_shares"]["China"]), "us_s_cn": pct(s["destinations"]["United States"]["China"]),
        "cn_s_us": pct(sm["China"]["named"]["United States"]), "in_s": pct(s["importer_shares"]["India"]),
        "eu_s_us": pct(sm["European Union"]["named"]["United States"]),
        "w_world": mt(w["world_tonnes"]), "de_w": pct(w["leader_share"]), "w_hhi": f'{w["hhi"]:,}', "c_hhi": f'{c["hhi"]:,}',
        "us_w_ca": pct(w["markets"]["United States"]["named"]["Canada"]),
        # forecasts
        "iea_m25": mt(iea["supply_kt"]["mining"]["2025"] * 1000), "iea_m30": mt(iea["supply_kt"]["mining"]["2030"] * 1000),
        "iea_m40": mt(iea["supply_kt"]["mining"]["2040"] * 1000),
        "d25": mt(d25["total"] * 1000), "d40_steps": mt(iea["demand_kt"]["2040_steps"]["total"] * 1000), "g_steps": pct(dem["growth_2040"]["steps"]),
        "g_cps": pct(dem["growth_2040"]["cps"]), "g_hds": pct(dem["growth_2040"]["hds"]),
        "icsg_m26": pct(ic["forecast"]["mine_growth"]["2026"], 1), "icsg_m27": pct(ic["forecast"]["mine_growth"]["2027"], 1),
        "icsg_b25": ic["forecast"]["balance_kt"]["2025"], "icsg_cap": mt(ic["monthly"]["mine_capacity_2025"] * 1000),
        "icsg_m25": mt(ic["monthly"]["mine_2025"] * 1000), "icsg_util": f'{ic["monthly"]["utilisation_2025"]:.1f}%',
        "icsg_sec": pct(out["icsg_secondary_share_2025"]), "icsg_stocks": f'{ic["monthly"]["exchange_stocks_oct_2026_t"]:,}',
        "req_m25": mt(rq["mine_kt"]["2025"] * 1000), "req_m31": mt(rq["mine_kt"]["2031"] * 1000), "req_m30": mt(rq["mine_kt"]["2030"] * 1000),
        "req_vs_iea": pct(out["req_2030_over_iea_2030"]), "req_r31": mt(rq["refined_kt"]["2031"] * 1000), "req_c31": mt(rq["consumption_kt"]["2031"] * 1000),
        "req_cn25": f'{rq["china_capacity_mt"]["2025"]:g}', "req_cn31": f'{rq["china_capacity_mt"]["2031"]:g}',
        # uses
        "net_25": mt(d25["electricity_networks"] * 1000, 2), "net_sh": pct(dem["shares_2025"]["electricity_networks"]),
        "ev_25": mt(d25["electric_vehicles"] * 1000, 2), "ev_sh": pct(dem["shares_2025"]["electric_vehicles"]),
        "pv_25": mt(d25["solar_pv"] * 1000, 2), "pv_sh": pct(dem["shares_2025"]["solar_pv"]),
        "oth_25": mt(d25["other_uses"] * 1000), "oth_sh": pct(dem["shares_2025"]["other_uses"]),
        "add_ev": mt(add["steps"]["electric_vehicles"] * 1000, 2), "add_net": mt(add["steps"]["electricity_networks"] * 1000, 2),
        "add_oth": mt(add["steps"]["other_uses"] * 1000, 2), "add_net_cps": mt(add["cps"]["electricity_networks"] * 1000, 2),
        "add_oth_cps": mt(add["cps"]["other_uses"] * 1000, 2), "add_ev_cps": mt(add["cps"]["electric_vehicles"] * 1000, 2),
        # United States
        "us_nir24": pct(us["net_import_reliance"]["2024"]), "us_nir25": pct(us["net_import_reliance"]["2025"]),
        "us_ri24": f'{us["refined_imports_kt"]["2024"]:,}', "us_ri25": f'{us["refined_imports_kt"]["2025"]:,}',
        "us_mine24": f'{us["mine_kt"]["2024"]:,}', "us_mine25": f'{us["mine_kt"]["2025"]:,}',
        "us_build": pct(us["end_use"]["building construction"]), "us_elec": pct(us["end_use"]["electrical and electronic products"]),
        "us_trans": pct(us["end_use"]["transportation equipment"]), "us_cons": pct(us["end_use"]["consumer and general products"]),
        "us_mach": pct(us["end_use"]["industrial machinery and equipment"]),
        "references": "\n".join(f'    <li><a href="{escape(s_["url"], quote=True)}">{escape(s_["title"])}</a> · {escape(s_["vintage"])}</li>' for s_ in src.values()),
    }
    values.update({"q_" + k: q(k) for k in quotes})
    values.update({"s_" + k: link(src, k, v) for k, v in LABELS.items()})
    return Template(TEMPLATE.read_text(encoding="utf-8")).substitute(values)


def page_checks(page):
    """The page as a reader sees it: no unfilled field, and no sentence that the site-wide check would read as a different
    share for the top miner (country, share, then 'mine' within a few words)."""
    if re.search(r"\$[a-z_]", page):
        raise SystemExit("copper page has an unfilled field: " + re.search(r"\$[a-z_]\w*", page).group(0))
    text = re.sub(r"<(script|style)\b.*?</\1>", " ", page, flags=re.S | re.I)
    text = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", text))
    gap = r"[^.%/→·|]{0,30}?"
    for sent in re.split(r"(?<=[.;!?])\s", text):
        sl = sent.lower()
        if "%" not in sl or not re.search(r"\bmin(e|es|ed|ing)\b", sl) or "copper" not in sl:
            continue
        rx = (r"\b" + TOP_MINER + r"\b" + gap + r"(~|about |around |roughly )?\b(\d{1,3}(?:\.\d+)?)\s?%" + gap
              + r"\b(?:of\s+)?(?:the\s+)?(?:world\S*\s+|global\s+)?(?:\w+\s+)?(?:mine|mining|mined)\b")
        for m in re.finditer(rx, sent):
            if abs(float(m.group(2)) - TOP_MINER_SHARE) > (2.5 if m.group(1) else 0.5):
                raise SystemExit("copper page: a sentence reads as a different top-miner share: " + sent[:200])
    body = re.sub(r"<head>.*?</head>", " ", page, flags=re.S)
    body = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", re.sub(r"<(script|style).*?</>", " ", body, flags=re.S | re.I)))
    for word in ("dominat", "stranglehold", "weaponi", "crisis", "the world's", "—", "–"):
        if word in body.lower():
            raise SystemExit(f"copper page uses a word or dash the house style excludes: {word}")


def build():
    inputs = load(INPUTS)
    results = evaluate(inputs)
    colours = results.pop("_stage_colours")
    page = render(inputs, {**results, "_stage_colours": colours})
    page_checks(page)
    t, m, mid = results["trade_by_weight"], results["mine"], results["midstream"]
    data = {
        "title": "Copper chain", "h1": TITLE, "deck": DECK, "published": True, "version": inputs["version"],
        "chokepoint": {
            "product": "Refined copper", "stage": "Smelting and refining", "mechanism": "capability",
            "physics": ("Concentrate is smelted and refined into cathode; about a fifth of mined copper is instead leached and electrowon at the mine. "
                        f'China made {pct(mid["refinery_china_2024"])} of refined copper in 2024 and in 2022 its primary refinery output was '
                        f'{mid["china_primary_refined_over_mine_2022"]:.1f} times its own mine output; it buys most traded concentrate'),
            "holder": "China (smelting, refining and concentrate imports) · Chile (mining and concentrate exports)",
            "share": (f'{pct(mid["refinery_china_2024"])} of refined copper (2024, USGS); {pct(mid["smelter_china_2022"])} of smelter output (2022, USGS); '
                      f'{pct(t["concentrate"]["importer_shares"]["China"])} of concentrate imports by gross weight ({results["trade_year"]}, BACI); '
                      f'Chile {pct(m["2024"]["share"]["Chile"])} of mine output (2024)'),
            "control": "—", "conf": "estimate",
        },
        "sources": inputs["sources"],
        "inputs": {k: inputs[k] for k in inputs if k not in ("sources", "version", "note")},
        "results": results,
    }
    OUT.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
    ARTICLE.write_text(page, encoding="utf-8", newline="\n")
    print("wrote copper_chain.json and copper-chain.html: Chile %s of mine output (2024); China %s of refined output (2024), %s of concentrate imports"
          % (pct(m["2024"]["share"]["Chile"]), pct(mid["refinery_china_2024"]), pct(t["concentrate"]["importer_shares"]["China"])))


if __name__ == "__main__":
    build()
