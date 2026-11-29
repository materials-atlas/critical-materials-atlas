"""Build the static neon study and its evidence JSON.

Inputs: evidence_inputs.json (USGS, USITC, European Commission JRC, DERA, US Census, Eurostat, Japan Customs and company figures
and quotations, transcribed and checked on 29 Nov 2026), article.html.in, out/neon_exposure.json (trade in the HS 2804.29
basket from and to the countries that matter for neon, written by extract_exposure.py) and out/neon_trade.json (trade by
value, written earlier by extract_baci.py and not rewritten). No network access. Run from the repository root:
    python neon-chain/record_neon.py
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
EXPOSURE = HERE / "out" / "neon_exposure.json"
TRADE = HERE / "out" / "neon_trade.json"
OUT = HERE / "out" / "neon_chain.json"
ARTICLE = HERE / "neon-chain.html"

TITLE = ("Neon output is not published by country; Ukraine's share of EU imports of neon, krypton and xenon "
         "fell from 27% in 2019 to 0.9% in 2025")
DECK = ("USGS estimates world neon output at 800 million litres in 2024 and names only the United States, at 112 million. "
        "The figure that Ukraine supplied about half of all neon is an estimate in a staff briefing of the US International "
        "Trade Commission, not a statistic. Neon shares its six-digit customs line with helium. The EU line for neon, krypton and "
        "xenon shows Ukraine's share falling from 2022, while the US neon line that opened in 2025 shows Ukraine at 40% of its value.")
MARKETS = ("United States", "European Union", "Japan", "South Korea", "India", "China")
SELLERS = ("Ukraine", "Russia", "China")
NAVY, TEAL, AMBER, GREY, INK, RULE = "#15323a", "#0e7c74", "#b7791f", "#aab5ba", "#1a1f24", "#e6e9e8"
FONT = "font-family:Inter,system-ui,Segoe UI,Arial,sans-serif"


def load(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def pct(x, places=0):
    return f"{100 * x:.{places}f}%"


def pct_cell(x):
    if x == 0:
        return "0%"
    if 0 < x < 0.001:
        return "under 0.1%"
    return pct(x, 1) if 0 < x < 0.01 else pct(x)


def row(label, cells, numeric=True):
    cls = ' class="n"' if numeric else ""
    return (f'<tr><th scope="row">{escape(str(label))}</th>'
            + "".join(f"<td{cls}>{escape(str(c))}</td>" for c in cells) + "</tr>")


def share(rec, country, key="usd"):
    """Share of a Census record held by one origin, by value (default) or volume. An origin the API did not return had no
    recorded trade on the line that year."""
    if key == "usd":
        return rec.get(country, [0, 0])[1] / rec["total_usd"]
    return rec.get(country, [0, 0])[0] / rec["total_km3"]


def evaluate(inputs):
    ug, us_n = inputs["usgs_rare_gases"], inputs["usgs_rare_gases"]["us_neon"]
    cen, cx, ex = inputs["census"], inputs["comext"], load(EXPOSURE)
    usitc, jrc, dera = inputs["usitc"], inputs["jrc"], inputs["dera"]

    # USGS: world neon by the two rows USGS prints
    neon = ug["neon"]
    for y in ("2024", "2025"):
        # USGS rounds the world total (110 + 700 is printed as 800 for 2025)
        if abs((neon["United States"][y] + neon["Other countries"][y]) / neon["World"][y] - 1) > 0.02:
            raise SystemExit("neon: the USGS United States and other-countries rows no longer add to the world total")
    us_world = {y: neon["United States"][y] / neon["World"][y] for y in ("2024", "2025")}
    nir = [imp / cons for imp, cons in zip(us_n["imports"], us_n["apparent_consumption"])]
    for s, i, x, c in zip(us_n["sold_or_used"], us_n["imports"], us_n["exports_neon_krypton_xenon"], us_n["apparent_consumption"]):
        if abs((s + i - x) / c - 1) > 0.03:
            raise SystemExit("neon: USGS sales plus imports minus exports no longer give apparent consumption")

    # US Census: the neon line (from 2025) and the combined other-rare-gas line (to 2024)
    nl25, nl26 = cen["neon_line_imports"]["2025"], cen["neon_line_imports"]["2026_jan_sep"]
    neon_line = {"2025": {c: {"value": share(nl25, c), "volume": share(nl25, c, "km3")} for c in ("Ukraine", "Germany", "China", "Taiwan")},
                 "2026_jan_sep": {c: {"value": share(nl26, c), "volume": share(nl26, c, "km3")} for c in ("China", "Ukraine", "Canada")}}
    neon_line_vs_usgs = nl25["total_km3"] / us_n["imports"][4]          # thousand m3 = million litres
    other = dict(cen["other_line_imports"])
    sp = cen["split_2025_imports"]
    combined = {"total_usd": nl25["total_usd"] + sp["2804290030"]["total_usd"] + sp["2804290055"]["total_usd"]}
    for c in ("Ukraine", "Russia", "China", "Germany", "South Korea", "France", "Switzerland"):
        combined[c] = [0, sum(r.get(c, [0, 0])[1] for r in (nl25, sp["2804290030"], sp["2804290055"]))]
    other["2025"] = combined
    us_other = {y: {c: share(r, c) for c in ("Ukraine", "Russia", "China", "Germany", "France", "South Korea", "United Arab Emirates")}
                for y, r in other.items()}
    us_other_total = {y: r["total_usd"] for y, r in other.items()}
    usgs_nkx_imports_2021 = us_n["imports"][0] + ug["us_krypton_imports"][0] + ug["us_xenon_imports"][0]
    census_qty_ratio_2021 = cen["other_line_imports"]["2021"]["total_km3"] / usgs_nkx_imports_2021
    oe = cen["other_line_exports"]
    us_exports = {y: {"total_usd": r["total_usd"], "South Korea": share(r, "South Korea"), "Japan": share(r, "Japan")} for y, r in oe.items()}

    # Eurostat: CN 2804 29 90, neon, krypton and xenon, extra-EU
    eu = {y: {c: r[c] / r["total_eur"] for c in r if c not in ("total_eur", "total_100kg")} for y, r in cx["imports"].items()}
    eu_tot = {y: r["total_eur"] for y, r in cx["imports"].items()}
    eu_exp = {y: {"total_eur": r["total_eur"], "South Korea": r["South Korea"] / r["total_eur"], "Japan": r["Japan"] / r["total_eur"],
                  "United States": r["United States"] / r["total_eur"]} for y, r in cx["exports"].items()}
    eu_uaru_2021 = eu["2021"]["Ukraine"] + eu["2021"]["Russia"]

    # BACI basket
    by = ex["by_year"]
    years = [str(y) for y in ex["years"]]
    ua = {y: by[y]["sellers"]["Ukraine"] for y in years}
    cn = {y: by[y]["sellers"]["China"] for y in years}
    ru = {y: by[y]["sellers"]["Russia"] for y in years}
    per_kg = {c: {y: (by[y]["sellers"][c]["kusd"] * 1000 / (by[y]["sellers"][c]["tonnes"] * 1000)) for y in years} for c in SELLERS}
    conv = inputs["helium_price"]
    helium_usd_per_kg = conv["usd_per_m3_2025"] / (conv["tonnes_per_1000_ft3"] / conv["m3_per_1000_ft3"] * 1000)
    kr = {y: by[y]["markets"]["South Korea"] for y in years}
    wp = inputs["usitc_wp"]
    wp_usd_2021 = wp["ukraine_exports_m3"]["2021"] * wp["ukraine_auv_usd_m3"]["2021"]
    markets = {m: {y: by[y]["markets"][m] for y in ("2019", "2021", "2024")} for m in MARKETS}
    dest = {y: {d["name"]: d["share"] for d in ua[y]["destinations_value"]} for y in years}
    cn_dest = {y: {d["name"]: d["share"] for d in cn[y]["destinations_value"]} for y in years}
    ru_dest = {y: {d["name"]: d["share"] for d in ru[y]["destinations_value"]} for y in years}

    checks = [
        (round(100 * us_world["2024"]) == 14, "the US share of USGS world neon output in 2024 is no longer 14%"),
        ([round(100 * x) for x in nir] == us_n["net_import_reliance_pct"], "computed US net import reliance no longer matches USGS"),
        (round(100 * neon_line["2025"]["Ukraine"]["value"]) == 40 and round(100 * neon_line["2025"]["Germany"]["value"]) == 36
         and round(100 * neon_line["2025"]["China"]["value"]) == 23, "the US neon line of 2025 no longer reads Ukraine 40%, Germany 36%, China 23%"),
        (round(100 * neon_line["2025"]["Ukraine"]["volume"]) == 45 and round(100 * neon_line["2025"]["China"]["volume"]) == 45,
         "the 2025 US neon volumes no longer split 45% and 45%"),
        (round(100 * neon_line["2026_jan_sep"]["China"]["value"]) == 57 and round(100 * neon_line["2026_jan_sep"]["Ukraine"]["value"]) == 38,
         "the 2026 US neon line no longer reads China 57% and Ukraine 38%"),
        (neon_line_vs_usgs < 0.3, "the Census neon volume is no longer far below the USGS import estimate"),
        (census_qty_ratio_2021 > 200, "Census volumes on the other-rare-gas line are no longer over 200 times the USGS estimate"),
        ([round(100 * us_other[y]["Ukraine"]) for y in ("2019", "2021", "2022", "2023", "2024", "2025")] == [22, 26, 22, 8, 14, 13],
         "Ukraine's share of US imports of other rare gases has changed"),
        (round(100 * us_other["2019"]["Russia"]) == 24 and round(100 * us_other["2021"]["Russia"]) == 20 and us_other["2022"]["Russia"] == 0
         and us_other["2024"]["Russia"] < 0.015, "Russia's share of US imports of other rare gases has changed"),
        (round(100 * us_other["2019"]["China"]) == 1 and round(100 * us_other["2022"]["China"]) == 39 and round(100 * us_other["2024"]["China"]) == 17,
         "China's share of US imports of other rare gases has changed"),
        (all(oe[y]["total_usd"] > other[y]["total_usd"] for y in ("2021", "2024", "2025")), "US exports of other rare gases no longer exceed imports"),
        (round(100 * us_exports["2021"]["South Korea"]) == 58 and round(100 * us_exports["2024"]["South Korea"]) == 46,
         "South Korea's share of US exports of other rare gases has changed"),
        ([round(100 * eu[y]["Ukraine"]) for y in ("2019", "2021", "2022", "2023", "2024")] == [27, 26, 18, 16, 4] and round(100 * eu["2025"]["Ukraine"], 1) == 0.9,
         "Ukraine's share of EU imports of neon, krypton and xenon has changed"),
        (round(100 * eu["2019"]["Russia"]) == 11 and round(100 * eu["2021"]["Russia"]) == 23 and all(eu[y]["Russia"] == 0 for y in ("2023", "2024", "2025")),
         "Russia's share of EU imports has changed"),
        (round(100 * eu["2023"]["China"]) == 47 and round(100 * eu["2024"]["China"]) == 42 and round(100 * eu["2025"]["United States"]) == 50,
         "China's or the United States' share of EU imports has changed"),
        (round(100 * eu_uaru_2021) == 49 and jrc["eu_imports_from_russia_ukraine_2021"] == 0.47, "the 2021 Russia and Ukraine share no longer reads 49% against the JRC's 47%"),
        (all(cx["exports"][y]["total_eur"] > cx["imports"][y]["total_eur"] for y in cx["imports"]), "the EU is no longer a net exporter on CN 2804 29 90 in every year"),
        (round(100 * eu_exp["2025"]["South Korea"]) == 47 and round(100 * eu_exp["2025"]["Japan"]) == 34, "EU exports to South Korea and Japan have changed"),
        (round(ua["2019"]["kusd"] / 1000) == 20 and round(ua["2021"]["kusd"] / 1000) == 48 and round(ua["2022"]["kusd"] / 1000) == 58
         and round(ua["2023"]["kusd"] / 1000) == 20 and round(ua["2024"]["kusd"] / 1000, 1) == 2.2, "Ukraine's exports of the basket have changed"),
        (max(by[y]["exporter_share_value"]["Ukraine"] for y in years) < 0.025, "Ukraine's share of world basket exports is no longer under 2.5% in every year"),
        (round(100 * dest["2021"]["South Korea"]) == 49 and round(100 * dest["2022"]["South Korea"]) == 43, "Ukraine's sales to South Korea have changed"),
        (round(per_kg["Ukraine"]["2019"]) == 84 and round(per_kg["Ukraine"]["2021"]) == 233 and round(per_kg["Ukraine"]["2022"]) == 578,
         "Ukraine's average value per kilogram has changed"),
        (round(cn["2021"]["kusd"] / 1000) == 79 and round(cn["2022"]["kusd"] / 1000) == 717 and round(cn["2024"]["kusd"] / 1000) == 101
         and round(100 * cn_dest["2022"]["South Korea"]) == 69, "China's exports of the basket have changed"),
        (per_kg["China"]["2022"] > 5 * helium_usd_per_kg and per_kg["China"]["2024"] < helium_usd_per_kg, "China's average value per kilogram against the helium price has changed"),
        (round(kr["2021"]["kusd"] / 1000) == 289 and round(kr["2022"]["kusd"] / 1000) == 883 and round(100 * kr["2022"]["share_value"]["China"]) == 56,
         "South Korea's imports of the basket in 2022 have changed"),
        (round(100 * ru_dest["2024"]["China"]) == 61, "Russia's sales to China have changed"),
        (round(100 * markets["South Korea"]["2021"]["share_value"]["Ukraine"]) == 8 and round(100 * markets["United States"]["2021"]["share_value"]["Ukraine"]) == 8
         and all(markets[m]["2024"]["share_value"]["Ukraine"] < 0.005 for m in MARKETS), "the markets' purchases from Ukraine have changed"),
        (inputs["dera"]["korea_neon_origins_2017"]["Ukraine"] == 0.297, "the DERA Korea figure has changed"),
        (abs(wp_usd_2021 / (ua["2021"]["kusd"] * 1000) - 1) < 0.05, "the USITC working paper's 2021 Ukrainian exports no longer agree with BACI within 5%"),
        (inputs["usitc_wp"]["ukraine_share"]["2021"] == usitc["ukraine_share_world_neon_2022"], "the working paper's 2021 share no longer equals the briefing's 50%"),
        (round(per_kg["China"]["2022"] / helium_usd_per_kg) == 6, "China's 2022 value per kilogram is no longer about six times the helium price"),
    ]
    for ok, message in checks:
        if not ok:
            raise SystemExit("neon page text no longer matches the data: " + message)
    return {"usgs_us_share_of_world": us_world, "usgs_net_import_reliance": nir, "us_neon_line": neon_line,
            "us_neon_line_over_usgs_imports_2025": neon_line_vs_usgs, "us_other_rare_gases_import_shares": us_other,
            "us_other_rare_gases_import_total_usd": us_other_total, "census_quantity_over_usgs_2021": census_qty_ratio_2021,
            "us_other_rare_gases_exports": us_exports, "eu_import_shares": eu, "eu_import_total_eur": eu_tot, "eu_exports": eu_exp,
            "eu_ukraine_russia_2021": eu_uaru_2021, "basket": {"ukraine": ua, "china": cn, "russia": ru, "usd_per_kg": per_kg,
            "helium_usd_per_kg_2025": helium_usd_per_kg, "south_korea": kr, "markets": markets, "ukraine_destinations": dest,
            "china_destinations": cn_dest, "usitc_wp_ukraine_usd_2021": wp_usd_2021, "russia_destinations": ru_dest,
            "ukraine_share_world": {y: by[y]["exporter_share_value"]["Ukraine"] for y in years}, "years": years}}


def link(sources, key, label=None):
    s = sources[key]
    return f'<a href="{escape(s["url"], quote=True)}">{escape(label or s["title"])}</a>.'


def bar(x, y, w, h, fill, title):
    w = max(w, 1.0)
    r = min(3, w / 2)
    d = f"M{x} {y}h{w - r:.1f}a{r} {r} 0 0 1 {r} {r}v{h - 2 * r:.1f}a{r} {r} 0 0 1 -{r} {r}h-{w - r:.1f}z"
    return f'<path d="{d}" fill="{fill}"><title>{escape(title)}</title></path>'


def chart_ukraine(b):
    """Ukraine's exports of the HS 2804.29 basket by value, US$ million, one bar per year."""
    left, plot, h, step, scale = 48, 380, 14, 20, 60.0
    body, y = [], 4
    for yr in b["years"]:
        v = b["ukraine"][yr]["kusd"] / 1000
        body.append(f'<text x="{left - 8}" y="{y + 11}" fill="{INK}" text-anchor="end">{yr}</text>')
        w = v / scale * plot
        body.append(bar(left, y, w, h, NAVY if yr != "2022" else TEAL, f"Ukraine, {yr}: US${v:,.1f} million of HS 2804.29 exports"))
        body.append(f'<text x="{left + max(w, 1) + 6:.1f}" y="{y + 11}" fill="{INK}">{v:,.1f}</text>')
        y += step
    return (f'<svg viewBox="0 0 520 {y + 4}" role="img" aria-label="Ukraine exports of rare gases other than argon, US dollars, 2017 to 2024" style="{FONT};font-size:12.5px">'
            f'<line x1="{left}" x2="{left}" y1="2" y2="{y}" stroke="{RULE}"/>' + "".join(body) + "</svg>")


def chart_eu(eu):
    """Share of EU imports from outside the EU of CN 2804 29 90 by value: Ukraine, Russia, China, United States, by year."""
    series = (("Ukraine", NAVY), ("Russia", GREY), ("China", TEAL), ("United States", AMBER))
    left, plot, h = 48, 360, 9
    body, y = [], 4
    for yr in ("2019", "2021", "2022", "2023", "2024", "2025"):
        body.append(f'<text x="{left - 8}" y="{y + 20}" fill="{INK}" text-anchor="end">{yr}</text>')
        for name, col in series:
            v = eu[yr][name]
            w = v * plot / 0.6
            body.append(bar(left, y, w, h, col, f"{name}, {yr}: {pct_cell(v)} of EU imports of neon, krypton and xenon from outside the EU, by value"))
            body.append(f'<text x="{left + max(w, 1) + 5:.1f}" y="{y + 8}" fill="{INK}" font-size="10.5">{pct_cell(v)}</text>')
            y += h + 1
        y += 8
    legend_y = y + 6
    leg = "".join(f'<rect x="{left + i * 110}" y="{legend_y - 9}" width="10" height="10" fill="{col}"/>'
                  f'<text x="{left + i * 110 + 14}" y="{legend_y}" fill="{INK}">{escape(name)}</text>' for i, (name, col) in enumerate(series))
    return (f'<svg viewBox="0 0 520 {legend_y + 6}" role="img" aria-label="Origin of EU imports of neon, krypton and xenon, 2019 to 2025" style="{FONT};font-size:12.5px">'
            f'<line x1="{left}" x2="{left}" y1="2" y2="{y - 6}" stroke="{RULE}"/>' + "".join(body) + leg + "</svg>")


LABELS = {"mcs2026": "USGS, helium and rare gases, 2026 edition", "usitc2022": "USITC staff briefing, April 2022",
          "usitc_wp2022": "USITC staff working paper, July 2022", "jrc2022": "European Commission JRC, rare gases briefing, 2022", "dera2018": "DERA, Edelgase, 2018",
          "census": "US Census Bureau, HTS 2804.29", "comext": "Eurostat Comext, CN 2804 29 90", "japan_tariff": "Japan Customs tariff schedule, chapter 28",
          "micron": "Micron, company statement", "gigaphoton": "Gigaphoton, company statement, 30 September 2026",
          "posco": "POSCO, company statement, 4 September 2024", "ingas": "Ingas, company website", "baci": "CEPII BACI V202601"}


def render(inputs, r):
    src, quotes = inputs["sources"], inputs["quotes"]
    ug, us_n = inputs["usgs_rare_gases"], inputs["usgs_rare_gases"]["us_neon"]
    cen, cx = inputs["census"], inputs["comext"]
    usitc, jrc, dera, co = inputs["usitc"], inputs["jrc"], inputs["dera"], inputs["companies"]
    b, nl, uo, eu = r["basket"], r["us_neon_line"], r["us_other_rare_gases_import_shares"], r["eu_import_shares"]

    def q(key):
        return escape(quotes[key]["text"], quote=False)

    gas_rows = []
    for gas in ("neon", "krypton", "xenon"):
        g = ug[gas]
        gas_rows.append(row(gas.capitalize(), [g["United States"]["2024"], g["United States"]["2025"], g["Other countries"]["2024"],
                                               g["Other countries"]["2025"], g["World"]["2024"], g["World"]["2025"],
                                               pct(g["United States"]["2024"] / g["World"]["2024"], 1 if gas != "neon" else 0)]))
    us_rows = [row(str(y), [s, i, c, f"{n}%"]) for y, s, i, c, n in zip(us_n["years"], us_n["sold_or_used"], us_n["imports"],
                                                                      us_n["apparent_consumption"], us_n["net_import_reliance_pct"])]
    line_rows = [
        row("World (HS, six digits)", ["2804.29", "Helium, neon, krypton and xenon together", "BACI, all reporters"], numeric=False),
        row("European Union (CN, eight digits)", ["2804 29 10 / 2804 29 90", "Helium / neon, krypton and xenon together", "Eurostat, read"], numeric=False),
        row("United States, imports (HTS, ten digits)", ["2804.29.0010 / 0050 to 2024", "Helium / all other rare gases", "Census, read"], numeric=False),
        row("United States, imports from January 2025", ["2804.29.0020 / 0030 / 0055", "Neon / isotopically pure rare gases / other", "Census, read"], numeric=False),
        row("United States, exports", ["2804.29.0010 / 0050", "Helium / all other rare gases", "Census, read"], numeric=False),
        row("Japan (statistical code)", ["2804.29-100 / -200", "Helium / other", "Tariff schedule read; statistics not opened"], numeric=False),
        row("South Korea (HSK, ten digits)", ["2804292000", "Neon", "Named by the JRC and DERA; statistics not opened"], numeric=False),
    ]
    yrs = ("2019", "2021", "2022", "2023", "2024", "2025")
    us_other_rows = [row(c, [pct_cell(uo[y][c]) for y in yrs]) for c in ("Ukraine", "Russia", "China", "Germany", "France", "South Korea")]
    us_other_rows.append(row("Total, US$ million", [f'{r["us_other_rare_gases_import_total_usd"][y] / 1e6:.1f}' for y in yrs]))
    eu_rows = [row(c, [pct_cell(eu[y][c]) for y in yrs]) for c in ("Ukraine", "Russia", "China", "United States", "Switzerland")]
    eu_rows.append(row("Total, € million", [f'{cx["imports"][y]["total_eur"] / 1e6:.1f}' for y in yrs]))
    eu_rows.append(row("EU exports outside the EU, € million", [f'{cx["exports"][y]["total_eur"] / 1e6:.1f}' for y in yrs]))
    nl25 = cen["neon_line_imports"]["2025"]
    neon_rows = [row(c, [f'{nl["2025"][c]["value"]:.0%}' if c in nl["2025"] else "none recorded",
                         f'{nl["2025"][c]["volume"]:.0%}' if c in nl["2025"] else "none recorded",
                         f'{nl["2026_jan_sep"][c]["value"]:.0%}' if c in nl["2026_jan_sep"] else "none recorded"]) for c in ("Ukraine", "Germany", "China", "Canada")]
    neon_rows.append(row("Total", [f'US${nl25["total_usd"] / 1e6:.2f} million', f'{nl25["total_km3"]} million litres',
                                   f'US${cen["neon_line_imports"]["2026_jan_sep"]["total_usd"] / 1e6:.2f} million']))

    def own(m, c):
        return "own exporter" if m == c else None
    market_rows = []
    for m in MARKETS:
        x = b["markets"][m]
        cells = [f'{x["2024"]["kusd"] / 1000:,.0f}']
        for c in SELLERS:
            for y in ("2021", "2024"):
                cells.append(own(m, c) or pct_cell(x[y]["share_value"][c]))
        market_rows.append(row(m, cells))

    tr = load(TRADE)
    tyear = tr["years"][-1]
    boundary = inputs["trade_boundaries"]["280429"].format(ua=pct_cell(b["ukraine_share_world"][str(tyear)]), year=tyear)
    trade_rows = []
    for code in tr["codes"]:
        item = tr["years_data"][str(tyear)][code]
        top = item["exporters"][0]
        cells = (f"Rare gases other than argon ({code})", f'USD {item["world_usd"] / 1e6:,.0f} million', f'{top["name"]} · {top["share"]:.0%}', boundary)
        trade_rows.append(f'<tr data-trade-code="{escape(code)}">' + "".join(f"<td>{escape(c)}</td>" for c in cells) + "</tr>")

    sp = cen["split_2025_imports"]
    ue = r["us_other_rare_gases_exports"]
    values = {
        "title": escape(TITLE), "deck": escape(DECK), "date": inputs["version"], "trade_year": tyear,
        "chart_ukraine": chart_ukraine(b), "chart_eu": chart_eu(eu),
        "gas_rows": "\n".join(gas_rows), "us_rows": "\n".join(us_rows), "line_rows": "\n".join(line_rows),
        "us_other_rows": "\n".join(us_other_rows), "eu_rows": "\n".join(eu_rows), "neon_rows": "\n".join(neon_rows),
        "market_rows": "\n".join(market_rows), "trade_rows": "\n".join(trade_rows), "value_year": tyear,
        # USGS
        "w24": ug["neon"]["World"]["2024"], "w25": ug["neon"]["World"]["2025"], "us24": ug["neon"]["United States"]["2024"],
        "us25": ug["neon"]["United States"]["2025"], "oth24": ug["neon"]["Other countries"]["2024"],
        "us_s": pct(r["usgs_us_share_of_world"]["2024"]), "kr_w": ug["krypton"]["World"]["2024"], "xe_w": ug["xenon"]["World"]["2024"],
        "us_sold25": us_n["sold_or_used"][4], "us_imp25": us_n["imports"][4], "us_cons25": us_n["apparent_consumption"][4],
        "us_nir25": us_n["net_import_reliance_pct"][4], "us_imp21": us_n["imports"][0], "us_nir21": us_n["net_import_reliance_pct"][0],
        "eu_lamps": pct(ug["us_neon_end_use_2025"]["lamps"]), "eu_semi": pct(ug["us_neon_end_use_2025"]["semiconductors"]),
        # USITC, JRC, DERA
        "jrc_eu47": pct(jrc["eu_imports_from_russia_ukraine_2021"]), "jrc_kr34": pct(jrc["korea_neon_from_ukraine_russia_2019_2021"]),
        "jrc_us_ua": pct(jrc["us_rare_gases_from_ukraine_2018_2021"]), "jrc_us_ru": pct(jrc["us_rare_gases_from_russia_2018_2021"]),
        "jrc_kr_plant": f'{jrc["korea_first_plant_nm3"]:,}',
        "d_crude17": dera["crude_neon_2017_ml"], "d_pure17": dera["pure_neon_2017_ml"], "d_cap17": dera["crude_capacity_2017_ml"],
        "d_crude15": dera["crude_neon_2015_ml"], "d_dem15": dera["demand_2015_ml"],
        "d_ice07": pct(dera["iceblick_neon_share"]["2007"]), "d_ice15": pct(dera["iceblick_neon_share"]["2015"]),
        "d_kr17": f'{dera["korea_neon_imports_kg"]["2017"]:,}', "d_kr_us": pct(dera["korea_neon_origins_2017"]["United States"], 1),
        "d_kr_ua": pct(dera["korea_neon_origins_2017"]["Ukraine"], 1), "d_kr_cn": pct(dera["korea_neon_origins_2017"]["China"], 1),
        "d_cymer": pct(dera["cymer_reduction"]), "d_giga": pct(dera["gigaphoton_recycling_up_to"]),
        "g_kl": co["gigaphoton_kl_per_unit_year"], "g_share": pct_cell(co["gigaphoton_kl_per_unit_year"] / 1000 / ug["neon"]["World"]["2025"]),
        # Census
        "nl_tot": nl25["total_km3"], "nl_usd": f'{nl25["total_usd"] / 1e6:.2f}', "nl_ua": pct(nl["2025"]["Ukraine"]["value"]),
        "nl_de": pct(nl["2025"]["Germany"]["value"]), "nl_cn": pct(nl["2025"]["China"]["value"]),
        "nl_uav": pct(nl["2025"]["Ukraine"]["volume"]), "nl_cnv": pct(nl["2025"]["China"]["volume"]), "nl_dev": pct(nl["2025"]["Germany"]["volume"]),
        "nl26_cn": pct(nl["2026_jan_sep"]["China"]["value"]), "nl26_ua": pct(nl["2026_jan_sep"]["Ukraine"]["value"]),
        "nl26_tot": cen["neon_line_imports"]["2026_jan_sep"]["total_km3"],
        "nl_vs": pct(r["us_neon_line_over_usgs_imports_2025"]),
        "nesoi_usd": f'{sp["2804290055"]["total_usd"] / 1e6:.1f}', "nesoi_km3": f'{sp["2804290055"]["total_km3"]:,}',
        "iso_usd": f'{sp["2804290030"]["total_usd"] / 1e6:.1f}', "iso_de": pct(sp["2804290030"]["Germany"][1] / sp["2804290030"]["total_usd"]),
        "q_ratio": f'{round(r["census_quantity_over_usgs_2021"], -1):.0f}', "q21": f'{cen["other_line_imports"]["2021"]["total_km3"]:,}',
        "usgs_nkx21": f'{us_n["imports"][0] + ug["us_krypton_imports"][0] + ug["us_xenon_imports"][0]:.0f}',
        "uo19_ua": pct(uo["2019"]["Ukraine"]), "uo21_ua": pct(uo["2021"]["Ukraine"]), "uo22_ua": pct(uo["2022"]["Ukraine"]),
        "uo23_ua": pct(uo["2023"]["Ukraine"]), "uo24_ua": pct(uo["2024"]["Ukraine"]), "uo25_ua": pct(uo["2025"]["Ukraine"]),
        "uo19_ru": pct(uo["2019"]["Russia"]), "uo21_ru": pct(uo["2021"]["Russia"]), "uo24_ru": pct_cell(uo["2024"]["Russia"]),
        "uo19_cn": pct(uo["2019"]["China"]), "uo22_cn": pct(uo["2022"]["China"]), "uo24_cn": pct(uo["2024"]["China"]),
        "uo24_kr": pct(uo["2024"]["South Korea"]), "uo23_ae": pct(uo["2023"]["United Arab Emirates"]),
        "ux21": f'{ue["2021"]["total_usd"] / 1e6:.1f}', "ux24": f'{ue["2024"]["total_usd"] / 1e6:.1f}', "ux25": f'{ue["2025"]["total_usd"] / 1e6:.1f}',
        "um21": f'{r["us_other_rare_gases_import_total_usd"]["2021"] / 1e6:.1f}', "um24": f'{r["us_other_rare_gases_import_total_usd"]["2024"] / 1e6:.1f}',
        "ux21_kr": pct(ue["2021"]["South Korea"]), "ux24_kr": pct(ue["2024"]["South Korea"]),
        # Eurostat
        "eu19_ua": pct(eu["2019"]["Ukraine"]), "eu21_ua": pct(eu["2021"]["Ukraine"]), "eu22_ua": pct(eu["2022"]["Ukraine"]),
        "eu23_ua": pct(eu["2023"]["Ukraine"]), "eu24_ua": pct(eu["2024"]["Ukraine"]), "eu25_ua": pct_cell(eu["2025"]["Ukraine"]),
        "eu19_ru": pct(eu["2019"]["Russia"]), "eu21_ru": pct(eu["2021"]["Russia"]), "eu22_ru": pct_cell(eu["2022"]["Russia"]),
        "eu19_cn": pct(eu["2019"]["China"]), "eu23_cn": pct(eu["2023"]["China"]), "eu24_cn": pct(eu["2024"]["China"]),
        "eu24_ch": pct(eu["2024"]["Switzerland"]), "eu25_us": pct(eu["2025"]["United States"]), "eu25_cn": pct(eu["2025"]["China"]),
        "eu_uaru21": pct(r["eu_ukraine_russia_2021"]),
        "eu_m24": f'{cx["imports"]["2024"]["total_eur"] / 1e6:.1f}', "eu_x24": f'{cx["exports"]["2024"]["total_eur"] / 1e6:.1f}',
        "eu_m25": f'{cx["imports"]["2025"]["total_eur"] / 1e6:.1f}', "eu_x25": f'{cx["exports"]["2025"]["total_eur"] / 1e6:.1f}',
        "eux25_kr": pct(r["eu_exports"]["2025"]["South Korea"]), "eux25_jp": pct(r["eu_exports"]["2025"]["Japan"]),
        # BACI
        "ua17": f'{b["ukraine"]["2017"]["kusd"] / 1000:.1f}', "ua19": f'{b["ukraine"]["2019"]["kusd"] / 1000:.1f}',
        "ua21": f'{b["ukraine"]["2021"]["kusd"] / 1000:.1f}', "ua22": f'{b["ukraine"]["2022"]["kusd"] / 1000:.1f}',
        "ua23": f'{b["ukraine"]["2023"]["kusd"] / 1000:.1f}', "ua24": f'{b["ukraine"]["2024"]["kusd"] / 1000:.1f}',
        "ua_w21": pct_cell(b["ukraine_share_world"]["2021"]), "ua_w24": pct_cell(b["ukraine_share_world"]["2024"]),
        "ua_d21_kr": pct(b["ukraine_destinations"]["2021"]["South Korea"]), "ua_d21_us": pct(b["ukraine_destinations"]["2021"]["United States"]),
        "ua_d22_kr": pct(b["ukraine_destinations"]["2022"]["South Korea"]), "ua_d22_us": pct(b["ukraine_destinations"]["2022"]["United States"]),
        "kg_ua19": f'{b["usd_per_kg"]["Ukraine"]["2019"]:.0f}', "kg_ua21": f'{b["usd_per_kg"]["Ukraine"]["2021"]:.0f}',
        "kg_ua22": f'{b["usd_per_kg"]["Ukraine"]["2022"]:.0f}', "kg_cn19": f'{b["usd_per_kg"]["China"]["2019"]:.0f}',
        "kg_cn21": f'{b["usd_per_kg"]["China"]["2021"]:.0f}', "kg_cn22": f'{b["usd_per_kg"]["China"]["2022"]:.0f}',
        "kg_cn24": f'{b["usd_per_kg"]["China"]["2024"]:.0f}', "kg_he": f'{b["helium_usd_per_kg_2025"]:.0f}',
        "kg_ratio": f'{b["usd_per_kg"]["China"]["2022"] / b["helium_usd_per_kg_2025"]:.0f}',
        "he_m3": inputs["helium_price"]["usd_per_m3_2025"],
        "cn19": f'{b["china"]["2019"]["kusd"] / 1000:.1f}', "cn21": f'{b["china"]["2021"]["kusd"] / 1000:.1f}',
        "cn22": f'{b["china"]["2022"]["kusd"] / 1000:,.0f}', "cn23": f'{b["china"]["2023"]["kusd"] / 1000:,.0f}', "cn24": f'{b["china"]["2024"]["kusd"] / 1000:,.0f}',
        "cn_d22_kr": pct(b["china_destinations"]["2022"]["South Korea"]),
        "kr21": f'{b["south_korea"]["2021"]["kusd"] / 1000:,.0f}', "kr22": f'{b["south_korea"]["2022"]["kusd"] / 1000:,.0f}',
        "kr22_cn": pct(b["south_korea"]["2022"]["share_value"]["China"]),
        "wp_m3": f'{inputs["usitc_wp"]["ukraine_exports_m3"]["2021"]:,}', "wp_auv": f'{inputs["usitc_wp"]["ukraine_auv_usd_m3"]["2021"]:.0f}',
        "wp_usd": f'{b["usitc_wp_ukraine_usd_2021"] / 1e6:.1f}',
        "ru21": f'{b["russia"]["2021"]["kusd"] / 1000:.1f}', "ru24": f'{b["russia"]["2024"]["kusd"] / 1000:.1f}',
        "ru_d24_cn": pct(b["russia_destinations"]["2024"]["China"]),
        "m_kr21_ua": pct(b["markets"]["South Korea"]["2021"]["share_value"]["Ukraine"]), "m_us21_ua": pct(b["markets"]["United States"]["2021"]["share_value"]["Ukraine"]),
        "references": "\n".join(f'    <li><a href="{escape(s_["url"], quote=True)}">{escape(s_["title"])}</a> · {escape(s_["vintage"])}</li>' for s_ in src.values()),
    }
    values.update({"q_" + k: q(k) for k in quotes})
    values.update({"s_" + k: link(src, k, v) for k, v in LABELS.items()})
    return Template(TEMPLATE.read_text(encoding="utf-8")).substitute(values)


def page_checks(page):
    """No unfilled field; none of the words the house style excludes outside quotations; and neon is never said to be mined
    in the page's own words (USGS speaks of production by fractional distillation of air)."""
    if re.search(r"\$[a-z_]", page):
        raise SystemExit("neon page has an unfilled field: " + re.search(r"\$[a-z_]\w*", page).group(0))
    body = re.sub(r"<head>.*?</head>", " ", page, flags=re.S)
    body = re.sub(r"<(script|style|svg)\b.*?</\1>", " ", body, flags=re.S | re.I)
    body = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", body))
    own = re.sub(r"“[^”]*”", " ", body)          # the page's own words, quotations removed
    for word in ("dominat", "stranglehold", "weaponi", "crisis", "the world's", "—", "–", "chokepoint", "half the world"):
        if word in own.lower():
            raise SystemExit(f"neon page uses a word or dash the house style excludes: {word}")
    m = re.search(r"\bmin(e|es|ed|ing)\b", own, flags=re.I)
    if m:
        raise SystemExit("neon page uses a mining word outside a quotation: " + own[max(0, m.start() - 80):m.end() + 40])


def build():
    inputs = load(INPUTS)
    results = evaluate(inputs)
    page = render(inputs, results)
    page_checks(page)
    ug, b = inputs["usgs_rare_gases"], results["basket"]
    data = {
        "title": "Neon chain", "h1": TITLE, "deck": DECK, "published": True, "version": inputs["version"],
        "chokepoint": {
            "product": "Chip lithography", "stage": "Air separation and purification", "mechanism": "byproduct", "research": True,
            "physics": ("Neon is separated from air by fractional distillation in large air-separation units, many of them built to supply "
                        "oxygen to steel plants, as a crude mixture with helium that DERA puts at about 50% neon, and is then purified. "
                        f'USGS estimates world output at {ug["neon"]["World"]["2024"]} million litres in 2024'),
            "holder": "Not measured by country (USGS names only the United States); Ukraine before 2022, by estimate",
            "share": (f'United States {pct(results["usgs_us_share_of_world"]["2024"])} of world neon output in 2024 (USGS, from consultancy data; '
                      'no other country is named); Ukraine an estimated 50% of neon worldwide in 2022 (USITC staff briefing) and 70% to 75% '
                      'of crude neon supply in 2015 (DERA, from trade-press estimates). Ukraine 27% of EU imports of neon, krypton and xenon '
                      f'from outside the EU by value in 2019 and {pct_cell(results["eu_import_shares"]["2025"]["Ukraine"])} in 2025 (Eurostat)'),
            "control": "—", "conf": "estimate",
        },
        "related": [{"href": "../helium-chain/helium-chain", "label": "Helium chain"},
                    {"href": "../semiconductor-inputs-chain/semiconductor-inputs-chain", "label": "Semiconductor inputs"},
                    {"href": "../silicon-chip/silicon-chain", "label": "From silicon to chips"}],
        "sources": inputs["sources"],
        "inputs": {k: inputs[k] for k in inputs if k not in ("sources", "version", "note")},
        "results": results,
    }
    OUT.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
    ARTICLE.write_text(page, encoding="utf-8", newline="\n")
    print("wrote neon_chain.json and neon-chain.html: United States %s of world neon output (2024); Ukraine %s of EU imports in 2019, %s in 2025"
          % (pct(results["usgs_us_share_of_world"]["2024"]), pct(results["eu_import_shares"]["2019"]["Ukraine"]),
             pct_cell(results["eu_import_shares"]["2025"]["Ukraine"])))


if __name__ == "__main__":
    build()
