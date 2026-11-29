"""Build the static helium study and its evidence JSON.

Inputs: evidence_inputs.json (USGS, BLM, IEA, US Census, Eurostat and NIST figures and quotations, transcribed and checked on
29 Nov 2026), article.html.in, out/helium_exposure.json (trade in the HS 2804.29 basket by value and weight and each market's
suppliers, written by extract_exposure.py) and out/helium_trade.json (trade by value, written earlier by extract_baci.py and
not rewritten). No network access. Run from the repository root:
    python helium-chain/record_helium.py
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
EXPOSURE = HERE / "out" / "helium_exposure.json"
TRADE = HERE / "out" / "helium_trade.json"
OUT = HERE / "out" / "helium_chain.json"
ARTICLE = HERE / "helium-chain.html"

TITLE = "The United States and Qatar produced 79% of helium in 2024; plants ran at under half their capacity in 2023"
DECK = ("USGS puts 2024 output at 183 million cubic metres: 80 million in the United States, a sales figure that includes helium "
        "drawn from storage and helium extracted in Canada and purified there, and 64 million in Qatar. Helium is traded inside a customs basket "
        "of rare gases; the national lines that isolate it show the United States buying 55% of its helium imports from Canada "
        "by volume in 2024 and the EU 37% from Algeria by value.")
MARKETS = ("United States", "European Union", "Japan", "South Korea", "India", "China")
COUNTRIES = ("United States", "Qatar", "Russia", "Algeria", "Canada", "China", "Poland", "South Africa", "Australia")
NAVY, TEAL, AMBER, GREY, INK, RULE = "#15323a", "#0e7c74", "#b7791f", "#aab5ba", "#1a1f24", "#e6e9e8"
FONT = "font-family:Inter,system-ui,Segoe UI,Arial,sans-serif"


def load(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def pct(x, places=0):
    return f"{100 * x:.{places}f}%"


def pct_cell(x):
    if 0 < x < 0.001:
        return "under 0.1%"
    return pct(x, 1) if 0 < x < 0.01 else pct(x)


def row(label, cells, numeric=True):
    cls = ' class="n"' if numeric else ""
    return (f'<tr><th scope="row">{escape(str(label))}</th>'
            + "".join(f"<td{cls}>{escape(str(c))}</td>" for c in cells) + "</tr>")


def table_shares(rows, world, name, tolerance=0.03):
    """Shares of a published world total. USGS rounds the total to two or three significant figures (190 may stand for
    anything from 185 to 194), so the rows are allowed to differ from it by the tolerance."""
    if abs(sum(rows.values()) / world - 1) > tolerance:
        raise SystemExit(f"helium: the {name} country rows do not add to the published world total")
    ranked = sorted(rows, key=rows.get, reverse=True)
    return {"world": world, "ranked": ranked, "share": {k: v / world for k, v in rows.items()}}


def evaluate(inputs):
    wp, m25, yb, us, fr = inputs["world_production"], inputs["mcs2025_tables"], inputs["yearbook"], inputs["salient_us"], inputs["federal_reserve"]
    cen, cx, iea = inputs["census"], inputs["comext"], inputs["iea"]
    p24 = table_shares(wp["rows_2024"], wp["world_2024"], "2024")
    p25 = table_shares(wp["rows_2025"], wp["world_2025"], "2025")
    rows25ed = dict(m25["rows_2024"], **{"United States (extracted from natural gas)": m25["us_extracted_2024"],
                                          "United States (from the Cliffside Field)": m25["us_cliffside_2024"]})
    p24_first = table_shares(rows25ed, m25["world_2024"], "2025-edition 2024")
    s24, s25 = p24["share"], p25["share"]

    years = [str(y) for y in yb["years"]]
    history = {}
    for i, y in enumerate(years):
        rows = {c: v[i] for c, v in yb["production"].items()}
        history[y] = table_shares(rows, yb["world"][i], f"{y} yearbook", tolerance=0.02)["share"]
    history["2024"], history["2025e"] = s24, s25
    worlds = dict(zip(years, yb["world"]), **{"2024": wp["world_2024"], "2025e": wp["world_2025"]})

    i23 = years.index("2023")
    cap = yb["capacity_2023"]
    utilisation = {c: yb["production"][c][i23] / cap[c] for c in ("United States", "Qatar", "Algeria", "Russia", "Canada")}
    utilisation["world"] = yb["world"][i23] / cap["Total"]
    if abs(sum(v for k, v in cap.items() if k != "Total") / cap["Total"] - 1) > 0.02:
        raise SystemExit("helium: the 2023 capacity rows do not add to the published total")

    storage = {"conservation_end_2023": yb["blm_conservation_helium_dec31"][i23],
               "conservation_over_world_2023": yb["blm_conservation_helium_dec31"][i23] / yb["world"][i23],
               "net_withdrawal_2023": yb["us_withdrawn_from_storage"][i23] - yb["us_accepted_into_storage"][i23],
               "lots_total": fr["lot1_m3_million"] + fr["lot2_m3_million"],
               "cliffside_over_world_2024": m25["us_cliffside_2024"] / m25["world_2024"],
               "recovered_over_sales_2023": yb["us_recovered_from_gas"][i23] / yb["us_sales"][i23]}
    storage["net_withdrawal_over_world_2023"] = storage["net_withdrawal_2023"] / yb["world"][i23]

    conv = inputs["conversion"]
    tonnes_per_million_m3 = conv["tonnes_per_1000_ft3"] / conv["m3_per_1000_ft3"] * 1e6
    f = inputs["physics"]["usgs_substitute_limit_f"]
    kelvin = (f + 459.67) * 5 / 9

    # national lines that isolate helium
    ci, ce = cen["imports_helium"], cen["exports_helium"]
    us_lines = {}
    for y in ("2024", "2025"):
        rec = ci[y]
        us_lines[y] = {c: {"volume": rec[c][0] / rec["total_km3"], "value": rec[c][1] / rec["total_usd"]}
                       for c in rec if c not in ("total_km3", "total_usd")}
    us_basket = {y: ci[y]["total_usd"] / cen["imports_hs6_usd"][y] for y in ("2022", "2024", "2025")}
    us_basket_exports = {"2022": cen["exports_helium_usd_2022"] / cen["exports_hs6_usd"]["2022"],
                         "2024": ce["2024"]["total_usd"] / cen["exports_hs6_usd"]["2024"]}
    eu = {}
    for y, rec in cx["extra_eu_helium"].items():
        eu[y] = {c: rec[c] / rec["total_eur"] for c in rec if c not in ("total_eur", "total_100kg")}
    eu_basket = {y: cx["extra_eu_helium"][y]["total_eur"] / v for y, v in cx["extra_eu_rare_gases_eur"].items()}
    w24 = cx["weight_100kg_2024"]
    eu_weight_2024 = {c: w24[c] / cx["extra_eu_helium"]["2024"]["total_100kg"] for c in w24}
    eu_eur_per_kg_2024 = {c: cx["extra_eu_helium"]["2024"][c] / (w24[c] * 100) for c in w24}

    exposure = load(EXPOSURE)
    ty, by = [str(y) for y in exposure["years"]][-1], [str(y) for y in exposure["years"]][0]
    now, then = exposure["by_year"][ty], exposure["by_year"][by]
    leader = now["world"]["by_value"]["top"][0]["name"]
    markets = {}
    for m in MARKETS:
        rec = now["markets"][m]
        markets[m] = {"value_kusd": rec["by_value"]["tonnes"], "tonnes": rec["tonnes"],
                      "from_leader_value": None if m == leader else rec["by_value"]["named"].get(leader, 0.0),
                      "from_leader_weight": None if m == leader else rec["named"].get(leader, 0.0),
                      "largest_value": rec["by_value"]["top"][0]["name"], "largest_value_share": rec["by_value"]["top"][0]["share"],
                      "largest_weight": rec["top"][0]["name"], "largest_weight_share": rec["top"][0]["share"],
                      "named_value": rec["by_value"]["named"], "named_weight": rec["named"],
                      "base_named_value": then["markets"][m]["by_value"]["named"]}
    series = exposure["series"]
    world = now["world"]
    trade = {"year": int(ty), "base_year": int(by), "leader_by_value": leader, "world_kusd": world["by_value"]["tonnes"],
             "world_tonnes": world["tonnes"], "exporters_value": world["by_value"]["named"], "exporters_weight": world["named"],
             "leader_by_weight": world["top"][0]["name"], "usd_per_kg": world["usd_per_kg"], "usd_per_kg_all": world["usd_per_kg_all"],
             "markets": markets,
             "russia_exports_t": {y: series[y]["exporters_t"]["Russia"] for y in series},
             "china_from_russia_t": {y: series[y]["china_imports_from_t"]["Russia"] for y in series},
             "china_from_russia_share_t": {y: series[y]["china_imports_from_t"]["Russia"] / series[y]["china_imports_t"] for y in series},
             "russia_dest_china_t": now["destinations"]["Russia"]["named"]["China"],
             "us_exports_basket_t": series[ty]["exporters_t"]["United States"]}
    trade["us_helium_exports_converted_t"] = ce[ty]["total_km3"] / 1000 * tonnes_per_million_m3

    checks = [
        (p24["ranked"][:4] == ["United States", "Qatar", "Russia", "Algeria"], "the order of producers in 2024 has changed"),
        (round(100 * s24["United States"]) == 44 and round(100 * s24["Qatar"]) == 35 and round(100 * (s24["United States"] + s24["Qatar"])) == 79,
         "the 2024 shares no longer read United States 44%, Qatar 35%, together 79%"),
        (round(100 * s24["Russia"]) == 9 and round(100 * s24["Algeria"]) == 6, "Russia's or Algeria's 2024 share has changed"),
        (round(100 * s25["United States"]) == 43 and round(100 * s25["Qatar"]) == 33, "the 2025 estimates no longer read 43% and 33%"),
        (round(100 * p24_first["share"]["United States (extracted from natural gas)"]) == 38
         and round(100 * (p24_first["share"]["United States (extracted from natural gas)"] + p24_first["share"]["United States (from the Cliffside Field)"])) == 45,
         "the 2025-edition basis for the United States no longer reads 38% and 45%"),
        (round(100 * iea["qatar_share_of_production"]) == round(100 * s24["Qatar"]), "the IEA and USGS figures for Qatar no longer agree"),
        (round(100 * history["2019"]["United States"]) == 55 and round(100 * history["2019"]["Qatar"]) == 29
         and round(100 * history["2023"]["United States"]) == 47 and round(100 * history["2023"]["Qatar"]) == 38,
         "the 2019 and 2023 shares no longer read 55%, 29%, 47% and 38%"),
        (history["2019"]["Algeria"] > history["2023"]["Algeria"] and history["2023"]["Russia"] < history["2024"]["Russia"],
         "Algeria's fall or Russia's rise no longer shows"),
        (round(100 * utilisation["world"]) == 48 and round(100 * utilisation["Algeria"]) == 18 and round(100 * utilisation["Russia"]) == 26
         and round(100 * utilisation["Qatar"]) == 92 and round(100 * utilisation["United States"]) == 42, "the 2023 capacity use has changed"),
        (round(100 * storage["conservation_over_world_2023"]) == 30 and round(100 * storage["net_withdrawal_over_world_2023"]) == 10
         and round(100 * storage["cliffside_over_world_2024"]) == 7, "the storage figures no longer read 30%, 10% and 7% of world output"),
        (abs(storage["lots_total"] - storage["conservation_end_2023"]) < 3, "the helium sold in 2024 no longer matches the federal holding"),
        (round(100 * storage["recovered_over_sales_2023"]) == 78, "US recovery over sales in 2023 is no longer 78%"),
        (round(kelvin) == 17, "the USGS temperature limit no longer converts to about 17 K"),
        (round(100 * us_lines["2024"]["Canada"]["volume"]) == 55 and round(100 * us_lines["2024"]["Canada"]["value"]) == 69
         and round(100 * us_lines["2025"]["Canada"]["volume"]) == 78, "the US helium line no longer reads Canada 55%, 69% and 78%"),
        (round(100 * us_lines["2024"]["Algeria"]["volume"]) == 15 and round(100 * us_lines["2024"]["China"]["volume"]) == 14
         and round(100 * us_lines["2024"]["Qatar"]["volume"]) == 10, "the other US suppliers of 2024 have changed"),
        (abs(ci["2023"]["total_km3"] / 1000 - yb["us_imports_2023"]["total"]) < 0.1, "Census and USGS no longer agree on 2023 US imports"),
        (round(100 * us_basket["2024"]) == 88 and round(100 * us_basket["2022"]) == 43, "helium's share of US rare-gas imports has changed"),
        (round(100 * eu_basket["2024"]) == 97 and round(100 * eu_basket["2022"]) == 91, "helium's share of EU rare-gas imports has changed"),
        (round(100 * eu["2024"]["Algeria"]) == 37 and round(100 * eu["2024"]["Qatar"]) == 31 and round(100 * eu["2024"]["United States"]) == 21
         and round(100 * eu["2024"]["Russia"]) == 4 and eu["2025"]["Russia"] == 0, "the EU helium line no longer reads as the page states"),
        (round(100 * eu["2025"]["Qatar"]) == 36 and round(100 * eu["2025"]["Algeria"]) == 29, "the EU's 2025 suppliers have changed"),
        (trade["usd_per_kg"]["China"] < 0.3 * m25["base_price_2024_usd_m3"] / tonnes_per_million_m3 * 1000,
         "China's average export value is no longer well below the USGS helium price"),
        (round(100 * eu_weight_2024["China"]) == 32 and 0.10 < eu_eur_per_kg_2024["China"] / eu_eur_per_kg_2024["Qatar"] < 0.14,
         "the EU weight records for China no longer read as the page states"),
        (leader == "Qatar" and round(100 * trade["exporters_value"]["Qatar"]) == 31 and round(100 * trade["exporters_value"]["Algeria"]) == 17
         and round(100 * trade["exporters_value"]["United States"]) == 16, "the world exporters of the basket by value have changed"),
        (trade["leader_by_weight"] == "Qatar" and round(100 * trade["exporters_weight"]["China"]) == 11 and trade["usd_per_kg"]["China"] < 0.25 * trade["usd_per_kg"]["Qatar"],
         "the weight reading for China's exports has changed"),
        (trade["us_exports_basket_t"] < 0.7 * trade["us_helium_exports_converted_t"], "BACI's US tonnage no longer falls short of the converted Census volume"),
        (round(100 * markets["China"]["from_leader_value"]) == 59 and round(100 * markets["India"]["from_leader_value"]) == 71
         and round(100 * markets["South Korea"]["from_leader_value"]) == 49 and round(100 * markets["Japan"]["from_leader_value"]) == 30
         and round(100 * markets["European Union"]["from_leader_value"]) == 19 and round(100 * markets["United States"]["from_leader_value"]) == 8,
         "the share each market bought from Qatar has changed"),
        (markets["United States"]["largest_value"] == "Canada" and markets["European Union"]["largest_value"] == "Algeria"
         and markets["Japan"]["largest_value"] == "United States" and all(markets[m]["largest_value"] == "Qatar" for m in ("South Korea", "India", "China")),
         "the largest supplier of a market has changed"),
        (trade["china_from_russia_t"]["2021"] < 50 and round(100 * trade["china_from_russia_share_t"]["2024"]) == 33
         and round(100 * markets["China"]["named_value"]["Russia"]) == 24 and round(100 * markets["India"]["named_value"]["Russia"]) == 22,
         "the Russian supply to China and India no longer reads as the page states"),
        (round(100 * us["end_use_2025"]["magnetic resonance imaging"]) == 15 and us["end_use_2025"]["magnetic resonance imaging"] < us["end_use_2025"]["lifting gas"],
         "the US end-use ranking has changed"),
    ]
    for ok, message in checks:
        if not ok:
            raise SystemExit("helium page text no longer matches the data: " + message)
    return {"production": {"2024": p24, "2025e": p25, "2024_in_2025_edition": p24_first}, "history": history, "history_world": worlds,
            "capacity_use_2023": utilisation, "storage": storage, "tonnes_per_million_m3": tonnes_per_million_m3,
            "usgs_substitute_limit_kelvin": kelvin, "us_helium_line": us_lines, "us_helium_share_of_basket_imports": us_basket,
            "us_helium_share_of_basket_exports": us_basket_exports, "eu_helium_line": eu, "eu_helium_share_of_basket": eu_basket,
            "eu_weight_shares_2024": eu_weight_2024, "eu_eur_per_kg_2024": eu_eur_per_kg_2024, "basket_trade": trade}


def link(sources, key, label=None):
    s = sources[key]
    return f'<a href="{escape(s["url"], quote=True)}">{escape(label or s["title"])}</a>.'


def bar(x, y, w, h, fill, title):
    w = max(w, 1.0)
    r = min(3, w / 2)
    d = f"M{x} {y}h{w - r:.1f}a{r} {r} 0 0 1 {r} {r}v{h - 2 * r:.1f}a{r} {r} 0 0 1 -{r} {r}h-{w - r:.1f}z"
    return f'<path d="{d}" fill="{fill}"><title>{escape(title)}</title></path>'


def chart_capacity(yb):
    """2023 output beside 2023 capacity, million cubic metres, one pair of bars per country."""
    i = yb["years"].index(2023)
    left, plot, h, scale = 112, 330, 12, 200.0
    body, y = [], 6
    for c in ("United States", "Qatar", "Algeria", "Russia", "Canada", "Poland"):
        out, cap = yb["production"][c][i], yb["capacity_2023"][c]
        body.append(f'<text x="{left - 8}" y="{y + 18}" fill="{INK}" text-anchor="end">{escape(c)}</text>')
        wc = cap / scale * plot
        body.append(bar(left, y, wc, h, GREY, f"{c}: capacity {cap} million cubic metres a year, end of 2023"))
        body.append(f'<text x="{left + wc + 6:.1f}" y="{y + 10}" fill="{INK}">{cap} capacity</text>')
        y += h + 2
        wo = out / scale * plot
        body.append(bar(left, y, wo, h, NAVY, f"{c}: output {out} million cubic metres in 2023"))
        body.append(f'<text x="{left + max(wo, 1) + 6:.1f}" y="{y + 10}" fill="{INK}" font-weight="600">{out} output</text>')
        y += h + 12
    return (f'<svg viewBox="0 0 520 {y}" role="img" aria-label="Helium output and capacity by country, 2023" style="{FONT};font-size:12.5px">'
            f'<line x1="{left}" x2="{left}" y1="2" y2="{y - 8}" stroke="{RULE}"/>' + "".join(body) + "</svg>")


def chart_markets(trade):
    """Share of each market's imports of the HS 2804.29 basket, by value, bought from Qatar."""
    left, plot, h, step = 118, 300, 14, 20
    body, y = [], 4
    for m in MARKETS:
        v = trade["markets"][m]["from_leader_value"]
        body.append(f'<text x="{left - 8}" y="{y + 11}" fill="{INK}" text-anchor="end">{escape(m)}</text>')
        w = max(v * plot, 1.0)
        body.append(bar(left, y, w, h, TEAL, f"{m}: {v:.0%} of its rare-gas imports by value came from Qatar in {trade['year']}"))
        body.append(f'<text x="{left + w + 6:.1f}" y="{y + 11}" fill="{INK}">{v:.0%}</text>')
        y += step
    return (f'<svg viewBox="0 0 520 {y + 4}" role="img" aria-label="Share of rare-gas imports from Qatar, by market, {trade["year"]}" style="{FONT};font-size:12.5px">'
            f'<line x1="{left}" x2="{left}" y1="2" y2="{y}" stroke="{RULE}"/>' + "".join(body) + "</svg>")


LABELS = {"mcs2026": "USGS, helium and rare gases, 2026 edition", "mcs2025": "USGS, helium, 2025 edition", "mcs2024": "USGS, helium, 2024 edition",
          "mcs2023": "USGS, helium, 2023 edition", "myb2023": "USGS Minerals Yearbook 2023, helium", "sir2021": "USGS national helium assessment, 2021",
          "blm_bids": "BLM, 7 March 2024", "blm_sale": "BLM, 27 June 2024", "iea2026": "IEA, Global Critical Minerals Outlook 2026",
          "census": "US Census Bureau, HTS 2804.29.0010", "comext": "Eurostat Comext, CN 2804 29 10", "nist": "NIST Chemistry WebBook, helium",
          "baci": "CEPII BACI V202601"}


def render(inputs, r):
    src, quotes = inputs["sources"], inputs["quotes"]
    wp, m25, yb, us, fr = inputs["world_production"], inputs["mcs2025_tables"], inputs["yearbook"], inputs["salient_us"], inputs["federal_reserve"]
    cen, cx, iea = inputs["census"], inputs["comext"], inputs["iea"]
    p, hist, st, t = r["production"], r["history"], r["storage"], r["basket_trade"]
    s24, s25 = p["2024"]["share"], p["2025e"]["share"]
    ul, eu, mk = r["us_helium_line"], r["eu_helium_line"], t["markets"]
    i23 = yb["years"].index(2023)

    def q(key):
        return escape(quotes[key]["text"], quote=False)

    prod_rows = []
    for c in COUNTRIES:
        y23 = yb["production"].get(c, [None] * 5)[i23]
        cap = yb["capacity_2023"].get(c)
        v24, v25 = wp["rows_2024"].get(c), wp["rows_2025"].get(c)
        prod_rows.append(row(c, ["not listed" if y23 is None else y23,
                                 "not listed" if v24 is None else ("under 0.5" if c == "South Africa" and v24 == 0 else v24),
                                 "not listed" if v25 is None else ("under 0.5" if c == "South Africa" else v25),
                                 "not listed" if v24 is None else pct_cell(s24.get(c, 0)) if v24 else "0%",
                                 "not listed" if cap is None else cap]))
    prod_rows.append(row("World (rounded)", [yb["world"][i23], wp["world_2024"], wp["world_2025"], "100%", yb["capacity_2023"]["Total"]]))

    order = [str(y) for y in yb["years"]] + ["2024", "2025e"]
    history_rows = [row(y, [pct_cell(hist[y].get(c, 0)) for c in ("United States", "Qatar", "Russia", "Algeria", "Canada")]
                        + [r["history_world"][y], "Yearbook 2023" if y < "2024" else "Summaries 2026"]) for y in order]

    def us_cell(y, c):
        rec = ul[y].get(c)
        return "not listed" if rec is None else f'{pct(rec["volume"])} ({pct(rec["value"])})'
    us_rows = [row(c, [us_cell("2024", c), us_cell("2025", c)]) for c in ("Canada", "Algeria", "Qatar", "China", "Germany")]
    us_rows.append(row("Total, million cubic metres (US$ million)",
                       [f'{cen["imports_helium"]["2024"]["total_km3"] / 1000:.1f} ({cen["imports_helium"]["2024"]["total_usd"] / 1e6:.0f})',
                        f'{cen["imports_helium"]["2025"]["total_km3"] / 1000:.1f} ({cen["imports_helium"]["2025"]["total_usd"] / 1e6:.0f})']))
    eu_years = ("2019", "2021", "2024", "2025")
    eu_rows = [row(c, [pct_cell(eu[y][c]) if eu[y][c] else "0%" for y in eu_years]) for c in ("Algeria", "Qatar", "United States", "China", "Russia")]
    eu_rows.append(row("Total, € million", [f'{cx["extra_eu_helium"][y]["total_eur"] / 1e6:.0f}' for y in eu_years]))

    def m_cell(m):
        x = mk[m]
        return [f'{x["value_kusd"] / 1000:,.0f}', pct(x["from_leader_value"]), pct(x["from_leader_weight"]),
                f'{x["largest_value"]} {pct(x["largest_value_share"])}']
    market_rows = [row(m, m_cell(m)) for m in MARKETS]

    tr = load(TRADE)
    tyear = tr["years"][-1]
    boundary = inputs["trade_boundaries"]["280429"].format(eu=pct(r["eu_helium_share_of_basket"]["2024"]), us=pct(r["us_helium_share_of_basket_imports"]["2024"]))
    trade_rows = []
    for code, info in tr["codes"].items():
        item = tr["years_data"][str(tyear)][code]
        top = item["exporters"][0]
        cells = (f"Rare gases other than argon ({code})", f'USD {item["world_usd"] / 1e6:,.0f} million', f'{top["name"]} · {top["share"]:.0%}', boundary)
        trade_rows.append(f'<tr data-trade-code="{escape(code)}">' + "".join(f"<td>{escape(c)}</td>" for c in cells) + "</tr>")

    eu_c = r["eu_eur_per_kg_2024"]
    end = us["end_use_2025"]
    values = {
        "title": escape(TITLE), "deck": escape(DECK), "date": inputs["version"], "trade_year": t["year"], "base_year": t["base_year"], "value_year": tyear,
        "chart_capacity": chart_capacity(yb), "chart_markets": chart_markets(t), "prod_rows": "\n".join(prod_rows),
        "history_rows": "\n".join(history_rows), "us_rows": "\n".join(us_rows), "eu_rows": "\n".join(eu_rows),
        "market_rows": "\n".join(market_rows), "trade_rows": "\n".join(trade_rows),
        # production
        "w24": wp["world_2024"], "w25": wp["world_2025"], "us24": wp["rows_2024"]["United States"], "qa24": wp["rows_2024"]["Qatar"],
        "ru24": wp["rows_2024"]["Russia"], "dz24": wp["rows_2024"]["Algeria"], "ca24": wp["rows_2024"]["Canada"],
        "us_s": pct(s24["United States"]), "qa_s": pct(s24["Qatar"]), "ru_s": pct(s24["Russia"]), "dz_s": pct(s24["Algeria"]),
        "ca_s": pct(s24["Canada"]), "usqa_s": pct(s24["United States"] + s24["Qatar"]),
        "us_s25": pct(s25["United States"]), "qa_s25": pct(s25["Qatar"]), "ru_s25": pct(s25["Russia"]),
        "us_ext24": m25["us_extracted_2024"], "us_cl24": m25["us_cliffside_2024"], "w24_first": m25["world_2024"],
        "us_ext_s": pct(p["2024_in_2025_edition"]["share"]["United States (extracted from natural gas)"]),
        "us_both_s": pct(p["2024_in_2025_edition"]["share"]["United States (extracted from natural gas)"]
                         + p["2024_in_2025_edition"]["share"]["United States (from the Cliffside Field)"]),
        "us_rec23": yb["us_recovered_from_gas"][i23], "us_sales23": yb["us_sales"][i23], "rec_over_sales": pct(st["recovered_over_sales_2023"]),
        "h19_us": pct(hist["2019"]["United States"]), "h19_qa": pct(hist["2019"]["Qatar"]), "h19_dz": pct(hist["2019"]["Algeria"]),
        "h23_us": pct(hist["2023"]["United States"]), "h23_qa": pct(hist["2023"]["Qatar"]), "h23_dz": pct(hist["2023"]["Algeria"]),
        "h23_ru": pct(hist["2023"]["Russia"], 1), "w19": yb["world"][0], "w23": yb["world"][i23], "dz19": yb["production"]["Algeria"][0],
        "dz23": yb["production"]["Algeria"][i23], "ru22": yb["production"]["Russia"][3], "ru23": yb["production"]["Russia"][i23],
        "qa19": yb["production"]["Qatar"][0], "qa23": yb["production"]["Qatar"][i23],
        # capacity
        "cap_total": yb["capacity_2023"]["Total"], "cap_use": pct(r["capacity_use_2023"]["world"]), "cap_dz": yb["capacity_2023"]["Algeria"],
        "use_dz": pct(r["capacity_use_2023"]["Algeria"]), "cap_ru": yb["capacity_2023"]["Russia"], "use_ru": pct(r["capacity_use_2023"]["Russia"]),
        "cap_qa": yb["capacity_2023"]["Qatar"], "use_qa": pct(r["capacity_use_2023"]["Qatar"]), "cap_us": yb["capacity_2023"]["United States"],
        "use_us": pct(r["capacity_use_2023"]["United States"]), "amur": yb["amur_design_capacity"], "amur_train": yb["amur_train"],
        "qa4": yb["qatar4_capacity"],
        # storage and sale
        "cons23": st["conservation_end_2023"], "cons_share": pct(st["conservation_over_world_2023"]), "netw23": f'{st["net_withdrawal_2023"]:.1f}',
        "netw_share": pct(st["net_withdrawal_over_world_2023"]), "cl24_share": pct(st["cliffside_over_world_2024"]),
        "sys23": yb["storage_system_total_dec31"][i23], "sys19": yb["storage_system_total_dec31"][0],
        "lot1": fr["lot1_m3_million"], "lot2": fr["lot2_m3_million"], "bid": f'{fr["bid_usd"] / 1e6:.1f}',
        # conversion and physics
        "t_per_mm3": f'{r["tonnes_per_million_m3"]:.0f}', "kelvin": f'{r["usgs_substitute_limit_kelvin"]:.0f}', "tc": inputs["physics"]["critical_temperature_k"],
        # basket
        "us_bk24": pct(r["us_helium_share_of_basket_imports"]["2024"]), "us_bk22": pct(r["us_helium_share_of_basket_imports"]["2022"]),
        "us_bkx24": pct(r["us_helium_share_of_basket_exports"]["2024"]), "eu_bk24": pct(r["eu_helium_share_of_basket"]["2024"]),
        "eu_bk22": pct(r["eu_helium_share_of_basket"]["2022"]),
        "bk_world": f'{t["world_kusd"] / 1e6:.2f}', "bk_qa": pct(t["exporters_value"]["Qatar"]), "bk_dz": pct(t["exporters_value"]["Algeria"]),
        "bk_us": pct(t["exporters_value"]["United States"]), "bk_fr": pct(t["exporters_value"]["France"]), "bk_ru": pct(t["exporters_value"]["Russia"]),
        "bk_de": pct(t["exporters_value"]["Germany"]),
        "bkw_qa": pct(t["exporters_weight"]["Qatar"]), "bkw_cn": pct(t["exporters_weight"]["China"]), "bkw_us": pct(t["exporters_weight"]["United States"]),
        "kg_qa": f'{t["usd_per_kg"]["Qatar"]:.0f}', "kg_us": f'{t["usd_per_kg"]["United States"]:.0f}', "kg_dz": f'{t["usd_per_kg"]["Algeria"]:.0f}',
        "kg_cn": f'{t["usd_per_kg"]["China"]:.0f}', "kg_kr": f'{t["usd_per_kg"]["South Korea"]:.0f}',
        "bk_t": f'{t["world_tonnes"]:,.0f}', "us_bk_t": f'{t["us_exports_basket_t"]:,.0f}', "us_conv_t": f'{t["us_helium_exports_converted_t"]:,.0f}',
        # markets
        "m_cn": pct(mk["China"]["from_leader_value"]), "m_in": pct(mk["India"]["from_leader_value"]), "m_kr": pct(mk["South Korea"]["from_leader_value"]),
        "m_jp": pct(mk["Japan"]["from_leader_value"]), "m_eu": pct(mk["European Union"]["from_leader_value"]), "m_us": pct(mk["United States"]["from_leader_value"]),
        "mw_kr": pct(mk["South Korea"]["from_leader_weight"]), "m_jp_us": pct(mk["Japan"]["named_value"]["United States"]),
        "m_us_ca": pct(mk["United States"]["named_value"]["Canada"]), "m_eu_dz": pct(mk["European Union"]["named_value"]["Algeria"]),
        "m_cn_ru": pct(mk["China"]["named_value"]["Russia"]), "m_in_ru": pct(mk["India"]["named_value"]["Russia"]),
        "m_cn_ru_base": pct_cell(mk["China"]["base_named_value"]["Russia"]), "m_kr_us": pct(mk["South Korea"]["named_value"]["United States"]),
        "cn_ru21": f'{t["china_from_russia_t"]["2021"]:,.0f}', "cn_ru24": f'{t["china_from_russia_t"]["2024"]:,.0f}',
        "cn_ru24_s": pct(t["china_from_russia_share_t"]["2024"]), "ru_x21": f'{t["russia_exports_t"]["2021"]:,.0f}', "ru_x24": f'{t["russia_exports_t"]["2024"]:,.0f}',
        "ru_to_cn": pct(t["russia_dest_china_t"]),
        # national lines
        "us_im24": f'{cen["imports_helium"]["2024"]["total_km3"] / 1000:.1f}', "us_im25": f'{cen["imports_helium"]["2025"]["total_km3"] / 1000:.1f}',
        "us_ca24v": pct(ul["2024"]["Canada"]["volume"]), "us_ca24": pct(ul["2024"]["Canada"]["value"]), "us_ca25v": pct(ul["2025"]["Canada"]["volume"]),
        "us_dz24v": pct(ul["2024"]["Algeria"]["volume"]), "us_cn24v": pct(ul["2024"]["China"]["volume"]), "us_qa24v": pct(ul["2024"]["Qatar"]["volume"]),
        "us_ex24": f'{cen["exports_helium"]["2024"]["total_km3"] / 1000:.1f}', "us_ex25": f'{cen["exports_helium"]["2025"]["total_km3"] / 1000:.1f}',
        "mcs_ex24": us["exports"][3], "mcs25_ex24": m25["us_exports_2024"], "mcs_ex25": us["exports"][4],
        "eu_dz24": pct(eu["2024"]["Algeria"]), "eu_qa24": pct(eu["2024"]["Qatar"]), "eu_us24": pct(eu["2024"]["United States"]),
        "eu_cn24": pct(eu["2024"]["China"]), "eu_ru24": pct(eu["2024"]["Russia"]), "eu_qa25": pct(eu["2025"]["Qatar"]), "eu_dz25": pct(eu["2025"]["Algeria"]),
        "eu_us25": pct(eu["2025"]["United States"]), "eu_cn25": pct(eu["2025"]["China"]), "eu_ru24_eur": f'{cx["extra_eu_helium"]["2024"]["Russia"] / 1e6:.1f}',
        "eu_tot24": f'{cx["extra_eu_helium"]["2024"]["total_eur"] / 1e6:.0f}', "eu_cnw24": pct(r["eu_weight_shares_2024"]["China"]),
        "eu_kg_cn": f'{eu_c["China"]:.1f}', "eu_kg_qa": f'{eu_c["Qatar"]:.0f}',
        # 2026
        "p_feb": iea["price_feb_2026_usd_m3"], "p_apr": iea["price_apr_2026_usd_m3"], "price24": m25["base_price_2024_usd_m3"], "price24_kg": f'{m25["base_price_2024_usd_m3"] / r["tonnes_per_million_m3"] * 1000:.0f}', "price25": us["base_price_2025_usd_m3"],
        # United States
        "us_sold25": us["sold_or_used"][4], "us_cons25": us["apparent_consumption"][4], "us_imp25": us["imports"][4], "us_exp25": us["exports"][4],
        "us_val25": us["sales_value_2025_usd_m"],
        "is_ca": pct(us["import_sources_2021_24"]["Canada"]), "is_qa": pct(us["import_sources_2021_24"]["Qatar"]), "is_dz": pct(us["import_sources_2021_24"]["Algeria"]),
        "is_cn": pct(us["import_sources_2021_24"]["China"]), "is20_qa": pct(us["import_sources_2020_23"]["Qatar"]), "is20_ca": pct(us["import_sources_2020_23"]["Canada"]),
        "eu_lab": pct(end["analytical, engineering, lab, science and specialty gases"]), "eu_semi": pct(end["controlled atmospheres, fibre optics and semiconductors"]),
        "eu_lift": pct(end["lifting gas"]), "eu_mri": pct(end["magnetic resonance imaging"]), "eu_aero": pct(end["aerospace"]), "eu_weld": pct(end["welding"]),
        "eu_mri24": pct(us["end_use_2024"]["magnetic resonance imaging"]),
        "res_qa": wp["resources_bcm"]["Qatar"], "res_dz": wp["resources_bcm"]["Algeria"], "res_ru": wp["resources_bcm"]["Russia"],
        "res_us": wp["resources_bcm"]["united_states"], "res_row": wp["resources_bcm"]["world_outside_us"],
        "references": "\n".join(f'    <li><a href="{escape(s_["url"], quote=True)}">{escape(s_["title"])}</a> · {escape(s_["vintage"])}</li>' for s_ in src.values()),
    }
    values.update({"q_" + k: q(k) for k in quotes})
    values.update({"s_" + k: link(src, k, v) for k, v in LABELS.items()})
    return Template(TEMPLATE.read_text(encoding="utf-8")).substitute(values)


def page_checks(page):
    """No unfilled field; none of the words the house style excludes outside quotations; and helium is never said to be
    mined in the page's own words (USGS speaks of production and extraction from natural gas)."""
    if re.search(r"\$[a-z_]", page):
        raise SystemExit("helium page has an unfilled field: " + re.search(r"\$[a-z_]\w*", page).group(0))
    body = re.sub(r"<head>.*?</head>", " ", page, flags=re.S)
    body = re.sub(r"<(script|style)\b.*?</\1>", " ", body, flags=re.S | re.I)
    body = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", body))
    own = re.sub(r"“[^”]*”", " ", body)          # the page's own words, quotations removed
    for word in ("dominat", "stranglehold", "weaponi", "crisis", "the world's", "—", "–", "chokepoint"):
        if word in own.lower():
            raise SystemExit(f"helium page uses a word or dash the house style excludes: {word}")
    m = re.search(r"\bmin(e|es|ed|ing)\b", own, flags=re.I)
    if m:
        raise SystemExit("helium page uses a mining word outside a quotation: " + own[max(0, m.start() - 80):m.end() + 40])


def build():
    inputs = load(INPUTS)
    results = evaluate(inputs)
    page = render(inputs, results)
    page_checks(page)
    p, t = results["production"]["2024"]["share"], results["basket_trade"]
    data = {
        "title": "Helium chain", "h1": TITLE, "deck": DECK, "published": True, "version": inputs["version"],
        "chokepoint": {
            "product": "Cryogenics / MRI", "stage": "Extraction from natural gas", "mechanism": "byproduct", "secondary": "geological",
            "research": True,
            "physics": ("Helium is extracted from natural gas that holds it in unusual concentration (about 0.3 mole percent is the usual cut-off) "
                        f'and separated cryogenically; nothing replaces it below about {results["usgs_substitute_limit_kelvin"]:.0f} K. '
                        f'World output was {inputs["world_production"]["world_2024"]} million cubic metres in 2024, from a few plants; in 2023 they ran at '
                        f'{pct(results["capacity_use_2023"]["world"])} of capacity'),
            "holder": "United States and Qatar (production) · Qatar (exports)",
            "share": (f'United States {pct(p["United States"])} and Qatar {pct(p["Qatar"])} of world output, 2024 (USGS, million cubic metres; the US figure is sales, '
                      f'including helium from storage and helium extracted in Canada and purified in the US); Qatar {pct(t["exporters_value"]["Qatar"])} of world exports by value of HS 2804.29, '
                      f'a basket of helium, neon, krypton and xenon ({t["year"]}, BACI)'),
            "control": "—", "conf": "estimate",
        },
        "related": [{"href": "../neon-chain/neon-chain", "label": "Neon chain"},
                    {"href": "../semiconductor-inputs-chain/semiconductor-inputs-chain", "label": "Semiconductor inputs"}],
        "sources": inputs["sources"],
        "inputs": {k: inputs[k] for k in inputs if k not in ("sources", "version", "note")},
        "results": results,
    }
    OUT.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
    ARTICLE.write_text(page, encoding="utf-8", newline="\n")
    print("wrote helium_chain.json and helium-chain.html: United States %s and Qatar %s of world output (2024); Qatar %s of basket exports by value"
          % (pct(p["United States"]), pct(p["Qatar"]), pct(t["exporters_value"]["Qatar"])))


if __name__ == "__main__":
    build()
