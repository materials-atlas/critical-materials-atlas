"""Build the static magnesium study and its evidence JSON.

Inputs: evidence_inputs.json (source tables and quotations transcribed and checked 29 November 2026),
article.html.in, out/magnesium_exposure.json (trade by weight and each market's suppliers, written by
extract_exposure.py) and out/magnesium_trade.json (trade by value, written earlier by extract_baci.py). No network
access. Run from the repository root:
    python magnesium-chain/record_magnesium.py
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
EXPOSURE = HERE / "out" / "magnesium_exposure.json"
TRADE = HERE / "out" / "magnesium_trade.json"
OUT = HERE / "out" / "magnesium_chain.json"
ARTICLE = HERE / "magnesium-chain.html"

TITLE = "The EU bought 95% of its magnesium metal from China in 2025, by mass of goods, and has made no primary magnesium since 2002"
DECK = ("Magnesium metal is made in China mostly from dolomite by the Pidgeon process, an industry apart from magnesite, the mineral this "
        "atlas counts for magnesium. On USGS figures China made 88% of primary metal in 2024, and it shipped 76% of traded pure "
        "unwrought magnesium (at least 99.8%) by weight. The United States, which has levied anti-dumping duties on Chinese pure "
        "magnesium since 1997, bought 2% of its imports of pure magnesium from China in 2024, by weight.")
PRODUCTS = ("unwrought", "alloys", "powders", "magnesia", "magnesite")
MARKETS = ("United States", "European Union", "Japan", "South Korea", "India", "China")
EU_MEMBERS = ("Austria", "Belgium", "Bulgaria", "Croatia", "Cyprus", "Czechia", "Denmark", "Estonia", "Finland", "France", "Germany", "Greece",
              "Hungary", "Ireland", "Italy", "Latvia", "Lithuania", "Luxembourg", "Malta", "Netherlands", "Poland", "Portugal", "Romania",
              "Slovakia", "Slovenia", "Spain", "Sweden")
# the atlas's own top-miner fact for magnesium (out/data.json, World Mining Data, magnesite, 2024): the one share a page
# sentence may tie to China and to mining
TOP_MINER, TOP_MINER_SHARE = "China", 67
# the previous page's heading, quoted in the revision note with its own dash
OLD_TITLE = "One country makes almost all the magnesium — and once switched it off"
NAVY, TEAL, AMBER, GREY, INK, RULE = "#15323a", "#0e7c74", "#b7791f", "#aab5ba", "#1a1f24", "#e6e9e8"
FONT = "font-family:Inter,system-ui,Segoe UI,Arial,sans-serif"


def load(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def pct(x, places=0):
    return f"{100 * x:.{places}f}%"


def share_text(x):
    """A market share as printed: a share that rounds to 100% without being whole reads 'over 99%'."""
    return "over 99%" if 0.995 <= x < 1 else pct(x)


def row(label, cells, numeric=True):
    cls = ' class="n"' if numeric else ""
    return (f'<tr><th scope="row">{escape(str(label))}</th>'
            + "".join(f"<td{cls}>{escape(str(c))}</td>" for c in cells) + "</tr>")


def table_shares(rows, world, name, tol):
    """Shares of the sum of the country rows. USGS rounds world totals to two or three significant figures, so the
    sum is the consistent denominator; it must stay within tol of the published total."""
    total = sum(rows.values())
    if abs(total / world - 1) > tol:
        raise SystemExit(f"magnesium: the {name} country rows do not add to the published world total")
    return {c: v / total for c, v in rows.items()}, total


def evaluate(inputs):
    mo, mh, go = inputs["metal_output"], inputs["metal_history"], inputs["magnesite_output"]
    metal = {}
    for k in ("2024", "2025e", "2024_first_estimate", "capacity_2025", "capacity_2024"):
        share, total = table_shares(mo[k]["rows"], mo[k]["world"], "metal " + k, 0.05)
        metal[k] = {"share": share, "sum": total}
    history = {}
    for y, rec in mh["years"].items():
        share, total = table_shares(rec["rows"], rec["world"], "yearbook " + y, 0.01)
        history[y] = {"china": share["China"], "sum": total, "china_t": rec["rows"]["China"]}
    history["2024"] = {"china": metal["2024"]["share"]["China"], "sum": metal["2024"]["sum"] * 1000, "china_t": mo["2024"]["rows"]["China"] * 1000}
    history["2025e"] = {"china": metal["2025e"]["share"]["China"], "sum": metal["2025e"]["sum"] * 1000, "china_t": mo["2025e"]["rows"]["China"] * 1000}
    cap = {"china_2025": metal["capacity_2025"]["share"]["China"], "china_2024": metal["capacity_2024"]["share"]["China"],
           "china_2023": mh["capacity_2023"]["china"] / mh["capacity_2023"]["world"],
           "util_china_2025": mo["2025e"]["rows"]["China"] / mo["capacity_2025"]["rows"]["China"],
           "util_world_2025": metal["2025e"]["sum"] / metal["capacity_2025"]["sum"],
           "util_china_2023": mh["years"]["2023"]["rows"]["China"] / mh["capacity_2023"]["china"]}
    pr = inputs["process"]
    shaanxi_2019 = pr["myb2019_shaanxi_t"] / pr["myb2019_china_t"]

    magnesite = {}
    for k in ("2024", "2025e", "2024_first_estimate"):
        share, total = table_shares(go[k]["rows"], go[k]["world"], "magnesite " + k, 0.015)
        magnesite[k] = {"share": share, "sum": total}
    w = go["wmd_2024"]
    if abs(sum(w["rows"].values()) / w["world"] - 1) > 0.001:
        raise SystemExit("magnesium: the World Mining Data magnesite rows do not add to its total")
    wmd = {c: v / w["world"] for c, v in w["rows"].items()}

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
            top = rec["top"][0] if rec["top"] else {"name": "none", "share": 0.0}
            own = market == now["world_leader"] or (market == "European Union" and now["world_leader"] in EU_MEMBERS)
            markets[market] = {"tonnes": rec["tonnes"], "from_world_leader": None if own else rec["share_from_world_leader"],
                               "from_china": rec["share_from_china"], "largest_supplier": top["name"], "largest_supplier_share": top["share"],
                               "suppliers": [(t["name"], t["share"]) for t in rec["top"]], "named": rec["named"],
                               "base_year_from_china": then["markets"][market]["share_from_china"]}
        trade[key] = {"label": exposure["products"][key]["label"], "codes": exposure["products"][key]["codes"],
                      "world_tonnes": world["tonnes"], "leader": now["world_leader"], "leader_share": world["top"][0]["share"],
                      "named": world["named"], "base_year_named": then["world"]["named"], "base_year_leader": then["world_leader"],
                      "flows_without_weight": world["flows_without_weight"],
                      "top_exporters": [(t["name"], t["share"]) for t in world["top"]],
                      "top_importers": [(t["name"], t["share"]) for t in now["importers"]["top"]],
                      "china_export_share": now["china_exports_t"] / world["tonnes"], "china_exports_t": now["china_exports_t"],
                      "china_destinations": [(t["name"], t["share"]) for t in now["china_destinations"]["top"]],
                      "markets": markets}
    mt = exposure["metal"]
    eu_from_china = {y: mt[y]["eu_imports_from_china_t"] / mt[y]["eu_imports_t"] for y in years}
    derived = {
        "china_metal_exports_t": mt[year]["china_exports_t"],
        "china_metal_exports_over_output": mt[year]["china_exports_t"] / (mo["2024"]["rows"]["China"] * 1000),
        "eu_metal_from_china": eu_from_china,
        "eu_metal_imports_t": {y: mt[y]["eu_imports_t"] for y in years},
        "eu_metal_imports_from_china_t": {y: mt[y]["eu_imports_from_china_t"] for y in years},
        "shaanxi_share_2019": shaanxi_2019,
    }

    u, a, p, mg, ms = (trade[k] for k in PRODUCTS)
    stages = [
        ("Magnesite output, gross weight, 2024", magnesite["2024"]["share"]["China"], "USGS", NAVY),
        ("Magnesite output, 2024", wmd["China"], "World Mining Data", NAVY),
        ("Magnesite exports, by weight, " + year, ms["china_export_share"], "BACI", NAVY),
        ("Magnesia exports, by weight, " + year, mg["china_export_share"], "BACI", NAVY),
        ("Primary metal output, 2024", metal["2024"]["share"]["China"], "USGS", TEAL),
        ("Primary metal capacity, 2025", cap["china_2025"], "USGS", TEAL),
        ("Unwrought magnesium (99.8%) exports, by weight, " + year, u["china_export_share"], "BACI", TEAL),
        ("Other unwrought magnesium exports, by weight, " + year, a["china_export_share"], "BACI", TEAL),
        ("Powder and granule exports, by weight, " + year, p["china_export_share"], "BACI", TEAL),
    ]

    us = trade["unwrought"]["markets"]["United States"]
    big4 = [u["markets"][m]["from_china"] for m in ("European Union", "Japan", "South Korea", "India")]
    c21 = mh["china_2021_by_edition"]
    checks = [
        (round(100 * metal["2024"]["share"]["China"]) == 88 and round(100 * metal["2025e"]["share"]["China"]) == 88,
         "China's primary metal share no longer reads 88% in 2024 and 2025"),
        (sorted(mo["2024"]["rows"], key=mo["2024"]["rows"].get, reverse=True)[:2] == ["China", "Russia"], "the order of the two leading metal producers has changed"),
        (round(100 * cap["china_2025"]) == 84 and 0.6 < cap["util_china_2025"] < 0.7, "the capacity share or China's capacity use has changed"),
        (round(100 * metal["2024_first_estimate"]["share"]["China"]) == 91 and mo["2024_first_estimate"]["rows"]["Russia"] < mo["2024"]["rows"]["Russia"] / 3,
         "the revision sentence for 2024 metal output no longer matches the two editions"),
        (all(0.85 < history[y]["china"] < 0.90 for y in ("2019", "2020", "2021", "2022", "2023")), "China's 2019 to 2023 metal shares are no longer between 86% and 89%"),
        (c21["myb2023"]["value_kt"] < mh["years"]["2020"]["rows"]["China"] / 1000 and c21["myb2021"]["value_kt"] > c21["myb2023"]["value_kt"],
         "the sentence on the revised 2021 figure for China no longer matches"),
        (round(100 * magnesite["2024"]["share"]["China"]) == 61 and round(100 * wmd["China"]) == TOP_MINER_SHARE,
         "the two magnesite shares for China no longer read 61% (USGS) and 67% (World Mining Data)"),
        (round(100 * shaanxi_2019) == 53, "the Shaanxi share of 2019 output no longer reads 53%"),
        (all(trade[k]["leader"] == "China" for k in PRODUCTS), "China is no longer the leading exporter of every form"),
        (round(100 * u["china_export_share"]) == 76 and round(100 * a["china_export_share"]) == 58 and round(100 * p["china_export_share"]) == 80,
         "China's export shares of the three metal forms no longer read 76%, 58% and 80%"),
        (u["china_export_share"] < metal["2024"]["share"]["China"], "China's share of unwrought exports is no longer below its share of output"),
        (min(big4) >= 0.875 and round(100 * u["markets"]["European Union"]["from_china"]) == 88, "the EU, Japan, South Korea or India no longer bought 88% or more of their unwrought magnesium from China"),
        (round(100 * us["from_china"]) == 2 and us["largest_supplier"] == "Israel" and us["suppliers"][1][0] == "Turkey",
         "the United States no longer bought 2% from China and most from Israel and Turkey"),
        (all(trade[k]["markets"]["European Union"]["from_china"] > 0.9 for k in ("alloys", "powders")), "the EU no longer bought over 90% of its alloys and powders from China"),
        (trade["alloys"]["markets"]["United States"]["largest_supplier"] == "South Korea" and trade["powders"]["markets"]["United States"]["largest_supplier"] == "Austria",
         "the United States' largest suppliers of alloys or powders have changed"),
        (round(100 * mg["china_export_share"]) == 60 and mg["markets"]["European Union"]["largest_supplier"] == "China"
         and all(mg["markets"][m]["from_china"] > 0.8 for m in ("Japan", "South Korea", "India")), "the magnesia trade sentences no longer match"),
        (round(100 * ms["china_export_share"]) == 92 and ms["china_destinations"][0][0] == "Indonesia" and round(100 * ms["base_year_named"]["China"]) == 54
         and ms["markets"]["European Union"]["largest_supplier"] == "Turkey", "the magnesite trade sentences no longer match"),
        (0.35 < derived["china_metal_exports_over_output"] < 0.45, "China's metal exports are no longer about two-fifths of its output"),
        (derived["eu_metal_imports_from_china_t"]["2021"] > derived["eu_metal_imports_from_china_t"]["2020"]
         and derived["eu_metal_imports_from_china_t"]["2022"] > derived["eu_metal_imports_from_china_t"]["2021"],
         "EU imports from China no longer rose from 2020 to 2021 and 2022"),
        (inputs["europe"]["scrreen_mg_eu"]["suppliers"]["China"] == 0.97 and inputs["europe"]["scrreen_mgs_eu"]["import_reliance"] == 0.0,
         "the EU sourcing figures were changed"),
        (abs(sum(inputs["uses"]["eu_end_use"][k] for k in inputs["uses"]["eu_end_use"] if k != "note") - 1) < 0.005, "the EU end-use shares no longer add to 100%"),
    ]
    for ok, message in checks:
        if not ok:
            raise SystemExit("magnesium page text no longer matches the data: " + message)
    return {"trade_year": int(year), "base_year": int(base), "metal": metal, "metal_history": history, "capacity": cap,
            "magnesite": magnesite, "magnesite_wmd_2024": wmd, "trade_by_weight": trade, "derived": derived,
            "china_by_stage": [{"stage": st, "share": v, "source": src, "colour": col} for st, v, src, col in stages]}


def link(sources, key, label=None):
    src = sources[key]
    return f'<a href="{escape(src["url"], quote=True)}">{escape(label or src["title"])}</a>.'


def bar(x, y, w, h, fill, title):
    w = max(w, 1.0)
    r = min(3, w / 2)
    d = f"M{x} {y}h{w - r:.1f}a{r} {r} 0 0 1 {r} {r}v{h - 2 * r:.1f}a{r} {r} 0 0 1 -{r} {r}h-{w - r:.1f}z"
    return f'<path d="{d}" fill="{fill}"><title>{escape(title)}</title></path>'


def chart_stages(stages):
    """China's share at each stage, one bar per stage, label above the bar."""
    left, plot, h, y = 6, 420, 14, 6
    body = []
    for st in stages:
        body.append(f'<text x="{left}" y="{y + 11}" fill="{INK}">{escape(st["stage"])} ({escape(st["source"])})</text>')
        y += 16
        w = st["share"] * plot
        body.append(bar(left, y, w, h, st["colour"], f'China, {st["stage"].lower()}: {st["share"]:.0%} ({st["source"]})'))
        body.append(f'<text x="{left + max(w, 1) + 6:.1f}" y="{y + 11}" fill="{INK}" font-weight="600">{st["share"]:.0%}</text>')
        y += h + 12
    return (f'<svg viewBox="0 0 520 {y}" role="img" aria-label="China\'s share at each stage of the magnesium chain" style="{FONT};font-size:12.5px">'
            + "".join(body) + "</svg>")


def chart_history(history):
    """China's share of primary metal output by year, one column per year."""
    years = ["2019", "2020", "2021", "2022", "2023", "2024", "2025e"]
    base, top, colw, gap, left = 190, 20, 46, 22, 30
    scale = (base - top) / 1.0
    body = [f'<line x1="{left - 6}" x2="{left + len(years) * (colw + gap)}" y1="{base}" y2="{base}" stroke="{RULE}"/>']
    for i, y in enumerate(years):
        x = left + i * (colw + gap)
        v = history[y]["china"]
        hgt = v * scale
        fill = GREY if y == "2025e" else TEAL
        label = "2025 (est.)" if y == "2025e" else y
        src = "USGS Minerals Yearbook 2023" if y < "2024" else "USGS Mineral Commodity Summaries 2026"
        body.append(f'<rect x="{x}" y="{base - hgt:.1f}" width="{colw}" height="{hgt:.1f}" rx="3" fill="{fill}"><title>{escape(label)}: China {v:.0%} '
                    f'of primary magnesium output ({escape(src)})</title></rect>')
        body.append(f'<text x="{x + colw / 2}" y="{base - hgt - 6:.1f}" fill="{INK}" font-weight="600" text-anchor="middle">{v:.0%}</text>')
        body.append(f'<text x="{x + colw / 2}" y="{base + 16}" fill="{INK}" text-anchor="middle">{escape(label)}</text>')
    width = left + len(years) * (colw + gap)
    return (f'<svg viewBox="0 0 {width} {base + 26}" role="img" aria-label="China\'s share of primary magnesium output, 2019 to 2025" '
            f'style="{FONT};font-size:12.5px">' + "".join(body) + "</svg>")


def chart_markets(trade):
    """Share of each market's imports, by weight, bought from China, for four products."""
    left, plot, h, step, head = 118, 300, 14, 19, 26
    body, y = [], 4
    for key in ("unwrought", "alloys", "powders", "magnesia"):
        t = trade[key]
        body.append(f'<text x="4" y="{y + 14}" fill="{INK}" font-weight="600">{escape(t["label"])}: share bought from China</text>')
        y += head
        for market in MARKETS:
            v = t["markets"][market]["from_world_leader"]
            body.append(f'<text x="{left - 8}" y="{y + 11}" fill="{INK}" text-anchor="end">{escape(market)}</text>')
            if v is None:
                body.append(f'<text x="{left + 6}" y="{y + 11}" fill="{INK}" font-style="italic">own exporter</text>')
            else:
                w = max(v * plot, 1.0)
                body.append(bar(left, y, w, h, TEAL, f'{market}: {v:.0%} of imports of {t["label"].lower()} from China'))
                body.append(f'<text x="{left + w + 6:.1f}" y="{y + 11}" fill="{INK}">{v:.0%}</text>')
            y += step
        y += 10
    return (f'<svg viewBox="0 0 520 {y}" role="img" aria-label="Share of imports bought from China, by market" style="{FONT};font-size:12.5px">'
            f'<line x1="{left}" x2="{left}" y1="24" y2="{y - 8}" stroke="{RULE}"/>' + "".join(body) + "</svg>")


def render(inputs, r, e):
    src = inputs["sources"]
    mo, mh, go, pr = inputs["metal_output"], inputs["metal_history"], inputs["magnesite_output"], inputs["process"]
    eu, ep, cm, uses, us = inputs["europe"], inputs["episode_2021"], inputs["china_market"], inputs["uses"], inputs["united_states"]
    metal, cap, mag, wmd, trade, der = r["metal"], r["capacity"], r["magnesite"], r["magnesite_wmd_2024"], r["trade_by_weight"], r["derived"]
    hist = r["metal_history"]

    def q(text):
        return escape(text, quote=False)

    s24, s25, c25 = mo["2024"]["rows"], mo["2025e"]["rows"], mo["capacity_2025"]["rows"]
    order = sorted(s24, key=s24.get, reverse=True)
    metal_rows = [row(c, [f'{s24[c]:,}', f'{s25[c]:,}', pct(metal["2024"]["share"][c]), f'{c25[c]:,}']) for c in order]
    metal_rows.append(row("United States", ["0", "0", "0%", f'{c25["United States"]:,}']))
    metal_rows.append(row("Other countries", ["0", "0", "0%", f'{c25["Other countries"]:,}']))
    metal_rows.append(row("Sum of country rows", [f'{metal["2024"]["sum"]:,}', f'{metal["2025e"]["sum"]:,}', "100%", f'{metal["capacity_2025"]["sum"]:,}']))
    metal_rows.append(row("World total as published (rounded)", [f'{mo["2024"]["world"]:,}', f'{mo["2025e"]["world"]:,}', "", f'{mo["capacity_2025"]["world"]:,}']))

    g24, wr = go["2024"]["rows"], go["wmd_2024"]["rows"]
    gorder = [c for c in sorted(g24, key=g24.get, reverse=True) if c != "Other countries"]
    magnesite_rows = [row(c, [f'{g24[c]:,}', pct(mag["2024"]["share"][c]), f'{wr.get(c, 0) / 1000:,.0f}', pct(wmd.get(c, 0))]) for c in gorder]
    magnesite_rows.append(row("United States", ["withheld", "not in total", f'{wr["United States"] / 1000:,.0f}', pct(wmd["United States"])]))
    other_wmd = sum(v for c, v in wr.items() if c not in g24 and c != "United States")
    magnesite_rows.append(row("Other countries", [f'{g24["Other countries"]:,}', pct(mag["2024"]["share"]["Other countries"]),
                                                  f'{other_wmd / 1000:,.0f}', pct(other_wmd / go["wmd_2024"]["world"])]))
    magnesite_rows.append(row("Sum of rows", [f'{mag["2024"]["sum"]:,}', "100%", f'{go["wmd_2024"]["world"] / 1000:,.0f}', "100%"]))

    def cell(t, market):
        m = t["markets"][market]
        text = "own exporter" if m["from_world_leader"] is None else share_text(m["from_world_leader"])
        if m["from_world_leader"] is not None and m["largest_supplier"] != t["leader"]:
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

    u, a, p, mg, ms = (trade[k] for k in PRODUCTS)

    def mk(t, market, country):
        return share_text(t["markets"][market]["named"][country])

    years_h = ("2019", "2020", "2021", "2022", "2023")
    eui, euc = der["eu_metal_imports_t"], der["eu_metal_imports_from_china_t"]
    ms_dest = dict(ms["china_destinations"])
    values = {
        "title": escape(TITLE), "deck": escape(DECK), "date": inputs["version"], "trade_year": r["trade_year"], "base_year": r["base_year"],
        "chart_stages": chart_stages(r["china_by_stage"]), "chart_history": chart_history(hist), "chart_markets": chart_markets(trade),
        "metal_rows": "\n".join(metal_rows), "magnesite_rows": "\n".join(magnesite_rows), "exposure_rows": "\n".join(exposure_rows),
        # metal output
        "m_cn24": pct(metal["2024"]["share"]["China"]), "m_cn25": pct(metal["2025e"]["share"]["China"]), "m_cn24_t": f'{s24["China"]:,}',
        "m_ru24": pct(metal["2024"]["share"]["Russia"]), "m_br24": pct(metal["2024"]["share"]["Brazil"], 1), "m_il24": pct(metal["2024"]["share"]["Israel"], 1),
        "m_kz24": pct(metal["2024"]["share"]["Kazakhstan"], 1), "m_world24": f'{mo["2024"]["world"]:,}', "m_world25": f'{mo["2025e"]["world"]:,}',
        "m_sum24": f'{metal["2024"]["sum"]:,}',
        "cap_cn25": pct(cap["china_2025"]), "cap_cn25_t": f'{c25["China"]:,}', "cap_world25": f'{metal["capacity_2025"]["sum"]:,}',
        "cap_us25": f'{c25["United States"]:,}', "util_cn25": pct(cap["util_china_2025"]), "util_w25": pct(cap["util_world_2025"]),
        "cap_cn24_t": f'{mo["capacity_2024"]["rows"]["China"]:,}', "cap_cn23": pct(cap["china_2023"]), "util_cn23": pct(cap["util_china_2023"]),
        "m_rev": q(mo["revision_quote"]), "m_first_world": f'{mo["2024_first_estimate"]["world"]:,}',
        "m_first_ru": f'{mo["2024_first_estimate"]["rows"]["Russia"]:,}', "m_now_ru": f'{s24["Russia"]:,}',
        "m_cn24_first": pct(metal["2024_first_estimate"]["share"]["China"]),
        "h_min": pct(min(hist[y]["china"] for y in years_h)), "h_max": pct(max(hist[y]["china"] for y in years_h)),
        "h_23": pct(hist["2023"]["china"]), "h_23_t": f'{mh["years"]["2023"]["rows"]["China"] / 1000:,.1f}',
        "c21_mcs22": f'{mh["china_2021_by_edition"]["mcs2022"]["value_kt"]:,}', "c21_myb21": f'{mh["china_2021_by_edition"]["myb2021"]["value_kt"]:,}',
        "c21_myb23": f'{mh["china_2021_by_edition"]["myb2023"]["value_kt"]:,.1f}', "c20_myb23": f'{mh["years"]["2020"]["rows"]["China"] / 1000:,.0f}',
        "c20_mcs22": f'{mh["china_2020_by_edition"]["mcs2022_kt"]:,}',
        "scr_stats": q(pr["scrreen_statistics"]), "vsmpo": q(pr["myb2021_vsmpo"]), "halides": q(pr["myb2022_halides"]),
        # process
        "scr_pidgeon": q(pr["scrreen_pidgeon_china"]), "scr_dolomite": q(pr["scrreen_dolomite"]), "scr_silico": q(pr["scrreen_silicothermic"]),
        "myb_recovered": q(pr["myb2022_recovered"]), "myb_pidgeon": q(pr["myb2019_pidgeon"]),
        "in_dol": f'{pr["scrreen_inputs"]["dolomite_kg_per_kg"]}', "in_fesi": f'{pr["scrreen_inputs"]["ferrosilicon_kg_per_kg"]}',
        "in_kwh": f'{pr["scrreen_inputs"]["direct_electricity_kwh_per_t"]:,}', "in_co2": f'{pr["scrreen_inputs"]["co2e_kg_per_kg"]}',
        "semicoke": q(pr["myb2022_semicoke"]), "fugu": q(pr["myb2019_fugu"]), "shaanxi19": pct(der["shaanxi_share_2019"]),
        "shaanxi19_t": f'{pr["myb2019_shaanxi_t"]:,}', "china19_t": f'{pr["myb2019_china_t"]:,}', "scr_prov": q(pr["scrreen_provinces_2015"]),
        "liaoning": q(pr["mcs_comp_liaoning"]), "consolidation": q(pr["mcs_comp_consolidation"]), "resources": q(pr["mcs_resources"]),
        "utah": q(us["utah"]), "ngu": q(eu["ngu_closure"]), "ea_closure": q(eu["ea_closure"]), "no_ore": q(pr["scrreen_no_ore_imports"]),
        # magnesite
        "g_cn24": pct(mag["2024"]["share"]["China"]), "g_cn25": pct(mag["2025e"]["share"]["China"]), "g_world": f'{mag["2024"]["sum"] / 1000:.1f}',
        "g_br": pct(mag["2024"]["share"]["Brazil"]), "g_ru": pct(mag["2024"]["share"]["Russia"]), "g_tr": pct(mag["2024"]["share"]["Turkey"]),
        "g_cn_t": f'{g24["China"] / 1000:.1f}', "g_ru_t": f'{g24["Russia"] / 1000:.2f}', "g_rev": q(go["revision_quote"]),
        "g_cn24_first": pct(mag["2024_first_estimate"]["share"]["China"]), "g_ru_first_t": f'{go["2024_first_estimate"]["rows"]["Russia"] / 1000:.1f}',
        "wmd_cn": pct(wmd["China"]), "wmd_world": f'{go["wmd_2024"]["world"] / 1e6:.1f}', "wmd_cn_t": f'{wr["China"] / 1e6:.1f}',
        "wmd_ru_t": f'{wr["Russia"] / 1e6:.2f}', "g_ru_diff": f'{(g24["Russia"] * 1000 - wr["Russia"]) / 1e6:.1f}', "wmd_us_t": f'{wr["United States"] / 1000:,.0f}',
        "mgs_use": q(pr["scrreen_magnesite_use"]),
        "mgs_steel": pct(uses["scrreen_mgs_eu_end_use"]["Steel making"]), "mgs_agri": pct(uses["scrreen_mgs_eu_end_use"]["Agriculture"]),
        "mgs_paper": pct(uses["scrreen_mgs_eu_end_use"]["Paper industry"]), "mgs_cement": pct(uses["scrreen_mgs_eu_end_use"]["Cement making"]),
        "mgs_eu_sk": pct(eu["scrreen_mgs_eu"]["suppliers"]["Slovakia"]), "mgs_eu_at": pct(eu["scrreen_mgs_eu"]["suppliers"]["Austria"]),
        "mgs_eu_es": pct(eu["scrreen_mgs_eu"]["suppliers"]["Spain"]), "mgs_eu_gr": pct(eu["scrreen_mgs_eu"]["suppliers"]["Greece"]),
        "mgs_eu_ir": pct(eu["scrreen_mgs_eu"]["import_reliance"]), "mgs_global_cn": pct(eu["scrreen_mgs_eu"]["global_china"]),
        "mg_eu_cn": pct(eu["scrreen_mg_eu"]["suppliers"]["China"]), "mg_eu_ir": pct(eu["scrreen_mg_eu"]["import_reliance"]),
        "mg_eu_cons": f'{eu["scrreen_mg_eu"]["eu_consumption_t"] / 1000:,.0f}',
        # magnesia and magnesite trade
        "mg_world": f'{mg["world_tonnes"] / 1e6:.1f}', "mg_cn": pct(mg["china_export_share"]), "mg_tr": pct(mg["named"]["Turkey"]),
        "mg_br": pct(mg["named"]["Brazil"]), "mg_eu": mk(mg, "European Union", "China"), "mg_eu_tr": mk(mg, "European Union", "Turkey"),
        "mg_jp": mk(mg, "Japan", "China"), "mg_kr": mk(mg, "South Korea", "China"), "mg_in": mk(mg, "India", "China"), "mg_us": mk(mg, "United States", "China"),
        "mg_cn_base": pct(mg["base_year_named"]["China"]), "mg_eu_base": pct(mg["markets"]["European Union"]["base_year_from_china"]),
        "ms_world": f'{ms["world_tonnes"] / 1e6:.1f}', "ms_cn": pct(ms["china_export_share"]), "ms_cn_base": pct(ms["base_year_named"]["China"]),
        "ms_cn_id": pct(ms_dest["Indonesia"]), "ms_cn_jp": pct(ms_dest["Japan"]), "ms_eu_tr": mk(ms, "European Union", "Turkey"),
        "ms_eu_t": f'{ms["markets"]["European Union"]["tonnes"] / 1000:,.0f}', "ms_cn_t": f'{ms["china_exports_t"] / 1e6:.1f}',
        "us_crude": q(us["comp_crude_magnesite"]), "us_dbm": q(us["comp_dbm"]),
        # uses
        "scr_thirds": q(uses["scrreen_thirds"]), "ea_world": q(uses["ea_world"]["text"]),
        "eu_auto": pct(uses["eu_end_use"]["Transportation (automotive)"]), "eu_pack": pct(uses["eu_end_use"]["Packaging"]),
        "eu_constr": pct(uses["eu_end_use"]["Construction"]), "eu_desulf": pct(uses["eu_end_use"]["Desulphurisation"]),
        "eu_transp": pct(uses["eu_end_use"]["Transportation (air, marine and other)"]),
        "us_uses25": q(us["uses_2025"]), "us_sec25": q(us["secondary_2025"]), "us_uses22": q(us["uses_2022"]),
        "myb_alloy": q(uses["myb2022_alloy"]), "scr_sub": q(uses["scrreen_substitution"]), "sub_cast": q(uses["mcs_sub_castings"]),
        "sub_desulf": q(uses["mcs_sub_desulf"]),
        # metal trade
        "u_world": f'{u["world_tonnes"] / 1000:,.0f}', "u_cn": pct(u["china_export_share"]), "u_il": pct(u["named"]["Israel"]),
        "u_nl": pct(u["named"]["Netherlands"], 1), "u_tr": pct(u["named"]["Turkey"], 1), "u_cn_base": pct(u["base_year_named"]["China"]),
        "u_eu": mk(u, "European Union", "China"), "u_eu_il": mk(u, "European Union", "Israel"), "u_jp": mk(u, "Japan", "China"),
        "u_kr": mk(u, "South Korea", "China"), "u_in": mk(u, "India", "China"), "u_us": mk(u, "United States", "China"),
        "u_us_il": mk(u, "United States", "Israel"), "u_us_tr": mk(u, "United States", "Turkey"),
        "u_us_imp": pct(dict(u["top_importers"])["United States"]), "u_eu_base": pct(u["markets"]["European Union"]["base_year_from_china"]),
        "a_world": f'{a["world_tonnes"] / 1000:,.0f}', "a_cn": pct(a["china_export_share"]), "a_cz": pct(a["named"]["Czechia"], 1),
        "a_kr": pct(a["named"]["South Korea"], 1), "a_eu": mk(a, "European Union", "China"), "a_us_kr": mk(a, "United States", "South Korea"),
        "a_us_cn": mk(a, "United States", "China"),
        "p_world": f'{p["world_tonnes"] / 1000:,.0f}', "p_cn": pct(p["china_export_share"]), "p_eu": mk(p, "European Union", "China"),
        "p_us_at": mk(p, "United States", "Austria"), "p_in": mk(p, "India", "China"),
        "cn_metal_x": f'{der["china_metal_exports_t"] / 1000:,.0f}', "cn_x_ratio": pct(der["china_metal_exports_over_output"]),
        "cn_cons": q(cm["myb2022_consumption"]), "cn_exp": q(cm["myb2022_exports"]),
        "eu_cn24": pct(der["eu_metal_from_china"][str(r["trade_year"])]), "eu_t24": f'{eui[str(r["trade_year"])] / 1000:,.0f}',
        "eu_cn20": pct(der["eu_metal_from_china"]["2020"]), "eu_t20": f'{eui["2020"] / 1000:,.0f}',
        "eu_cn20_t": f'{euc["2020"] / 1000:,.0f}', "eu_cn21_t": f'{euc["2021"] / 1000:,.0f}', "eu_cn22_t": f'{euc["2022"] / 1000:,.0f}',
        "eu_cn21": pct(der["eu_metal_from_china"]["2021"]),
        "ea_imports": q(eu["ea_imports_2020"]["text"]),
        "ad97": q(us["antidumping_1997"]), "ad_review": q(us["antidumping_review"]), "ad01": q(us["antidumping_2001"]),
        "us_src_metal": q(us["import_sources_metal"]), "us_src_alloys": q(us["import_sources_alloys"]),
        "u_nowt": pct(u["flows_without_weight"], 1), "a_nowt": pct(a["flows_without_weight"], 1), "p_nowt": pct(p["flows_without_weight"], 1),
        "ms_nowt": pct(ms["flows_without_weight"], 1),
        # 2021
        "e_china": q(ep["mcs2022_china"]), "e_smelters": q(ep["mcs2022_smelters"]), "e_prices": q(ep["mcs2022_prices"]), "e_q1": q(ep["mcs2022_q1"]),
        "e_mandate": q(ep["myb2021_mandate"]), "e_fugu": q(ep["myb2021_fugu"]), "e_restart": q(ep["myb2021_restart"]),
        "e_exports": q(ep["myb2021_exports"]), "e_q3": q(ep["myb2021_q3"]), "ea_stocks": q(ep["ea_stocks"]), "ea_nov": q(ep["ea_november"]),
        "e_133": q(ep["myb2021_europe_133"]), "p20": f'{ep["europe_price_annual"]["2020"]:,}', "p25": f'{ep["europe_price_annual"]["2025"]:,}',
        "p26q2": ep["mis_2026q2"]["end"], "kaiser": q(ep["myb2022_kaiser"]), "kaiser_end": q(ep["myb2022_kaiser_end"]), "outlook": q(ep["myb2022_outlook"]),
        # United States
        "us_bank": q(us["bankruptcy"]), "us_nir25": us["nir_metal"]["2025"].replace(">", "more than ") + "%", "us_imp25": f'{us["imports_kt"]["2025"]}',
        "us_cap_hist": q(us["capacity_history"]), "us_stock": f'{us["stockpile_fy2025_kt"]:,}', "us_pilot": q(us["pilot"]),
        "us_comp_nir": f'{us["comp_nir"]["2025"]}%',
        "trade_rows": "\n".join(trade_rows), "value_year": tyear,
        "references": "\n".join(f'    <li><a href="{escape(s["url"], quote=True)}">{escape(s["title"])}</a> · {escape(s["vintage"])}</li>' for s in src.values()),
    }
    labels = {"mcs2026_metal": "USGS, magnesium metal, 2026 edition", "mcs2026_comp": "USGS, magnesium compounds, 2026 edition",
              "mcs2025_metal": "USGS, magnesium metal, 2025 edition", "mcs2025_comp": "USGS, magnesium compounds, 2025 edition",
              "mcs2023_metal": "USGS, magnesium metal, 2023 edition", "mcs2022_metal": "USGS, magnesium metal, 2022 edition",
              "myb2023": "USGS Minerals Yearbook 2023, tables 7 and 8", "myb2022": "USGS Minerals Yearbook 2022, magnesium",
              "myb2021": "USGS Minerals Yearbook 2021, magnesium", "myb2019": "USGS Minerals Yearbook 2019, magnesium",
              "mis2026q2": "USGS Mineral Industry Surveys, second quarter 2026", "wmd": "World Mining Data 2026",
              "scrreen_mg": "SCRREEN2 magnesium factsheet", "scrreen_mgs": "SCRREEN2 magnesite factsheet",
              "ngu": "Geological Survey of Norway (2023)", "ea2021": "European Aluminium, 27 September 2021",
              "wco_ch25": "WCO, HS 2022, Chapter 25", "wco_ch81": "WCO, HS 2022, Chapter 81", "baci": "CEPII BACI V202601"}
    values.update({"s_" + k: link(src, k, v) for k, v in labels.items()})
    values.update(render_europe(inputs, r, e))
    values.update({"cx_metal_24": kt(e["metal_imports_kg"]["2024"], 0), "cx_cn_24": pct(e["metal_china_kg"]["2024"] / e["metal_imports_kg"]["2024"]),
                   "cx_metal_20": kt(e["metal_imports_kg"]["2020"], 0),
                   "cx_pure_cn_24": pct(e["lines"]["81041100"]["china_share"]["2024"]),
                   "cx_cn20": kt(e["metal_china_kg"]["2020"], 0), "cx_cn21": kt(e["metal_china_kg"]["2021"], 0), "cx_cn22": kt(e["metal_china_kg"]["2022"], 0)})
    return Template(TEMPLATE.read_text(encoding="utf-8")).substitute(values)


# ---------------------------------------------------------------------------------------------------------------
# Europe: EU trade (Comext), content, goods, plants, links, the 2021 monthly record, the reference cross-check.
# Every figure below is computed from the files in data/; see data/README.md.
# ---------------------------------------------------------------------------------------------------------------
DATA = HERE / "data"
EU27 = "AT BE BG CY CZ DE DK EE ES FI FR GR HR HU IE IT LT LU LV MT NL PL PT RO SE SI SK".split()
METAL = ("81041100", "81041900", "81043000")
LINE_LABEL = {"81041100": "Unwrought magnesium, at least 99.8%", "81041900": "Other unwrought magnesium (alloys)",
              "81043000": "Raspings, turnings, granules and powders", "81042000": "Waste and scrap",
              "81049000": "Other articles of magnesium", "25191000": "Natural magnesite",
              "25199010": "Magnesium oxide (other than calcined magnesite)", "25199030": "Dead-burned (sintered) magnesia",
              "25199090": "Fused magnesia"}
NAMES = {"CN": "China", "IL": "Israel", "TR": "Turkey", "HK": "Hong Kong", "JP": "Japan", "RU": "Russia", "CA": "Canada",
         "GB": "United Kingdom", "NO": "Norway", "US": "United States", "CH": "Switzerland", "TW": "Taiwan", "BR": "Brazil",
         "KZ": "Kazakhstan", "IN": "India", "KR": "South Korea", "MX": "Mexico", "TN": "Tunisia", "NG": "Nigeria",
         "BH": "Bahrain", "XS": "Serbia", "TH": "Thailand", "PK": "Pakistan", "SA": "Saudi Arabia", "AU": "Australia",
         "UA": "Ukraine", "VN": "Vietnam", "ZA": "South Africa", "MA": "Morocco", "AE": "United Arab Emirates", "SG": "Singapore",
         "NL": "Netherlands", "DE": "Germany", "IT": "Italy", "ES": "Spain", "FR": "France", "CZ": "Czechia", "GR": "Greece",
         "PL": "Poland", "RO": "Romania", "SK": "Slovakia", "BG": "Bulgaria", "HR": "Croatia", "PT": "Portugal", "AT": "Austria",
         "BE": "Belgium", "HU": "Hungary", "SI": "Slovenia", "SE": "Sweden", "FI": "Finland", "DK": "Denmark", "IE": "Ireland",
         "LT": "Lithuania", "LV": "Latvia", "EE": "Estonia", "LU": "Luxembourg", "MT": "Malta", "CY": "Cyprus", "MY": "Malaysia",
         "ID": "Indonesia", "EG": "Egypt", "QA": "Qatar", "OM": "Oman", "IS": "Iceland", "BA": "Bosnia and Herzegovina"}


def csv_rows(name):
    import csv
    with (DATA / name).open(encoding="utf-8") as f:
        return list(csv.DictReader(f))


def name(code):
    return NAMES.get(code, code)


def kt(x, places=1):
    return f"{x / 1e6:,.{places}f}"


def evaluate_europe(inputs, world):
    from collections import defaultdict
    factors, refs, plants, links = (load(DATA / n) for n in ("content_factors.json", "references.json", "plants.json", "sourcing_links.json"))
    goods, prodcom, versions = (load(DATA / n) for n in ("goods_2025.json", "prodcom.json", "pull_versions.json"))
    stamps = sorted({v for k, v in versions.items() if not k.startswith("DS-")})
    if len(stamps) != 1:
        raise SystemExit("magnesium: the Comext tables come from more than one Eurostat update")
    comext_update = stamps[0][:10]

    # annual EU-27 trade with partners outside the EU
    ext, cn, eur = defaultdict(float), defaultdict(float), defaultdict(float)
    by_origin, by_origin_eur = defaultdict(float), defaultdict(float)
    for r in csv_rows("eu_trade_annual.csv"):
        k = (r["year"], r["line"], r["flow"])
        if r["country"] == "EXT_EU27_2020":
            ext[k] += float(r["kg"]); eur[k] += float(r["eur"])
        elif r["country"] == "CN":
            cn[k] += float(r["kg"])
        if len(r["country"]) == 2 and r["country"] not in EU27:
            by_origin[k + (r["country"],)] += float(r["kg"]); by_origin_eur[k + (r["country"],)] += float(r["eur"])
    years = [str(y) for y in range(2019, 2026)]
    last = years[-1]
    for y in years:
        for line in LINE_LABEL:
            s = sum(v for kk, v in by_origin.items() if kk[:3] == (y, line, "import"))
            if ext[(y, line, "import")] and abs(s / ext[(y, line, "import")] - 1) > (0.03 if line.startswith("2519") else 0.005):
                raise SystemExit(f"magnesium: origins of {line} in {y} do not add to the extra-EU total")
    lines = {}
    for line in LINE_LABEL:
        imp = {y: ext[(y, line, "import")] for y in years}
        exp = {y: ext[(y, line, "export")] for y in years}
        top = sorted(((v, k[3]) for k, v in by_origin.items() if k[:3] == (last, line, "import")), reverse=True)
        lines[line] = {"label": LINE_LABEL[line], "imports_kg": imp, "exports_kg": exp,
                       "china_share": {y: cn[(y, line, "import")] / imp[y] if imp[y] else 0.0 for y in years},
                       "unit_value": {y: eur[(y, line, "import")] / imp[y] if imp[y] else 0.0 for y in years},
                       "top_origins": [{"origin": o, "kg": v, "share": v / imp[last], "eur_per_kg": by_origin_eur[(last, line, "import", o)] / v}
                                       for v, o in top[:6]]}
    metal_imp = {y: sum(lines[l]["imports_kg"][y] for l in METAL) for y in years}
    metal_cn = {y: sum(lines[l]["imports_kg"][y] * lines[l]["china_share"][y] for l in METAL) for y in years}
    metal_exp = {y: sum(lines[l]["exports_kg"][y] for l in METAL) for y in years}

    # content: grade-mix scenarios on each metal line
    ml = factors["magnesium_lines"]
    content = {}
    for case in ("low", "central", "high"):
        content[case] = {y: sum(lines[l]["imports_kg"][y] * ml[l][case] for l in METAL) for y in years}
    content_cn = {y: sum(lines[l]["imports_kg"][y] * lines[l]["china_share"][y] * ml[l]["central"] for l in METAL) for y in years}
    # one line at a time
    oat = {}
    for l in METAL:
        lo = content["central"][last] + lines[l]["imports_kg"][last] * (ml[l]["low"] - ml[l]["central"])
        hi = content["central"][last] + lines[l]["imports_kg"][last] * (ml[l]["high"] - ml[l]["central"])
        oat[l] = (lo, hi)
    # SCRREEN3's own method: imports minus exports of the three lines with its factors, 2020-2024
    sf = refs["scrreen3"]["content_factors"]
    period = [str(y) for y in range(2020, 2025)]
    scr_app = sum(sum((lines[l]["imports_kg"][y] - lines[l]["exports_kg"][y]) * sf[l] for l in METAL) for y in period) / len(period)
    scr_imp = sum(metal_imp[y] for y in period) / len(period)
    scr_cn = sum(metal_cn[y] for y in period) / sum(metal_imp[y] for y in period)
    pure_cn_2020_24 = sum(lines["81041100"]["imports_kg"][y] * lines["81041100"]["china_share"][y] for y in period) / sum(lines["81041100"]["imports_kg"][y] for y in period)
    alloy_cn_2021_24 = (sum(lines["81041900"]["imports_kg"][y] * lines["81041900"]["china_share"][y] for y in period[1:])
                        / sum(lines["81041900"]["imports_kg"][y] for y in period[1:]))
    scrap_exp_avg = sum(lines["81042000"]["exports_kg"][y] for y in period) / len(period)
    scrap_dest = defaultdict(float)
    for r in csv_rows("eu_trade_annual.csv"):
        if r["year"] == "2024" and r["line"] == "81042000" and r["flow"] == "export" and len(r["country"]) == 2 and r["country"] not in EU27:
            scrap_dest[r["country"]] += float(r["kg"])
    scrap_dest_tot = lines["81042000"]["exports_kg"]["2024"]
    scrap_us_24, scrap_br_24 = scrap_dest["US"] / scrap_dest_tot, scrap_dest["BR"] / scrap_dest_tot

    # member states (importing member state as recorded; not where the metal is used)
    mem = defaultdict(float)
    for r in csv_rows("eu_trade_members.csv"):
        if r["year"] == last and r["flow"] == "import":
            mem[(r["line"], r["member"], r["counterpart"])] += float(r["kg"])
    members = {}
    for l in METAL:
        tot = sum(v for (ll, m, c), v in mem.items() if ll == l and c == "EXT_EU27_2020")
        if abs(tot / lines[l]["imports_kg"][last] - 1) > 0.005:
            raise SystemExit(f"magnesium: member-state imports of {l} do not add to the EU total")
        rank = sorted(((v, m) for (ll, m, c), v in mem.items() if ll == l and c == "EXT_EU27_2020"), reverse=True)
        members[l] = [{"member": m, "share": v / tot, "kg": v, "china": mem[(l, m, "CN")] / v if v else 0.0} for v, m in rank[:6]]

    # monthly record
    mon = defaultdict(lambda: [0.0, 0.0])
    for r in csv_rows("eu_monthly.csv"):
        if r["origin"] in ("EXT_EU27_2020", "CN"):
            rec = mon[(r["month"], r["line"], r["origin"])]
            rec[0] += float(r["kg"]); rec[1] += float(r["eur"])
    months_all = sorted({k[0] for k in mon})
    last_month = months_all[-1]
    lm = int(last_month[5:])
    ytd_now = {l: sum(mon[(f"{last_month[:4]}-{m:02d}", l, "EXT_EU27_2020")][0] for m in range(1, lm + 1)) for l in METAL}
    ytd_prev = {l: sum(mon[(f"{int(last_month[:4]) - 1}-{m:02d}", l, "EXT_EU27_2020")][0] for m in range(1, lm + 1)) for l in METAL}
    ep_months = [f"2021-{m:02d}" for m in range(7, 13)] + [f"2022-{m:02d}" for m in range(1, 4)]
    episode = []
    for mth in ep_months:
        e, c = mon[(mth, "81041100", "EXT_EU27_2020")], mon[(mth, "81041100", "CN")]
        a = mon[(mth, "81041900", "CN")]
        episode.append({"month": mth, "ext_kg": e[0], "cn_kg": c[0], "cn_eur_per_kg": c[1] / c[0], "alloy_cn_kg": a[0],
                        "alloy_cn_eur_per_kg": a[1] / a[0]})
    series = [{"month": m, "cn_kg": mon[(m, "81041100", "CN")][0], "ext_kg": mon[(m, "81041100", "EXT_EU27_2020")][0],
               "cn_eur_per_kg": (mon[(m, "81041100", "CN")][1] / mon[(m, "81041100", "CN")][0]) if mon[(m, "81041100", "CN")][0] else None}
              for m in months_all if "2020-01" <= m <= "2022-12"]
    h1_2021 = [mon[(f"2021-{m:02d}", "81041100", "CN")][0] for m in range(1, 7)]
    ep = {e["month"]: e for e in episode}
    low_month = min(("2021-10", "2021-11"), key=lambda m: ep[m]["cn_kg"])
    sep_to_low = ep[low_month]["cn_kg"] / ep["2021-09"]["cn_kg"] - 1
    uv_jan21 = mon[("2021-01", "81041100", "CN")][1] / mon[("2021-01", "81041100", "CN")][0]
    uv_dec21 = ep["2021-12"]["cn_eur_per_kg"]
    min_2020 = min(mon[(f"2020-{m:02d}", "81041100", "CN")][0] for m in range(1, 13))
    min_2020_month = min((f"2020-{m:02d}" for m in range(1, 13)), key=lambda m: mon[(m, "81041100", "CN")][0])
    peak_month = max((m for m in months_all if m >= "2019-01"), key=lambda m: mon[(m, "81041100", "CN")][0])
    uv_peak_month = max((m for m in months_all), key=lambda m: (mon[(m, "81041100", "CN")][1] / mon[(m, "81041100", "CN")][0]) if mon[(m, "81041100", "CN")][0] else 0)
    # member states in the fourth quarter of 2021 against the third
    mm = defaultdict(float)
    for r in csv_rows("members_monthly.csv"):
        if r["line"] == "81041100" and r["origin"] == "CN" and r["month"][:4] == "2021":
            q = (int(r["month"][5:]) - 1) // 3 + 1
            mm[(r["importer"], q)] += float(r["kg"])
    q3, q4 = sum(v for (m, q), v in mm.items() if q == 3), sum(v for (m, q), v in mm.items() if q == 4)
    members_q = sorted(((mm[(m, 3)], m) for m in EU27), reverse=True)[:4]
    members_q = [{"member": m, "q3": mm[(m, 3)], "q4": mm[(m, 4)]} for _, m in members_q]

    # PRODCOM
    pc = prodcom["codes"]

    def pcq(code, rep, year):
        rec = pc[code]["data"].get(rep, {}).get(year, {})
        return rec.get("PRODQNT"), rec.get("PQNTFLAG"), rec.get("PQNTBASE")
    prod = {c: {y: pcq(c, "EU27_2020", y) for y in years} for c in pc}

    # magnesium inside goods (Modelled), 2025
    al = defaultdict(float)
    for r in csv_rows("aluminium_imports.csv"):
        al[(r["year"], r["line"], r["origin"])] += float(r["kg"])
    af, sm, ag, car = factors["aluminium_forms"], factors["aluminium_semis"], factors["aluminium_goods"], factors["cars"]
    hd = goods["headings_2025"]
    items = []
    for code in ("76012030", "76012040", "76012080"):
        items.append({"code": code, "label": af[code]["label"], "kg": al[(last, code, "EXT_EU27_2020")], "cn_kg": al[(last, code, "CN")],
                      "f": af[code], "basis": "; ".join(f"{k}: {v}" for k, v in af[code]["scenarios"].items()), "family": "unwrought aluminium alloys"})
    for code in ("7604", "7605", "7606", "7607", "7608"):
        items.append({"code": code, "label": sm[code]["label"], "kg": al[(last, code, "EXT_EU27_2020")], "cn_kg": al[(last, code, "CN")],
                      "f": sm[code], "basis": sm[code]["basis"], "family": "aluminium semi-finished goods"})
    for code in ("7610", "7612", "7614"):
        items.append({"code": code, "label": ag[code]["label"], "kg": hd[code]["EXT_EU27_2020"]["kg"], "cn_kg": hd[code]["CN"]["kg"],
                      "f": ag[code], "basis": ag[code]["basis"], "family": "aluminium goods"})
    for it in items:
        for case in ("low", "central", "high"):
            it["mg_" + case] = it["kg"] * it["f"][case]
        it["mg_cn"] = it["cn_kg"] * it["f"]["central"]
    cars_ext = goods["cars_2025_by_origin"]["EXT_EU27_2020"]["units"]
    cars_cn = goods["cars_2025_by_origin"]["CN"]["units"]
    car_item = {"code": "8703", "label": "Passenger cars", "units": cars_ext, "cn_units": cars_cn, "kg": goods["cars_2025_by_origin"]["EXT_EU27_2020"]["kg"],
                "mg_low": cars_ext * car["low"], "mg_central": cars_ext * car["central"], "mg_high": cars_ext * car["high"],
                "mg_cn": cars_cn * car["central"], "family": "vehicles"}
    allitems = items + [car_item]
    inside = {case: sum(i["mg_" + case] for i in allitems) for case in ("low", "central", "high")}
    inside_cn = sum(i["mg_cn"] for i in allitems)
    inside_oat = []
    for i in allitems:
        inside_oat.append({"code": i["code"], "low": inside["central"] + i["mg_low"] - i["mg_central"],
                           "high": inside["central"] + i["mg_high"] - i["mg_central"]})
    oat_lo = min(x["low"] for x in inside_oat)
    oat_hi = max(x["high"] for x in inside_oat)
    widest = max(inside_oat, key=lambda x: x["high"] - x["low"])
    alloys_2025 = sum(i["mg_central"] for i in items if i["family"] == "unwrought aluminium alloys")
    # benchmark: the 2020 unwrought-alloy imports at the IMA study's 0.9%, against the material system analysis's 25 kt
    al2020 = al[("2020", "76012020", "EXT_EU27_2020")] + al[("2020", "76012080", "EXT_EU27_2020")]
    bench_2020 = al2020 * af["benchmarks"]["bell2017_all_unwrought_alloys"]
    no_factor = [{"code": c, "label": t, "kg": hd[c]["EXT_EU27_2020"]["kg"], "eur": hd[c]["EXT_EU27_2020"]["eur"],
                  "cn_share_eur": hd[c]["CN"]["eur"] / hd[c]["EXT_EU27_2020"]["eur"]} for c, t in factors["no_factor"].items()]
    metal_content_last = content["central"][last]
    inside_share = inside["central"] / (inside["central"] + metal_content_last)

    # sourcing links
    L = links["links"]
    by_stage = defaultdict(list)
    for l in L:
        by_stage[l["stage"]].append(l)
    n_links = len(L)
    n_eu = sum(1 for l in L if l["europe"])
    n_eu_cn = sum(1 for l in L if l["europe"] and l["china"])
    n_silent = sum(1 for l in L if l["relation"] in ("origin not stated", "customers not named"))
    classes = defaultdict(int)
    for l in L:
        classes[l["class"]] += 1

    # plants
    P = plants["plants"]
    agg = plants["aggregates"]
    eu_recyclers = [p for p in P if p["eu"] and "recycl" in p["stage"] and p["capacity_t"]]
    regional_capacity = agg["magontec_installed_t"] / agg["magontec_share_of_regional_capacity"]

    r = {"comext_update": comext_update, "year": last, "years": years, "lines": lines, "metal_imports_kg": metal_imp,
         "metal_china_kg": metal_cn, "metal_exports_kg": metal_exp, "content": content, "content_china": content_cn,
         "content_one_at_a_time": oat, "scrreen_method": {"apparent_consumption_kg": scr_app, "imports_kg": scr_imp, "china_share": scr_cn,
                                                         "pure_china_2020_2024": pure_cn_2020_24, "alloys_china_2021_2024": alloy_cn_2021_24,
                                                         "scrap_exports_kg": scrap_exp_avg, "scrap_us_2024": scrap_us_24, "scrap_br_2024": scrap_br_24},
         "members": members, "last_month": last_month, "ytd_now": ytd_now, "ytd_prev": ytd_prev, "episode": episode, "series": series,
         "episode_derived": {"low_month": low_month, "sep_to_low": sep_to_low, "uv_jan21": uv_jan21, "uv_dec21": uv_dec21,
                             "min_2020": min_2020, "min_2020_month": min_2020_month, "peak_month": peak_month, "uv_peak_month": uv_peak_month,
                             "h1_2021_mean": sum(h1_2021) / 6, "q3": q3, "q4": q4, "members_q": members_q},
         "prodcom": prod, "inside": {"items": allitems, "total": inside, "china": inside_cn, "one_at_a_time": inside_oat, "range": (oat_lo, oat_hi),
                                     "widest": widest["code"], "alloys": alloys_2025, "benchmark_2020_kg": bench_2020, "al_alloys_2020_kg": al2020,
                                     "share_of_all": inside_share, "no_factor": no_factor, "cars_cn_share": cars_cn / cars_ext},
         "links": {"n": n_links, "europe": n_eu, "europe_china": n_eu_cn, "silent": n_silent, "classes": dict(classes),
                   "by_stage": {k: len(v) for k, v in by_stage.items()},
                   "by_stage_china": {k: sum(1 for l in v if l["china"]) for k, v in by_stage.items()}},
         "plants": {"regional_capacity_t": regional_capacity, "eu_recycler_capacity_t": sum(p["capacity_t"] for p in eu_recyclers),
                    "eu_recyclers_n": len(eu_recyclers)}}
    return r


NUMBER_WORDS = ("no", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine")
MONTHS_EN = ("January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December")


def month_name(m):
    return f"{MONTHS_EN[int(m[5:]) - 1]} {m[:4]}"


def cells_row(cells, head=None):
    out = f'<tr><th scope="row">{escape(str(head))}</th>' if head is not None else "<tr>"
    return out + "".join(f"<td>{c}</td>" for c in cells) + "</tr>"


def chart_monthly(series):
    """Monthly EU imports of pure magnesium from China, bars, with the unit value at the end of each quarter."""
    left, base, top, colw, gap = 34, 200, 34, 11, 3
    vmax = max(s["cn_kg"] for s in series) / 1e6
    scale = (base - top) / (vmax * 1.05)
    body = [f'<line x1="{left - 4}" x2="{left + len(series) * (colw + gap)}" y1="{base}" y2="{base}" stroke="{RULE}"/>']
    for i, s in enumerate(series):
        x = left + i * (colw + gap)
        v = s["cn_kg"] / 1e6
        h = v * scale
        fill = AMBER if "2021-09" <= s["month"] <= "2022-01" else TEAL
        body.append(f'<rect x="{x}" y="{base - h:.1f}" width="{colw}" height="{h:.1f}" rx="2" fill="{fill}"><title>{escape(month_name(s["month"]))}: '
                    f'{v:.1f} thousand tonnes from China, {s["cn_eur_per_kg"]:.2f} euros a kilogram</title></rect>')
        if s["month"][5:] in ("03", "06", "09", "12"):
            body.append(f'<text x="{x + colw / 2}" y="{base - h - 5:.1f}" fill="{INK}" font-size="10" text-anchor="middle">{s["cn_eur_per_kg"]:.1f}</text>')
        if s["month"][5:] == "01":
            body.append(f'<text x="{x}" y="{base + 16}" fill="{INK}">{s["month"][:4]}</text>')
    body.append(f'<text x="{left}" y="14" fill="{INK}">Thousand tonnes a month (bars); euros a kilogram (figures above the bars)</text>')
    body.append(f'<text x="2" y="{base - vmax * scale + 4:.1f}" fill="{INK}" font-size="10">{vmax:.0f}</text>')
    width = left + len(series) * (colw + gap) + 6
    return (f'<svg viewBox="0 0 {width} {base + 24}" role="img" aria-label="Monthly EU imports of pure magnesium from China, 2020 to 2022" '
            f'style="{FONT};font-size:12px">' + "".join(body) + "</svg>")


def render_europe(inputs, r, e):
    from collections import defaultdict
    y = e["year"]
    L = e["lines"]
    factors, refs, plants, links, cases, split = (load(DATA / n) for n in ("content_factors.json", "references.json", "plants.json", "sourcing_links.json",
                                                                          "trade_cases.json", "customs_split.json"))

    def p(x, places=0):
        return pct(x, places)

    # three layers
    t = r["trade_by_weight"]
    ls, lsc = e["links"]["by_stage"], e["links"]["by_stage_china"]

    def lk(stage, note):
        return f'{ls.get(stage, 0)} links, {lsc.get(stage, 0)} naming China. {note}'
    al25 = sum(i["kg"] for i in e["inside"]["items"] if i["family"] == "unwrought aluminium alloys")
    al25_cn = sum(i["cn_kg"] for i in e["inside"]["items"] if i["family"] == "unwrought aluminium alloys")
    mgs = L["25191000"]
    tl = [
        ("Raw material: magnesite (dolomite is the metal plants' feed)",
         f'China {p(r["magnesite"]["2024"]["share"]["China"])} of magnesite output, gross weight, 2024 (USGS); no world table for dolomite',
         f'Magnesite: China {p(mgs["china_share"][y], 1)}, Turkey {p(next(o["share"] for o in mgs["top_origins"] if o["origin"] == "TR"))}',
         "None. SCRREEN2: there are no imports of magnesium ores into the EU for metal making."),
        ("Primary metal: pure unwrought magnesium (8104 11)",
         f'China {p(r["metal"]["2024"]["share"]["China"])} of primary metal output, 2024 (USGS)',
         f'China {p(L["81041100"]["china_share"][y])}, Israel {p(next(o["share"] for o in L["81041100"]["top_origins"] if o["origin"] == "IL"))}',
         lk("primary magnesium", "Strongest: the Commission's finding that China's share of Community consumption rose to 22.8% in 1996-97 (regulator's finding)."
            " Latest: twelve associations, October 2021: 95% (association statement).")),
        ("Alloys (8104 19)", f'China {p(t["alloys"]["china_export_share"])} of world exports by weight, 2024 (BACI); no world output table',
         f'China {p(L["81041900"]["china_share"][y])}',
         lk("magnesium alloys", "Strongest: Magontec, 2025: European die casters receive primary alloys from Chinese manufacturers (company statement).")),
        ("Powders and granules (8104 30)", f'China {p(t["powders"]["china_export_share"])} of world exports by weight, 2024 (BACI)',
         f'China {p(L["81043000"]["china_share"][y])}',
         lk("powders and granules", "Strongest: the Commission's 1998 finding on granule makers' imports from China (regulator's finding).")),
        ("Scrap and recycling (8104 20)", "no world table",
         f'EU is a net exporter: exports {kt(L["81042000"]["exports_kg"][y])} thousand tonnes, imports {kt(L["81042000"]["imports_kg"][y])} thousand ({p(L["81042000"]["china_share"][y])} from China)',
         lk("scrap and recycling", "European die casters' scrap goes to recyclers in Germany and Romania (company statement).")),
        ("Magnesium inside aluminium alloys (7601 20)", f'Primary metal as above: China {p(r["metal"]["2024"]["share"]["China"])}',
         f'Aluminium alloys from China: {p(al25_cn / al25, 1)} by mass; where the magnesium in them was made is not recorded',
         lk("aluminium alloys", "None names a supplier: AMAG, Constellium and the Community's aluminium founders in 1997 name no origin.")),
        ("Castings and cars (8104 90; 8703)", "no world table",
         f'Magnesium articles: China {p(L["81049000"]["china_share"][y])}; cars: {p(e["inside"]["cars_cn_share"])} of cars imported from outside the EU, by number, came from China',
         lk("die castings", "ZF told Reuters in 2021 it sought sources outside China (press report); the die caster Meridian has belonged to China's Wanfeng group since 2013, by the German raw materials agency (official statement).")),
    ]
    three_rows = "\n".join(cells_row([escape(b), escape(c), escape(d)], a) for a, b, c, d in tl)

    # EU lines table
    order = ("81041100", "81041900", "81043000", "81042000", "81049000", "25191000", "25199010", "25199030", "25199090")
    eu_line_rows = []
    for code in order:
        rec = L[code]
        cells = [f'{kt(rec["imports_kg"][yy])}' for yy in ("2019", "2021", "2022", "2024", y)]
        cells += [p(rec["china_share"][y]), kt(rec["exports_kg"][y]), f'{rec["unit_value"][y]:.2f}']
        eu_line_rows.append(f'<tr><th scope="row">{escape(rec["label"])} ({code[:4]} {code[4:6]} {code[6:]})</th>' + "".join(f'<td class="n">{c}</td>' for c in cells) + "</tr>")
    total = [kt(e["metal_imports_kg"][yy]) for yy in ("2019", "2021", "2022", "2024", y)]
    total += [p(e["metal_china_kg"][y] / e["metal_imports_kg"][y]), kt(e["metal_exports_kg"][y]), ""]
    eu_line_rows.insert(3, '<tr><th scope="row">Three primary forms together</th>' + "".join(f'<td class="n">{c}</td>' for c in total) + "</tr>")

    origin_rows = []
    for code in METAL:
        for o in L[code]["top_origins"][:4]:
            origin_rows.append(f'<tr><th scope="row">{escape(L[code]["label"])}</th><td>{escape(name(o["origin"]))}</td><td class="n">{o["kg"] / 1e6:,.2f}</td>'
                               f'<td class="n">{p(o["share"], 1)}</td><td class="n">{o["eur_per_kg"]:.2f}</td></tr>')
    alloy_other = [o["eur_per_kg"] for o in L["81041900"]["top_origins"] if o["origin"] != "CN" and o["kg"] > 1e4]
    member_rows = []
    for code in METAL:
        for m in e["members"][code][:5]:
            member_rows.append(f'<tr><th scope="row">{escape(L[code]["label"])}</th><td>{escape(name(m["member"]))}</td><td class="n">{p(m["share"], 1)}</td><td class="n">{p(m["china"])}</td></tr>')

    customs_rows = "\n".join(cells_row([escape(x) for x in (row["cn8"], row["taric"], row["us"], row["japan"], row["china"], row["mixes"])],
                                       f'{row["hs6"]} {row["text"]}') for row in split["rows"])

    # content table
    ml = factors["magnesium_lines"]
    src_label = {"cn2026": "legal text (Combined Nomenclature)", "bell2017": "industry-association study, table 35 (citing NADCA); producers' limits",
                 "scrreen3": "assumption; SCRREEN3 uses 99.8%"}
    content_rows = []
    for code in METAL:
        f = ml[code]
        scen = "; ".join(f'{k} {p(f[k], 1)}' for k in ("low", "central", "high"))
        if "scenarios" in f:
            scen += ". " + "; ".join(f"{k}: {v}" for k, v in f["scenarios"].items())
        lo, hi = e["content_one_at_a_time"][code]
        content_rows.append(f'<tr><th scope="row">{escape(L[code]["label"])}</th><td class="n">{kt(L[code]["imports_kg"][y])}</td><td>{escape(scen)}</td>'
                            f'<td class="n">{kt(L[code]["imports_kg"][y] * f["central"])}</td><td class="n">{kt(lo)} to {kt(hi)}</td><td>{escape(src_label[f["source"]])}</td></tr>')
    content_rows.append(f'<tr><th scope="row">Three lines together</th><td class="n">{kt(e["metal_imports_kg"][y])}</td><td></td><td class="n">{kt(e["content"]["central"][y])}</td>'
                        f'<td class="n">{kt(e["content"]["low"][y])} to {kt(e["content"]["high"][y])}</td><td>Modelled; the range moves all lines together</td></tr>')

    # inside goods
    ins = e["inside"]
    oat = {x["code"]: x for x in ins["one_at_a_time"]}
    inside_rows = []
    for i in ins["items"]:
        if i["code"] == "8703":
            imp = f'{i["units"] / 1000:,.0f} thousand cars'
            fc = f'{factors["cars"]["central"]} kg a car'
            fr = f'{factors["cars"]["low"]} to {factors["cars"]["high"]} kg'
        else:
            imp = kt(i["kg"], 0)
            fc = p(i["f"]["central"], 2)
            fr = f'{p(i["f"]["low"], 2)} to {p(i["f"]["high"], 2)}'
        inside_rows.append(f'<tr><th scope="row">{escape(i["label"])} ({i["code"]})</th><td class="n">{imp}</td><td class="n">{fc}</td><td class="n">{fr}</td>'
                           f'<td class="n">{i["mg_central"] / 1e6:,.2f}</td><td class="n">{oat[i["code"]]["low"] / 1e6:,.1f} to {oat[i["code"]]["high"] / 1e6:,.1f}</td>'
                           f'<td class="n">{i["mg_cn"] / 1e6:,.2f}</td></tr>')
    inside_rows.append(f'<tr><th scope="row">All goods above</th><td></td><td></td><td></td><td class="n">{ins["total"]["central"] / 1e6:,.1f}</td>'
                       f'<td class="n">{ins["range"][0] / 1e6:,.1f} to {ins["range"][1] / 1e6:,.1f}</td><td class="n">{ins["china"] / 1e6:,.1f}</td></tr>')
    nofactor_rows = "\n".join(f'<tr><th scope="row">{escape(n["label"])} ({n["code"]})</th><td class="n">{kt(n["kg"], 0)}</td><td class="n">{n["eur"] / 1e6:,.0f}</td>'
                              f'<td class="n">{p(n["cn_share_eur"])}</td></tr>' for n in ins["no_factor"])
    widest_label = {i["code"]: i["label"].lower() for i in ins["items"]}[ins["widest"]]

    # plants
    def cap_text(pl):
        return pl["capacity_text"]
    plant_rows = "\n".join(
        f'<tr><th scope="row">{escape(pl["operator"])}, {escape(pl["place"])} ({escape(pl["country"])})</th><td>{escape(pl["stage"])}</td>'
        f'<td>{escape(pl["status"])} ({escape(pl["status_date"])}): {escape(pl["status_text"])}</td><td>{escape(cap_text(pl))}</td><td>{escape(pl["output_text"])}</td>'
        f'<td>{escape(pl["inputs"])}</td><td><a href="{escape(pl["url"], quote=True)}">{escape(pl["class"])}</a></td></tr>' for pl in plants["plants"])
    pc = e["prodcom"]

    def pcv(code, yy):
        q, flag, base = pc[code][yy]
        return q, flag, base
    pure25, pure19, alloy25, art25 = pcv("24453024", y), pcv("24453024", "2019"), pcv("24453026", y), pcv("24453028", y)
    ro25 = load(DATA / "prodcom.json")["codes"]["24453024"]["data"]["RO"][y]["PRODQNT"]

    # links
    LL = links["links"]
    cls_order = ("regulator's finding", "party statement to a regulator", "official statement", "company statement", "industry association statement", "press report")
    link_class_rows = "\n".join(f'<tr><th scope="row">{escape(c)}</th><td class="n">{e["links"]["classes"].get(c, 0)} '
                                f'({sum(1 for l in LL if l["class"] == c and l["china"])})</td></tr>' for c in cls_order)
    link_class_rows += "\n" + "\n".join(f'<tr><th scope="row">Stage: {escape(s)}</th><td class="n">{n} ({e["links"]["by_stage_china"].get(s, 0)})</td></tr>'
                                        for s, n in sorted(e["links"]["by_stage"].items(), key=lambda kv: -kv[1]))
    pick = ("eu-china-share-1997", "eu-importers-cn-1999", "eu-processors-cn-1997", "magontec-diecasters-china-2025", "magontec-new-chinese-supplier-2025",
            "magontec-qslm-ownership-2025", "dera-germany-net-imports-2017", "joint-statement-eu-china-2021", "reuters-zf-2021", "amag-alloys-2023",
            "constellium-alloying-2025", "dsm-vw-ownership-1996-2009")
    byid = {l["id"]: l for l in LL}
    srcs = links["sources"]

    def short(q, n=260):
        q = q.replace("’", "'")
        return q if len(q) <= n else q[:n].rsplit(" ", 1)[0] + " [...]"
    link_rows = []
    for i in pick:
        l = byid[i]
        text = l.get("translation") or l["quote"]
        if i == "magontec-new-chinese-supplier-2025":
            text = text.split(". ")[0] + "."
        link_rows.append(f'<tr><th scope="row">{escape(l["buyer"])} ({escape(l["buyer_country"])})</th><td>{escape(l["seller"])} ({escape(l["seller_country"])})</td>'
                         f'<td>{escape(l["relation"])}, {escape(l["period"])}</td><td>“{escape(short(text))}”</td>'
                         f'<td><a href="{escape(srcs[l["source"]]["url"], quote=True)}">{escape(l["class"])}</a></td></tr>')

    # episode
    ed = e["episode_derived"]
    ep = {x["month"]: x for x in e["episode"]}
    episode_rows = "\n".join(f'<tr><th scope="row">{escape(month_name(x["month"]))}</th><td class="n">{x["cn_kg"] / 1e6:.1f}</td><td class="n">{x["cn_eur_per_kg"]:.2f}</td>'
                             f'<td class="n">{x["ext_kg"] / 1e6:.1f}</td><td class="n">{x["alloy_cn_kg"] / 1e6:.1f}</td><td class="n">{x["alloy_cn_eur_per_kg"]:.2f}</td></tr>'
                             for x in e["episode"])

    # cross-check
    s3, s2, rm, m15, m23 = refs["scrreen3"], refs["scrreen2"], refs["rmis"], refs["msa2015"], refs["msa2023"]
    sm = e["scrreen_method"]
    xs = [
        ("EU consumption of magnesium metal, magnesium content, average 2020-2024",
         f'{sm["apparent_consumption_kg"] / 1e6:,.1f} thousand tonnes a year (Comext imports minus exports of the three lines, with SCRREEN3\'s factors)',
         f'SCRREEN3: {s3["eu_consumption_t"]:,} tonnes; text: about 132 thousand tonnes', "Agree within 2%: the same method on the same statistics."),
        ("EU imports of the three lines, mass of goods, average 2020-2024", f'{sm["imports_kg"] / 1e6:,.1f} thousand tonnes a year (EU-27 from outside the EU)',
         "SCRREEN3: about 163 thousand tonnes a year, citing the International Magnesium Association",
         "Differ by about 5%. The factsheet cites an industry association whose European trade reports cover the EU with the United Kingdom, Norway and Switzerland; the scope of this figure is not stated."),
        ("Share from China", f'{p(sm["china_share"])} of the three lines, 2020-2024, by mass; pure metal {p(sm["pure_china_2020_2024"])}; alloys {p(sm["alloys_china_2021_2024"])} (2021-2024)',
         f'SCRREEN3: 96% of supply; pure metal 95% (2020-2024); alloys 98% (2021-2024). RMIS dashboard: 97%. SCRREEN2: 97% (2016-2020)', "Agree."),
        ("Import reliance at the processing stage", "No primary output in the EU since 2002; PRODCOM output is remelted metal",
         "SCRREEN3, SCRREEN2 and RMIS: 100%", "Agree."),
        ("Pure magnesium imported in 2020", f'{kt(L["81041100"]["imports_kg"]["2020"])} thousand tonnes (CN 8104 11 00, mass of goods)',
         "Material system analysis 2023: 70 thousand tonnes of magnesium, from Eurostat; experts at its workshop suggested about 120 thousand",
         "Agree with the Eurostat figure. The report does not explain the experts' figure; alloys and powders added "
         f'{kt(L["81041900"]["imports_kg"]["2020"] + L["81043000"]["imports_kg"]["2020"])} thousand tonnes of goods in 2020.'),
        ("Magnesium in imported aluminium alloys", f'{bench_text(e)}',
         "Material system analysis 2023: 25 thousand tonnes in 2020; industry-association study: 20.4 thousand in 2012", "Agree in size; both rest on an assumed average content near 0.9%."),
        ("Magnesium imported in finished products", f'{ins["total"]["central"] / 1e6:,.0f} thousand tonnes in aluminium goods and cars, {y} (Modelled; semi-finished goods included)',
         "Material system analysis 2023: 39 thousand tonnes in 2020, of which 11 in automotive parts and 13 in desulphurisation powders",
         "Not comparable line by line: the analysis counts powders as products and includes vehicle parts; this page counts powders as metal and has no factor for parts."),
        ("Scrap exports, average 2020-2024", f'{sm["scrap_exports_kg"] / 1e6:,.1f} thousand tonnes a year; in 2024 {p(sm["scrap_us_2024"])} to the United States and {p(sm["scrap_br_2024"])} to Brazil',
         "SCRREEN3: about 7 thousand tonnes a year; in 2024, 78% to the United States and 20% to Brazil", "Agree."),
        ("EU recycling capacity", f'{NUMBER_WORDS[e["plants"]["eu_recyclers_n"]].capitalize()} EU plants state capacities adding to {e["plants"]["eu_recycler_capacity_t"] / 1000:,.0f} thousand tonnes; Magontec implies about {e["plants"]["regional_capacity_t"] / 1000:,.0f} thousand for its region',
         "SCRREEN2 and SCRREEN3: about 75 thousand tonnes a year, mostly for new scrap", "Differ: different plant lists and dates; no source gives output."),
        ("China's share of world primary output", f'{p(r["metal"]["2024"]["share"]["China"])} in 2024 (USGS)',
         f'SCRREEN3: 92% (2020-2024 average); RMIS: 88%', "Differ by period and source: SCRREEN3 averages five years from several sources."),
    ]
    xcheck_rows = "\n".join(cells_row([escape(b), escape(c), escape(d)], a) for a, b, c, d in xs)
    rec_vals = {v["source"]: v["value"] for v in rm["eol_rir_variants"]}

    ytd_m = e["last_month"]
    cs = cases
    vals = {
        "eu_year": y, "comext_update": date_text(e["comext_update"]), "al_update": "13 November 2026",
        "eu_metal_kt": kt(e["metal_imports_kg"][y], 0), "eu_metal_cn": p(e["metal_china_kg"][y] / e["metal_imports_kg"][y]),
        "eu_metal_19": kt(e["metal_imports_kg"]["2019"], 0), "eu_metal_22": kt(e["metal_imports_kg"]["2022"], 0),
        "eu_pure_kt": kt(L["81041100"]["imports_kg"][y], 0), "eu_pure_cn": p(L["81041100"]["china_share"][y]),
        "eu_pure_il": p(next(o["share"] for o in L["81041100"]["top_origins"] if o["origin"] == "IL")),
        "eu_alloy_kt": kt(L["81041900"]["imports_kg"][y], 0), "eu_alloy_cn": p(L["81041900"]["china_share"][y]),
        "eu_pow_kt": kt(L["81043000"]["imports_kg"][y], 0), "eu_pow_cn": p(L["81043000"]["china_share"][y]),
        "eu_mg_kt": kt(e["content"]["central"][y], 0), "eu_mg_lo": kt(e["content"]["low"][y], 0), "eu_mg_hi": kt(e["content"]["high"][y], 0),
        "eu_mg_oat_lo": kt(min(v[0] for v in e["content_one_at_a_time"].values())), "eu_mg_oat_hi": kt(max(v[1] for v in e["content_one_at_a_time"].values())),
        "eu_mg_all_lo": kt(e["content"]["low"][y]), "eu_mg_all_hi": kt(e["content"]["high"][y]),
        "eu_mg_cn": p(e["content_china"][y] / e["content"]["central"][y]),
        "in_kt": f'{ins["total"]["central"] / 1e6:,.0f}', "in_lo": f'{ins["range"][0] / 1e6:,.0f}', "in_hi": f'{ins["range"][1] / 1e6:,.0f}',
        "in_cn": p(ins["china"] / ins["total"]["central"]), "in_al_cn": p(al25_cn / al25, 1),
        "in_cn_top": ", ".join(f'{i["label"].lower()} ({i["mg_cn"] / 1e6:,.1f} thousand tonnes)' for i in sorted(ins["items"], key=lambda i: -i["mg_cn"])[:3]),
        "eu_mg_span": kt(e["content"]["high"][y] - e["content"]["low"][y]), "eu_mg_span_pct": p((e["content"]["high"][y] - e["content"]["low"][y]) / e["content"]["central"][y], 1), "in_share": p(ins["share_of_all"]), "in_widest": escape(widest_label),
        "in_alloys": f'{ins["alloys"] / 1e6:,.0f}', "cars_m": f'{next(i for i in ins["items"] if i["code"] == "8703")["units"] / 1e6:,.1f}',
        "cars_cn": p(ins["cars_cn_share"]), "al20_kt": f'{ins["al_alloys_2020_kg"] / 1e6:,.0f}', "bench20": f'{ins["benchmark_2020_kg"] / 1e6:,.1f}',
        "ln_n": e["links"]["n"], "ln_eu": e["links"]["europe"], "ln_eu_cn": e["links"]["europe_china"], "ln_silent": e["links"]["silent"],
        "ep_sep": f'{ep["2021-09"]["cn_kg"] / 1e6:.1f}', "ep_low": f'{ep[ed["low_month"]]["cn_kg"] / 1e6:.1f}', "ep_low_month": month_name(ed["low_month"]),
        "ep_dip": p(-ed["sep_to_low"]), "ep_dec": f'{ep["2021-12"]["cn_kg"] / 1e6:.1f}',
        "ep_peak": f'{ep[ed["peak_month"]]["cn_kg"] / 1e6:.1f}' if ed["peak_month"] in ep else "", "ep_peak_month": month_name(ed["peak_month"]),
        "ep_uv_jan": f'{ed["uv_jan21"]:.2f}', "ep_uv_dec": f'{ed["uv_dec21"]:.2f}', "ep_uv_mult": f'{ed["uv_dec21"] / ed["uv_jan21"]:.0f}',
        "ep_uv_peak_month": month_name(ed["uv_peak_month"]), "ep_min20": f'{ed["min_2020"] / 1e6:.1f}', "ep_min20_month": month_name(ed["min_2020_month"]),
        "ep_q3": f'{ed["q3"] / 1e6:.1f}', "ep_q4": f'{ed["q4"] / 1e6:.1f}',
        "nl_pure": p(next(m["share"] for m in e["members"]["81041100"] if m["member"] == "NL")),
        "ytd_month_name": MONTHS_EN[int(ytd_m[5:]) - 1], "ytd_year": ytd_m[:4], "ytd_prev_year": str(int(ytd_m[:4]) - 1),
        "ytd_pure": kt(e["ytd_now"]["81041100"]), "ytd_pure_prev": kt(e["ytd_prev"]["81041100"]),
        "ytd_alloy": kt(e["ytd_now"]["81041900"]), "ytd_alloy_prev": kt(e["ytd_prev"]["81041900"]),
        "eu_scrap_x": kt(L["81042000"]["exports_kg"][y]), "eu_scrap_m": kt(L["81042000"]["imports_kg"][y]),
        "mgs_tr": p(next(o["share"] for o in L["25191000"]["top_origins"] if o["origin"] == "TR")),
        "mgo_cn": p(L["25199010"]["china_share"][y]), "dbm_cn": p(L["25199030"]["china_share"][y]), "fm_cn": p(L["25199090"]["china_share"][y]),
        "uv_il": f'{next(o["eur_per_kg"] for o in L["81041100"]["top_origins"] if o["origin"] == "IL"):.2f}',
        "uv_cn": f'{next(o["eur_per_kg"] for o in L["81041100"]["top_origins"] if o["origin"] == "CN"):.2f}',
        "uv_alloy_min": f'{min(alloy_other):.2f}', "uv_alloy_max": f'{max(alloy_other):.2f}',
        "ad_alloy": escape(cs["duty"]["alloy_quote"]), "ad_scope": escape(cs["duty"]["scope_quote"]), "customs_russia": escape(split["russia"]),
        "scr_ours": f'{sm["apparent_consumption_kg"] / 1e6:,.0f}', "scr_theirs": f'{s3["eu_consumption_t"] / 1000:,.0f}',
        "pl_usgs_2002": escape(plants["plants"][0]["quote"]), "pl_hydro": escape(plants["plants"][1]["quote"]),
        "pl_eu_cap": f'{e["plants"]["eu_recycler_capacity_t"] / 1000:,.0f}', "pl_n_cap": NUMBER_WORDS[e["plants"]["eu_recyclers_n"]], "pl_regional": f'{e["plants"]["regional_capacity_t"] / 1000:,.0f}',
        "pl_mgt_share": escape(plants["plants"][2]["quote"].replace("Magontec operates ", "")), "pl_mgt_t": f'{plants["aggregates"]["magontec_installed_t"] / 1000:,.0f}',
        "pl_scrreen": f'{plants["aggregates"]["scrreen2_recycling_capacity_t"] / 1000:,.0f}',
        "pl_mgt_peak": escape(plants["aggregates"]["magontec_alloy_industry_peak_quote"].rstrip(".")), "pl_mgt_cn": escape(plants["aggregates"]["magontec_china_share_quote"]),
        "pl_mgt_700": escape(plants["aggregates"]["magontec_primary_traded_quote"]) + ".",
        # PRODCOM quantities are in kilograms
        "pc_pure_25": f'{pure25[0] / 1000:,.0f}', "pc_pure_19": f'{pure19[0] / 1000:,.0f}', "pc_alloy_25": f'{alloy25[0] / 1000:,.0f}',
        "pc_alloy_25_base": f'{alloy25[2] / 1000:,.0f}', "pc_art_25": f'{art25[0] / 1000:,.0f}', "pc_art_25_base": f'{art25[2] / 1000:,.0f}',
        "pc_ro_25": f'{ro25 / 1000:,.0f}',
        "rc_cn_93": p(cs["china_1997"]["china_share"]["1993"], 1), "rc_cn_97": p(cs["china_1997"]["china_share"]["July 1996 to June 1997"], 1),
        "rc_cons_93": f'{cases["russia_ukraine_1993"]["consumption_t"]["1993"] / 1000:,.0f}', "rc_cn_share": escape(cs["china_1997"]["china_share_quote"].rstrip(".")),
        "rc_cn_tonnes": escape(cs["china_1997"]["china_tonnes_quote"].replace("imports from the People's Republic of China, which have risen ", "")),
        "rc_duty": p(cs["duty"]["definitive_ad_valorem"], 1), "rc_minprice": f'{cs["duty"]["minimum_price_ecu_per_t"]:,}', "rc_duty2": p(cs["duty"]["raised_to"], 1),
        "rc_importers": escape(cs["duty"]["importers_quote"]), "rc_repeal": escape(cs["repeal"]["quote"]), "rc_users": escape(cs["repeal"]["users_quote"]),
        "rc_al_users": escape(cs["china_1997"]["aluminium_users_quote"]), "rc_al_silent": escape(cs["china_1997"]["aluminium_silent_quote"]),
        "rmis_eolrir": p(rm["eol_rir_variants"][0]["value"]), "rmis_eolrir2": p(rm["eol_rir_variants"][1]["value"]),
        "rmis_cr1": p(rm["eol_collection_variants"][0]["value"]), "rmis_cr2": p(rm["eol_collection_variants"][1]["value"]),
        "rmis_auto": p(rm["eu_uses"]["Automotive products"]), "rmis_pack": p(rm["eu_uses"]["Al packaging"]), "rmis_constr": p(rm["eu_uses"]["Construction elements"]),
        "scr3_dual": escape(s3["dual_use_text"].replace(" [IMA,2026] .", ".")),
        "scr3_uses_note": "In the absence of distinct data for European and Global repartition of uses, they are considered similar.",
        "three_layer_rows": three_rows, "eu_line_rows": "\n".join(eu_line_rows), "origin_rows": "\n".join(origin_rows), "member_rows": "\n".join(member_rows),
        "customs_rows": customs_rows, "content_rows": "\n".join(content_rows), "inside_rows": "\n".join(inside_rows), "nofactor_rows": nofactor_rows,
        "plant_rows": plant_rows, "link_class_rows": link_class_rows, "link_rows": "\n".join(link_rows), "episode_rows": episode_rows,
        "xcheck_rows": xcheck_rows, "chart_monthly": chart_monthly(e["series"]),
    }
    return vals


def bench_text(e):
    ins = e["inside"]
    return (f'{ins["alloys"] / 1e6:,.0f} thousand tonnes in {e["year"]} on the form scenarios (Modelled); '
            f'{ins["benchmark_2020_kg"] / 1e6:,.1f} thousand in 2020 at 0.9% on all unwrought alloys')


def date_text(iso):
    yy, mm, dd = iso.split("-")
    return f"{int(dd)} {MONTHS_EN[int(mm) - 1]} {yy}"


def check_europe(inputs, r, e):
    """Stop when a sentence about Europe would no longer match the data."""
    y, L, ins, ed, sm = e["year"], e["lines"], e["inside"], e["episode_derived"], e["scrreen_method"]
    refs, plants, links = load(DATA / "references.json"), load(DATA / "plants.json"), load(DATA / "sourcing_links.json")
    prod = load(DATA / "prodcom.json")["codes"]
    s3 = refs["scrreen3"]
    ep = {x["month"]: x for x in e["episode"]}
    al = [i for i in ins["items"] if i["family"] == "unwrought aluminium alloys"]
    de = [(prod["24453024"]["data"]["DE"][yy].get("PRODQNT"), prod["24453026"]["data"]["DE"][yy].get("PRODQNT")) for yy in e["years"]]
    rm = refs["rmis"]
    checks = [
        (e["metal_china_kg"][y] / e["metal_imports_kg"][y] > 0.9, "the EU no longer bought over nine tenths of its metal from China"),
        (max(e["years"], key=lambda yy: e["metal_imports_kg"][yy]) == "2022", "2022 is no longer the peak year of EU metal imports"),
        (0.45 < L["81041100"]["imports_kg"][y] / e["metal_imports_kg"][y] < 0.55, "pure metal is no longer about half the mass of the three lines"),
        (L["81042000"]["exports_kg"][y] > L["81042000"]["imports_kg"][y], "the EU is no longer a net exporter of magnesium scrap"),
        (next(o["share"] for o in L["25191000"]["top_origins"] if o["origin"] == "TR") > 0.5, "Turkey no longer supplies most EU magnesite imports"),
        (e["members"]["81041100"][0]["member"] == "NL", "the Netherlands no longer records the largest share of pure magnesium imports"),
        (next(o["eur_per_kg"] for o in L["81041100"]["top_origins"] if o["origin"] == "IL")
         > next(o["eur_per_kg"] for o in L["81041100"]["top_origins"] if o["origin"] == "CN"), "Israeli pure magnesium is no longer dearer than Chinese"),
        (ins["china"] / ins["total"]["central"] < 0.5, "most of the magnesium inside goods no longer comes from outside China"),
        (sum(i["cn_kg"] for i in al) / sum(i["kg"] for i in al) < 0.02, "the EU no longer buys little aluminium alloy from China"),
        (abs(ins["benchmark_2020_kg"] / 1e6 - refs["msa2023"]["al_alloy_mg_kt"]) < 2.5, "the 0.9% benchmark no longer agrees in size with the material system analysis"),
        (abs(L["81041100"]["imports_kg"]["2020"] / 1e6 - refs["msa2023"]["pure_imports_kt"]) < 1.5, "Comext pure magnesium in 2020 no longer agrees with the 70 thousand tonnes of the analysis"),
        (abs(sm["apparent_consumption_kg"] / s3["eu_consumption_t"] / 1000 - 1) < 0.02, "the SCRREEN3 method no longer reproduces its consumption within 2%"),
        (0.03 < 1 - sm["imports_kg"] / s3["eu_imports_t_per_year"] / 1000 < 0.07, "the gap with SCRREEN3's import figure is no longer about 5%"),
        (abs(sm["china_share"] - s3["eu_suppliers_china"]) < 0.01 and abs(sm["pure_china_2020_2024"] - s3["pure_china_share"]) < 0.01
         and abs(sm["alloys_china_2021_2024"] - s3["alloys_china_share"]) < 0.01, "the China shares no longer agree with SCRREEN3"),
        (abs(sm["scrap_exports_kg"] / 1e6 - 7) < 1 and abs(sm["scrap_us_2024"] - s3["scrap_exports_2024_us"]) < 0.02
         and abs(sm["scrap_br_2024"] - s3["scrap_exports_2024_br"]) < 0.02, "the scrap exports no longer agree with SCRREEN3"),
        (ed["low_month"] == "2021-10" and ed["sep_to_low"] < -0.3, "the October 2021 dip is no longer in the record"),
        (ed["peak_month"] == "2022-01", "January 2022 is no longer the largest month of imports from China"),
        (ed["min_2020"] < ep[ed["low_month"]]["cn_kg"], "no month of 2020 is lower than the 2021 low any more"),
        (ed["uv_peak_month"] == "2021-12" and ed["uv_dec21"] / ed["uv_jan21"] > 3.5, "the unit-value rise of 2021 no longer matches"),
        (ed["q4"] < ed["q3"], "imports from China no longer fell from the third to the fourth quarter of 2021"),
        (all(l["relation"] in ("origin not stated", "customers not named") for l in links["links"] if l["stage"] == "aluminium alloys"),
         "an aluminium link now names a supplier"),
        (rm["eol_collection_variants"][0]["value"] > rm["eol_collection_variants"][1]["value"] and rm["eol_rir_variants"][0]["value"] < rm["eol_rir_variants"][1]["value"],
         "the two JRC recycling studies no longer pair the higher collection with the lower input rate"),
        (all(a == b for a, b in de if a is not None and b is not None), "Germany's PRODCOM estimates differ between the two codes"),
        (e["prodcom"]["24453024"][y][1] == ":E" and e["prodcom"]["24453024"]["2019"][1] == ":R" and e["prodcom"]["24453026"][y][1] == ":R"
         and e["prodcom"]["24453028"][y][1] == ":R", "the PRODCOM flags no longer match the sentence"),
        (e["plants"]["eu_recyclers_n"] == 3, "the number of EU recyclers with a stated capacity changed"),
        (all(p["output_t"] in (None, 0) or p["id"] == "toging" or not p["eu"] for p in plants["plants"]), "an EU plant now has a published output"),
        (e["links"]["by_stage_china"].get("magnesium alloys", 0) >= 1 and e["links"]["by_stage_china"].get("powders and granules", 0) >= 1,
         "the three-layer table's link notes no longer match"),
    ]
    for ok, message in checks:
        if not ok:
            raise SystemExit("magnesium page text no longer matches the European data: " + message)


def three_layers(r, e):
    """The three-layer block of the evidence JSON: per stage, China's share of world production or exports, China's share of EU
    imports from outside the EU, and the documented links (schema of data/sourcing_links.json)."""
    y, L, t = e["year"], e["lines"], r["trade_by_weight"]
    ls, lsc = e["links"]["by_stage"], e["links"]["by_stage_china"]

    def layer3(stage):
        return {"links": ls.get(stage, 0), "naming_china": lsc.get(stage, 0), "file": "data/sourcing_links.json"}
    return {
        "question": "How far does the EU depend on China for magnesium metal, as metal and inside goods, and what do records beyond customs statistics show?",
        "note": "Layer 1 is a share of world production (USGS) or, where none is published, of world exports by weight (CEPII BACI). Layer 2 is China's share of "
                "EU-27 imports from outside the EU by mass of goods (Eurostat Comext). Layer 3 counts documented links, not volumes.",
        "year": y,
        "stages": [
            {"stage": "primary metal (8104 11)", "layer1": {"china_share": r["metal"]["2024"]["share"]["China"], "basis": "primary output, 2024, USGS"},
             "layer2": {"china_share": L["81041100"]["china_share"][y], "eu_imports_t": L["81041100"]["imports_kg"][y] / 1000}, "layer3": layer3("primary magnesium")},
            {"stage": "alloys (8104 19)", "layer1": {"china_share": t["alloys"]["china_export_share"], "basis": "world exports by weight, 2024, BACI"},
             "layer2": {"china_share": L["81041900"]["china_share"][y], "eu_imports_t": L["81041900"]["imports_kg"][y] / 1000}, "layer3": layer3("magnesium alloys")},
            {"stage": "powders and granules (8104 30)", "layer1": {"china_share": t["powders"]["china_export_share"], "basis": "world exports by weight, 2024, BACI"},
             "layer2": {"china_share": L["81043000"]["china_share"][y], "eu_imports_t": L["81043000"]["imports_kg"][y] / 1000}, "layer3": layer3("powders and granules")},
            {"stage": "scrap and recycling (8104 20)", "layer1": None,
             "layer2": {"china_share": L["81042000"]["china_share"][y], "eu_imports_t": L["81042000"]["imports_kg"][y] / 1000,
                        "eu_exports_t": L["81042000"]["exports_kg"][y] / 1000}, "layer3": layer3("scrap and recycling")},
            {"stage": "magnesium inside aluminium alloys (7601 20)", "layer1": {"china_share": r["metal"]["2024"]["share"]["China"], "basis": "primary output of the metal, 2024, USGS"},
             "layer2": {"china_share_of_magnesium_inside_goods": e["inside"]["china"] / e["inside"]["total"]["central"], "modelled": True}, "layer3": layer3("aluminium alloys")},
            {"stage": "castings and cars (8104 90; 8703)", "layer1": None,
             "layer2": {"china_share_8104_90": L["81049000"]["china_share"][y], "china_share_cars_by_number": e["inside"]["cars_cn_share"]}, "layer3": layer3("die castings")},
        ],
    }


def page_checks(page):
    """The page as a reader sees it: no unfilled field, no excluded word or dash, and no sentence that the site-wide check
    would read as the top miner's share (a country, then a share, then 'mine' within a few words) unless it is the atlas's
    own figure, China 67% (World Mining Data, magnesite, 2024)."""
    if re.search(r"\$[a-z_]", page):
        raise SystemExit("magnesium page has an unfilled field: " + re.search(r"\$[a-z_]\w*", page).group(0))
    text = re.sub(r"<(script|style)\b.*?</\1>", " ", page, flags=re.S | re.I)
    text = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", text))
    gap = r"[^.%/→·|]{0,30}?"
    country = (r"(China|Russia|Brazil|Turkey|Israel|Kazakhstan|Iran|Austria|Spain|Slovakia|Greece|Australia|Canada|India|United States|the US|US|"
               r"Japan|South Korea|Czechia|Netherlands|Germany|Indonesia|Norway|Ukraine|Taiwan|Mexico|Hungary)")
    for sent in re.split(r"(?<=[.;!?])\s", text):
        sl = sent.lower()
        if "%" not in sl or not re.search(r"\bmin(e|es|ed|ing)\b", sl):
            continue
        rx = (r"\b" + country + r"\b" + gap + r"(~|about |around |roughly )?\b(\d{1,3}(?:\.\d+)?)\s?%" + gap
              + r"\b(?:of\s+)?(?:the\s+)?(?:world\S*\s+|global\s+)?(?:\w+\s+)?(?:mine|mining|mined)\b")
        for m in re.finditer(rx, sent, flags=re.I):
            if m.group(1) != TOP_MINER or abs(float(m.group(3)) - TOP_MINER_SHARE) > (2.5 if m.group(2) else 0.5):
                raise SystemExit("magnesium page: a sentence reads as a top-miner share: " + sent[:220])
    body = re.sub(r"<head>.*?</head>", " ", page, flags=re.S)
    body = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", re.sub(r"<(script|style).*?</\1>", " ", body, flags=re.S | re.I)))
    body = body.replace(OLD_TITLE, " ")
    for word in ("dominat", "stranglehold", "weaponi", "crisis", "the world's", "—", "–", "monopoly"):
        if word in body.lower():
            raise SystemExit(f"magnesium page uses a word or dash the house style excludes: {word}")
    head = re.search(r"<head>.*?</head>", page, flags=re.S).group(0)
    if "the world's" in head.lower():
        raise SystemExit("magnesium page head uses 'the world's'")


def build():
    inputs = load(INPUTS)
    results = evaluate(inputs)
    europe = evaluate_europe(inputs, results)
    check_europe(inputs, results, europe)
    page = render(inputs, results, europe)
    page_checks(page)
    t, m, cap = results["trade_by_weight"], results["metal"], results["capacity"]
    data = {
        "title": "Magnesium chain", "h1": TITLE, "deck": DECK, "published": True, "version": inputs["version"],
        "chokepoint": {
            "product": "Magnesium metal for aluminium alloys, die castings and steel desulphurisation", "stage": "Reduction",
            "mechanism": "thermodynamic",
            "physics": ("Pidgeon process: calcined dolomite is reduced with ferrosilicon under vacuum at high temperature, about 10.5 kg of dolomite and 1.05 kg "
                        "of ferrosilicon per kg of magnesium; many Chinese smelters burn waste gas from semicoke and coke ovens. Chinese output is "
                        "concentrated in Shaanxi (Fugu County) and Shanxi. Magnesite, the atlas's mine series for magnesium, mainly feeds "
                        "magnesia and refractories; the sources read name dolomite as this stage's feed"),
            "holder": "China (primary metal output and capacity; exports of unwrought metal)",
            "share": (f'{pct(m["2024"]["share"]["China"])} of primary metal output (2024, USGS) and {pct(cap["china_2025"])} of capacity (2025); '
                      f'{pct(t["unwrought"]["china_export_share"])} of unwrought magnesium (99.8%) exports by weight ({results["trade_year"]}, BACI); '
                      f'the EU bought {pct(europe["lines"]["81041100"]["china_share"][europe["year"]])} of its imports of pure magnesium from China in '
                      f'{europe["year"]} (Eurostat Comext; BACI gives {pct(t["unwrought"]["markets"]["European Union"]["from_china"])} for {results["trade_year"]}), '
                      f'the United States {pct(t["unwrought"]["markets"]["United States"]["from_china"])} ({results["trade_year"]}, BACI)'),
            "control": "—", "conf": "estimate",
        },
        "related": [{"href": "../aluminium-chain/aluminium-chain", "label": "Aluminium chain"},
                    {"href": "../titanium-chain/titanium-chain", "label": "Titanium chain"}],
        "sources": inputs["sources"],
        "inputs": {k: inputs[k] for k in inputs if k not in ("sources", "version", "note")},
        "results": results,
        "three_layers": three_layers(results, europe),
        "europe": {k: v for k, v in europe.items() if k not in ("series",)},
    }
    OUT.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
    ARTICLE.write_text(page, encoding="utf-8", newline="\n")
    y = europe["year"]
    print("wrote magnesium_chain.json and magnesium-chain.html: China %s of primary metal (2024); EU imports of the three metal lines %s kt in %s, %s from China; "
          "magnesium inside goods %s kt (Modelled)" % (pct(m["2024"]["share"]["China"]), kt(europe["metal_imports_kg"][y], 0), y,
                                                       pct(europe["metal_china_kg"][y] / europe["metal_imports_kg"][y]), kt(europe["inside"]["total"]["central"], 0)))


if __name__ == "__main__":
    build()
