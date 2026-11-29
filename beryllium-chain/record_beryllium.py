"""Build the static beryllium study and its evidence JSON.

Inputs: evidence_inputs.json (source tables and quotations transcribed and checked on 29 November 2026), article.html.in,
out/beryllium_exposure.json (trade by value and by weight and each market's suppliers, written by extract_exposure.py)
and out/beryllium_trade.json (trade by value, written earlier by extract_baci.py). No network access. Run from the
repository root:
    python beryllium-chain/record_beryllium.py
"""
from __future__ import annotations

from html import escape
import json
from pathlib import Path
from string import Template

HERE = Path(__file__).resolve().parent
INPUTS = HERE / "evidence_inputs.json"
TEMPLATE = HERE / "article.html.in"
EXPOSURE = HERE / "out" / "beryllium_exposure.json"
TRADE = HERE / "out" / "beryllium_trade.json"
OUT = HERE / "out" / "beryllium_chain.json"
ARTICLE = HERE / "beryllium-chain.html"

TITLE = ("One company in Utah produced 53% of beryllium ore output in 2024, on USGS estimates; "
         "Kazakhstan shipped 89% of traded unwrought beryllium, mostly to China")
DECK = ("USGS puts United States output at 230 of 433 tonnes of beryllium content in 2024. World Mining Data, the source used elsewhere in this "
        "atlas, gives 59% by gross weight of concentrate, and BGS 55%. USGS names three countries that turn ore into beryllium products: "
        "the United States, China and Kazakhstan. In 2024 Kazakhstan shipped 89% of traded unwrought beryllium by value and China bought 86%, while the "
        "United States shipped half of other beryllium articles.")
MARKETS = ("United States", "European Union", "Japan", "South Korea", "India", "China")
EU_MEMBERS = ("Austria", "Belgium", "Bulgaria", "Croatia", "Cyprus", "Czechia", "Denmark", "Estonia", "Finland", "France", "Germany", "Greece",
              "Hungary", "Ireland", "Italy", "Latvia", "Lithuania", "Luxembourg", "Malta", "Netherlands", "Poland", "Portugal", "Romania",
              "Slovakia", "Slovenia", "Spain", "Sweden")
VIEWS = (("unwrought", "value"), ("articles", "value"))
NAVY, TEAL, AMBER, GREY, INK, RULE = "#15323a", "#0e7c74", "#b7791f", "#aab5ba", "#1a1f24", "#e6e9e8"
FONT = "font-family:Inter,system-ui,Segoe UI,Arial,sans-serif"
STRIP = ("7409901030", "7409905030", "7409909030")


def load(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def pct(x, places=0):
    return f"{100 * x:.{places}f}%"


def pct_t(x):
    """A share for a table cell: under half a per cent but above zero shows as "<1%"."""
    return "<1%" if 0 < x < 0.005 else pct(x)


def money(kusd):
    """Thousand US dollars as words: USD 1.7 million, or USD 147 thousand below one million."""
    return f"USD {kusd / 1000:,.1f} million" if kusd >= 1000 else f"USD {kusd:,.0f} thousand"


def row(label, cells, numeric=True):
    cls = ' class="n"' if numeric else ""
    return (f'<tr><th scope="row">{escape(str(label))}</th>'
            + "".join(f"<td{cls}>{escape(str(c))}</td>" for c in cells) + "</tr>")


def shares(rows, world=None, tol=None, name=""):
    """Each country's row over the published world total (or, where none is published, over the sum of the rows)."""
    total = sum(rows.values())
    if world is not None and tol is not None and abs(total / world - 1) > tol:
        raise SystemExit(f"{name}: the country rows do not add to the published world total")
    base = world if world is not None else total
    return {c: v / base for c, v in rows.items()}, total


def census_sum(rec, year, countries=None):
    """Kilograms and dollars for one year of one Census line: the published total, or a set of countries."""
    cell = rec["years"].get(year, {})
    if countries is None:
        t = cell.get("total", {"kg": 0, "usd": 0})
        return t["kg"], t["usd"]
    return (sum(cell.get(c, {"kg": 0})["kg"] for c in countries), sum(cell.get(c, {"usd": 0})["usd"] for c in countries))


def evaluate(inputs):
    oo = inputs["ore_output"]
    s24, sum24 = shares(oo["2024"]["rows"], oo["2024"]["world"], 0.01, "USGS 2024")
    s25, sum25 = shares(oo["2025e"]["rows"], oo["2025e"]["world"], 0.01, "USGS 2025")
    s24f, _ = shares(oo["2024_first_estimate"]["rows"], oo["2024_first_estimate"]["world"], 0.02, "USGS 2024 first estimate")
    s23, _ = shares(oo["2023"]["rows"], oo["2023"]["world"], 0.01, "USGS 2023")
    g = inputs["gross_2024"]
    w24, wsum = shares(g["wmd"]["rows"], g["wmd"]["world"], 0.001, "World Mining Data 2024")
    b24, bsum = shares(g["bgs"]["rows"])
    t4, _ = shares(g["myb2022_table4"]["rows"], g["myb2022_table4"]["world"], 0.001, "USGS yearbook table 4")
    # USGS content over the gross weight in World Mining Data: the content share each gross figure would need to hold
    implied = {c: oo["2024"]["rows"][c] / g["wmd"]["rows"][c] for c in ("United States", "China", "Brazil", "Nigeria", "Mozambique")}
    ranked = sorted(oo["2024"]["rows"], key=oo["2024"]["rows"].get, reverse=True)
    lr = inputs["long_run"]
    long_run = {}
    for y, rec in lr["usgs"].items():
        bg = lr["bgs"][y]
        bt = sum(bg.values())
        long_run[y] = {"usgs_us": rec["United States"] / rec["world"], "usgs_cn": rec["China"] / rec["world"],
                       "bgs_us": bg["United States"] / bt, "bgs_cn": bg["China"] / bt}
    ec = inputs["ec_2016_2020"]
    for key in ("extraction_global", "processing_global", "processing_eu_sourcing", "uses"):
        if abs(sum(ec[key].values()) - 100) > 0.5:
            raise SystemExit(f"EC {key}: shares do not add to 100")
    us = inputs["united_states"]
    for key in ("uses_2025", "uses_2024", "import_sources_2021_24", "import_sources_2020_23"):
        if sum(us[key]["shares"].values()) != 100:
            raise SystemExit(f"USGS {key}: shares do not add to 100")
    wu = inputs["world_use"]
    if wu["copper_base_alloys"] + wu["metal_and_high_beryllium_alloys"] + wu["oxide_ceramics"] != 100:
        raise SystemExit("USGS world use split does not add to 100")
    mt = inputs["materion"]
    lb = mt["pound_kg"] / 1000  # thousand pounds to tonnes: x 1000 lb x kg/lb / 1000 kg
    company = {"ore_t": {y: v * 1000 * lb for y, v in mt["unyielded_domestic_ore"].items()},
               "produced_t": {y: v * 1000 * lb for y, v in mt["beryllium_produced"].items()},
               "reserves_t": mt["reserves_proven_probable_million_lb"]["2025"] * 1e6 * mt["pound_kg"] / 1000}

    exposure = load(EXPOSURE)
    years = [str(y) for y in exposure["years"]]
    year, base = years[-1], years[0]
    trade = {}
    for key in exposure["products"]:
        now, then = exposure["by_year"][year][key], exposure["by_year"][base][key]
        rec = {"label": exposure["products"][key]["label"], "codes": exposure["products"][key]["codes"],
               "flows_without_weight": now["world"]["flows_without_weight"], "low_price_tonnes_share": now["world"]["low_price_tonnes_share"],
               "low_price_value_share": now["world"]["low_price_value_share"], "unit_value": now["unit_value_usd_per_t"]}
        for basis in ("weight", "value"):
            world = now["world"][basis]
            leader = world["top"][0]["name"]
            markets = {}
            for market in MARKETS:
                m = now["markets"][market][basis]
                top = m["top"][0] if m["top"] else {"name": "none recorded", "share": 0.0}
                own = market == leader or (market == "European Union" and leader in EU_MEMBERS)
                markets[market] = {"total": m["total"], "from_world_leader": None if own else m["share_from_world_leader"],
                                   "largest_supplier": top["name"], "largest_supplier_share": top["share"],
                                   "suppliers": [(t["name"], t["share"]) for t in m["top"]], "named": m["named"]}
            rec[basis] = {"total": world["total"], "leader": leader, "leader_share": world["top"][0]["share"], "named": world["named"],
                          "top_exporters": [(t["name"], t["share"]) for t in world["top"]],
                          "top_importers": [(t["name"], t["share"]) for t in now["importers"][basis]["top"]],
                          "importers_named": now["importers"][basis]["named"],
                          "base_year_named": then["world"][basis]["named"], "base_year_total": then["world"][basis]["total"],
                          "base_year_importers_named": then["importers"][basis]["named"], "markets": markets}
        trade[key] = rec
    flows = exposure["largest_flows"][year]
    ut, at, st = trade["unwrought"], trade["articles"], trade["scrap"]
    uv, av = ut["value"], at["value"]

    def combined(named_key, country):
        num = uv[named_key][country] * (uv["total"] if named_key == "named" else uv["base_year_total"]) \
            + av[named_key][country] * (av["total"] if named_key == "named" else av["base_year_total"])
        return num / ((uv["total"] + av["total"]) if named_key == "named" else (uv["base_year_total"] + av["base_year_total"]))

    def flow(key, exporter, importer):
        return next(f for f in flows[key] if f["exporter"] == exporter and f["importer"] == importer)

    cen = inputs["census"]
    imp, exp = cen["imports"], cen["exports"]

    def strip(year_, countries=None):
        kg = sum(census_sum(imp[c], year_, countries)[0] for c in STRIP)
        return kg

    us_t = {
        "bcma_kz": {y: census_sum(imp["7405006030"], y, ["Kazakhstan"])[0] / census_sum(imp["7405006030"], y)[0] for y in ("2022", "2024", "2025")},
        "bcma_t": {y: census_sum(imp["7405006030"], y)[0] / 1000 for y in ("2022", "2024", "2025")},
        "strip_t": {y: strip(y) / 1000 for y in ("2022", "2024", "2025")},
        "strip_jp": {y: strip(y, ["Japan"]) / strip(y) for y in ("2022", "2024", "2025")},
        "strip_de": {y: strip(y, ["Germany"]) / strip(y) for y in ("2022", "2024", "2025")},
        "other_imp_usd": census_sum(imp["8112190000"], "2024")[1],
        "other_imp_kz": census_sum(imp["8112190000"], "2024", ["Kazakhstan"])[1] / census_sum(imp["8112190000"], "2024")[1],
        "other_imp_lv": census_sum(imp["8112190000"], "2024", ["Latvia"])[1] / census_sum(imp["8112190000"], "2024")[1],
        "other_imp_kz_usd": census_sum(imp["8112190000"], "2024", ["Kazakhstan"])[1],
        "unwr_imp_2024_kg": census_sum(imp["8112120000"], "2024")[0],
        "bcma_kz_usd_2024": census_sum(imp["7405006030"], "2024", ["Kazakhstan"])[1],
        "other_exp_usd": {y: census_sum(exp["8112190000"], y)[1] for y in ("2024", "2025")},
        "other_exp_jp": census_sum(exp["8112190000"], "2024", ["Japan"])[1] / census_sum(exp["8112190000"], "2024")[1],
        "other_exp_de": census_sum(exp["8112190000"], "2024", ["Germany"])[1] / census_sum(exp["8112190000"], "2024")[1],
    }
    derived = {
        "usgs_us_2024": s24["United States"], "usgs_us_2025": s25["United States"], "usgs_us_2024_first": s24f["United States"],
        "usgs_us_2023": s23["United States"], "wmd_us_2024": w24["United States"], "bgs_us_2024": b24["United States"],
        "myb_us_2022": t4["United States"], "implied_content": implied,
        "kz_metal_combined": combined("named", "Kazakhstan"), "us_metal_combined": combined("named", "United States"),
        "kz_metal_combined_base": combined("base_year_named", "Kazakhstan"), "us_metal_combined_base": combined("base_year_named", "United States"),
        "kz_cn_unwrought": flow("unwrought", "Kazakhstan", "China"), "kz_us_unwrought": flow("unwrought", "Kazakhstan", "United States"),
        "kz_ru_articles": flow("articles", "Kazakhstan", "Russia"), "lu_es_unwrought": flow("unwrought", "Luxembourg", "Spain"),
        "mg_cn_unwrought": flow("unwrought", "Madagascar", "China"),
        "bcma_value_per_kg_gross_2024": us["salient"]["bcma_unit_value_usd_per_kg_be"]["2024"] * 0.04,
        "company": company, "united_states_trade": us_t,
    }

    stages = [
        ("Ore, beryllium content, 2024", "United States", s24["United States"], "USGS"),
        ("Ore, concentrate weight, 2024", "United States", w24["United States"], "World Mining Data"),
        ("Processing, 2016 to 2020", "United States", ec["processing_global"]["United States"] / 100, "European Commission"),
        ("Unwrought beryllium exports, by value, " + year, uv["leader"], uv["leader_share"], "BACI"),
        ("Unwrought beryllium imports, by value, " + year, "China", uv["importers_named"]["China"], "BACI"),
        ("Other articles exports, by value, " + year, av["leader"], av["leader_share"], "BACI"),
    ]

    lrr = long_run
    checks = [
        (ranked[:3] == ["United States", "Brazil", "China"], "the order of the three leading producers in the USGS 2024 table has changed"),
        (round(100 * s24["United States"]) == 53 and round(100 * s25["United States"]) == 53 and round(100 * s24["Brazil"]) == 18
         and round(100 * s24["China"]) == 18 and round(100 * s24["Nigeria"]) == 9, "the USGS shares no longer read 53%, 18%, 18% and 9%"),
        (round(100 * w24["United States"]) == 59 and round(100 * b24["United States"]) == 55 and round(100 * w24["Mozambique"]) == 15
         and round(100 * b24["Mozambique"]) == 14, "the World Mining Data or BGS shares no longer read 59% and 55%"),
        (round(100 * s24f["United States"]) == 50 and oo["2024_first_estimate"]["rows"]["Mozambique"] == 24,
         "the revision sentence for 2024 no longer matches the two editions"),
        (0.035 < implied["United States"] < 0.045 and 0.035 < implied["China"] < 0.045 and implied["Brazil"] > 0.2 and implied["Nigeria"] > 0.2
         and implied["Mozambique"] < 0.005, "the comparison of USGS content with World Mining Data weights no longer reads as the page says"),
        (abs(company["ore_t"]["2024"] - oo["2024"]["rows"]["United States"]) < 1, "the company's 2024 ore content no longer equals the USGS figure"),
        (round(company["produced_t"]["2024"]) == 190 and mt["non_domestic_ore"]["2024"] == 0 and mt["mill_capacity_pct"]["2024"] == 65,
         "the company production sentence no longer matches its table"),
        (round(100 * lrr["2000"]["usgs_us"]) == 64 and round(100 * lrr["2000"]["bgs_us"]) == 83 and round(100 * lrr["2024"]["bgs_us"]) == 55
         and round(100 * lrr["2000"]["usgs_cn"]) == 20 and round(100 * lrr["2000"]["bgs_cn"]) == 9 and round(100 * lrr["2024"]["usgs_cn"]) == 18,
         "the long-run comparison no longer reads 64% and 83% in 2000, or China 20% and 9%"),
        (ec["processing_global"]["United States"] == 50.2 and ec["processing_global"]["Kazakhstan"] == 25.0 and ec["processing_global"]["Japan"] == 16.9,
         "the EC processing shares were changed"),
        (uv["leader"] == "Kazakhstan" and round(100 * uv["leader_share"]) == 89 and round(100 * uv["importers_named"]["China"]) == 86
         and round(100 * uv["base_year_named"]["Kazakhstan"]) == 81 and round(100 * uv["base_year_importers_named"]["China"]) == 70,
         "the unwrought beryllium shares no longer read 89%, 86%, 81% and 70%"),
        (round(100 * ut["low_price_tonnes_share"]) == 96 and ut["low_price_value_share"] < 0.05, "the unwrought weight caveat no longer matches the data"),
        (av["leader"] == "United States" and round(100 * av["leader_share"]) == 50 and round(100 * av["named"]["Kazakhstan"]) == 23
         and round(100 * av["importers_named"]["Russia"]) == 23 and derived["kz_ru_articles"]["kusd"] > 9000,
         "the other-articles shares no longer read 50%, 23% and 23%"),
        (round(100 * derived["kz_metal_combined"]) == 50 and round(100 * derived["us_metal_combined"]) == 30
         and round(100 * derived["us_metal_combined_base"]) == 44 and round(100 * derived["kz_metal_combined_base"]) == 32,
         "the combined metal-trade shares no longer read 50% and 30% (2024) and 44% and 32% (2019)"),
        (uv["markets"]["China"]["largest_supplier"] == "Kazakhstan" and round(100 * uv["markets"]["China"]["from_world_leader"]) == 97
         and uv["markets"]["European Union"]["largest_supplier"] == "United States" and uv["markets"]["United States"]["largest_supplier"] == "Kazakhstan",
         "a market's largest supplier of unwrought beryllium has changed"),
        (av["markets"]["European Union"]["largest_supplier"] == "United States" and av["markets"]["Japan"]["largest_supplier"] == "United States"
         and av["markets"]["South Korea"]["largest_supplier"] == "United States" and av["markets"]["China"]["largest_supplier"] == "United States"
         and av["markets"]["India"]["largest_supplier"] == "Germany" and av["markets"]["United States"]["largest_supplier"] == "Latvia",
         "a market's largest supplier of other beryllium articles has changed"),
        (st["value"]["leader"] == "United States" and st["value"]["total"] < 1000, "the waste and scrap sentence no longer matches the data"),
        (round(100 * us_t["bcma_kz"]["2024"]) == 97 and round(100 * us_t["bcma_kz"]["2025"]) == 79 and round(100 * us_t["strip_jp"]["2022"]) == 98
         and round(100 * us_t["strip_de"]["2024"]) == 50 and us_t["unwr_imp_2024_kg"] == 0, "the US Census shares have changed"),
        (all(y in inputs["census_absent"]["imports"]["2617900030"] for y in ("2022", "2023", "2024", "2025")) and "2617900030" not in imp
         and "2024" not in imp["8112120000"]["years"], "the absence of US ore imports, or of unwrought imports in 2024, no longer holds"),
        (round(100 * us_t["other_exp_jp"]) == 42 and round(100 * us_t["other_exp_de"]) == 20, "the US export shares for other beryllium have changed"),
    ]
    for ok, message in checks:
        if not ok:
            raise SystemExit("beryllium page text no longer matches the data: " + message)
    return {"trade_year": int(year), "base_year": int(base), "ore": {"usgs_2024": s24, "usgs_2025": s25, "usgs_2024_first_estimate": s24f,
            "usgs_2023": s23, "wmd_2024": w24, "bgs_2024": b24, "bgs_2024_rows_sum": bsum, "usgs_rows_sum_2024": sum24,
            "usgs_rows_sum_2025": sum25, "myb_table4_2022": t4, "ranked_2024": ranked}, "long_run": long_run,
            "trade": trade, "derived": derived,
            "leader_by_stage": [{"stage": st_, "country": c, "share": v, "source": src} for st_, c, v, src in stages]}


def link(sources, key, label=None):
    src = sources[key]
    return f'<a href="{escape(src["url"], quote=True)}">{escape(label or src["title"])}</a>.'


def bar(x, y, w, h, fill, title):
    w = max(w, 1.0)
    r = min(3, w / 2)
    d = f"M{x} {y}h{w - r:.1f}a{r} {r} 0 0 1 {r} {r}v{h - 2 * r:.1f}a{r} {r} 0 0 1 -{r} {r}h-{w - r:.1f}z"
    return f'<path d="{d}" fill="{fill}"><title>{escape(title)}</title></path>'


def chart_stages(stages):
    """The leading country's share at each stage, one bar per stage, label above the bar."""
    left, plot, h, y = 6, 420, 14, 6
    body = []
    for st in stages:
        colour = AMBER if st["source"] in ("European Commission", "World Mining Data") else TEAL
        body.append(f'<text x="{left}" y="{y + 11}" fill="{INK}">{escape(st["country"])}, {escape(st["stage"].lower())} ({escape(st["source"])})</text>')
        y += 16
        w = st["share"] * plot
        body.append(bar(left, y, w, h, colour, f'{st["country"]}, {st["stage"].lower()}: {st["share"]:.0%} ({st["source"]})'))
        body.append(f'<text x="{left + max(w, 1) + 6:.1f}" y="{y + 11}" fill="{INK}" font-weight="600">{st["share"]:.0%}</text>')
        y += h + 12
    return (f'<svg viewBox="0 0 520 {y}" role="img" aria-label="The leading country and its share at each stage of the beryllium chain" style="{FONT};font-size:12.5px">'
            + "".join(body) + "</svg>")


def view_label(trade, key, basis):
    return f'{trade[key]["label"]}, by {basis}'


def chart_markets(trade):
    """Share of each market's imports that came from the leading world exporter, for the two metal codes."""
    left, plot, h, step, head = 118, 300, 14, 19, 26
    body, y = [], 4
    for key, basis in VIEWS:
        t = trade[key][basis]
        body.append(f'<text x="4" y="{y + 14}" fill="{INK}" font-weight="600">{escape(view_label(trade, key, basis))}: share from {escape(t["leader"])}</text>')
        y += head
        for market in MARKETS:
            v = t["markets"][market]["from_world_leader"]
            body.append(f'<text x="{left - 8}" y="{y + 11}" fill="{INK}" text-anchor="end">{escape(market)}</text>')
            if v is None:
                body.append(f'<text x="{left + 6}" y="{y + 11}" fill="{INK}" font-style="italic">own exporter</text>')
            else:
                w = max(v * plot, 1.0)
                body.append(bar(left, y, w, h, TEAL, f'{market}: {v:.0%} of imports ({basis}) of {trade[key]["label"].lower()} from {t["leader"]}'))
                body.append(f'<text x="{left + w + 6:.1f}" y="{y + 11}" fill="{INK}">{v:.0%}</text>')
            y += step
        y += 10
    return (f'<svg viewBox="0 0 520 {y}" role="img" aria-label="Share of imports from the leading world exporter, by market, 2024" style="{FONT};font-size:12.5px">'
            f'<line x1="{left}" x2="{left}" y1="24" y2="{y - 8}" stroke="{RULE}"/>' + "".join(body) + "</svg>")


def render(inputs, r):
    src, oo, ec, qt = inputs["sources"], inputs["ore_output"], inputs["ec_2016_2020"], inputs["quotes"]
    ore, trade, der, lr = r["ore"], r["trade"], r["derived"], r["long_run"]
    us, mt, g, wu = inputs["united_states"], inputs["materion"], inputs["gross_2024"], inputs["world_use"]
    cmp_, ust = der["company"], der["united_states_trade"]

    def q(key):
        return escape(qt[key]["text"], quote=False)

    # ore output table: USGS content (2024, 2025) beside World Mining Data and BGS gross weight (2024), with shares
    countries = ore["ranked_2024"] + [c for c in ("Zambia", "Namibia", "Uganda") if c in g["wmd"]["rows"] or c in g["bgs"]["rows"]]
    ore_rows = []
    for c in countries:
        u = oo["2024"]["rows"].get(c)
        u25 = oo["2025e"]["rows"].get(c)
        wv, bv = g["wmd"]["rows"].get(c), g["bgs"]["rows"].get(c)
        mark = "e" if c in oo["2024"]["estimated"] else ""
        ore_rows.append(row(c, [f"{mark}{u:,}" if u is not None else "not listed", f"{u25:,}" if u25 is not None else "not listed",
                                pct_t(ore["usgs_2024"][c]) if u is not None else "",
                                f"{wv:,.0f}" if wv is not None else "not listed", pct_t(ore["wmd_2024"][c]) if wv is not None else "",
                                f"{bv:,.0f}" if bv is not None else "not listed", pct_t(ore["bgs_2024"][c]) if bv is not None else ""]))
    ore_rows.append(row("World", [f'{oo["2024"]["world"]:,} (rounded)', f'{oo["2025e"]["world"]:,} (rounded)', "100%",
                                  f'{g["wmd"]["world"]:,.0f}', "100%", f'{ore["bgs_2024_rows_sum"]:,.0f} (sum of rows)', "100%"]))
    lr_rows = []
    for y, rec in lr.items():
        usgs = inputs["long_run"]["usgs"][y]
        lr_rows.append(row(y, [pct(rec["usgs_us"]), pct(rec["usgs_cn"]), src[usgs["source"]]["title"].replace("USGS Mineral Commodity Summaries ", "MCS ").replace(", Beryllium", ""),
                               pct(rec["bgs_us"]), pct(rec["bgs_cn"])]))

    def cell(t, market, basis):
        m = t[basis]["markets"][market]
        if m["total"] == 0:
            return "no imports recorded"
        text = "own exporter" if m["from_world_leader"] is None else pct(m["from_world_leader"])
        if m["largest_supplier"] != t[basis]["leader"]:
            text += f' (largest: {m["largest_supplier"]} {pct(m["largest_supplier_share"])})'
        return text + "; imports " + money(m["total"])

    exposure_rows = [row(view_label(trade, k, b), [f'USD {trade[k][b]["total"] / 1000:,.1f} million', f'{trade[k][b]["leader"]} {pct(trade[k][b]["leader_share"])}']
                         + [cell(trade[k], m, b) for m in MARKETS]) for k, b in VIEWS]

    tr = load(TRADE)
    tyear = tr["years"][-1]
    trade_rows = []
    for code, info in tr["codes"].items():
        item = tr["years_data"][str(tyear)][code]
        top = next(iter(item["exporters"]), None)
        lead = f'{ {"USA": "United States"}.get(top["name"], top["name"]) } · {top["share"]:.0%}' if top else "not available"
        cells = (f'{info["title"]} ({code})', f'USD {item["world_usd"] / 1e6:,.0f} million', lead, inputs["trade_boundaries"][code])
        trade_rows.append(f'<tr data-trade-code="{escape(code)}">' + "".join(f"<td>{escape(c)}</td>" for c in cells) + "</tr>")

    ut, at, st = trade["unwrought"], trade["articles"], trade["scrap"]
    uv, av = ut["value"], at["value"]

    def mk(t, market, country):
        return pct(t["value"]["markets"][market]["named"][country])

    def msize(t, market):
        return money(t["value"]["markets"][market]["total"])

    kzcn, kzus, kzru = der["kz_cn_unwrought"], der["kz_us_unwrought"], der["kz_ru_articles"]
    lues, mgcn = der["lu_es_unwrought"], der["mg_cn_unwrought"]
    sal = us["salient"]
    uses25, uses24 = us["uses_2025"]["shares"], us["uses_2024"]["shares"]
    imp21, imp20 = us["import_sources_2021_24"]["shares"], us["import_sources_2020_23"]["shares"]
    imp_ = inputs["census"]["imports"]
    values = {
        "title": escape(TITLE), "deck": escape(DECK), "date": inputs["version"], "trade_year": r["trade_year"], "base_year": r["base_year"],
        "chart_stages": chart_stages(r["leader_by_stage"]), "chart_markets": chart_markets(trade),
        "ore_rows": "\n".join(ore_rows), "lr_rows": "\n".join(lr_rows), "exposure_rows": "\n".join(exposure_rows),
        # ore output
        "o_us": pct(ore["usgs_2024"]["United States"]), "o_us_t": oo["2024"]["rows"]["United States"], "o_world": oo["2024"]["world"],
        "o_br": pct(ore["usgs_2024"]["Brazil"]), "o_cn": pct(ore["usgs_2024"]["China"]), "o_ng": pct(ore["usgs_2024"]["Nigeria"]),
        "o_mz_t": oo["2024"]["rows"]["Mozambique"], "o_us25": pct(ore["usgs_2025"]["United States"]), "o_world25": oo["2025e"]["world"],
        "o_first_us": pct(ore["usgs_2024_first_estimate"]["United States"]), "o_first_us_t": oo["2024_first_estimate"]["rows"]["United States"],
        "o_first_world": oo["2024_first_estimate"]["world"], "o_first_mz": oo["2024_first_estimate"]["rows"]["Mozambique"],
        "o_us23": pct(ore["usgs_2023"]["United States"]),
        "w_us": pct(ore["wmd_2024"]["United States"]), "w_cn": pct(ore["wmd_2024"]["China"]), "w_mz": pct(ore["wmd_2024"]["Mozambique"]),
        "w_br": pct(ore["wmd_2024"]["Brazil"]), "w_ng": pct(ore["wmd_2024"]["Nigeria"]),
        "b_us": pct(ore["bgs_2024"]["United States"]), "b_mz": pct(ore["bgs_2024"]["Mozambique"]), "b_ng": pct(ore["bgs_2024"]["Nigeria"]),
        "w_us_t": f'{g["wmd"]["rows"]["United States"]:,.0f}', "w_mz_t": f'{g["wmd"]["rows"]["Mozambique"]:,.0f}',
        "w_br_t": f'{g["wmd"]["rows"]["Brazil"]:,.0f}', "w_ng_t": f'{g["wmd"]["rows"]["Nigeria"]:,.0f}', "b_ng_t": f'{g["bgs"]["rows"]["Nigeria"]:,.0f}',
        "i_us": pct(der["implied_content"]["United States"], 1), "i_cn": pct(der["implied_content"]["China"], 1),
        "i_br": pct(der["implied_content"]["Brazil"]), "i_ng": pct(der["implied_content"]["Nigeria"]), "i_mz": pct(der["implied_content"]["Mozambique"], 1),
        "t4_us": pct(der["myb_us_2022"]),
        "q_4pct": q("mcs26_4pct"), "q_uncertain": q("myb_uncertain"), "q_revisions": q("mcs26_revisions"), "q_kz_pt": q("mcs26_kz_pt"),
        "q_bert_eq": q("myb_us_bertrandite_eq"), "q_beryl5": q("myb_beryl5"), "q_sales": q("mcs26_sales"), "q_us_prod": q("mcs26_us_prod"), "q_reserves": q("mcs26_reserves"),
        # company
        "c_ore_lb": f'{mt["unyielded_domestic_ore"]["2024"]:,}', "c_ore_t": f'{cmp_["ore_t"]["2024"]:,.0f}',
        "c_prod_lb": f'{mt["beryllium_produced"]["2024"]:,}', "c_prod_t": f'{cmp_["produced_t"]["2024"]:,.0f}',
        "c_prod25_t": f'{cmp_["produced_t"]["2025"]:,.0f}', "c_yield": f'{mt["annual_yield_pct"]["2024"]}%',
        "c_cap24": f'{mt["mill_capacity_pct"]["2024"]}%', "c_cap25": f'{mt["mill_capacity_pct"]["2025"]}%', "c_cap23": f'{mt["mill_capacity_pct"]["2023"]}%',
        "c_res_lb": f'{mt["reserves_proven_probable_million_lb"]["2025"]:.2f}', "c_res_t": f'{cmp_["reserves_t"]:,.0f}',
        "q_mt_largest": q("mt_largest"), "q_mt_hydroxide": q("mt_hydroxide"), "q_mt_elmore": q("mt_elmore"), "q_mt_cbd": q("mt_cbd"),
        "q_mt_75": q("mt_75"), "q_mt_comp": q("mt_competitors"), "q_bert100": q("myb_bertrandite_100"),
        # long run
        "lr_us00": pct(lr["2000"]["usgs_us"]), "lr_bus00": pct(lr["2000"]["bgs_us"]), "lr_cn00": pct(lr["2000"]["usgs_cn"]),
        "lr_bcn00": pct(lr["2000"]["bgs_cn"]), "lr_cn24": pct(lr["2024"]["usgs_cn"]), "lr_bcn24": pct(lr["2024"]["bgs_cn"]),
        "lr_us15": pct(lr["2015"]["usgs_us"]), "lr_bus15": pct(lr["2015"]["bgs_us"]),
        # processing
        "q_three": q("myb_three"), "q_pp_three": q("pp_three"), "q_pp_single": q("pp_single"), "q_ultra": q("pp_ultra"),
        "ec_p_us": f'{ec["processing_global"]["United States"]}%', "ec_p_kz": f'{ec["processing_global"]["Kazakhstan"]}%',
        "ec_p_jp": f'{ec["processing_global"]["Japan"]}%', "ec_p_cn": f'{ec["processing_global"]["China"]}%',
        "ec_e_us": f'{ec["extraction_global"]["United States"]}%', "ec_e_cn": f'{ec["extraction_global"]["China"]}%',
        "ec_s_us": f'{ec["processing_eu_sourcing"]["United States"]}%', "ec_s_kz": f'{ec["processing_eu_sourcing"]["Kazakhstan"]}%',
        "ec_s_jp": f'{ec["processing_eu_sourcing"]["Japan"]}%', "ec_s_cn": f'{ec["processing_eu_sourcing"]["China"]}%',
        "q_ec_ir": q("ec_ir"), "q_ec_trade": q("ec_trade"),
        "q_kz_stock": q("myb_kz_stockpile"), "q_kz94": q("myb_kz_94"), "q_ulba15": q("pp_ulba_2015"),
        "q_cn_plants": q("myb_cn_plants"), "q_cn70": q("myb_cn_70"), "q_cn_half": q("myb_cn_half"), "q_cn15": q("pp_cn_2015"),
        # uses
        "q_cu75": q("myb_cu75"), "q_metal20": q("myb_metal20"), "wu_ox": f'{wu["oxide_ceramics"]}%', "q_props": q("myb_properties"),
        "q_forms": q("mcs26_forms"), "q_subs_metal": q("mcs26_subs_metal"), "q_subs_cu": q("mcs26_subs_cu"), "q_toxic": q("mcs26_toxic"),
        "q_osha": q("osha_cbd"), "q_osha_w": q("osha_workers"),
        "u25_ce": f'{uses25["Consumer electronics"]}%', "u25_ad": f'{uses25["Aerospace and defense"]}%', "u25_ic": f'{uses25["Industrial components"]}%',
        "u25_au": f'{uses25["Automotive electronics"]}%', "u25_en": f'{uses25["Energy"]}%', "u25_se": f'{uses25["Semiconductor"]}%', "u25_ot": f'{uses25["Other"]}%',
        "u24_ce": f'{uses24["Consumer electronics"]}%', "u24_ad": f'{uses24["Aerospace and defense"]}%', "u24_ic": f'{uses24["Industrial components"]}%',
        "u24_ot": f'{uses24["Other"]}%',
        "ecu_ic": f'{ec["uses"]["Industrial components"]}%', "ecu_ad": f'{ec["uses"]["Aerospace and defence"]}%', "ecu_au": f'{ec["uses"]["Automotive"]}%',
        "ecu_ce": f'{ec["uses"]["Consumer electronics"]}%', "ecu_te": f'{ec["uses"]["Telecommunication infrastructure"]}%',
        # unwrought trade
        "uv_world": f'{uv["total"] / 1000:,.1f}', "uv_kz": pct(uv["leader_share"]), "uv_fr": pct(uv["named"]["France"]), "uv_us": pct(uv["named"]["United States"], 1),
        "uv_kz_base": pct(uv["base_year_named"]["Kazakhstan"]), "uv_us_base": pct(uv["base_year_named"]["United States"]),
        "uv_world_base": f'{uv["base_year_total"] / 1000:,.1f}',
        "uv_cn_imp": pct(uv["importers_named"]["China"]), "uv_cn_imp_base": pct(uv["base_year_importers_named"]["China"]),
        "uv_us_imp": pct(uv["importers_named"]["United States"]), "uv_de_imp": pct(uv["importers_named"]["Germany"]),
        "kzcn_t": f'{kzcn["tonnes"]:.1f}', "kzcn_m": f'{kzcn["kusd"] / 1000:.1f}', "kzcn_uv": f'{kzcn["usd_per_t"] / 1e6:.2f}',
        "kzus_t": f'{kzus["tonnes"]:.1f}', "kzus_m": f'{kzus["kusd"] / 1000:.1f}',
        "uw_world": f'{ut["weight"]["total"]:,.0f}', "uw_low": pct(ut["low_price_tonnes_share"]), "uw_low_v": pct(ut["low_price_value_share"], 1),
        "lues_t": f'{lues["tonnes"]:,.0f}', "lues_uv": f'{lues["usd_per_t"]:,}', "mgcn_t": f'{mgcn["tonnes"]:,.0f}', "mgcn_uv": f'{mgcn["usd_per_t"]:,}',
        "low_price": "50,000", "bcma_gross": f'{der["bcma_value_per_kg_gross_2024"]:.0f}', "bcma_uv24": f'{sal["bcma_unit_value_usd_per_kg_be"]["2024"]:,}',
        "uvu_kz": f'{ut["unit_value"]["Kazakhstan"] / 1000:,.0f}', "uva_us": f'{at["unit_value"]["United States"] / 1000:,.0f}',
        "um_cn_kz": mk(ut, "China", "Kazakhstan"), "um_cn_size": msize(ut, "China"), "um_eu_us": mk(ut, "European Union", "United States"),
        "um_eu_size": msize(ut, "European Union"), "um_us_kz": mk(ut, "United States", "Kazakhstan"), "um_us_size": msize(ut, "United States"),
        # articles trade
        "av_world": f'{av["total"] / 1000:,.1f}', "av_us": pct(av["leader_share"]), "av_kz": pct(av["named"]["Kazakhstan"]),
        "av_cn": pct(av["named"]["China"]), "av_gb": pct(av["named"]["United Kingdom"]), "av_lv": pct(av["named"]["Latvia"]),
        "av_us_base": pct(av["base_year_named"]["United States"]), "av_kz_base": pct(av["base_year_named"]["Kazakhstan"]),
        "av_ru_imp": pct(av["importers_named"]["Russia"]), "av_de_imp": pct(av["importers_named"]["Germany"]), "av_jp_imp": pct(av["importers_named"]["Japan"]),
        "kzru_m": f'{kzru["kusd"] / 1000:.1f}',
        "am_eu_us": mk(at, "European Union", "United States"), "am_jp_us": mk(at, "Japan", "United States"), "am_kr_us": mk(at, "South Korea", "United States"),
        "am_cn_us": mk(at, "China", "United States"), "am_in_de": mk(at, "India", "Germany"), "am_in_size": msize(at, "India"),
        "am_us_lv": mk(at, "United States", "Latvia"), "am_us_size": msize(at, "United States"), "am_cn_size": msize(at, "China"),
        "aw_low": pct(at["low_price_tonnes_share"]), "aw_low_v": pct(at["low_price_value_share"], 1),
        "kz_comb": pct(der["kz_metal_combined"]), "us_comb": pct(der["us_metal_combined"]),
        "kz_comb_base": pct(der["kz_metal_combined_base"]), "us_comb_base": pct(der["us_metal_combined_base"]),
        "sv_world": f'{st["value"]["total"] / 1000:,.1f}', "sv_us": pct(st["value"]["leader_share"]), "sv_ca_imp": pct(st["value"]["importers_named"]["Canada"]),
        "nowt_u": pct(ut["flows_without_weight"]), "nowt_a": pct(at["flows_without_weight"]),
        # United States
        "us_prod24": sal["mine_shipments"]["2024"], "us_imp24": sal["imports"]["2024"], "us_exp24": sal["exports"]["2024"],
        "us_imp25": sal["imports"]["2025"], "us_exp25": sal["exports"]["2025"], "us_app25": sal["apparent_consumption"]["2025"],
        "us_nir22": sal["net_import_reliance_pct"]["2022"] + "%", "bcma_uv25": f'{sal["bcma_unit_value_usd_per_kg_be"]["2025"]:,}',
        "bcma_uv21": f'{sal["bcma_unit_value_usd_per_kg_be"]["2021"]:,}',
        "imp21_kz": f'{imp21["Kazakhstan"]}%', "imp21_lv": f'{imp21["Latvia"]}%', "imp21_jp": f'{imp21["Japan"]}%', "imp21_de": f'{imp21["Germany"]}%',
        "imp20_kz": f'{imp20["Kazakhstan"]}%', "imp20_lv": f'{imp20["Latvia"]}%',
        "q_trend": q("mcs26_trend"), "q_dpa": q("mcs26_dpa"), "q_recycling": q("mcs26_recycling"), "q_ndsale": q("myb_ndsale"),
        "q_schedb": q("myb_schedule_b"), "q_bcma85": q("myb_bcma85"), "stock_disp": us["stockpile_fy2025_disposals_t"],
        "c_bcma_kz24": pct(ust["bcma_kz"]["2024"]), "c_bcma_kz25": pct(ust["bcma_kz"]["2025"]), "c_bcma_kz22": pct(ust["bcma_kz"]["2022"]),
        "c_bcma_t24": f'{ust["bcma_t"]["2024"]:.1f}', "c_bcma_t25": f'{ust["bcma_t"]["2025"]:.1f}', "c_bcma_t22": f'{ust["bcma_t"]["2022"]:.1f}',
        "c_strip_t22": f'{ust["strip_t"]["2022"]:,.0f}', "c_strip_t24": f'{ust["strip_t"]["2024"]:,.0f}', "c_strip_t25": f'{ust["strip_t"]["2025"]:,.0f}',
        "c_strip_jp22": pct(ust["strip_jp"]["2022"]), "c_strip_jp24": pct(ust["strip_jp"]["2024"]), "c_strip_de24": pct(ust["strip_de"]["2024"]),
        "c_strip_jp25": pct(ust["strip_jp"]["2025"]),
        "c_oth_imp": f'{ust["other_imp_usd"] / 1e6:.1f}', "c_oth_kz": pct(ust["other_imp_kz"]), "c_oth_lv": pct(ust["other_imp_lv"]),
        "c_oth_kz_m": f'{ust["other_imp_kz_usd"] / 1e6:.1f}', "c_bcma_kz_m": f'{ust["bcma_kz_usd_2024"] / 1e6:.1f}',
        "c_exp24": f'{ust["other_exp_usd"]["2024"] / 1e6:.1f}', "c_exp25": f'{ust["other_exp_usd"]["2025"] / 1e6:.1f}',
        "c_exp_jp": pct(ust["other_exp_jp"]), "c_exp_de": pct(ust["other_exp_de"]),
        # customs
        "hs_8112": escape(inputs["hs"]["8112"]), "hs_2617": escape(inputs["hs"]["2617"]), "hs_2825": escape(inputs["hs"]["2825"]),
        "hs_7405": escape(inputs["hs"]["7405"]),
        "trade_rows": "\n".join(trade_rows), "value_year": tyear,
        "references": "\n".join(f'    <li><a href="{escape(s["url"], quote=True)}">{escape(s["title"])}</a> · {escape(s["vintage"])}</li>' for s in src.values()),
    }
    labels = {"mcs2026": "USGS, beryllium, 2026 edition", "mcs2025": "USGS, beryllium, 2025 edition", "mcs2022": "USGS, 2022 edition",
              "mcs2017": "USGS, 2017 edition", "mcs2012": "USGS, 2012 edition", "mcs2002": "USGS, 2002 edition",
              "myb2022": "USGS Minerals Yearbook 2022, beryllium", "pp1802e": "USGS Professional Paper 1802-E",
              "wmd": "World Mining Data, table 6.4", "bgs": "BGS World Mineral Statistics", "ec_crm_2023": "European Commission, critical raw materials study (2023)",
              "materion_10k": "Materion annual report for 2025 (company statement)", "osha": "OSHA, beryllium",
              "census": "US Census Bureau trade records", "wco_ch26": "WCO, HS 2017, Chapter 26", "wco_ch28": "WCO, HS 2017, Chapter 28",
              "wco_ch74": "WCO, HS 2017, Chapter 74", "wco_ch81_2017": "WCO, HS 2017, Chapter 81", "wco_ch81_2022": "WCO, HS 2022, Chapter 81",
              "baci": "CEPII BACI V202601"}
    values.update({"s_" + k: link(src, k, v) for k, v in labels.items()})
    return Template(TEMPLATE.read_text(encoding="utf-8")).substitute(values)


def build():
    inputs = load(INPUTS)
    results = evaluate(inputs)
    t, ore, ec = results["trade"], results["ore"], inputs["ec_2016_2020"]
    data = {
        "title": "Beryllium", "h1": TITLE, "deck": DECK, "published": True, "version": inputs["version"],
        "chokepoint": {
            "product": "Beryllium metal, oxide and beryllium-copper master alloy", "stage": "Ore and its conversion to beryllium hydroxide and products",
            "mechanism": "capability",
            "physics": ("Bertrandite (Utah) and beryl (elsewhere) are converted to beryllium hydroxide, then to metal, oxide and beryllium-copper "
                        "master alloy. USGS names three countries that turn ore into beryllium products: the United States, China and Kazakhstan; "
                        "75% of world use is copper alloys holding 0.2% to 2% beryllium (USGS, citing a 2014 source)"),
            "holder": "United States (ore output and processing, one company); Kazakhstan (unwrought beryllium exports)",
            "share": (f'United States {pct(ore["usgs_2024"]["United States"])} of 2024 ore output in beryllium content (USGS; '
                      f'{pct(ore["wmd_2024"]["United States"])} by gross weight of concentrate, World Mining Data; {pct(ore["bgs_2024"]["United States"])}, BGS); '
                      f'United States {ec["processing_global"]["United States"]}% and Kazakhstan {ec["processing_global"]["Kazakhstan"]}% of processing '
                      f'(2016-2020, European Commission); Kazakhstan {pct(t["unwrought"]["value"]["leader_share"])} of unwrought beryllium exports and '
                      f'China {pct(t["unwrought"]["value"]["importers_named"]["China"])} of imports by value; United States '
                      f'{pct(t["articles"]["value"]["leader_share"])} of other beryllium articles exports by value ({results["trade_year"]}, BACI)'),
            "control": "—", "conf": "estimate",
        },
        "related": [{"href": "../defence-chain/defence-chain", "label": "Defence chain"},
                    {"href": "../aerospace-chain/aerospace-chain", "label": "Aerospace chain"},
                    {"href": "../copper-chain/copper-chain", "label": "Copper chain"}],
        "sources": inputs["sources"],
        "inputs": {k: inputs[k] for k in inputs if k not in ("sources", "version", "note")},
        "results": results,
    }
    OUT.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
    ARTICLE.write_text(render(inputs, results), encoding="utf-8", newline="\n")
    print("wrote beryllium_chain.json and beryllium-chain.html: United States %s of 2024 ore output (USGS, content), %s (World Mining Data, weight); "
          "Kazakhstan %s of unwrought exports by value" % (pct(ore["usgs_2024"]["United States"]), pct(ore["wmd_2024"]["United States"]),
                                                          pct(t["unwrought"]["value"]["leader_share"])))


if __name__ == "__main__":
    build()
