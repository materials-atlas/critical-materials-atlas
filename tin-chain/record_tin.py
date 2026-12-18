"""Build the static tin study and its evidence JSON.

Inputs: evidence_inputs.json (source tables and quotations transcribed and checked on 29 Nov 2026), article.html.in,
out/tin_exposure.json (trade by weight and each market's suppliers, written by extract_exposure.py),
out/tin_trade.json (trade by value, written earlier by extract_baci.py and not rewritten) and, through europe_section.py,
the EU tables in data/ (Eurostat Comext and PRODCOM, transcribed figures, sourcing links; added 16 Dec 2026).
No network access.
Run from the repository root:
    python tin-chain/record_tin.py
"""
from __future__ import annotations

from html import escape
import json
from pathlib import Path
import re
from string import Template
import sys

HERE = Path(__file__).resolve().parent
INPUTS = HERE / "evidence_inputs.json"
TEMPLATE = HERE / "article.html.in"
EXPOSURE = HERE / "out" / "tin_exposure.json"
TRADE = HERE / "out" / "tin_trade.json"
OUT = HERE / "out" / "tin_chain.json"
ARTICLE = HERE / "tin-chain.html"

TITLE = "China smelted 49% of tin in 2023 and imports most of its ore from Myanmar, a flow world trade data leave out"
DECK = ("China mined 24% of tin in 2024 but made 49% of smelter output in 2023, 2.5 times its own mine output. Myanmar supplied 99% of "
        "the ore China imported in 2018 and 48% in 2024, by gross weight; USGS estimates Myanmar's output from industry counts of that "
        "trade: 54,600 t in 2018 and an estimated 12,000 t in 2025, after the Wa State suspension that began in August 2023. Indonesia "
        "shipped 26% of the refined tin traded in 2024, and about half of tin is used in solder.")
MARKETS = ("United States", "European Union", "Japan", "South Korea", "India", "China")
STAGES = ("unalloyed", "alloys")    # concentrate is left out of the market table: BACI lacks most of China's imports
CODES = {
    "concentrate": "Cassiterite ore concentrated at the mine. Gross weight of concentrate, not tin content; almost none of China's reported imports from Myanmar.",
    "unalloyed": "Refined tin metal, not alloyed: ingots and other unwrought forms. The country recorded is the smelter's.",
    "alloys": "Unwrought tin alloys, including tin-lead and other alloy ingots.",
}
EU_MEMBERS = ("Austria", "Belgium", "Bulgaria", "Croatia", "Cyprus", "Czechia", "Denmark", "Estonia", "Finland", "France", "Germany", "Greece",
              "Hungary", "Ireland", "Italy", "Latvia", "Lithuania", "Luxembourg", "Malta", "Netherlands", "Poland", "Portugal", "Romania",
              "Slovakia", "Slovenia", "Spain", "Sweden")
SMALL = 2000           # a market importing less than this many tonnes of a form is shown as such, without shares
TOP_MINER, TOP_MINER_SHARE = "China", 24   # the top miner in the current USGS year (2024, USGS 2026 edition)
COUNTRY_WORDS = ("China", "Indonesia", "Myanmar", "Burma", "Peru", "Brazil", "DR Congo", "Congo", "Bolivia", "Australia", "Malaysia",
                 "Thailand", "Rwanda", "Nigeria", "Vietnam", "Laos", "Russia", "United States", "Japan", "India", "South Korea", "Singapore",
                 "Belgium", "Spain")
NAVY, TEAL, AMBER, GREY, INK, RULE = "#15323a", "#0e7c74", "#b7791f", "#aab5ba", "#1a1f24", "#e6e9e8"
FONT = "font-family:Inter,system-ui,Segoe UI,Arial,sans-serif"


def load(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def pct(x, places=0):
    return f"{100 * x:.{places}f}%"


def pct_cell(x):
    """A share in a table cell: one decimal below 1%, so that a small share is not printed as 0% or 1%."""
    if x is None:
        return "not available"
    if 0 < x < 0.001:
        return "under 0.1%"
    return pct(x, 1) if 0 < x < 0.01 else pct(x)


def kt(x):
    return f"{x / 1000:,.0f}"


def t(x):
    return f"{x:,.0f}"


def row(label, cells, numeric=True):
    cls = ' class="n"' if numeric else ""
    return (f'<tr><th scope="row">{escape(str(label))}</th>'
            + "".join(f"<td{cls}>{escape(str(c))}</td>" for c in cells) + "</tr>")


def table_shares(rows, world, name, tolerance=0.01):
    """Shares of a published world total. The tolerance allows for the rounding of that total."""
    if abs(sum(rows.values()) / world - 1) > tolerance:
        raise SystemExit(f"tin: the {name} country rows do not add to the published world total")
    ranked = sorted((k for k in rows if k != "Other countries"), key=rows.get, reverse=True)
    return {"world": world, "ranked": ranked, "share": {k: v / world for k, v in rows.items()}}


def evaluate(inputs):
    mp, m25 = inputs["mine_production"], inputs["mcs2025_tables"]
    mine24 = table_shares(mp["rows_2024"], mp["world_2024"], "2024 mine")
    mine25 = table_shares(mp["rows_2025"], mp["world_2025"], "2025 mine")
    first24 = table_shares(m25["rows_2024_first"], m25["world_2024_first"], "2024 first-estimate mine", tolerance=0.02)
    s24, s25 = mine24["share"], mine25["share"]
    mine = {"2024": mine24, "2025e": mine25, "first_estimate_2024": first24,
            "top_five_2024": sum(s24[k] for k in mine24["ranked"][:5]), "top_five_2025": sum(s25[k] for k in mine25["ranked"][:5]),
            "drc_rwanda_2024": (mp["rows_2024"]["DR Congo"] + mp["rows_2024"]["Rwanda"]) / mp["world_2024"]}

    hist = {y: {c: rec[c] / rec["world"] for c in rec if c not in ("source", "world")} for y, rec in inputs["history"]["years"].items()}
    hist["2024"] = {c: s24[c] for c in ("China", "Indonesia", "Peru", "Myanmar", "Bolivia", "Brazil", "DR Congo")}
    sm = inputs["smelter"]
    smelt = {y: {c: rec[c] / rec["world"] for c in rec if c not in ("source", "world")} for y, rec in sm["years"].items()}
    sm23 = table_shares(sm["rows_2023"], sm["world_2023"], "2023 smelter", tolerance=0.01)
    midstream = {"china_smelter_over_mine_2023": sm["rows_2023"]["China"] / inputs["history"]["years"]["2023"]["China"],
                 "malaysia_smelter_over_mine_2023": sm["rows_2023"]["Malaysia"] / sm["mine_2023_malaysia"],
                 "indonesia_smelter_over_mine_2023": sm["rows_2023"]["Indonesia"] / inputs["history"]["years"]["2023"]["Indonesia"],
                 "secondary_share_2023": sm["secondary_2023"] / sm["world_2023"],
                 "ita_china_refined_2024": inputs["ita_refined_2024"]["china_t"] / inputs["ita_refined_2024"]["world_t"]}

    ct = inputs["comtrade_china_2609"]
    myan = inputs["myanmar"]
    china_reported = {y: {"world_t": ct["world_t"][y], "myanmar_t": ct["myanmar_t"][y], "myanmar_share": ct["myanmar_t"][y] / ct["world_t"][y]}
                      for y in ct["world_t"]}
    exposure = load(EXPOSURE)
    series = exposure["series"]
    for y in china_reported:
        if y in series:
            china_reported[y]["baci_myanmar_t"] = series[y]["concentrate"]["myanmar_to_china_tonnes"]
            china_reported[y]["baci_china_t"] = series[y]["concentrate"]["china_import_tonnes"]
            china_reported[y]["baci_world_t"] = series[y]["concentrate"]["world_tonnes"]
        if y in myan["usgs_mine_t"]:
            china_reported[y]["usgs_over_gross"] = myan["usgs_mine_t"][y] / ct["myanmar_t"][y]
    myanmar = {"china_reported": china_reported,
               "share_2024_of_world_mine": s24["Myanmar"],
               "fall_2018_2025": 1 - myan["usgs_mine_t"]["2025"] / myan["usgs_mine_t"]["2018"],
               "china_reported_fall_2023_2024": 1 - ct["myanmar_t"]["2024"] / ct["myanmar_t"]["2023"],
               "first_vs_revised_2024": (m25["rows_2024_first"]["Myanmar"], mp["rows_2024"]["Myanmar"])}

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
                               "named": rec["named"], "named_base_year": old_rec["named"]}
        trade[key] = {"label": exposure["products"][key]["label"], "codes": exposure["products"][key]["codes"],
                      "world_tonnes": now["world"]["tonnes"], "world_tonnes_base_year": then["world"]["tonnes"],
                      "leader": leader, "leader_share": now["world"]["top"][0]["share"],
                      "leader_base_year": then["world_leader"], "leader_share_base_year": then["world"]["top"][0]["share"],
                      "top_exporters": [(x["name"], x["share"]) for x in now["world"]["top"]],
                      "top_importers": [(x["name"], x["share"]) for x in now["importers"]["top"]],
                      "exporter_shares": now["world"]["named"], "exporter_shares_base_year": then["world"]["named"],
                      "importer_shares": now["importers"]["named"], "importer_shares_base_year": then["importers"]["named"],
                      "destinations": {e: dict((x["name"], x["share"]) for x in d["top"]) for e, d in now["destinations"].items()},
                      "markets": markets}
    indonesia_share = {y: series[y]["unalloyed"]["indonesia_export_share"] for y in sorted(series)}
    trade["indonesia_export_share_unalloyed"] = indonesia_share
    trade["indonesia_2023"] = exposure["by_year"]["2023"]["unalloyed"]["world"]["named"]["Indonesia"]

    stages = [
        ("Mine output, 2024 (USGS)", s24["China"], s24["Indonesia"]),
        ("Smelter output, 2023 (USGS)", sm23["share"]["China"], sm23["share"]["Indonesia"]),
        ("Exports of refined tin by weight, 2024 (BACI, 8001.10)", trade["unalloyed"]["exporter_shares"]["China"], trade["unalloyed"]["exporter_shares"]["Indonesia"]),
        ("Imports of refined tin by weight, 2024 (BACI, 8001.10)", trade["unalloyed"]["importer_shares"]["China"], trade["unalloyed"]["importer_shares"]["Indonesia"]),
    ]

    u, c, a = trade["unalloyed"], trade["concentrate"], trade["alloys"]
    um = u["markets"]
    us, uses = inputs["united_states"], inputs["uses"]
    checks = [
        (mine24["ranked"][0] == TOP_MINER and round(100 * s24["China"]) == TOP_MINER_SHARE, "China's 2024 share of mine output is no longer 24%"),
        (mine24["ranked"][:5] == ["China", "Indonesia", "Peru", "Brazil", "DR Congo"] and round(100 * mine["top_five_2024"]) == 72,
         "the five largest producers of 2024 or their 72% have changed"),
        (round(100 * s24["Indonesia"]) == 19 and round(100 * s24["Peru"]) == 11 and round(100 * s24["Myanmar"]) == 7, "the 2024 mine shares have changed"),
        (mine25["ranked"][:2] == ["China", "Indonesia"] and round(100 * mine["top_five_2025"]) == 76, "the 2025 estimates have changed"),
        (round(100 * mine["drc_rwanda_2024"]) == 10, "the DR Congo and Rwanda share of 2024 output is no longer 10%"),
        (round(100 * hist["2000"]["China"]) == 36 and round(100 * hist["2000"]["Peru"]) == 26 and hist["2000"]["Myanmar"] < 0.001,
         "the 2000 mine shares have changed"),
        (round(100 * hist["2010"]["China"]) == 45 and hist["2024"]["China"] < hist["2010"]["China"], "the 2010 mine share has changed"),
        (round(100 * smelt["2000"]["China"]) == 39 and round(100 * smelt["2023"]["China"]) == 49 and smelt["2023"]["China"] > smelt["2010"]["China"],
         "China's smelter shares no longer read 39% (2000) and 49% (2023)"),
        (round(100 * sm23["share"]["China"]) == 49 and round(100 * sm23["share"]["Indonesia"]) == 19 and sm23["ranked"][:2] == ["China", "Indonesia"],
         "the 2023 smelter shares have changed"),
        (round(midstream["china_smelter_over_mine_2023"], 1) == 2.5, "China's smelter output is no longer 2.5 times its mine output"),
        (round(100 * midstream["ita_china_refined_2024"]) == 52, "the ITA China refined share is no longer 52%"),
        (round(100 * china_reported["2018"]["myanmar_share"]) == 99 and round(100 * china_reported["2023"]["myanmar_share"]) == 73
         and round(100 * china_reported["2024"]["myanmar_share"]) == 48, "Myanmar's share of China's reported ore imports has changed"),
        (all(china_reported[y]["baci_myanmar_t"] < 0.02 * china_reported[y]["myanmar_t"] for y in ("2018", "2019", "2020", "2021", "2022", "2023", "2024")),
         "BACI now carries the Myanmar to China concentrate flow; the page says it does not"),
        (all(inputs["comtrade_china_2609"]["myanmar_reported_exports_to_china_t"][y] == china_reported[y]["baci_myanmar_t"] for y in ("2018", "2022", "2023", "2024")),
         "BACI's Myanmar to China figure no longer equals Myanmar's own export report"),
        (china_reported["2024"]["baci_world_t"] < china_reported["2024"]["world_t"], "BACI world concentrate trade is no longer smaller than China's reported imports"),
        (myan["usgs_mine_t"]["2017"] == 47000 and myan["usgs_2017_country_chapter_t"] == myan["ita_tin_in_china_imports_t"]["2017"] == 67500,
         "the two USGS figures for Myanmar in 2017 have changed"),
        (abs(myan["usgs_mine_t"]["2022"] - myan["ita_2022_from_mine_t"]) <= 1000, "the USGS and ITA figures for Myanmar in 2022 are no longer within 1,000 t"),
        (myanmar["first_vs_revised_2024"] == (34000, 20000) and myan["usgs_mine_t"]["2025"] < myan["usgs_mine_t"]["2024"], "the Myanmar revision or 2025 estimate has changed"),
        (round(100 * myanmar["fall_2018_2025"]) == 78, "the fall in Myanmar's estimated output since 2018 is no longer 78%"),
        (u["leader"] == "Indonesia" and round(100 * u["leader_share"]) == 26 and round(100 * trade["indonesia_2023"]) == 37
         and round(100 * u["leader_share_base_year"]) == 41, "Indonesia's export shares of refined tin no longer read 41%, 37% and 26%"),
        (round(100 * u["exporter_shares"]["Peru"]) == 15 and round(100 * u["exporter_shares"]["Bolivia"]) == 11, "Peru's or Bolivia's export share has changed"),
        (round(100 * um["India"]["from_world_leader"]) == 76 and round(100 * um["China"]["from_world_leader"]) == 64
         and round(100 * um["South Korea"]["from_world_leader"]) == 40, "India's, China's or South Korea's reliance on Indonesia has changed"),
        (um["United States"]["largest_supplier"] == "Peru" and um["European Union"]["largest_supplier"] == "Bolivia" and um["Japan"]["largest_supplier"] == "Peru"
         and um["United States"]["from_world_leader"] < 0.1, "the largest suppliers of the US, EU or Japan have changed"),
        (um["Japan"]["named_base_year"]["Indonesia"] > 0.5 > um["Japan"]["named"]["Indonesia"], "Japan's share from Indonesia no longer fell below half"),
        (abs(um["United States"]["named"]["Peru"] - us["refined_import_sources_2021_24"]["Peru"]) > 0.15, "BACI and USGS on US imports from Peru now agree; the page says they differ"),
        (c["leader"] == "DR Congo" and round(100 * c["importer_shares"]["China"]) == 72 and all(c["markets"][m]["tonnes"] < SMALL for m in MARKETS if m != "China"),
         "the recorded concentrate trade no longer reads as the page states"),
        (a["leader"] == "Spain" and a["leader_share"] < 0.25, "the alloy exporters have changed"),
        (uses["ita_via_usgs_2022"]["solder"] == 0.50 and uses["ita_2023"]["solder"] == 0.51 and us["end_use_2025"]["solder"] == 0.11, "the solder shares were changed"),
        (round(100 * us["net_import_reliance"]["2025"]) == 77, "US net import reliance has changed"),
        (abs(uses["china_2022"]["refined_consumption_t"] / inputs["smelter"]["china_2022"] - 1) < 0.05, "China's 2022 use is no longer about equal to its smelter output"),
    ]
    for ok, message in checks:
        if not ok:
            raise SystemExit("tin page text no longer matches the data: " + message)
    return {"trade_year": int(year), "base_year": int(base), "mine": mine, "history_mine": hist, "history_smelter": smelt, "smelter_2023": sm23,
            "midstream": midstream, "myanmar": myanmar, "trade_by_weight": trade,
            "china_and_indonesia_by_stage": [{"stage": s, "china": cn, "indonesia": idn} for s, cn, idn in stages]}


def link(sources, key, label=None):
    s = sources[key]
    return f'<a href="{escape(s["url"], quote=True)}">{escape(label or s["title"])}</a>.'


def bar(x, y, w, h, fill, title):
    w = max(w, 1.0)
    r = min(3, w / 2)
    d = f"M{x} {y}h{w - r:.1f}a{r} {r} 0 0 1 {r} {r}v{h - 2 * r:.1f}a{r} {r} 0 0 1 -{r} {r}h-{w - r:.1f}z"
    return f'<path d="{d}" fill="{fill}"><title>{escape(title)}</title></path>'


def chart_stages(stages):
    """China (navy) and Indonesia (teal) at each stage, two bars per stage, label above."""
    left, plot, h, y = 6, 400, 12, 6
    body = []
    for s in stages:
        body.append(f'<text x="{left}" y="{y + 11}" fill="{INK}">{escape(s["stage"])}</text>')
        y += 16
        for name, v, colour in (("China", s["china"], NAVY), ("Indonesia", s["indonesia"], TEAL)):
            w = v * plot
            body.append(bar(left, y, w, h, colour, f'{name}, {s["stage"]}: {v:.0%}'))
            body.append(f'<text x="{left + max(w, 1) + 6:.1f}" y="{y + 10}" fill="{INK}">{name} {v:.0%}</text>')
            y += h + 4
        y += 10
    return (f'<svg viewBox="0 0 520 {y}" role="img" aria-label="China and Indonesia at each stage of the tin chain" style="{FONT};font-size:12.5px">'
            + "".join(body) + "</svg>")


def chart_myanmar(usgs, sources):
    """USGS estimates of Myanmar's tin output, tonnes of tin."""
    years = [y for y in sorted(usgs) if int(y) >= 2015]
    left, plot, h, step = 50, 380, 14, 20
    top = max(usgs[y] for y in years)
    body, y = [], 6
    for yr in years:
        v = usgs[yr]
        w = v / top * plot
        colour = AMBER if int(yr) >= 2024 else NAVY
        body.append(f'<text x="{left - 8}" y="{y + 11}" fill="{INK}" text-anchor="end">{yr}{"e" if yr == "2025" else ""}</text>')
        body.append(bar(left, y, w, h, colour, f'Myanmar, {yr}: {v:,} t of tin (USGS, {sources[yr]})'))
        body.append(f'<text x="{left + w + 6:.1f}" y="{y + 11}" fill="{INK}">{v:,}</text>')
        y += step
    return (f'<svg viewBox="0 0 520 {y + 4}" role="img" aria-label="USGS estimates of Myanmar tin output, 2015 to 2025" style="{FONT};font-size:12.5px">'
            f'<line x1="{left}" x2="{left}" y1="2" y2="{y}" stroke="{RULE}"/>' + "".join(body) + "</svg>")


def chart_markets(trade, base, year):
    """Share of each market's refined tin imports, by weight, from Indonesia: base year (grey) and last year (teal)."""
    left, plot, h, step = 118, 300, 11, 30
    u = trade["unalloyed"]
    body, y = [f'<text x="4" y="14" fill="{INK}" font-weight="600">Share of refined tin imports (8001.10) from Indonesia, {base} and {year}</text>'], 26
    for market in MARKETS:
        m = u["markets"][market]
        body.append(f'<text x="{left - 8}" y="{y + 15}" fill="{INK}" text-anchor="end">{escape(market)}</text>')
        for v, colour, yr in ((m["named_base_year"]["Indonesia"], GREY, base), (m["named"]["Indonesia"], TEAL, year)):
            w = max(v * plot, 1.0)
            body.append(bar(left, y, w, h, colour, f'{market}, {yr}: {v:.0%} of its refined tin imports came from Indonesia'))
            body.append(f'<text x="{left + w + 6:.1f}" y="{y + 10}" fill="{INK}">{v:.0%} ({yr})</text>')
            y += h + 2
        y += step - 2 * (h + 2)
    return (f'<svg viewBox="0 0 520 {y}" role="img" aria-label="Share of refined tin imports from Indonesia, by market" style="{FONT};font-size:12.5px">'
            f'<line x1="{left}" x2="{left}" y1="24" y2="{y - 6}" stroke="{RULE}"/>' + "".join(body) + "</svg>")


LABELS = {"mcs2026": "USGS, tin, 2026 edition", "mcs2025": "USGS, tin, 2025 edition", "mcs2024": "USGS, tin, 2024 edition",
          "myb2023": "USGS Minerals Yearbook 2023, tin tables", "myb2022": "USGS Minerals Yearbook 2022, tin", "myb2017": "USGS Minerals Yearbook 2017, tin",
          "myb2012": "USGS Minerals Yearbook 2012, tin", "myb2003": "USGS Minerals Yearbook 2003, tin",
          "burma2024": "USGS, The Mineral Industry of Burma, 2024", "burma2020": "USGS, The Mineral Industry of Burma, 2020-21",
          "burma2019": "USGS, The Mineral Industry of Burma, 2019",
          "indonesia2024": "USGS, The Mineral Industry of Indonesia, 2024", "indonesia2022": "USGS, The Mineral Industry of Indonesia, 2022",
          "kmk2025": "Indonesian Ministry of Finance, Decision 6/KM.4/2025", "ec_cmr": "European Commission, conflict minerals regulation explained",
          "comtrade": "UN Comtrade, China's reported imports", "baci": "CEPII BACI V202601",
          "ita_2018_02": "ITA, 2 February 2018", "ita_2023_04": "ITA, 17 April 2023", "ita_2023_08": "ITA, 3 August 2023", "ita_2024_01": "ITA, 3 January 2024",
          "ita_2024_02": "ITA, 28 February 2024", "ita_2025_02": "ITA, 27 February 2025", "ita_2025_03": "ITA, 25 March 2025", "ita_2025_07": "ITA, 17 July 2025",
          "ita_2026_03": "ITA, 3 March 2026", "ita_use_2024": "ITA, tin use survey, 30 October 2024", "ita_prod_2025": "ITA, 13 March 2025",
          "ita_id_2022": "ITA, 20 May 2022", "ita_id_2024": "ITA, 25 July 2024", "ita_id_2025": "ITA, 7 October 2025"}


def render(inputs, r, extra=None, extra_refs=""):
    src, quotes = inputs["sources"], inputs["quotes"]
    mine, hm, hs, trade, mid, my = r["mine"], r["history_mine"], r["history_smelter"], r["trade_by_weight"], r["midstream"], r["myanmar"]
    mp, m25, myan, sm = inputs["mine_production"], inputs["mcs2025_tables"], inputs["myanmar"], inputs["smelter"]
    us, uses, ita24 = inputs["united_states"], inputs["uses"], inputs["ita_refined_2024"]
    year, base = r["trade_year"], r["base_year"]
    s24, s25 = mine["2024"]["share"], mine["2025e"]["share"]
    sm23 = r["smelter_2023"]["share"]

    def q(key):
        return escape(quotes[key]["text"], quote=False)

    order = mine["2024"]["ranked"] + ["Other countries"]
    est = set(mp["estimated_2024"])
    mine_rows = [row(c, [("e " if c in est else "") + f'{mp["rows_2024"][c]:,}', f'{mp["rows_2025"][c]:,}', pct_cell(s24[c]),
                         f'{m25["rows_2024_first"][c]:,}']) for c in order]
    mine_rows.append(row("World (rounded)", [f'{mp["world_2024"]:,}', f'{mp["world_2025"]:,}', "100%", f'{m25["world_2024_first"]:,}']))

    hy, sy = inputs["history"]["years"], sm["years"]
    history_rows = []
    for y in ("2000", "2010", "2019", "2023", "2024"):
        world = hy[y]["world"] if y in hy else mp["world_2024"]
        source = LABELS[hy[y]["source"]] if y in hy else LABELS["mcs2026"]
        smelt = pct_cell(hs[y]["China"]) if y in hs else "not published"
        history_rows.append(row(y, [pct_cell(hm[y][c]) for c in ("China", "Indonesia", "Peru", "Myanmar")] + [f"{world / 1000:.0f}", smelt, source]))

    cr = my["china_reported"]
    myanmar_rows = []
    for y in sorted(cr):
        if y == "2016":      # China reported no net weight for 2016; Comtrade's estimated quantity is not used
            continue
        rec = cr[y]
        usgs = myan["usgs_mine_t"].get(y)
        myanmar_rows.append(row(y, [t(rec["myanmar_t"]), pct_cell(rec["myanmar_share"]), t(rec["baci_myanmar_t"]),
                                    f"{usgs:,}" if usgs else "", pct_cell(rec.get("usgs_over_gross")) if usgs else ""]))

    def exposure_cell(tr, market):
        m = tr["markets"][market]
        if m["tonnes"] < SMALL:
            return "under 2,000 t"
        text = "own exporter" if m["from_world_leader"] is None else pct_cell(m["from_world_leader"])
        if m["largest_supplier"] != tr["leader"]:
            text += f' ({m["largest_supplier"]} {pct(m["largest_supplier_share"])})'
        return text

    exposure_rows = [row(f'{trade[k]["label"]} ({", ".join(c[:4] + "." + c[4:] for c in trade[k]["codes"])})',
                         [kt(trade[k]["world_tonnes"]), f'{trade[k]["leader"]} {pct(trade[k]["leader_share"])}']
                         + [exposure_cell(trade[k], m) for m in MARKETS]) for k in STAGES]
    code_rows = []
    for k, text in CODES.items():
        tr = trade[k]
        codes = ", ".join(c[:4] + "." + c[4:] for c in tr["codes"])
        code_rows.append("<tr>" + f'<th scope="row">{codes}</th><td>{escape(tr["label"])}</td>'
                         + f'<td class="n">{kt(tr["world_tonnes_base_year"])}</td><td class="n">{kt(tr["world_tonnes"])}</td>'
                         + f'<td class="n">{escape(tr["leader"])} {pct(tr["leader_share"])}</td><td>{escape(text)}</td></tr>')

    tv = load(TRADE)
    tyear = tv["years"][-1]
    trade_rows = []
    for code, info in tv["codes"].items():
        item = tv["years_data"][str(tyear)][code]
        top = next(iter(item["exporters"]), None)
        name = {"Dem. Rep. of the Congo": "DR Congo", "USA": "United States", "Bolivia (Plurinational State of)": "Bolivia"}.get(top["name"], top["name"]) if top else None
        lead = f'{name} · {top["share"]:.0%}' if top else "not available"
        cells = (f'{info["title"]} ({code})', f'USD {item["world_usd"] / 1e6:,.0f} million', lead, inputs["trade_boundaries"][code])
        trade_rows.append(f'<tr data-trade-code="{escape(code)}">' + "".join(f"<td>{escape(c)}</td>" for c in cells) + "</tr>")

    u, c, a = trade["unalloyed"], trade["concentrate"], trade["alloys"]
    um = u["markets"]
    ct = inputs["comtrade_china_2609"]
    idx = trade["indonesia_export_share_unalloyed"]
    values = {
        "title": escape(TITLE), "deck": escape(DECK), "date": inputs["version"], "trade_year": year, "base_year": base,
        "chart_stages": chart_stages(r["china_and_indonesia_by_stage"]), "chart_myanmar": chart_myanmar(myan["usgs_mine_t"], {k: LABELS[v] for k, v in myan["usgs_mine_sources"].items()}),
        "chart_markets": chart_markets(trade, base, year),
        "mine_rows": "\n".join(mine_rows), "history_rows": "\n".join(history_rows), "myanmar_rows": "\n".join(myanmar_rows),
        "exposure_rows": "\n".join(exposure_rows), "code_rows": "\n".join(code_rows), "trade_rows": "\n".join(trade_rows), "value_year": tyear,
        # mine output
        "world_24": f'{mp["world_2024"]:,}', "world_25": f'{mp["world_2025"]:,}', "cn": pct(s24["China"]), "id": pct(s24["Indonesia"]),
        "pe": pct(s24["Peru"]), "br": pct(s24["Brazil"]), "cd": pct(s24["DR Congo"]), "bo": pct(s24["Bolivia"]), "mm": pct(s24["Myanmar"]),
        "top5_24": pct(mine["top_five_2024"]), "top5_25": pct(mine["top_five_2025"]), "cn_25": pct(s25["China"]), "id_25": pct(s25["Indonesia"]),
        "mm_25": pct(s25["Myanmar"]), "bo_25": pct(s25["Bolivia"]), "drc_rw": pct(mine["drc_rwanda_2024"]),
        "mm_first": f'{m25["rows_2024_first"]["Myanmar"]:,}', "mm_now": f'{mp["rows_2024"]["Myanmar"]:,}',
        "ng_first": f'{m25["rows_2024_first"]["Nigeria"]:,}', "ng_now": f'{mp["rows_2024"]["Nigeria"]:,}',
        "mm_first_share": pct(mine["first_estimate_2024"]["share"]["Myanmar"]),
        # history
        "h00_cn": pct(hm["2000"]["China"]), "h00_pe": pct(hm["2000"]["Peru"]), "h00_id": pct(hm["2000"]["Indonesia"]), "h10_cn": pct(hm["2010"]["China"]),
        "h19_mm": pct(hm["2019"]["Myanmar"]), "h19_cn": pct(hm["2019"]["China"]), "h19_id": pct(hm["2019"]["Indonesia"]), "h23_cn": pct(hm["2023"]["China"]),
        "mm_00": f'{hy["2000"]["Myanmar"]:,}', "mm_10": f'{hy["2010"]["Myanmar"]:,}',
        "s00_cn": pct(hs["2000"]["China"]), "s10_cn": pct(hs["2010"]["China"]), "s19_cn": pct(hs["2019"]["China"]), "s23_cn": pct(hs["2023"]["China"]),
        # smelting
        "sm_world": f'{sm["world_2023"]:,}', "sm_cn": pct(sm23["China"]), "sm_id": pct(sm23["Indonesia"]), "sm_pe": pct(sm23["Peru"]),
        "sm_my": pct(sm23["Malaysia"]), "sm_bo": pct(sm23["Bolivia"]), "sm_br": pct(sm23["Brazil"]), "sm_th": pct(sm23["Thailand"]),
        "sm_cn_t": f'{sm["rows_2023"]["China"]:,}', "mine_cn_23": f'{hy["2023"]["China"]:,}', "cn_ratio": f'{mid["china_smelter_over_mine_2023"]:.1f}',
        "my_ratio": f'{mid["malaysia_smelter_over_mine_2023"]:.1f}', "my_mine_23": f'{sm["mine_2023_malaysia"]:,}', "my_sm_23": f'{sm["rows_2023"]["Malaysia"]:,}',
        "id_sm_23": f'{sm["rows_2023"]["Indonesia"]:,}', "id_mine_23": f'{hy["2023"]["Indonesia"]:,}', "sec_23": pct(mid["secondary_share_2023"]),
        "ita_ref_24": f'{ita24["world_t"]:,}', "ita_cn_24": f'{ita24["china_t"]:,}', "ita_cn_sh": pct(mid["ita_china_refined_2024"]),
        "ita_top10": pct(ita24["top_ten_share"]), "ita_id_fall": pct(-ita24["indonesia_change"], 1),
        # Myanmar
        "mm_18": f'{myan["usgs_mine_t"]["2018"]:,}', "mm_17": f'{myan["usgs_mine_t"]["2017"]:,}', "mm_17_cc": f'{myan["usgs_2017_country_chapter_t"]:,}',
        "mm_22": f'{myan["usgs_mine_t"]["2022"]:,}', "mm_22_first": f'{myan["usgs_2022_first_t"]:,}', "mm_23": f'{myan["usgs_mine_t"]["2023"]:,}',
        "mm_24": f'{myan["usgs_mine_t"]["2024"]:,}', "mm_25e": f'{myan["usgs_mine_t"]["2025"]:,}', "mm_fall": pct(my["fall_2018_2025"]),
        "ita_22_cn": f'{myan["ita_tin_in_china_imports_t"]["2022"]:,}', "ita_22_mine": f'{myan["ita_2022_from_mine_t"]:,}',
        "ita_22_stock": f'{myan["ita_2022_from_wa_stocks_t"]:,}', "ita_22_wa": pct(myan["ita_2022_wa_share_of_mine"]),
        "ita_23_cn": f'{myan["ita_tin_in_china_imports_t"]["2023"]:,}', "ita_24_out": f'{myan["ita_2024_output_t"]:,}',
        "ita_wa_world": pct(myan["ita_wa_share_world_concentrate"]), "ita_sh_before": pct(myan["ita_share_of_china_ore_imports"]["before"]),
        "ita_sh_after": pct(myan["ita_share_of_china_ore_imports"]["after"]),
        "ita_late25": f'{myan["ita_exports_late_2025_t_per_month"]:,}', "ita_mid25": f'{myan["ita_exports_mid_2025_t_per_month"]:,}',
        "cr_18": t(ct["myanmar_t"]["2018"]), "cr_22": t(ct["myanmar_t"]["2022"]), "cr_23": t(ct["myanmar_t"]["2023"]), "cr_24": t(ct["myanmar_t"]["2024"]),
        "cr_w24": t(ct["world_t"]["2024"]), "cr_sh18": pct(my["china_reported"]["2018"]["myanmar_share"]), "cr_sh23": pct(my["china_reported"]["2023"]["myanmar_share"]),
        "cr_sh24": pct(my["china_reported"]["2024"]["myanmar_share"]), "cr_fall": pct(my["china_reported_fall_2023_2024"]),
        "baci_mm_22": t(my["china_reported"]["2022"]["baci_myanmar_t"]), "baci_mm_24": t(my["china_reported"]["2024"]["baci_myanmar_t"]),
        "baci_mm_18": t(my["china_reported"]["2018"]["baci_myanmar_t"]), "baci_w24": t(my["china_reported"]["2024"]["baci_world_t"]),
        "baci_cn24": t(my["china_reported"]["2024"]["baci_china_t"]),
        "cr_ratio_18": f'{ct["myanmar_t"]["2018"] / my["china_reported"]["2018"]["baci_myanmar_t"]:,.0f}',
        "cr_ratio_22": f'{ct["myanmar_t"]["2022"] / my["china_reported"]["2022"]["baci_myanmar_t"]:,.0f}',
        "cr_ratio_24": f'{ct["myanmar_t"]["2024"] / my["china_reported"]["2024"]["baci_myanmar_t"]:,.0f}',
        "cn_mine_sm_23": pct(hy["2023"]["China"] / sm["rows_2023"]["China"]),
        "mm_sm_23": pct(myan["usgs_mine_t"]["2023"] / sm["rows_2023"]["China"]),
        # concentrate trade as recorded
        "c_world": kt(c["world_tonnes"]), "c_cd": pct(c["exporter_shares"]["DR Congo"]), "c_au": pct(c["exporter_shares"]["Australia"]),
        "c_ng": pct(c["exporter_shares"]["Nigeria"]), "c_cn_m": pct(c["importer_shares"]["China"]), "c_my_m": pct(c["importer_shares"]["Malaysia"]),
        "c_th_m": pct(c["importer_shares"]["Thailand"]), "c_cn_m_base": pct(c["importer_shares_base_year"]["China"]),
        "c_my_m_base": pct(c["importer_shares_base_year"]["Malaysia"]),
        # refined trade
        "u_world": kt(u["world_tonnes"]), "u_id": pct(u["leader_share"]), "u_id_23": pct(trade["indonesia_2023"]), "u_id_base": pct(u["leader_share_base_year"]),
        "u_pe": pct(u["exporter_shares"]["Peru"]), "u_bo": pct(u["exporter_shares"]["Bolivia"]), "u_my": pct(u["exporter_shares"]["Malaysia"]),
        "u_cn_x": pct(u["exporter_shares"]["China"]), "u_us_m": pct(u["importer_shares"]["United States"]), "u_cn_m": pct(u["importer_shares"]["China"]),
        "u_jp_m": pct(u["importer_shares"]["Japan"]), "u_nl_m": pct(u["importer_shares"]["Netherlands"]),
        "id_cn": pct(u["destinations"]["Indonesia"]["China"]), "id_in": pct(u["destinations"]["Indonesia"]["India"]),
        "id_sg": pct(u["destinations"]["Indonesia"]["Singapore"]), "id_kr": pct(u["destinations"]["Indonesia"]["South Korea"]),
        "in_id": pct(um["India"]["named"]["Indonesia"]), "cn_id": pct(um["China"]["named"]["Indonesia"]), "kr_id": pct(um["South Korea"]["named"]["Indonesia"]),
        "jp_id": pct(um["Japan"]["named"]["Indonesia"]), "jp_id_base": pct(um["Japan"]["named_base_year"]["Indonesia"]), "jp_pe": pct(um["Japan"]["named"]["Peru"]),
        "eu_bo": pct(um["European Union"]["named"]["Bolivia"]), "eu_id": pct(um["European Union"]["named"]["Indonesia"]),
        "eu_id_base": pct(um["European Union"]["named_base_year"]["Indonesia"]), "us_pe": pct(um["United States"]["named"]["Peru"]),
        "us_id": pct(um["United States"]["named"]["Indonesia"]), "us_id_base": pct(um["United States"]["named_base_year"]["Indonesia"]),
        "us_bo": pct(um["United States"]["named"]["Bolivia"]), "kr_cn": pct(um["South Korea"]["named"]["China"]), "in_my": pct(um["India"]["named"]["Malaysia"]),
        "kr_id_base": pct(um["South Korea"]["named_base_year"]["Indonesia"]),
        "a_world": kt(a["world_tonnes"]), "a_es": pct(a["leader_share"]), "a_us": pct(a["exporter_shares"]["United States"]),
        "a_my_m": pct(a["importer_shares"]["Malaysia"]), "a_be_m": pct(a["importer_shares"]["Belgium"]),
        "idx_15": pct(idx["2015"]), "idx_20": pct(idx["2020"]), "idx_22": pct(idx["2022"]),
        # Indonesia
        "id_h1_24": f'{inputs["indonesia"]["ita_h1_2024_exports_t"]:,}', "timah_ref_24": f'{inputs["indonesia"]["timah_2024_refined_t"]:,}',
        # uses
        "u22_solder": pct(uses["ita_via_usgs_2022"]["solder"]), "u22_tinplate": pct(uses["ita_via_usgs_2022"]["tinplate"]),
        "u22_batt": pct(uses["ita_via_usgs_2022"]["batteries"]), "u22_cu": pct(uses["ita_via_usgs_2022"]["tin_copper"]), "u22_other": pct(uses["ita_via_usgs_2022"]["other"]),
        "u23_ref": f'{uses["ita_2023"]["refined_use_t"]:,}', "u23_total": f'{uses["ita_2023"]["total_use_t"]:,}', "u23_rir": pct(uses["ita_2023"]["recycling_input_rate"], 1),
        "u23_pbfree": pct(uses["ita_2023"]["lead_free_share"]), "u23_n": uses["ita_2023"]["surveyed_companies"],
        "cn_use_t": f'{uses["china_2022"]["refined_consumption_t"]:,}', "cn_sm_22": f'{sm["china_2022"]:,}', "cn_use_solder": pct(uses["china_2022"]["solder_share"]),
        # United States
        "us_nir24": pct(us["net_import_reliance"]["2024"]), "us_nir25": pct(us["net_import_reliance"]["2025"]),
        "us_ri24": f'{us["refined_imports_t"]["2024"]:,}', "us_ri25": f'{us["refined_imports_t"]["2025"]:,}',
        "us_ac25": f'{us["apparent_consumption_t"]["2025"]:,}', "us_chem": pct(us["end_use_2025"]["chemicals"]), "us_tinplate": pct(us["end_use_2025"]["tinplate"]),
        "us_alloys": pct(us["end_use_2025"]["alloys"]), "us_solder": pct(us["end_use_2025"]["solder"]), "us_other": pct(us["end_use_2025"]["other"]),
        "us_scrap": pct(us["old_scrap_share_of_consumption_2025"]),
        "references": "\n".join(f'    <li><a href="{escape(s_["url"], quote=True)}">{escape(s_["title"])}</a> · {escape(s_["vintage"])}</li>' for s_ in src.values()),
    }
    values.update({"q_" + k: q(k) for k in quotes})
    values.update({"s_" + k: link(src, k, v) for k, v in LABELS.items()})
    values.update(extra or {})
    values["references"] += extra_refs
    return Template(TEMPLATE.read_text(encoding="utf-8")).substitute(values)


def page_checks(page):
    """The page as a reader sees it: no unfilled field, no sentence that a site-wide check would read as a mine share other than the
    top miner's current one (a country, then a share, then 'mine' within a few words), and none of the excluded words."""
    if re.search(r"\$[a-z_]", page):
        raise SystemExit("tin page has an unfilled field: " + re.search(r"\$[a-z_]\w*", page).group(0))
    text = re.sub(r"<(script|style)\b.*?</\1>", " ", page, flags=re.S | re.I)
    text = re.sub(r"<svg\b.*?</svg>", " ", text, flags=re.S | re.I)
    text = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", text))
    gap = r"[^.%/→·|]{0,30}?"
    for sent in re.split(r"(?<=[.;!?])\s", text):
        sl = sent.lower()
        if "%" not in sl or not re.search(r"\bmin(e|es|ed|ing)\b", sl):
            continue
        for country in COUNTRY_WORDS:
            rx = (r"\b" + re.escape(country) + r"\b" + gap + r"(~|about |around |roughly )?\b(\d{1,3}(?:\.\d+)?)\s?%" + gap
                  + r"\b(?:of\s+)?(?:the\s+)?(?:world\S*\s+|global\s+)?(?:\w+\s+)?(?:mine|mining|mined)\b")
            for m in re.finditer(rx, sent):
                if country != TOP_MINER or abs(float(m.group(2)) - TOP_MINER_SHARE) > (2.5 if m.group(1) else 0.5):
                    raise SystemExit("tin page: a sentence reads as a different top-miner share: " + sent[:220])
    body = re.sub(r"<head>.*?</head>", " ", page, flags=re.S)
    body = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", re.sub(r"<(script|style).*?</\1>", " ", body, flags=re.S | re.I)))
    for word in ("dominat", "stranglehold", "weaponi", "crisis", "the world's", "—", "–", "keystone"):
        # "dominat" as the start of a word: the legal text of chapter 80 says tin "predominates", which is not the excluded word
        if (re.search(r"\bdominat", body.lower()) if word == "dominat" else word in body.lower()):
            raise SystemExit(f"tin page uses a word or dash the house style excludes: {word}")


def _plain(obj):
    """JSON-ready copy: tuple keys become 'a / b' strings."""
    if isinstance(obj, dict):
        return {(" / ".join(k) if isinstance(k, tuple) else k): _plain(v) for k, v in obj.items()}
    if isinstance(obj, (list, tuple)):
        return [_plain(v) for v in obj]
    return obj


def build():
    inputs = load(INPUTS)
    results = evaluate(inputs)
    sys.path.insert(0, str(HERE))
    import europe_section as eu
    d = eu.load()
    eur = eu.evaluate(d)
    eu.checks(d, eur)
    world = {"mine_cn": results["mine"]["2024"]["share"]["China"], "smelter_cn": results["smelter_2023"]["share"]["China"]}
    eu_values = eu.render(d, eur, world)
    eu_refs = "".join(f'\n    <li><a href="{escape(s_["url"], quote=True)}">{escape(s_["title"])}</a> · {escape(s_["vintage"])}</li>'
                      for s_ in d["x"]["sources"].values())
    page = render(inputs, results, eu_values, eu_refs)
    page_checks(page)
    t_, m, mid, sm23 = results["trade_by_weight"], results["mine"], results["midstream"], results["smelter_2023"]["share"]
    my = results["myanmar"]["china_reported"]
    data = {
        "title": "Tin chain", "h1": TITLE, "deck": DECK, "published": True, "version": inputs["version"],
        "chokepoint": {
            "product": "Solder", "stage": "Smelting, and the concentrate that feeds it", "mechanism": "governance",
            "physics": (f'Cassiterite concentrate is smelted into tin metal; about half of tin use is solder. China made {pct(sm23["China"])} of smelter output '
                        f'in 2023, {mid["china_smelter_over_mine_2023"]:.1f} times its own mine output, and Myanmar supplied {pct(my["2024"]["myanmar_share"])} '
                        f'of the ore China reported importing in 2024 ({pct(my["2018"]["myanmar_share"])} in 2018), under a local mining suspension from '
                        f'August 2023. Indonesia smelts its own ore and licenses exports of refined tin'),
            "holder": "China (smelting and ore imports) · Myanmar, Wa State (ore to China) · Indonesia (refined exports)",
            "share": (f'China {pct(sm23["China"])} of smelter output (2023, USGS), {pct(m["2024"]["share"]["China"])} of mine output (2024, USGS); '
                      f'Myanmar {pct(my["2024"]["myanmar_share"])} of China\'s reported ore imports by gross weight (2024, UN Comtrade); '
                      f'Indonesia {pct(t_["unalloyed"]["leader_share"])} of refined tin exports by weight ({results["trade_year"]}, BACI); '
                      f'EU-27 imports of refined tin from outside the EU: Indonesia {pct(eur["origins"]["2025"]["origins"]["Indonesia"]["share"])}, '
                      f'China {pct(eur["origins"]["2025"]["origins"]["China"]["share"])} by mass (2025, Eurostat Comext)'),
            "control": "—", "conf": "estimate",
        },
        "sources": inputs["sources"],
        "inputs": {k: inputs[k] for k in inputs if k not in ("sources", "version", "note")},
        "results": results,
        "europe": _plain(eur),
        "three_layers": eu.json_block(d, eur, world),
    }
    OUT.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
    ARTICLE.write_text(page, encoding="utf-8", newline="\n")
    print("wrote tin_chain.json and tin-chain.html: China %s of mine output (2024), %s of smelter output (2023); Indonesia %s of refined exports (%s)"
          % (pct(m["2024"]["share"]["China"]), pct(sm23["China"]), pct(t_["unalloyed"]["leader_share"]), results["trade_year"]))


if __name__ == "__main__":
    build()
