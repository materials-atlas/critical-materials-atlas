"""Build the static manganese study and its evidence JSON.

Inputs: evidence_inputs.json (world source tables and quotations, transcribed and checked 29 Nov 2026), article.html.in,
out/manganese_exposure.json (trade by weight and each market's suppliers, written by extract_exposure.py),
out/manganese_trade.json (trade by value, written earlier by extract_baci.py), and the files in data/ (Europe's own
record, read through europe_section.py and drawn by europe_render.py; see data/README.md). No network access. Run
from the repository root:
    python manganese-chain/record_manganese.py
"""
from __future__ import annotations

from html import escape
import json
from pathlib import Path
from string import Template
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import europe_section as eu  # noqa: E402
import europe_render as er  # noqa: E402
from europe_section import TOTAL  # noqa: E402

HERE = Path(__file__).resolve().parent
INPUTS = HERE / "evidence_inputs.json"
TEMPLATE = HERE / "article.html.in"
EXPOSURE = HERE / "out" / "manganese_exposure.json"
TRADE = HERE / "out" / "manganese_trade.json"
OUT = HERE / "out" / "manganese_chain.json"
ARTICLE = HERE / "manganese-chain.html"

DATE_TEXT = "16 December 2026"
OPEN_SECTION = """  <h2 id="open">What remains open</h2>
  <p>Several things are not measured. The EU customs record gives no manganese content, so the content of the ore and alloy imports rests on the US record of
  another market's imports and on grade classes stated by a producer, and the reference sources print no factors that could settle it; the
  content of the metal, the dioxide, the steel and the cathode material rests on chemistry, tariff descriptions and published steel analyses. No record
  gives the share of chromium-manganese grades in EU stainless imports, or the manganese in imported vehicles, machinery, batteries and
  aluminium. Manganese sulphate cannot be followed in EU customs at all. Output of manganese alloys by plant in Europe is not published in the
  documents read, and PRODCOM rounds most of it. China's ten-digit tariff schedule and the descriptions of three TARIC lines could not be read.
  Stocks held by smelters, traders and steelmakers are not published, so the note says nothing about how long an interruption could be
  absorbed. No source read gives a world production share for manganese metal or for electrolytic dioxide.</p>"""
REVISION_NOTE = """  <h2>Revision note · 16 December 2026</h2>
  <p>The page now opens with the question it answers and adds Europe's own record: EU imports by customs line, origin and member state from
  Eurostat; the manganese content of those imports in stated grade scenarios; the finest customs split of each line; the plants in the EU
  and Norway with capacity kept apart from output; the ferro-alloy safeguard of 2025 and the anti-dumping duties on electrolytic manganese
  dioxide as recorded episodes; the manganese inside imported steel and cathode material; documented sourcing links; and a cross-check against
  the EU's reference sources. Two sentences of the earlier page are corrected: the heading on manganese metal now says the customs heading
  also holds scrap and articles, and the sentence on manganese sulphate now says that the US schedule has a line for it. The world sections
  are kept as they were. The <a href="PRODUCTION.md">claim register</a> lists each change.</p>"""
TITLE = "China produces little manganese ore but makes most of the alloy and nearly all the battery-grade sulphate"
DECK = ("South Africa mined 40% of the manganese in 2024. It shipped 56% of the ore that crossed a border, and China bought 67% of it. "
        "China made 69% of the manganese alloys reported for 2023, by weight (USGS withholds the United States' figure), and exported 0.5% "
        "of them; in 2024 it shipped 68% by weight of world exports under the manganese-metal heading, which also holds scrap and articles, "
        "and the IEA puts it at 95% of battery-grade sulphate output.")
PRODUCTS = ("ore", "alloys", "metal")
MARKETS = ("United States", "European Union", "Japan", "South Korea", "India", "China")
HISTORY_COUNTRIES = ("South Africa", "Gabon", "Australia", "China")
EU_MEMBERS = ("Austria", "Belgium", "Bulgaria", "Croatia", "Cyprus", "Czechia", "Denmark", "Estonia", "Finland", "France", "Germany", "Greece",
              "Hungary", "Ireland", "Italy", "Latvia", "Lithuania", "Luxembourg", "Malta", "Netherlands", "Poland", "Portugal", "Romania",
              "Slovakia", "Slovenia", "Spain", "Sweden")
HUBS = ("Netherlands", "South Korea")   # appear among exporters of manganese metal; no source read records production there
NAVY, TEAL, AMBER, GREY, INK, RULE = "#15323a", "#0e7c74", "#b7791f", "#aab5ba", "#1a1f24", "#e6e9e8"
FONT = "font-family:Inter,system-ui,Segoe UI,Arial,sans-serif"


def load(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def pct(x, places=0):
    return f"{100 * x:.{places}f}%"


def row(label, cells, numeric=True):
    cls = ' class="n"' if numeric else ""
    return (f'<tr><th scope="row">{escape(str(label))}</th>'
            + "".join(f"<td{cls}>{escape(str(c))}</td>" for c in cells) + "</tr>")


def table_shares(table, name):
    rows, world = table["rows"], table["world"]
    if abs(sum(rows.values()) / world - 1) > 0.01:
        raise SystemExit(f"{name}: the country rows do not add to the published world total")
    ranked = sorted((k for k in rows if k != "Other countries"), key=rows.get, reverse=True)
    return {"world": world, "ranked": ranked, "share": {k: rows[k] / world for k in rows}}


def evaluate_world(inputs):
    oo = inputs["ore_output"]
    m24, m25, first = (table_shares(oo[k], k) for k in ("2024", "2025e", "2024_first_estimate"))
    s24 = m24["share"]
    ore = {"2024": m24, "2025e": m25, "first_estimate_2024": first,
           "top_two_2024": s24[m24["ranked"][0]] + s24[m24["ranked"][1]],
           "top_three_2024": sum(s24[k] for k in m24["ranked"][:3])}
    res = inputs["reserves_2025"]
    if abs(sum(res["rows"].values()) / res["world"] - 1) > 0.01:
        raise SystemExit("reserves: the country rows do not add to the published world total")
    reserves = {k: v / res["world"] for k, v in res["rows"].items()}

    hist = inputs["history"]
    history = {y: {c: rec["rows"][c] / rec["world"] for c in HISTORY_COUNTRIES} for y, rec in hist["years"].items()}
    history["2024"] = {c: s24[c] for c in HISTORY_COUNTRIES}
    g13 = hist["gross_2013"]
    gross_2013 = {c: v / g13["world"] for c, v in g13["rows"].items()}
    bc = hist["basis_check"]
    basis_check = {}
    for y in bc["old_page_percent"]:
        g, c, old = bc["gross"][y], bc["content"][y], bc["old_page_percent"][y]
        gap_g = sum(abs(100 * g[k] / g["world"] - old[k]) for k in old)
        gap_c = sum(abs(100 * c[k] / c["world"] - old[k]) for k in old)
        basis_check[y] = {"gap_to_gross_points": gap_g, "gap_to_content_points": gap_c}

    b23 = inputs["ore_2023_by_basis"]
    basis_2023 = {"gross": {k: v / b23["gross_world"] for k, v in b23["gross"].items()},
                  "content": {k: v / b23["content_world"] for k, v in b23["content"].items()}}
    sa_grade_2023 = b23["content"]["South Africa"] / b23["gross"]["South Africa"]

    fa = inputs["ferroalloys_2023"]
    ferro = {k: v / fa["world"] for k, v in fa["rows"].items()}

    exposure = load(EXPOSURE)
    years = [str(y) for y in exposure["years"]]
    year, base = years[-1], years[0]
    trade = {}
    for key in PRODUCTS:
        now, then = exposure["by_year"][year][key], exposure["by_year"][base][key]
        world = now["world"]
        markets = {}
        for market in MARKETS:
            rec = now["markets"][market]
            top = rec["top"][0]
            # a market that is, or contains, the leading exporter cannot import from it in this table
            own = market == now["world_leader"] or (market == "European Union" and now["world_leader"] in EU_MEMBERS)
            markets[market] = {"tonnes": rec["tonnes"], "share_of_world_trade": rec["tonnes"] / world["tonnes"],
                               "from_world_leader": None if own else rec["share_from_world_leader"],
                               "from_china": rec["share_from_china"], "largest_supplier": top["name"], "largest_supplier_share": top["share"],
                               "suppliers": [(t["name"], t["share"]) for t in rec["top"]]}
        shares = [m["from_world_leader"] for m in markets.values() if m["from_world_leader"] is not None]
        trade[key] = {"label": exposure["products"][key]["label"], "codes": exposure["products"][key]["codes"],
                      "world_tonnes": world["tonnes"], "leader": now["world_leader"], "leader_share": world["top"][0]["share"],
                      "leader_base_year": then["world_leader"], "leader_share_base_year": then["world"]["top"][0]["share"],
                      "top_exporters": [(t["name"], t["share"]) for t in world["top"]],
                      "top_importers": [(t["name"], t["share"]) for t in now["importers"]["top"]],
                      "china_export_share": now["china_exports_t"] / world["tonnes"], "china_import_share": now["china_imports_t"] / world["tonnes"],
                      "markets": markets, "markets_led_by_leader": sum(1 for m in markets.values() if m["largest_supplier"] == now["world_leader"]),
                      "lowest_market_share": min(shares), "highest_market_share": max(shares)}

    # alloys in 2023, the year of the USGS production table
    a23 = exposure["by_year"]["2023"]["alloys"]
    codes23 = exposure["exporters_by_code"]["2023"]
    india_x = {c: codes23[c].get("India", 0) for c in ("720211", "720219", "720230")}
    alloys_2023 = {"china_exports_t": a23["china_exports_t"], "china_share_of_world_exports": a23["china_exports_t"] / a23["world"]["tonnes"],
                   "china_exports_over_output": a23["china_exports_t"] / fa["rows"]["China"],
                   "india_exports_t": india_x, "india_exports_total_t": sum(india_x.values()),
                   "india_silicomanganese_exports_over_output": india_x["720230"] / fa["india"]["silicomanganese"],
                   "india_exports_over_output": sum(india_x.values()) / fa["rows"]["India"]}

    # Modelled: South Africa's 2024 ore exports at its 2023 average production grade, against its 2024 output
    sa_x = exposure["exporters_by_code"][year]["260200"]["South Africa"]
    sa_contained = sa_x * sa_grade_2023
    sa_out = oo["2024"]["rows"]["South Africa"] * 1000
    modelled = {"south_africa_ore_exports_t": sa_x, "assumed_grade": sa_grade_2023, "contained_t": sa_contained,
                "output_t": sa_out, "ratio": sa_contained / sa_out,
                "assumptions": "South Africa's 2024 exports carry its 2023 average production grade (USGS yearbook table 6); no stock change"}

    mt = trade["metal"]
    imports_cn = exposure["by_year"][year]["metal"]["markets"]["China"]
    metal = {"indonesia_share_of_world_exports": dict(mt["top_exporters"]).get("Indonesia"),
             "indonesia_share_of_china_imports": dict((t["name"], t["share"]) for t in imports_cn["top"]).get("Indonesia", 0.0),
             "hubs": {h: dict(mt["top_exporters"]).get(h) for h in HUBS}}

    bg = inputs["battery_grade"]
    stages = [
        ("Ore output, manganese content, 2024", s24["China"], "USGS"),
        ("Ore output, gross weight, 2023", basis_2023["gross"]["China"], "USGS"),
        ("Ore imports, by weight, 2024", trade["ore"]["china_import_share"], "BACI"),
        ("Ferromanganese and silicomanganese output, gross weight, 2023", ferro["China"], "USGS"),
        ("Ferromanganese and silicomanganese exports, by weight, 2023", alloys_2023["china_share_of_world_exports"], "BACI"),
        ("Manganese metal exports, by weight, 2024", mt["china_export_share"], "BACI"),
        ("High-purity manganese sulphate output, 2024", bg["iea_china_share_2024"], "IEA"),
    ]

    ot, at = trade["ore"], trade["alloys"]
    others = [m for m in MARKETS if m != "China"]
    checks = [
        (m24["ranked"][0] == "South Africa" and round(100 * s24["South Africa"]) == 40, "South Africa's 2024 share of ore output is no longer 40%"),
        (m24["ranked"][1] == "Gabon" and round(100 * s24["Gabon"]) == 25 and round(100 * ore["top_two_2024"]) == 65,
         "Gabon's share or the two-country total has changed"),
        ([*m24["ranked"][2:4]] == ["Australia", "Ghana"], "the order of Australia and Ghana in 2024 has changed"),
        (s24["China"] < 0.05, "China's share of ore output by content is no longer under 5%"),
        (m25["ranked"][:4] == ["South Africa", "Gabon", "Ghana", "Australia"], "the 2025 order no longer matches the USGS text"),
        (round(100 * first["share"]["South Africa"]) == 37 and oo["2024_first_estimate"]["rows"]["Australia"] > oo["2024"]["rows"]["Australia"],
         "the revision sentence no longer matches the two editions"),
        (reserves["Australia"] > reserves["South Africa"], "USGS no longer lists Australia's reserves above South Africa's"),
        (all(history[a]["South Africa"] < history[b]["South Africa"] for a, b in zip(sorted(history)[1:], sorted(history)[2:]))
         and history["2000"]["South Africa"] > history["2004"]["South Africa"] and 0.2 < history["2000"]["South Africa"] < 0.25,
         "South Africa's shares from 2000 no longer read as the page states"),
        (history["2013"]["China"] > 0.15 and history["2023"]["China"] < 0.05, "China's shares for 2013 and 2023 no longer read as the page states"),
        (max(gross_2013, key=gross_2013.get) == "China", "China was no longer the largest producer by gross weight in 2013"),
        (all(v["gap_to_gross_points"] < v["gap_to_content_points"] for v in basis_check.values()),
         "the old series no longer matches gross weight more closely than content"),
        (basis_2023["gross"]["China"] > 2.5 * basis_2023["content"]["China"], "the gross and content shares for China no longer differ as stated"),
        (0.685 < ferro["China"] < 0.695 and round(100 * ferro["India"]) == 8, "the ferroalloy production shares no longer read 69% and 8%"),
        (ot["leader"] == "South Africa" and round(100 * ot["leader_share"]) == 56 and round(100 * ot["china_import_share"]) == 67,
         "the ore trade sentences in the deck no longer match the data"),
        (ot["markets"]["United States"]["largest_supplier"] == "Gabon"
         and all(ot["markets"][m]["largest_supplier"] == "South Africa" for m in MARKETS if m != "United States"),
         "South Africa is no longer the largest ore supplier of every market except the United States"),
        (alloys_2023["china_share_of_world_exports"] < 0.02 and alloys_2023["china_exports_over_output"] < 0.01,
         "China's alloy exports are no longer 'almost none'"),
        (pct(alloys_2023["china_exports_over_output"], 1) == "0.5%" and year == "2024" and pct(trade["metal"]["leader_share"]) == "68%",
         "the deck's 0.5% of China's alloy output exported, or its 68% of metal exports in 2024, no longer matches the data"),
        (at["leader"] == "India" and [n for n, _ in at["top_exporters"][:3]] == ["India", "Norway", "Malaysia"],
         "the three leading alloy exporters have changed"),
        (at["markets"]["European Union"]["largest_supplier"] == "Norway" and at["markets"]["United States"]["largest_supplier"] == "Malaysia"
         and at["markets"]["Japan"]["largest_supplier"] == "India" and at["markets"]["South Korea"]["largest_supplier"] == "Malaysia",
         "the largest alloy supplier of the EU, the United States, Japan or South Korea has changed"),
        ([n for n, _ in at["markets"]["European Union"]["suppliers"][:2]] == ["Norway", "India"]
         and ot["markets"]["European Union"]["largest_supplier"] == "South Africa" and mt["markets"]["European Union"]["largest_supplier"] == "China",
         "the EU's three leading suppliers sentence no longer matches the data"),
        (0.55 < sum(s for _, s in at["top_exporters"][:3]) < 0.65, "the three leading alloy exporters no longer ship about three-fifths"),
        (all(at["markets"][m]["from_china"] < 0.01 for m in others), "a market now buys 1% or more of its alloy from China"),
        (alloys_2023["india_silicomanganese_exports_over_output"] > 3 and 0.95 < alloys_2023["india_exports_over_output"] < 1.05,
         "the India alloy comparison no longer reads as the page states"),
        (1.15 < modelled["ratio"] < 1.3, "the modelled South African ore comparison no longer gives about 1.2 times"),
        (mt["leader"] == "China" and round(100 * mt["leader_share"]) == 68 and mt["markets_led_by_leader"] == 5,
         "China is no longer the leading metal exporter at 68% and the largest supplier of the five other markets"),
        ([n for n, _ in mt["top_exporters"][:2]] == ["China", "Indonesia"] and metal["indonesia_share_of_china_imports"] > 0.8,
         "the Indonesian metal sentences no longer match the data"),
        (all(v for v in metal["hubs"].values()), "the Netherlands or South Korea no longer appear among metal exporters"),
        (bg["iea_china_share_2024"] == 0.95 and bg["iea_china_share_2030"] < bg["iea_china_share_2024"], "the IEA figures were changed"),
    ]
    for ok, message in checks:
        if not ok:
            raise SystemExit("manganese page text no longer matches the data: " + message)
    return {"trade_year": int(year), "base_year": int(base), "ore_output": ore, "reserves_share": reserves, "history": history,
            "gross_2013": gross_2013, "old_series_basis_check": basis_check, "ore_2023_by_basis": basis_2023,
            "south_africa_grade_2023": sa_grade_2023, "ferroalloys_2023": ferro, "trade_by_weight": trade, "alloys_2023": alloys_2023,
            "modelled_south_africa_ore": modelled, "metal": metal,
            "china_by_stage": [{"stage": s, "share": v, "source": src} for s, v, src in stages]}


def evaluate(inputs):
    """The world results, then Europe's own record, then the checks on the Europe sentences."""
    w = evaluate_world(inputs)
    e = eu.evaluate(w)
    e["three_layers"] = er.three_layers(e, w)
    europe_checks(w, e)
    w["europe"] = e
    return w


def europe_checks(w, e):
    _, d = er.europe_values(e, w)
    L, c, i = e["lines"], e["content"], e["inside"]
    top = lambda g: [o for o, _ in L[g]["top"]]
    ocs, sg = c["ore_content_share_year"], e["safeguard"]["lines"]
    sis = e["sister"]
    ore_sc = {sc: {o: v / sum(e_by.values()) for o, v in e_by.items()} for sc, e_by in
              ((sc, {o: L["ore"]["kg"] * s * e["ore_grades"][o][sc] for o, s in L["ore"]["top"]}) for sc in ("floor", "us_record", "ceiling"))}
    ab = d["ab_share"]
    checks = [
        (top("ore")[:2] == ["South Africa", "Gabon"] and L["ore"]["china_mass"] < 0.001, "South Africa and Gabon are no longer the two leading ore origins, or China now ships ore"),
        (all(ore_sc[s]["Gabon"] > ore_sc[s]["South Africa"] for s in ore_sc), "Gabon no longer leads by manganese content in every scenario"),
        (L["ore"]["kg"] < L["ore"]["kg_first"], "ore imports are no longer lower than in 2019"),
        (abs(L["ore"]["kg"] / 1000 - sis["steel_alloys_chain"]["imports_2025_t"]["ore"]) < 1 and
         abs((L["femn_hc"]["kg"] + L["femn_ref"]["kg"]) / 1000 - sis["steel_alloys_chain"]["imports_2025_t"]["femn"]) < 1,
         "ore or ferromanganese imports no longer equal the steel note's figures"),
        (0 < abs(L["simn"]["kg"] / 1000 - sis["steel_alloys_chain"]["imports_2025_t"]["simn"]) < 100, "the ferro-silico-manganese revision sentence no longer holds"),
        (abs(L["sulphates"]["kg"] - sis["battery_chain"]["imports_2025_kg"]["28332980"]) < 0.001 * L["sulphates"]["kg"], "the sulphate basket no longer matches the battery note"),
        (abs(e["nmc"]["jan_sep_kg"] / 1000 - sis["battery_chain"]["nmc_jan_sep_2026_t"]) < 0.01 * e["nmc"]["jan_sep_kg"] / 1000, "NMC imports to September no longer match the battery note"),
        (d["alloy_cn"] < 0.01, "China's share of alloy imports is no longer under 1%"),
        (sorted(ab, key=ab.get, reverse=True)[:3] == ["Norway", "India", "Georgia"], "the leading suppliers of manganese in alloys are no longer Norway, India, Georgia"),
        (L["metal"]["china_mass"] > 0.9 and top("metal")[0] == "China", "China no longer supplies over 90% of unwrought metal"),
        (0.45 < L["dioxide"]["china_mass"] < 0.55, "China's share of dioxide imports is no longer about half"),
        (dict(L["ore"]["members"])["France"] > 0.5 and [m for m, _ in L["ore"]["members"]][:2] == ["France", "Spain"], "France and Spain no longer declare most ore"),
        (L["simn"]["members"][0][0] == "Netherlands" and L["metal"]["members"][0][0] == "Netherlands", "the Netherlands no longer declares most alloy and metal"),
        (top("sulphates")[0] == "Serbia", "Serbia is no longer the leading origin of the sulphate basket"),
        (sg["femn"][TOTAL]["change"] < 0 and sg["simn"][TOTAL]["change"] < 0 and sg["simn"]["Norway"]["change"] < 0
         and sg["simn"]["South Africa"]["change"] > 0 and sg["simn"]["Malaysia"]["change"] > 0, "the safeguard sentences no longer match the monthly record"),
        (e["emd"]["annual"]["2022"]["china_kg"] > 4 * e["emd"]["annual"]["2025"]["china_kg"], "dioxide imports from China no longer fell as stated"),
        (abs(e["emd"]["annual"]["2022"]["china_kg"] - e["trade_cases"]["emd"]["imports_china_kg"]["2022"]) < 0.001 * e["emd"]["annual"]["2022"]["china_kg"],
         "the CN line no longer matches the regulator's figure for China in 2022"),
        (0.15 < i["steel_over_direct"] < 0.3, "the steel share of direct imports is no longer about a fifth"),
        (d["scr_grade"] < 0.30 and e["ref"]["scrreen_2025"]["eu_ore_imports_mn_t_per_year_2019_2024"] < c["ore_avg_2019_2024"]["floor"],
         "the SCRREEN implied grade or tonnage is no longer below every scenario"),
        (e["ref"]["scrreen_2023"]["extraction"]["eu_suppliers"]["South Africa"] == 42 and e["ref"]["rmis"]["eu_sourcing_extraction"]["South Africa"] == 41,
         "the RMIS and 2023 factsheet sentence changed"),
        (sg["ore"][TOTAL]["change"] > 0, "ore imports no longer rose in 2026"),
        (abs(c["ore_mass_share_2020_2024"]["Gabon"] * 100 - e["ref"]["scrreen_2025"]["extraction"]["eu_suppliers"]["Gabon"]) < 4
         and abs(c["ore_mass_share_2020_2024"]["South Africa"] * 100 - e["ref"]["scrreen_2025"]["extraction"]["eu_suppliers"]["South Africa"]) < 4,
         "SCRREEN's supplier shares are no longer close to the mass shares"),
        (c["ore_content_share_2020_2024"]["Gabon"] - c["ore_mass_share_2020_2024"]["Gabon"] > 0.05, "content and mass shares no longer differ"),
        (e["n_links_china"] == 2 and all(not (l["china"] and l["relation"] == "ownership") for l in eu.read_json("sourcing_links.json")["links"]),
         "the count of Chinese links changed"),
        (d["metal_line_share"] > 0.99, "unwrought metal is no longer over 99% of the heading"),
        (len(d["uv_prem"]) >= 4, "the unit-value premium sentence no longer holds"),
    ]
    for ok, message in checks:
        if not ok:
            raise SystemExit("manganese page text no longer matches the data: " + message)


def link(sources, key, label=None):
    s = sources[key]
    return f'<a href="{escape(s["url"], quote=True)}">{escape(label or s["title"])}</a>.'


def bar(x, y, w, h, fill, title):
    w = max(w, 1.0)
    r = min(3, w / 2)
    d = f"M{x} {y}h{w - r:.1f}a{r} {r} 0 0 1 {r} {r}v{h - 2 * r:.1f}a{r} {r} 0 0 1 -{r} {r}h-{w - r:.1f}z"
    return f'<path d="{d}" fill="{fill}"><title>{escape(title)}</title></path>'


def chart_stages(stages):
    """China's share at each stage, one bar per stage, label above the bar."""
    left, plot, h, y = 6, 420, 14, 6
    body = []
    for s in stages:
        colour = AMBER if s["source"] == "IEA" else TEAL
        body.append(f'<text x="{left}" y="{y + 11}" fill="{INK}">{escape(s["stage"])} ({escape(s["source"])})</text>')
        y += 16
        w = s["share"] * plot
        body.append(bar(left, y, w, h, colour, f'China, {s["stage"].lower()}: {s["share"]:.0%} ({s["source"]})'))
        body.append(f'<text x="{left + max(w, 1) + 6:.1f}" y="{y + 11}" fill="{INK}" font-weight="600">{s["share"]:.0%}</text>')
        y += h + 12
    return (f'<svg viewBox="0 0 520 {y}" role="img" aria-label="China\'s share at each stage of the manganese chain" style="{FONT};font-size:12.5px">'
            + "".join(body) + "</svg>")


def chart_markets(trade):
    """Share of each market's imports, by weight, from the leading world exporter of three products."""
    left, plot, h, step, head = 118, 300, 14, 19, 26
    body, y = [], 4
    for key in PRODUCTS:
        t = trade[key]
        body.append(f'<text x="4" y="{y + 14}" fill="{INK}" font-weight="600">{escape(t["label"].split(",")[0])}: share bought from {escape(t["leader"])}</text>')
        y += head
        for market in MARKETS:
            v = t["markets"][market]["from_world_leader"]
            body.append(f'<text x="{left - 8}" y="{y + 11}" fill="{INK}" text-anchor="end">{escape(market)}</text>')
            if v is None:
                body.append(f'<text x="{left + 6}" y="{y + 11}" fill="{INK}" font-style="italic">own exporter</text>')
            else:
                w = max(v * plot, 1.0)
                body.append(bar(left, y, w, h, TEAL, f'{market}: {v:.0%} of {t["label"].lower()} imports from {t["leader"]}'))
                body.append(f'<text x="{left + w + 6:.1f}" y="{y + 11}" fill="{INK}">{v:.0%}</text>')
            y += step
        y += 10
    return (f'<svg viewBox="0 0 520 {y}" role="img" aria-label="Share of imports from the leading world exporter, by market, 2024" style="{FONT};font-size:12.5px">'
            f'<line x1="{left}" x2="{left}" y1="24" y2="{y - 8}" stroke="{RULE}"/>' + "".join(body) + "</svg>")


def render(inputs, r):
    src = inputs["sources"]
    oo, ore, hist, trade = inputs["ore_output"], r["ore_output"], r["history"], r["trade_by_weight"]
    use, met, bg, us, fa = inputs["uses"], inputs["metal"], inputs["battery_grade"], inputs["united_states"], inputs["ferroalloys_2023"]

    def q(text):
        return escape(text, quote=False)

    s24 = ore["2024"]["share"]
    order = ore["2024"]["ranked"] + ["Other countries"]
    output_rows = [row(c, [f'{oo["2024"]["rows"][c]:,}', f'{oo["2025e"]["rows"].get(c, 0):,}', pct(s24[c])]) for c in order]
    output_rows.append(row("World (rounded)", [f'{oo["2024"]["world"]:,}', f'{oo["2025e"]["world"]:,}', "100%"]))
    hy = inputs["history"]["years"]
    def history_source(y):
        if y not in hy:
            return "Mineral Commodity Summaries 2026"
        return f'Minerals Yearbook {hy[y]["source"][3:]}, {hy[y]["table"].lower()}'

    history_rows = [row(y, [pct(hist[y][c]) for c in HISTORY_COUNTRIES]
                        + [f'{(hy[y]["world"] if y in hy else oo["2024"]["world"]) / 1000:.1f}', history_source(y)])
                    for y in sorted(hist)]

    def cell(t, market):
        m = t["markets"][market]
        text = "own exporter" if m["from_world_leader"] is None else pct(m["from_world_leader"])
        if m["largest_supplier"] != t["leader"]:
            text += f' ({m["largest_supplier"]} {pct(m["largest_supplier_share"])})'
        return text

    exposure_rows = [row(trade[k]["label"], [f'{trade[k]["world_tonnes"] / 1000:,.0f}', f'{trade[k]["leader"]} {pct(trade[k]["leader_share"])}']
                         + [cell(trade[k], m) for m in MARKETS]) for k in PRODUCTS]

    tr = load(TRADE)
    tyear = tr["years"][-1]
    trade_rows = []
    for code, info in tr["codes"].items():
        item = tr["years_data"][str(tyear)][code]
        top = next(iter(item["exporters"]), None)
        lead = f'{top["name"]} · {top["share"]:.0%}' if top else "not available"
        cells = (f'{info["title"]} ({code})', f'USD {item["world_usd"] / 1e6:,.0f} million', lead, inputs["trade_boundaries"][code])
        trade_rows.append(f'<tr data-trade-code="{escape(code)}">' + "".join(f"<td>{escape(c)}</td>" for c in cells) + "</tr>")

    ot, at, mt = trade["ore"], trade["alloys"], trade["metal"]
    a23, mod, metal = r["alloys_2023"], r["modelled_south_africa_ore"], r["metal"]
    b23 = r["ore_2023_by_basis"]
    first = ore["first_estimate_2024"]
    exp = dict(ot["top_exporters"])
    imp = dict(ot["top_importers"])
    ax = dict(at["top_exporters"])
    mx = dict(mt["top_exporters"])
    ore_markets = [m for m in MARKETS if m != "United States"]
    metal_list = "; ".join(f'{m} {pct(mt["markets"][m]["from_world_leader"])}' for m in MARKETS if m != "China")
    values = {
        "title": escape(TITLE), "deck": escape(DECK), "date": inputs["version"], "trade_year": r["trade_year"], "base_year": r["base_year"],
        "chart_stages": chart_stages(r["china_by_stage"]), "chart_markets": chart_markets(trade),
        "output_rows": "\n".join(output_rows), "history_rows": "\n".join(history_rows), "exposure_rows": "\n".join(exposure_rows),
        "sa": pct(s24["South Africa"]), "ga": pct(s24["Gabon"]), "au": pct(s24["Australia"]), "gh": pct(s24["Ghana"]), "cn": pct(s24["China"]),
        "top_two": pct(ore["top_two_2024"]), "top_three": pct(ore["top_three_2024"]),
        "sa_25": pct(ore["2025e"]["share"]["South Africa"]), "gh_25": pct(ore["2025e"]["share"]["Ghana"]),
        "world_24": f'{oo["2024"]["world"] / 1000:.1f}', "world_25": f'{oo["2025e"]["world"] / 1000:.1f}',
        "first_world": f'{oo["2024_first_estimate"]["world"] / 1000:.1f}', "first_au": f'{oo["2024_first_estimate"]["rows"]["Australia"] / 1000:.1f}',
        "now_au": f'{oo["2024"]["rows"]["Australia"] / 1000:.1f}', "first_gh": f'{oo["2024_first_estimate"]["rows"]["Ghana"] / 1000:.2f}',
        "now_gh": f'{oo["2024"]["rows"]["Ghana"] / 1000:.2f}', "first_sa": pct(first["share"]["South Africa"]),
        "res_au": f'{inputs["reserves_2025"]["rows"]["Australia"] / 1000:,.0f}', "res_sa": f'{inputs["reserves_2025"]["rows"]["South Africa"] / 1000:,.0f}',
        "res_jorc": f'{inputs["reserves_2025"]["australia_jorc"] / 1000:,.0f}', "res_world": f'{inputs["reserves_2025"]["world"] / 1e6:.1f}',
        "g23_sa": pct(b23["gross"]["South Africa"]), "c23_sa": pct(b23["content"]["South Africa"]),
        "g23_cn": pct(b23["gross"]["China"]), "c23_cn": pct(b23["content"]["China"]),
        "h00_sa": pct(hist["2000"]["South Africa"]), "h00_ga": pct(hist["2000"]["Gabon"]), "h04_sa": pct(hist["2004"]["South Africa"]), "h13_cn": pct(hist["2013"]["China"]),
        "h23_cn": pct(hist["2023"]["China"]), "g13_cn": pct(r["gross_2013"]["China"]),
        "cn_grade_13": hy["2013"]["china_grade"], "cn_grade_23": hy["2023"]["china_grade"],
        "ore_sa": pct(ot["leader_share"]), "ore_sa_base": pct(ot["leader_share_base_year"]), "ore_ga": pct(exp["Gabon"]), "ore_gh": pct(exp["Ghana"]),
        "ore_au": pct(exp["Australia"]), "ore_world": f'{ot["world_tonnes"] / 1e6:.1f}',
        "ore_cn_imp": pct(ot["china_import_share"]), "ore_in_imp": pct(imp["India"]),
        "ore_low": pct(min(ot["markets"][m]["from_world_leader"] for m in ore_markets)),
        "ore_high": pct(max(ot["markets"][m]["from_world_leader"] for m in ore_markets)),
        "ore_us_ga": pct(ot["markets"]["United States"]["largest_supplier_share"]), "ore_us_sa": pct(ot["markets"]["United States"]["from_world_leader"]),
        "imni_china": q(inputs["china_ore_use"]["quote"]),
        "mod_x": f'{mod["south_africa_ore_exports_t"] / 1e6:.1f}', "mod_grade": pct(mod["assumed_grade"]), "mod_c": f'{mod["contained_t"] / 1e6:.1f}',
        "mod_out": f'{mod["output_t"] / 1e6:.1f}', "mod_ratio": f'{mod["ratio"]:.1f}',
        "fa_cn": pct(r["ferroalloys_2023"]["China"]), "fa_in": pct(r["ferroalloys_2023"]["India"]), "fa_ru": pct(r["ferroalloys_2023"]["Russia"]),
        "fa_world": f'{fa["world"] / 1e6:.1f}', "fa_cn_t": f'{fa["rows"]["China"] / 1e6:.1f}', "fa_cn_simn": f'{fa["china"]["silicomanganese"] / 1e6:.1f}',
        "cn_ax_t": f'{a23["china_exports_t"] / 1000:,.0f}', "cn_ax_out": pct(a23["china_exports_over_output"], 1),
        "cn_ax_world": pct(a23["china_share_of_world_exports"], 1),
        "ax_in": pct(ax["India"]), "ax_no": pct(ax["Norway"]), "ax_my": pct(ax["Malaysia"]), "ax_world": f'{at["world_tonnes"] / 1e6:.1f}',
        "ax_in_base": pct(at["leader_share_base_year"]), "ax_top3": pct(sum(s for _, s in at["top_exporters"][:3])),
        "eu_in": pct(dict(at["markets"]["European Union"]["suppliers"])["India"]),
        "eu_ore_sa": pct(ot["markets"]["European Union"]["from_world_leader"]), "eu_metal_cn": pct(mt["markets"]["European Union"]["from_world_leader"]),
        "eu_no": pct(at["markets"]["European Union"]["largest_supplier_share"]), "us_my": pct(at["markets"]["United States"]["largest_supplier_share"]),
        "jp_in": pct(at["markets"]["Japan"]["largest_supplier_share"]), "kr_my": pct(at["markets"]["South Korea"]["largest_supplier_share"]),
        "cn_a_imp": f'{at["markets"]["China"]["tonnes"] / 1000:,.0f}',
        "in_simn_x": f'{a23["india_exports_t"]["720230"] / 1000:,.0f}', "in_simn_out": f'{fa["india"]["silicomanganese"] / 1000:,.0f}',
        "in_simn_ratio": f'{a23["india_silicomanganese_exports_over_output"]:.1f}', "in_x_total": f'{a23["india_exports_total_t"] / 1e6:.2f}',
        "in_out_total": f'{fa["rows"]["India"] / 1e6:.2f}',
        "emm_use": q(met["imni_emm_use"]), "emm_sulphate": q(met["imni_emm_sulphate"]), "emm_price": q(met["myb2023_metal_price"]),
        "emm_mostly": q(met["imni_mostly_chinese"]), "hs_8111": q(inputs["hs"]["811100"]),
        "mt_cn": pct(mt["leader_share"]), "mt_cn_base": pct(mt["leader_share_base_year"]), "mt_world": f'{mt["world_tonnes"] / 1000:,.0f}',
        "mt_list": metal_list, "mt_id": pct(metal["indonesia_share_of_world_exports"]), "mt_id_cn": pct(metal["indonesia_share_of_china_imports"]),
        "mt_nl": pct(metal["hubs"]["Netherlands"]), "mt_kr": pct(metal["hubs"]["South Korea"]),
        "iea_supply": q(bg["iea_supply_quote"]), "iea_two": q(bg["iea_two_refineries"]), "iea_2030": q(bg["iea_2030_quote"]),
        "iea_2035": q(bg["iea_2035_cover"]), "iea_prices": q(bg["iea_prices"]), "iea_ores": q(bg["iea_ores"]), "iea_high": q(bg["iea_high_grade"]),
        "iea_mining": q(bg["iea_mining_text"]), "iea_high_where": q(bg["iea_high_grade_where"]), "iea_pcam": q(bg["iea_pcam"]), "myb22_cars": q(bg["myb2022_car_batteries"]), "iea_us": q(bg["iea_us"]),
        "u_steel": q(use["myb2023_steel"]), "u_imni_steel": q(use["imni_steel"]), "u_imni_batt": q(use["imni_batteries"]),
        "u_iea": q(use["iea_energy_share"]), "u_follow": q(use["mcs_follows_steel"]), "u_kg": q(use["pp_kg_per_tonne"]),
        "u_nosub": q(use["pp_no_substitute"]), "u_mcs_sub": q(use["mcs_substitute"]), "u_recycling": q(use["mcs_recycling"]),
        "us_sources": q(us["import_sources_2021_24"]), "us_contained": q(us["import_sources_contained"]),
        "trade_rows": "\n".join(trade_rows), "value_year": tyear,
        "references": "\n".join(f'    <li><a href="{escape(s["url"], quote=True)}">{escape(s["title"])}</a> · {escape(s["vintage"])}</li>' for s in src.values()),
    }
    labels = {"mcs2026": "USGS, manganese, 2026 edition", "mcs2025": "USGS, manganese, 2025 edition", "myb2023": "USGS Minerals Yearbook 2023, manganese",
              "myb2022": "USGS Minerals Yearbook 2022, manganese", "myb2018": "USGS Minerals Yearbook 2018", "myb2013": "USGS Minerals Yearbook 2013",
              "myb2008": "USGS Minerals Yearbook 2008", "pp1802l": "USGS Professional Paper 1802-L", "iea": "IEA, Global Critical Minerals Outlook 2025",
              "imni_steel": "International Manganese Institute, steel", "imni_batteries": "International Manganese Institute, batteries",
              "imni_emm": "International Manganese Institute, electrolytic metal", "imni_committee": "International Manganese Institute, electrolytic committee",
              "imni_mining": "International Manganese Institute, mining and transport", "wco_ch26": "WCO, HS 2017, Chapter 26",
              "wco_ch28": "WCO, HS 2017, Chapter 28", "wco_ch72": "WCO, HS 2017, Chapter 72", "wco_ch81": "WCO, HS 2017, Chapter 81", "myb2003": "USGS Minerals Yearbook 2003",
              "baci": "CEPII BACI V202601"}
    values.update({"s_" + k: link(src, k, v) for k, v in labels.items()})
    ev, _ = er.europe_values(r["europe"], r)
    values.update(ev)
    values["date_text"] = DATE_TEXT
    era = eu.read_json("eramet_ore_estimates.json")
    values["eramet_sa24"] = f'{era["mt_mn"]["South Africa"]["2024"]:.1f}'
    values["eramet_sa25"] = f'{era["mt_mn"]["South Africa"]["2025"]:.1f}'
    values["s_eramet"] = link({"e": era["source"]}, "e", "Eramet, Universal Registration Document 2025, p. 54")
    mod = r["modelled_south_africa_ore"]
    if not (mod["output_t"] / 1e6 < era["mt_mn"]["South Africa"]["2024"] < mod["contained_t"] / 1e6):
        raise SystemExit("manganese page text no longer matches the data: Eramet's estimate no longer sits between the two figures")
    values["open_section"] = OPEN_SECTION
    values["revision_note"] = REVISION_NOTE
    values["references"] += "\n" + "\n".join(
        f'    <li><a href="{escape(s["url"], quote=True)}">{escape(s["title"])}</a> · {escape(s.get("vintage", s.get("date", "")))}</li>'
        for s in europe_sources().values())
    return Template(TEMPLATE.read_text(encoding="utf-8")).substitute(values)


def europe_sources():
    """the documents behind the Europe sections, from the data files, without repeats"""
    out = {"comext": {"title": "Eurostat, Comext DS-045409, EU trade since 1988 by HS2-4-6 and CN8", "url": "https://ec.europa.eu/eurostat/databrowser/view/ds-045409/default/table?lang=en",
                      "vintage": "updates of 15 and 16 December 2026, read 16 December 2026"},
           "prodcom": {"title": "Eurostat, PRODCOM DS-059358 (to 2024) and DS-059367 (2025), sold production", "url": "https://ec.europa.eu/eurostat/databrowser/view/ds-059358/default/table?lang=en",
                       "vintage": "update of 15 December 2026"}}
    seen = set()
    for name in ("trade_cases.json", "eu_reference_sources.json", "content_factors.json", "plants.json", "sourcing_links.json", "customs_lines.json"):
        for k, s in eu.read_json(name)["sources"].items():
            if s["url"] in seen:
                continue
            seen.add(s["url"])
            out[name + k] = s
    return out


def build():
    inputs = load(INPUTS)
    results = evaluate(inputs)
    t = results["trade_by_weight"]
    e = results["europe"]
    data = {
        "title": "Manganese", "h1": TITLE, "deck": DECK, "published": True, "version": inputs["version"],
        "question": "How dependent is the European Union on any one country for manganese, stage by stage, and how much of the chain does Europe still run itself?",
        "three_layers": {
            "definitions": {
                "layer1": "share of world production of the stage held by the leading country (and China), with stage, year, unit and denominator",
                "layer2": "share of EU-27 imports from outside the EU, by declared origin, under the customs line that holds the good; mass, and manganese content where Modelled",
                "layer3": "documented sourcing links of buyers with plants in the EU or Norway: links recorded, links that name a seller, origin or owner, links that name a "
                          "Chinese seller or origin, links that name a Chinese owner; each link carries a class of evidence (data/sourcing_links.json)"},
            "rows": e["three_layers"], "links_file": "data/sourcing_links.json", "links": e["n_links"], "links_buyers_in_europe": e["n_links_europe"]},
        "chokepoint": {
            "product": "Battery manganese", "stage": "Sulphate / EMM", "mechanism": "capability",
            "physics": ("High-purity manganese sulphate for battery cathodes: about 90 kt in 2024, with two refineries outside China, in Belgium "
                        "and Japan (IEA). Electrolytic manganese metal is used mainly in steel and aluminium alloys and is also a feed for the sulphate"),
            "holder": "China",
            "share": (f'95% of high-purity manganese sulphate output (2024, IEA); {pct(t["metal"]["leader_share"])} of manganese metal exports '
                      f'by weight ({results["trade_year"]}, BACI)'),
            "control": "—", "conf": "estimate",
        },
        "sources": inputs["sources"],
        "inputs": {k: inputs[k] for k in inputs if k not in ("sources", "version", "note")},
        "results": results,
    }
    OUT.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
    ARTICLE.write_text(render(inputs, results), encoding="utf-8", newline="\n")
    print("wrote manganese_chain.json and manganese-chain.html: South Africa %s of ore output (2024), %s of ore trade; China %s of metal exports"
          % (pct(results["ore_output"]["2024"]["share"]["South Africa"]), pct(t["ore"]["leader_share"]), pct(t["metal"]["leader_share"])))


if __name__ == "__main__":
    build()
