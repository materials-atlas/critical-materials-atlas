"""Build the static silver study and its evidence JSON.

Inputs: evidence_inputs.json (source tables and quotations transcribed and checked on 29 Nov 2026), article.html.in,
out/silver_exposure.json (trade by weight and by value and each market's suppliers, written by extract_exposure.py) and
out/silver_trade.json (trade by value, written earlier by extract_baci.py and not rewritten). No network access.
Run from the repository root:
    python silver-chain/record_silver.py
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
EXPOSURE = HERE / "out" / "silver_exposure.json"
TRADE = HERE / "out" / "silver_trade.json"
OUT = HERE / "out" / "silver_chain.json"
ARTICLE = HERE / "silver-chain.html"

TITLE = ("About three-quarters of mined silver came from lead-zinc, copper and gold mines in 2025; "
         "China took 94% of traded silver concentrate")
DECK = ("Mexico produced 24% of mined silver in 2025, by the USGS estimate, and Peru and China about 13% to 14% each. "
        "In 2024 China took 94% of the silver ores and concentrates traded across borders by weight and shipped a fifth of the unwrought silver, "
        "almost all of it to Hong Kong and the United Kingdom. Trade in unwrought silver includes bars bought for investment and is not a measure of industrial supply.")
MARKETS = ("United States", "European Union", "Japan", "South Korea", "India", "China")
STAGES = ("concentrate", "powder", "unwrought")          # rows of the exposure table, in the order of the chain
SMALL = {"concentrate": 1000, "powder": 100, "unwrought": 100, "semi": 100}   # tonnes; a market importing less is shown as such
CODES = {  # what each customs line holds
    "concentrate": "Silver ores and concentrates. Gross weight of the concentrate, not its silver content.",
    "powder": "Silver powder, the form used in conductive pastes, including those for solar cells.",
    "unwrought": "Bars, grain, dore and other unwrought silver, for industry and for investment alike.",
    "semi": "Sheet, strip, wire, tubes and other semi-manufactured silver and silver alloys.",
}
EU_MEMBERS = ("Austria", "Belgium", "Bulgaria", "Croatia", "Cyprus", "Czechia", "Denmark", "Estonia", "Finland", "France", "Germany", "Greece",
              "Hungary", "Ireland", "Italy", "Latvia", "Lithuania", "Luxembourg", "Malta", "Netherlands", "Poland", "Portugal", "Romania",
              "Slovakia", "Slovenia", "Spain", "Sweden")
T_PER_MOZ = 31.1035      # tonnes per million troy ounces
OZ_PER_KG = 32.1507
TOP_MINER, TOP_MINER_SHARE = "Mexico", 24   # USGS 2025 estimate (Mineral Commodity Summaries 2026), the share a site-wide check reads
NAVY, TEAL, AMBER, GREY, INK, RULE = "#15323a", "#0e7c74", "#b7791f", "#aab5ba", "#1a1f24", "#e6e9e8"
FONT = "font-family:Inter,system-ui,Segoe UI,Arial,sans-serif"


def load(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def pct(x, places=0):
    return f"{100 * x:.{places}f}%"


def pct_cell(x):
    """A share in a table cell: one decimal below 1%, so that a small share is not printed as 0% or 1%."""
    if x is None:
        return "none"
    if x == 0:
        return "none"
    if 0 < x < 0.001:
        return "under 0.1%"
    return pct(x, 1) if 0 <= x < 0.01 else pct(x)


def t(x):
    return f"{x:,.0f}"


def kt(x, places=1):
    return f"{x / 1000:,.{places}f}"


def row(label, cells, numeric=True):
    cls = ' class="n"' if numeric else ""
    return (f'<tr><th scope="row">{escape(str(label))}</th>'
            + "".join(f"<td{cls}>{escape(str(c))}</td>" for c in cells) + "</tr>")


def table_shares(rows, world, name, tolerance=0.01):
    """Shares of a published world total. The tolerance allows for the rounding of that total."""
    if abs(sum(rows.values()) / world - 1) > tolerance:
        raise SystemExit(f"silver: the {name} country rows do not add to the published world total")
    ranked = sorted((k for k in rows if k != "Other countries"), key=rows.get, reverse=True)
    return {"world": world, "ranked": ranked, "share": {k: v / world for k, v in rows.items()}}


def evaluate(inputs):
    mp, m25 = inputs["mine_production"], inputs["mcs2025_tables"]
    mine24 = table_shares(mp["rows_2024"], mp["world_2024"], "2024 mine")
    mine25 = table_shares(mp["rows_2025"], mp["world_2025"], "2025 mine")
    mine23 = table_shares(m25["mine_2023"], m25["mine_world_2023"], "2023 mine")
    first24 = table_shares(m25["mine_2024_first"], m25["mine_world_2024"], "2024 first-estimate mine")
    s24, s25 = mine24["share"], mine25["share"]
    mine = {"2024": mine24, "2025e": mine25, "2023": mine23, "first_estimate_2024": first24,
            "top_three_2025": sum(s25[k] for k in mine25["ranked"][:3]), "top_three_2024": sum(s24[k] for k in mine24["ranked"][:3])}

    hist = {}
    for y, rec in inputs["history"]["years"].items():
        hist[y] = {c: rec[c] / rec["world"] for c in ("Mexico", "Peru", "China")} | {"world_t": rec["world"] / 1000, "source": "myb2022"}
    hist["2023"] = {c: mine23["share"][c] for c in ("Mexico", "Peru", "China")} | {"world_t": m25["mine_world_2023"], "source": "mcs2025"}
    hist["2024"] = {c: s24[c] for c in ("Mexico", "Peru", "China")} | {"world_t": mp["world_2024"], "source": "mcs2026"}
    hist["2025e"] = {c: s25[c] for c in ("Mexico", "Peru", "China")} | {"world_t": mp["world_2025"], "source": "mcs2026"}
    mx_range = (min(h["Mexico"] for h in hist.values()), max(h["Mexico"] for h in hist.values()))

    wc = inputs["wss_countries_moz"]
    wss = {y: {c: v * T_PER_MOZ for c, v in wc[y].items()} for y in ("2024", "2025")}
    wss_share = {y: {c: wc[y][c] / wc[y]["total"] for c in wc[y] if c != "total"} for y in ("2024", "2025")}

    sm = inputs["source_metal"]
    m = sm["wss2026_2025_moz"]
    source = {"2025": {"lead_zinc": m["lead_zinc"] / m["total"], "copper": m["copper"] / m["total"], "gold": m["gold"] / m["total"],
                       "primary": 1 - m["non_primary"] / m["total"], "other": (m["non_primary"] - m["lead_zinc"] - m["copper"] - m["gold"]) / m["total"]},
              "2022": {k: v / 100 for k, v in sm["myb2022_2022_percent"].items()}}
    source["byproduct_2025"] = m["non_primary"] / m["total"]
    source["byproduct_2022"] = 1 - source["2022"]["primary"]
    source["tonnes_2025"] = {k: m[k] * T_PER_MOZ for k in m}
    printed = sm["wss2026_2025_percent_as_printed"]
    pie_gap = max(abs(100 * source["2025"][k] - printed[k]) for k in printed)

    b = inputs["wss_balance_moz"]["rows"]
    d25 = {k: v["2025"] for k, v in b.items()}
    demand = {"shares_2025": {k: d25[k] / d25["total_demand"] for k in ("industrial", "photovoltaics", "coin_bar", "jewellery", "silverware", "photography")},
              "industrial_over_mine_2025": d25["industrial"] / d25["mine"],
              "pv_over_mine_2025": d25["photovoltaics"] / d25["mine"],
              "pv_change_2025": b["photovoltaics"]["2025"] / b["photovoltaics"]["2024"] - 1,
              "pv_change_2026f": b["photovoltaics"]["2026F"] / b["photovoltaics"]["2025"] - 1,
              "pv_peak_year": max(("2021", "2022", "2023", "2024", "2025"), key=lambda y: b["photovoltaics"][y]),
              "industrial_share_2022": b["industrial"]["2022"] / b["total_demand"]["2022"],
              "tonnes_2025": {k: v * T_PER_MOZ for k, v in d25.items()}}
    years = ["2017", "2018", "2019", "2020", "2021", "2022", "2023", "2024", "2025"]
    bal = inputs["wss_balance_moz"]["balance_2017_to_2020"] | {y: b["balance"][y] for y in ("2021", "2022", "2023", "2024", "2025")}
    run = 0
    for y in reversed(years):
        if bal[y] < 0:
            run += 1
        else:
            break
    balance = {"consecutive_deficits_to_2025": run, "first_deficit_year": years[-run],
               "deficit_2025_t": -b["balance"]["2025"] * T_PER_MOZ, "deficit_less_etp_2025_t": -b["balance_less_etp"]["2025"] * T_PER_MOZ,
               "deficit_2024_t": -b["balance"]["2024"] * T_PER_MOZ, "etp_2025_t": b["etp"]["2025"] * T_PER_MOZ,
               "recycling_2025_t": b["recycling"]["2025"] * T_PER_MOZ, "deficit_2022_t": -b["balance"]["2022"] * T_PER_MOZ}
    wo = inputs["wss_other"]
    balance["etp_holdings_over_mine_2025"] = wo["etp_holdings_end_2025_t"] / (b["mine"]["2025"] * T_PER_MOZ)

    exposure = load(EXPOSURE)
    yrs = [str(y) for y in exposure["years"]]
    year, base = yrs[-1], yrs[0]
    trade = {}
    for key in exposure["products"]:
        now, then = exposure["by_year"][year][key], exposure["by_year"][base][key]
        rec = {"label": exposure["products"][key]["label"], "codes": exposure["products"][key]["codes"],
               "tonnes_left_out": now["tonnes_left_out_below_floor"], "flows_without_weight": now["flows_without_weight"]}
        for meas in ("by_weight", "by_value"):
            n, o = now[meas], then[meas]
            leader = n["world_leader"]
            markets = {}
            for market in MARKETS:
                r_, ro = n["markets"][market], o["markets"][market]
                own = market == leader or (market == "European Union" and leader in EU_MEMBERS)
                markets[market] = {"total": r_["total"], "total_base_year": ro["total"],
                                   "from_world_leader": None if own else r_["share_from_world_leader"],
                                   "largest_supplier": r_["top"][0]["name"] if r_["top"] else None,
                                   "largest_supplier_share": r_["top"][0]["share"] if r_["top"] else None,
                                   "suppliers": [(s["name"], s["share"]) for s in r_["top"]], "named": r_["named"], "named_base_year": ro["named"]}
            rec[meas] = {"world": n["world"]["total"], "world_base_year": o["world"]["total"], "hhi": n["world"]["hhi"],
                         "leader": leader, "leader_share": n["world"]["top"][0]["share"],
                         "leader_base_year": o["world_leader"], "leader_share_base_year": o["world"]["top"][0]["share"],
                         "top_exporters": [(s["name"], s["share"]) for s in n["world"]["top"]],
                         "top_importers": [(s["name"], s["share"]) for s in n["importers"]["top"]],
                         "exporter_shares": n["world"]["named"], "exporter_shares_base_year": o["world"]["named"],
                         "importer_shares": n["importers"]["named"], "importer_shares_base_year": o["importers"]["named"],
                         "destinations": {e: dict((s["name"], s["share"]) for s in dd["top"]) for e, dd in n["destinations"].items()},
                         "markets": markets}
        trade[key] = rec
    series = exposure["series"]
    china_conc = {y: (series[y]["concentrate"]["china_import_share_tonnes"], series[y]["concentrate"]["china_import_share_value"],
                      series[y]["concentrate"]["world_tonnes"]) for y in sorted(series)}
    low = series[year]["unwrought"]
    big = low["largest_flows_below_floor"][0]
    defect = {"tonnes": low["tonnes_below_floor"], "raw_world_tonnes": low["world_tonnes"], "largest": big,
              "price_usd_per_kg": exposure["price_usd_per_troy_ounce"][year] * OZ_PER_KG,
              "largest_share_of_left_out": big["tonnes"] / low["tonnes_below_floor"]}

    c, p, u = trade["concentrate"]["by_weight"], trade["powder"]["by_weight"], trade["unwrought"]["by_weight"]
    cv, uv = trade["concentrate"]["by_value"], trade["unwrought"]["by_value"]
    others = ("United States", "European Union", "Japan", "India")
    china_unwrought_to_markets = max(u["markets"][mk]["named"]["China"] for mk in others)

    stages = [
        ("Mine output, 2025 estimate (USGS)", s25["China"], NAVY),
        ("Mine output, 2025 (Silver Institute)", wss_share["2025"]["China"], NAVY),
        (f"Imports of silver concentrate by gross weight, {year} (BACI)", c["importer_shares"]["China"], TEAL),
        (f"Imports of silver concentrate by value, {year} (BACI)", cv["importer_shares"]["China"], TEAL),
        (f"Exports of unwrought silver by weight, {year} (BACI)", u["exporter_shares"]["China"], TEAL),
        (f"Imports of silver powder by weight, {year} (BACI)", p["importer_shares"]["China"], TEAL),
    ]
    us = inputs["united_states"]
    q = inputs["myb2022_world"]

    checks = [
        (mine25["ranked"][0] == TOP_MINER and round(100 * s25[TOP_MINER]) == TOP_MINER_SHARE, "Mexico's 2025 share of mine output is no longer 24%"),
        (mine25["ranked"][:3] == ["Mexico", "Peru", "China"] and mine24["ranked"][:3] == ["Mexico", "Peru", "China"],
         "Mexico, Peru and China are no longer the three largest producers of 2024 and 2025"),
        (round(100 * s25["Peru"]) == 14 and round(100 * s25["China"]) == 13 and round(100 * s24["Mexico"]) == 23, "the 2024 and 2025 mine shares have changed"),
        (round(100 * mine["top_three_2025"]) == 51, "the top three no longer hold about half of 2025 output"),
        (first24["ranked"][1] == "China" and m25["mine_2024_first"]["Mexico"] - mp["rows_2024"]["Mexico"] == 520, "the 2024 revision no longer reads as stated"),
        (round(100 * mx_range[0]) == 22 and round(100 * mx_range[1]) == 25, "Mexico's share range for 2018 to 2025 has changed"),
        (wss["2025"]["Mexico"] < mp["rows_2025"]["Mexico"] - 500 and round(100 * wss_share["2025"]["Mexico"]) == 20,
         "the Silver Institute and USGS figures for Mexico no longer differ as stated"),
        (abs(wc["2025"]["total"] * T_PER_MOZ - wc["total_2025_tonnes_as_printed"]) < 2, "the ounce conversion no longer reproduces the survey's tonnes"),
        (round(100 * source["byproduct_2025"]) == 74 and round(100 * source["byproduct_2022"]) == 72, "the by-product shares are no longer 74% and 72%"),
        (pie_gap < 0.15, "the source-metal shares no longer reproduce the survey's printed percentages"),
        (source["2025"]["lead_zinc"] > source["2025"]["copper"] > source["2025"]["primary"] > source["2025"]["gold"]
         and source["2025"]["copper"] > source["2022"]["copper"], "the order of the source metals has changed"),
        (round(100 * demand["shares_2025"]["industrial"]) == 58 and round(100 * demand["shares_2025"]["photovoltaics"]) == 17,
         "industry's or solar's share of 2025 demand has changed"),
        (demand["industrial_over_mine_2025"] < 1 and round(100 * demand["industrial_over_mine_2025"]) == 78, "industrial demand is no longer 78% of mine output"),
        (round(100 * demand["pv_change_2025"]) == -6 and demand["pv_peak_year"] == "2024" and demand["pv_change_2026f"] < -0.15, "the solar demand path has changed"),
        (round(100 * demand["industrial_share_2022"]) == 46 and round(100 * q["industrial_share_2022"]) == 45, "the 2022 industrial shares no longer read 46% and 45%"),
        (b["photovoltaics"]["2022"] * T_PER_MOZ < q["pv_2022_t"] - 500, "the 2022 solar figure is no longer revised down between editions"),
        (run == 5 and balance["first_deficit_year"] == "2021", "the run of deficits is no longer five years from 2021"),
        (b["balance_less_etp"]["2025"] < 7 * b["balance"]["2025"], "the 2025 deficit counting exchange-traded products is no longer more than seven times the other"),
        (1.5 < balance["etp_holdings_over_mine_2025"] < 1.6, "ETP holdings are no longer about one and a half years of mine output"),
        (abs(us["world_consumption_t"]["2025"] - d25["total_demand"] * T_PER_MOZ) > 300, "the USGS and survey demand totals now agree"),
        (c["leader"] == "Peru" and round(100 * c["leader_share"]) == 43 and round(100 * c["exporter_shares"]["Mexico"]) == 18
         and cv["leader"] == "Mexico", "the concentrate exporters no longer read as stated"),
        (round(100 * c["importer_shares"]["China"]) == 94 and round(100 * c["importer_shares_base_year"]["China"]) == 71
         and round(100 * cv["importer_shares"]["China"]) == 77 and round(100 * cv["importer_shares_base_year"]["China"]) == 38,
         "China's share of concentrate imports is no longer 94% (71% in 2018) by weight and 77% (38%) by value"),
        (all(china_conc[y][0] < china_conc[z][0] for y, z in (("2018", "2020"), ("2020", "2023"), ("2023", "2024"))), "China's concentrate share no longer rises"),
        (min(c["destinations"][e]["China"] for e in ("Peru", "Mexico", "Bolivia")) > 0.9, "Peru, Mexico or Bolivia no longer send over 90% to China"),
        (c["markets"]["United States"]["total"] < SMALL["concentrate"] and c["markets"]["India"]["total"] < SMALL["concentrate"]
         and c["markets"]["South Korea"]["largest_supplier"] == "Mexico" and c["markets"]["European Union"]["largest_supplier"] == "Mexico",
         "the concentrate suppliers of the six markets have changed"),
        (u["leader"] == "China" and uv["leader"] == "China" and round(100 * u["leader_share"]) == 20 and round(100 * uv["leader_share"]) == 20,
         "China is no longer the leading exporter of unwrought silver with 20%"),
        (u["destinations"]["China"]["Hong Kong"] + u["destinations"]["China"]["United Kingdom"] > 0.9, "China's unwrought silver no longer goes mostly to Hong Kong and the UK"),
        (china_unwrought_to_markets < 0.02, "a large market now buys unwrought silver from China"),
        (u["markets"]["United States"]["largest_supplier"] == "Mexico" and u["markets"]["European Union"]["largest_supplier"] == "Switzerland"
         and u["markets"]["Japan"]["largest_supplier"] == "South Korea" and u["markets"]["India"]["largest_supplier"] == "United Arab Emirates"
         and u["markets"]["South Korea"]["total"] < SMALL["unwrought"], "the unwrought silver suppliers of the six markets have changed"),
        (abs(u["markets"]["United States"]["named"]["Mexico"] - us["import_sources_2021_24"]["Mexico"]) < 0.05,
         "BACI and USGS no longer agree within 5 points on US imports from Mexico"),
        (big["exporter"] == "Russia" and big["importer"] == "Armenia" and big["usd_per_kg"] < 0.1 * defect["price_usd_per_kg"]
         and u["world"] > mp["world_2024"], "the unwrought silver tonnage defect or the comparison with mine output no longer reads as stated"),
        (p["leader"] == "Japan" and round(100 * p["leader_share"]) == 62 and round(100 * p["importer_shares"]["China"]) == 47
         and p["markets"]["China"]["largest_supplier"] == "Japan", "the silver powder trade no longer reads as stated"),
        (0.2 < cv["world"] / defect["price_usd_per_kg"] / mp["world_2024"] < 0.3, "the value bound on concentrate is no longer about a quarter of mine output"),
        (round(100 * us["net_import_reliance"]["2025"]) == 77 and round(100 * us["net_import_reliance"]["2024"]) == 68, "US net import reliance has changed"),
    ]
    for ok, message in checks:
        if not ok:
            raise SystemExit("silver page text no longer matches the data: " + message)
    return {"trade_year": int(year), "base_year": int(base), "mine": mine, "history": hist, "mexico_share_range_2018_2025": mx_range,
            "silver_institute_tonnes": wss, "silver_institute_shares": wss_share, "source_metal": source, "source_metal_largest_gap_points": pie_gap,
            "demand": demand, "balance": balance, "trade": trade, "china_concentrate_share_by_year": china_conc,
            "unwrought_tonnage_defect": defect, "china_share_of_four_markets_unwrought_max": china_unwrought_to_markets,
            "china_by_stage": [{"stage": a, "share": v} for a, v, _ in stages], "_stage_colours": [col for *_, col in stages]}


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
        body.append(f'<text x="{left}" y="{y + 11}" fill="{INK}">{escape(s["stage"])}</text>')
        y += 16
        w = s["share"] * plot
        body.append(bar(left, y, w, h, colour, f'China, {s["stage"][0].lower() + s["stage"][1:]}: {s["share"]:.0%}'))
        body.append(f'<text x="{left + max(w, 1) + 6:.1f}" y="{y + 11}" fill="{INK}" font-weight="600">{s["share"]:.0%}</text>')
        y += h + 12
    return (f'<svg viewBox="0 0 520 {y}" role="img" aria-label="China\'s share at each stage of the silver chain" style="{FONT};font-size:12.5px">'
            + "".join(body) + "</svg>")


SOURCE_LABELS = (("lead_zinc", "Lead-zinc mines"), ("copper", "Copper mines"), ("gold", "Gold mines"), ("primary", "Silver mines"), ("other", "Other"))


def chart_source(source):
    """Share of mine output by the main metal of the mine, 2022 and 2025, two bars per group."""
    left, plot, h, step = 118, 330, 13, 34
    body, y = [], 24
    body.append(f'<rect x="{left}" y="4" width="10" height="10" fill="{GREY}"/><text x="{left + 14}" y="13" fill="{INK}">2022</text>'
                f'<rect x="{left + 60}" y="4" width="10" height="10" fill="{NAVY}"/><text x="{left + 74}" y="13" fill="{INK}">2025</text>')
    for key, label in SOURCE_LABELS:
        body.append(f'<text x="{left - 8}" y="{y + 17}" fill="{INK}" text-anchor="end">{escape(label)}</text>')
        for i, (yr, col) in enumerate((("2022", GREY), ("2025", NAVY))):
            v = source[yr][key]
            yy = y + i * (h + 2)
            w = v * plot / 0.35
            body.append(bar(left, yy, w, h, col, f'{label}, {yr}: {v:.1%} of mine output'))
            body.append(f'<text x="{left + max(w, 1) + 6:.1f}" y="{yy + 11}" fill="{INK}">{v:.1%}</text>')
        y += step
    return (f'<svg viewBox="0 0 520 {y}" role="img" aria-label="Mine output of silver by the main metal of the mine, 2022 and 2025" style="{FONT};font-size:12.5px">'
            f'<line x1="{left}" x2="{left}" y1="22" y2="{y - 6}" stroke="{RULE}"/>' + "".join(body) + "</svg>")


LABELS = {"mcs2026": "USGS, silver, 2026 edition", "mcs2025": "USGS, silver, 2025 edition", "myb2022": "USGS Minerals Yearbook 2022, silver",
          "wss2026": "Silver Institute, World Silver Survey 2026", "si_about": "Silver Institute, About", "iea2026": "IEA, Global Critical Minerals Outlook 2026",
          "wco_ch71": "WCO, HS 2017, Chapter 71", "wco_ch26": "WCO, HS 2017, Chapter 26", "baci": "CEPII BACI V202601"}
HIST_SOURCE = {"myb2022": "USGS Minerals Yearbook 2022", "mcs2025": "USGS, 2025 edition", "mcs2026": "USGS, 2026 edition"}


def render(inputs, r):
    src, quotes = inputs["sources"], inputs["quotes"]
    mine, hist, trade, src_m, dem, bal = r["mine"], r["history"], r["trade"], r["source_metal"], r["demand"], r["balance"]
    mp, m25, us, wo, iea = inputs["mine_production"], inputs["mcs2025_tables"], inputs["united_states"], inputs["wss_other"], inputs["iea"]
    q22, b = inputs["myb2022_world"], inputs["wss_balance_moz"]["rows"]
    year, base = r["trade_year"], r["base_year"]
    s24, s25 = mine["2024"]["share"], mine["2025e"]["share"]
    wss, wsh = r["silver_institute_tonnes"], r["silver_institute_shares"]

    def qt(key):
        return escape(quotes[key]["text"], quote=False)

    order = mine["2025e"]["ranked"] + ["Other countries"]
    first = m25["mine_2024_first"]
    mine_rows = [row(c, [t(mp["rows_2024"][c]), t(mp["rows_2025"][c]), pct(s25[c]), t(first[c]),
                         f'{wss["2025"][c]:,.0f}' if c in wss["2025"] else "not listed"]) for c in order]
    mine_rows.append(row("World (rounded)", [t(mp["world_2024"]), t(mp["world_2025"]), "100%", t(m25["mine_world_2024"]), f'{wss["2025"]["total"]:,.0f}']))

    history_rows = [row(y.replace("e", " (estimate)"), [pct(hist[y][c]) for c in ("Mexico", "Peru", "China")]
                        + [f'{hist[y]["world_t"] / 1000:.1f}', HIST_SOURCE[hist[y]["source"]]]) for y in sorted(hist)]

    def exposure_cell(key, market):
        tr = trade[key]["by_weight"]
        m = tr["markets"][market]
        if m["total"] < SMALL[key]:
            return f'under {SMALL[key]:,} t'
        text = "own exporter" if m["from_world_leader"] is None else pct_cell(m["from_world_leader"])
        if m["largest_supplier"] != tr["leader"]:
            text += f' ({m["largest_supplier"]} {pct(m["largest_supplier_share"])})'
        return text

    exposure_rows = [row(f'{trade[k]["label"]} ({", ".join(c[:4] + "." + c[4:] for c in trade[k]["codes"])})',
                         [t(trade[k]["by_weight"]["world"]), f'{trade[k]["by_weight"]["leader"]} {pct(trade[k]["by_weight"]["leader_share"])}']
                         + [exposure_cell(k, m) for m in MARKETS]) for k in STAGES]
    code_rows = []
    for k, text in CODES.items():
        w_, v_ = trade[k]["by_weight"], trade[k]["by_value"]
        codes = ", ".join(c[:4] + "." + c[4:] for c in trade[k]["codes"])
        code_rows.append("<tr>" + f'<th scope="row">{codes}</th><td>{escape(trade[k]["label"])}</td>'
                         + f'<td class="n">{t(w_["world_base_year"])}</td><td class="n">{t(w_["world"])}</td>'
                         + f'<td class="n">{escape(w_["leader"])} {pct(w_["leader_share"])}</td>'
                         + f'<td class="n">{escape(v_["leader"])} {pct(v_["leader_share"])}</td><td>{escape(text)}</td></tr>')
    cc = r["china_concentrate_share_by_year"]
    conc_rows = [row(y, [kt(cc[y][2], 0), pct(cc[y][0]), pct(cc[y][1])]) for y in sorted(cc)]

    bal_rows = []
    for y in ("2021", "2022", "2023", "2024", "2025", "2026F"):
        bal_rows.append(row(y.replace("F", " (forecast)"), [t(b["mine"][y] * T_PER_MOZ), t(b["recycling"][y] * T_PER_MOZ), t(b["total_demand"][y] * T_PER_MOZ),
                                                             t(b["photovoltaics"][y] * T_PER_MOZ), t(b["balance"][y] * T_PER_MOZ), t(b["etp"][y] * T_PER_MOZ),
                                                             t(b["balance_less_etp"][y] * T_PER_MOZ)]))

    tr = load(TRADE)
    tyear = tr["years"][-1]
    trade_rows = []
    for code, info in tr["codes"].items():
        item = tr["years_data"][str(tyear)][code]
        top = next(iter(item["exporters"]), None)
        lead = f'{top["name"]} · {top["share"]:.0%}' if top else "not available"
        cells = (f'{info["title"]} ({code})', f'USD {item["world_usd"] / 1e6:,.0f} million', lead, inputs["trade_boundaries"][code])
        trade_rows.append(f'<tr data-trade-code="{escape(code)}">' + "".join(f"<td>{escape(c)}</td>" for c in cells) + "</tr>")

    c, cv = trade["concentrate"]["by_weight"], trade["concentrate"]["by_value"]
    u, uv = trade["unwrought"]["by_weight"], trade["unwrought"]["by_value"]
    p, pv = trade["powder"]["by_weight"], trade["powder"]["by_value"]
    cm, um, pm = c["markets"], u["markets"], p["markets"]
    dt, ds = dem["tonnes_2025"], dem["shares_2025"]
    sm, st = src_m["2025"], src_m["tonnes_2025"]
    defect = r["unwrought_tonnage_defect"]
    values = {
        "title": escape(TITLE), "deck": escape(DECK), "date": inputs["version"], "trade_year": year, "base_year": base,
        "chart_stages": chart_stages(r["china_by_stage"], r["_stage_colours"]), "chart_source": chart_source(src_m),
        "mine_rows": "\n".join(mine_rows), "history_rows": "\n".join(history_rows), "exposure_rows": "\n".join(exposure_rows),
        "code_rows": "\n".join(code_rows), "conc_rows": "\n".join(conc_rows), "bal_rows": "\n".join(bal_rows),
        "trade_rows": "\n".join(trade_rows), "value_year": tyear,
        # mine output
        "w24": kt(mp["world_2024"]), "w25": kt(mp["world_2025"]), "mx_25": pct(s25["Mexico"]), "pe_25": pct(s25["Peru"]), "cn_25": pct(s25["China"]),
        "mx_24": pct(s24["Mexico"]), "pe_24": pct(s24["Peru"]), "cn_24": pct(s24["China"]), "bo_25": pct(s25["Bolivia"]), "cl_25": pct(s25["Chile"]),
        "pl_25": pct(s25["Poland"]), "ru_25": pct(s25["Russia"]), "us_25": pct(s25["United States"]),
        "top3_25": pct(mine["top_three_2025"]), "mx_first": t(first["Mexico"]), "mx_now": t(mp["rows_2024"]["Mexico"]),
        "pe_first": t(first["Peru"]), "pe_now": t(mp["rows_2024"]["Peru"]), "cn_first": t(first["China"]), "cn_now": t(mp["rows_2024"]["China"]),
        "kz_first": t(first["Kazakhstan"]), "kz_now": t(mp["rows_2024"]["Kazakhstan"]),
        "mx_first_sh": pct(mine["first_estimate_2024"]["share"]["Mexico"]),
        "wss_w25": kt(wss["2025"]["total"]), "wss_mx": t(wss["2025"]["Mexico"]), "wss_pe": t(wss["2025"]["Peru"]), "wss_cn": t(wss["2025"]["China"]),
        "wss_mx_sh": pct(wsh["2025"]["Mexico"]), "wss_pe_sh": pct(wsh["2025"]["Peru"]), "wss_cn_sh": pct(wsh["2025"]["China"]),
        "mx25_t": t(mp["rows_2025"]["Mexico"]), "pe25_t": t(mp["rows_2025"]["Peru"]), "cn25_t": t(mp["rows_2025"]["China"]),
        "mx_min": pct(r["mexico_share_range_2018_2025"][0]), "mx_max": pct(r["mexico_share_range_2018_2025"][1]),
        "pe_18": pct(hist["2018"]["Peru"]), "pe_20": pct(hist["2020"]["Peru"]), "n_countries": inputs["history"]["countries_2022"],
        # source metal
        "byp_25": pct(src_m["byproduct_2025"]), "byp_22": pct(src_m["byproduct_2022"]),
        "lz_25": pct(sm["lead_zinc"], 1), "cu_25": pct(sm["copper"], 1), "au_25": pct(sm["gold"], 1), "pr_25": pct(sm["primary"], 1),
        "lz_22": pct(src_m["2022"]["lead_zinc"], 1), "cu_22": pct(src_m["2022"]["copper"], 1), "au_22": pct(src_m["2022"]["gold"], 1),
        "pr_22": pct(src_m["2022"]["primary"], 1),
        "lz_t": t(st["lead_zinc"]), "cu_t": t(st["copper"]), "au_t": t(st["gold"]), "np_t": t(st["non_primary"]),
        "us_prim_22": pct(us["myb2022_primary_ore_share"]),
        # concentrate
        "c_world": f'{c["world"] / 1e6:.2f}', "c_world_base": f'{c["world_base_year"] / 1e6:.2f}', "pe_c": pct(c["exporter_shares"]["Peru"]),
        "mx_c": pct(c["exporter_shares"]["Mexico"]), "bo_c": pct(c["exporter_shares"]["Bolivia"]), "mx_cv": pct(cv["exporter_shares"]["Mexico"]),
        "pe_cv": pct(cv["exporter_shares"]["Peru"]), "bo_cv": pct(cv["exporter_shares"]["Bolivia"]),
        "cn_c": pct(c["importer_shares"]["China"]), "cn_c_base": pct(c["importer_shares_base_year"]["China"]),
        "cn_cv": pct(cv["importer_shares"]["China"]), "cn_cv_base": pct(cv["importer_shares_base_year"]["China"]),
        "kr_c": pct(c["importer_shares"]["South Korea"]), "kr_cv": pct(cv["importer_shares"]["South Korea"]),
        "pe_to_cn": pct(c["destinations"]["Peru"]["China"]), "mx_to_cn": pct(c["destinations"]["Mexico"]["China"]),
        "bo_to_cn": pct(c["destinations"]["Bolivia"]["China"]),
        "eu_c_t": t(cm["European Union"]["total"]), "kr_c_t": t(cm["South Korea"]["total"]), "jp_c_t": t(cm["Japan"]["total"]),
        "eu_c_mx": pct(cm["European Union"]["named"]["Mexico"]), "kr_c_mx": pct(cm["South Korea"]["named"]["Mexico"]),
        "kr_c_pe": pct(cm["South Korea"]["named"]["Peru"]), "jp_c_ar": pct(cm["Japan"]["named"]["Argentina"]),
        "cn_c_pe": pct(cm["China"]["named"]["Peru"]), "cn_c_mx": pct(cm["China"]["named"]["Mexico"]),
        "c_usd_bn": f'{cv["world"] / 1e6:.1f}', "c_ub_t": f'{round(cv["world"] * 1000 / defect["price_usd_per_kg"] / 1000, -2):,.0f}',
        "cn_bx_t": t(wo["china_bullion_exports_2025_t"]), "hk_im_t": t(wo["hong_kong_imports_2025_t"]),
        # unwrought
        "u_raw": kt(defect["raw_world_tonnes"]), "u_out": t(defect["tonnes"]), "ru_am": t(defect["largest"]["tonnes"]),
        "ru_am_uv": f'{defect["largest"]["usd_per_kg"]:.0f}', "price_kg": f'{defect["price_usd_per_kg"]:.0f}',
        "u_world": kt(u["world"]), "u_world_base": kt(u["world_base_year"]),
        "cn_u": pct(u["leader_share"]), "cn_uv": pct(uv["leader_share"]), "mx_u": pct(u["exporter_shares"]["Mexico"]),
        "ae_u": pct(u["exporter_shares"]["United Arab Emirates"]), "kr_u": pct(u["exporter_shares"]["South Korea"]),
        "gb_u": pct(u["exporter_shares"]["United Kingdom"]), "ch_u": pct(u["exporter_shares"]["Switzerland"]),
        "mx_u_base": pct(u["exporter_shares_base_year"]["Mexico"]), "cn_u_base": pct(u["exporter_shares_base_year"]["China"]),
        "us_ui": pct(u["importer_shares"]["United States"]), "hk_ui": pct(u["importer_shares"]["Hong Kong"]),
        "gb_ui": pct(u["importer_shares"]["United Kingdom"]), "in_ui": pct(u["importer_shares"]["India"]),
        "in_ui_base": pct(u["importer_shares_base_year"]["India"]),
        "cn_u_hk": pct(u["destinations"]["China"]["Hong Kong"]), "cn_u_uk": pct(u["destinations"]["China"]["United Kingdom"]),
        "max_cn_mkt": pct(r["china_share_of_four_markets_unwrought_max"], 1),
        "us_u_mx": pct(um["United States"]["named"]["Mexico"]), "us_u_ca": pct(um["United States"]["named"]["Canada"]),
        "eu_u_ch": pct(um["European Union"]["named"]["Switzerland"]), "jp_u_kr": pct(um["Japan"]["named"]["South Korea"]),
        "jp_u_mx": pct(um["Japan"]["named"]["Mexico"]), "in_u_ae": pct(um["India"]["named"]["United Arab Emirates"]),
        "in_u_gb": pct(um["India"]["named"]["United Kingdom"]), "ae_to_in": pct(u["destinations"]["United Arab Emirates"]["India"]),
        "mx_to_us": pct(u["destinations"]["Mexico"]["United States"]), "kr_u_t": t(um["South Korea"]["total"]), "cn_u_t": t(um["China"]["total"]),
        "us_src_mx": pct(us["import_sources_2021_24"]["Mexico"]), "us_src_ca": pct(us["import_sources_2021_24"]["Canada"]),
        "in_25_t": t(wo["india_imports_2025_t"]), "in_25_uk": pct(wo["india_from_uk"]), "in_25_hk": pct(wo["india_from_hong_kong"]),
        "etp_t": t(wo["etp_holdings_end_2025_t"]), "etp_lon_t": t(wo["etp_london_t"]), "etp_ratio": f'{bal["etp_holdings_over_mine_2025"]:.1f}',
        "us_q1_t": t(wo["us_imports_q1_2025_t"]), "uk_x_t": t(wo["uk_exports_2025_t"]),
        "comex_24": t(us["comex_stocks_t"]["2024"]), "comex_25": t(us["comex_stocks_t"]["2025"]),
        # powder
        "p_world": t(p["world"]), "jp_p": pct(p["leader_share"]), "jp_pv": pct(pv["leader_share"]), "us_p": pct(p["exporter_shares"]["United States"]),
        "us_pv": pct(pv["exporter_shares"]["United States"]), "cn_p": pct(p["importer_shares"]["China"]),
        "cn_p_base": pct(p["importer_shares_base_year"]["China"]), "cn_p_jp": pct(pm["China"]["named"]["Japan"]),
        "kr_p_jp": pct(pm["South Korea"]["named"]["Japan"]), "eu_p_jp": pct(pm["European Union"]["named"]["Japan"]),
        "cn_px": pct(p["exporter_shares"]["China"]),
        # demand
        "td_t": t(dt["total_demand"]), "ind_t": t(dt["industrial"]), "ind_sh": pct(ds["industrial"]), "pv_t": t(dt["photovoltaics"]),
        "pv_sh": pct(ds["photovoltaics"]), "cb_sh": pct(ds["coin_bar"]), "jw_sh": pct(ds["jewellery"]), "sw_sh": pct(ds["silverware"]),
        "ind_mine": pct(dem["industrial_over_mine_2025"]), "pv_mine": pct(dem["pv_over_mine_2025"]), "mine_t": t(dt["mine"]),
        "pv_chg": pct(-dem["pv_change_2025"]), "pv_chg26": pct(-dem["pv_change_2026f"]), "pv_24_t": t(b["photovoltaics"]["2024"] * T_PER_MOZ),
        "pv_22_t": t(b["photovoltaics"]["2022"] * T_PER_MOZ), "pv_22_myb": t(q22["pv_2022_t"]), "ind22": pct(dem["industrial_share_2022"]),
        "ind22_myb": pct(q22["industrial_share_2022"]), "usgs_cons25": t(us["world_consumption_t"]["2025"]),
        "usgs_cons24": t(us["world_consumption_t"]["2024"]), "wss_cons24": t(b["total_demand"]["2024"] * T_PER_MOZ),
        "iea_mg20": iea["pv_intensity_mg_per_w"]["2020"], "iea_mg24": iea["pv_intensity_mg_per_w"]["2024"],
        "cost_start": wo["pv_cell_cost_share_start_2025"], "cost_later": wo["pv_cell_cost_share_later_2025"],
        # balance
        "def25_t": t(bal["deficit_2025_t"]), "def24_t": t(bal["deficit_2024_t"]), "def22_t": t(bal["deficit_2022_t"]),
        "def_etp_t": t(bal["deficit_less_etp_2025_t"]), "etp25_t": t(bal["etp_2025_t"]), "rec25_t": t(bal["recycling_2025_t"]),
        "n_def": {5: "five"}.get(bal["consecutive_deficits_to_2025"], str(bal["consecutive_deficits_to_2025"])), "first_def": bal["first_deficit_year"],
        # United States
        "us_nir24": pct(us["net_import_reliance"]["2024"]), "us_nir25": pct(us["net_import_reliance"]["2025"]),
        "us_imp24": t(us["imports_t"]["2024"]), "us_imp25": t(us["imports_t"]["2025"]), "us_mine25": t(us["mine_t"]["2025"]),
        "us_ac24": t(us["apparent_consumption_t"]["2024"]), "us_ac25": t(us["apparent_consumption_t"]["2025"]),
        "us_rec25": t(us["recycled_t_2025"]), "us_rec_sh": pct(us["recycled_share_2025"]),
        "us_ee": pct(us["end_use_2025"]["electrical and electronics"]), "us_oth": pct(us["end_use_2025"]["other industrial uses and photography"]),
        "us_bar": pct(us["end_use_2025"]["net physical investment (bars)"]), "us_pvuse": pct(us["end_use_2025"]["photovoltaics"]),
        "us_coin": pct(us["end_use_2025"]["coins and medals"]), "us_jw": pct(us["end_use_2025"]["jewelry and silverware"]),
        "us_braz": pct(us["end_use_2025"]["brazing and solder"]), "us_price25": f'{us["price_usd_oz"]["2025"]:g}', "us_price24": f'{us["price_usd_oz"]["2024"]:g}',
        "references": "\n".join(f'    <li><a href="{escape(s_["url"], quote=True)}">{escape(s_["title"])}</a> · {escape(s_["vintage"])}</li>' for s_ in src.values()),
    }
    values.update({"q_" + k: qt(k) for k in quotes})
    values.update({"s_" + k: link(src, k, v) for k, v in LABELS.items()})
    return Template(TEMPLATE.read_text(encoding="utf-8")).substitute(values)


def page_checks(page):
    """The page as a reader sees it: no unfilled field, no excluded word or dash, and no sentence that a site-wide check would read
    as a share for the top miner (a country, then a share, then 'mine' within a few words) unless it is Mexico's 24% of 2025."""
    if re.search(r"\$[a-z_]", page):
        raise SystemExit("silver page has an unfilled field: " + re.search(r"\$[a-z_]\w*", page).group(0))
    text = re.sub(r"<(script|style)\b.*?</\1>", " ", page, flags=re.S | re.I)
    text = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", text))
    gap = r"[^.%/→·|]{0,30}?"
    country = (r"(Mexico|Peru|China|Bolivia|Chile|Poland|Russia|Australia|Argentina|Kazakhstan|India|Canada|Sweden|United States|the US|US|"
               r"Japan|South Korea|United Kingdom|Switzerland|Hong Kong|Germany|Turkey|Armenia|DR Congo|Congo|Zambia|Indonesia)")
    for sent in re.split(r"(?<=[.;!?])\s", text):
        sl = sent.lower()
        if "%" not in sl or not re.search(r"\bmin(e|es|ed|ing)\b", sl):
            continue
        rx = (r"\b" + country + r"\b" + gap + r"(~|about |around |roughly )?\b(\d{1,3}(?:\.\d+)?)\s?%" + gap
              + r"\b(?:of\s+)?(?:the\s+)?(?:world\S*\s+|global\s+)?(?:\w+\s+)?(?:mine|mining|mined)\b")
        for m in re.finditer(rx, sent):
            if m.group(1) != TOP_MINER or abs(float(m.group(3)) - TOP_MINER_SHARE) > (2.5 if m.group(2) else 0.5):
                raise SystemExit("silver page: a sentence reads as a top-miner share: " + sent[:220])
    body = re.sub(r"<head>.*?</head>", " ", page, flags=re.S)
    body = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", re.sub(r"<(script|style).*?</\1>", " ", body, flags=re.S | re.I)))
    for word in ("dominat", "stranglehold", "weaponi", "crisis", "the world's", "—", "–"):
        if word in body.lower():
            raise SystemExit(f"silver page uses a word or dash the house style excludes: {word}")
    head = re.search(r"<head>.*?</head>", page, flags=re.S).group(0)
    if "the world's" in head.lower():
        raise SystemExit("silver page head uses 'the world's'")


def build():
    inputs = load(INPUTS)
    results = evaluate(inputs)
    colours = results.pop("_stage_colours")
    page = render(inputs, {**results, "_stage_colours": colours})
    page_checks(page)
    tr, m, src_m = results["trade"], results["mine"], results["source_metal"]
    c = tr["concentrate"]["by_weight"]
    data = {
        "title": "Silver chain", "h1": TITLE, "deck": DECK, "published": True, "version": inputs["version"],
        "chokepoint": {
            "product": "Solar paste · contacts", "stage": "Mine (by-product)", "mechanism": "byproduct",
            "physics": (f'About three-quarters of mined silver ({pct(src_m["byproduct_2025"])} in 2025, Metals Focus for the Silver Institute, an industry association) '
                        f'is recovered at lead-zinc, copper and gold mines, so most output follows the mining of those metals; mines worked for silver gave '
                        f'{pct(src_m["2025"]["primary"])}. China takes most of the silver concentrate traded across borders, by gross weight'),
            "holder": "Mexico (mining) · China (imports of silver concentrate) · Peru (mining and concentrate exports)",
            "share": (f'Mexico {pct(m["2025e"]["share"]["Mexico"])} of mine output (2025 estimate, USGS); '
                      f'China {pct(c["importer_shares"]["China"])} of silver concentrate imports by gross weight ({results["trade_year"]}, BACI); '
                      f'by-product sources {pct(src_m["byproduct_2025"])} of mine output (2025, Silver Institute)'),
            "control": "—", "conf": "estimate",
        },
        "related": [{"href": "../solar-chain/solar-chain", "label": "Solar-PV chain"}, {"href": "../copper-chain/copper-chain", "label": "Copper chain"},
                    {"href": "../germanium-chain/germanium-chain", "label": "Germanium chain"}],
        "sources": inputs["sources"],
        "inputs": {k: inputs[k] for k in inputs if k not in ("sources", "version", "note")},
        "results": results,
    }
    OUT.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
    ARTICLE.write_text(page, encoding="utf-8", newline="\n")
    print("wrote silver_chain.json and silver-chain.html: Mexico %s of mine output (2025e); by-product %s (2025); China %s of concentrate imports (%d)"
          % (pct(m["2025e"]["share"]["Mexico"]), pct(src_m["byproduct_2025"]), pct(c["importer_shares"]["China"]), results["trade_year"]))


if __name__ == "__main__":
    build()
