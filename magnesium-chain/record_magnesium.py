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

TITLE = "China makes 88% of primary magnesium, and the EU, Japan, South Korea and India buy 88% or more of their pure magnesium from it"
DECK = ("Magnesium metal is made in China mostly from dolomite by the Pidgeon process, an industry apart from magnesite, the mineral this "
        "atlas counts for magnesium. On USGS figures China made 88% of primary metal in 2024, and it shipped 76% of traded pure "
        "unwrought magnesium (at least 99.8%) by weight. The United States, which has levied anti-dumping duties on Chinese pure "
        "magnesium since 1997, bought 2% of its pure magnesium from China.")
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


def render(inputs, r):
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
    return Template(TEMPLATE.read_text(encoding="utf-8")).substitute(values)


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
    page = render(inputs, results)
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
                      f'the EU bought {pct(t["unwrought"]["markets"]["European Union"]["from_china"])} of its imports from China, the United States '
                      f'{pct(t["unwrought"]["markets"]["United States"]["from_china"])}'),
            "control": "—", "conf": "estimate",
        },
        "related": [{"href": "../aluminium-chain/aluminium-chain", "label": "Aluminium chain"},
                    {"href": "../titanium-chain/titanium-chain", "label": "Titanium chain"}],
        "sources": inputs["sources"],
        "inputs": {k: inputs[k] for k in inputs if k not in ("sources", "version", "note")},
        "results": results,
    }
    OUT.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
    ARTICLE.write_text(page, encoding="utf-8", newline="\n")
    print("wrote magnesium_chain.json and magnesium-chain.html: China %s of primary metal (2024), %s of unwrought exports (%d); EU %s from China, US %s"
          % (pct(m["2024"]["share"]["China"]), pct(t["unwrought"]["china_export_share"]), results["trade_year"],
             pct(t["unwrought"]["markets"]["European Union"]["from_china"]), pct(t["unwrought"]["markets"]["United States"]["from_china"])))


if __name__ == "__main__":
    build()
