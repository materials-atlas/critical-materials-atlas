"""Build the static indium study and its evidence JSON.

Inputs: evidence_inputs.json (USGS, IEA, British Geological Survey and European Commission figures and quotations, the
Chinese export-control texts, and the US Census and Eurostat records for the indium tariff lines, transcribed and
checked 29 Nov 2026), article.html.in and out/indium_trade.json (trade by value for the HS 811292 basket and HS 901380,
written by an earlier extract and left unchanged). No network access. Run from the repository root:
    python displays-indium-chain/record_indium.py
"""
from __future__ import annotations

from html import escape
import json
from pathlib import Path
from string import Template

HERE = Path(__file__).resolve().parent
INPUTS = HERE / "evidence_inputs.json"
TEMPLATE = HERE / "article.html.in"
TRADE = HERE / "out" / "indium_trade.json"
OUT = HERE / "out" / "indium_chain.json"
ARTICLE = HERE / "displays-indium-chain.html"

TITLE = "China made 70% of primary refined indium in 2024 on USGS estimates, but the United States bought most of its indium from South Korea, Japan and Taiwan"
DECK = ("Indium is recovered from the residues of zinc smelting. USGS puts China at 760 of 1,090 tonnes of primary refinery output in 2024; "
        "the IEA gives 86% for 2025 and the European Commission 50% for 2016 to 2020. By weight, China supplied 62% of the unwrought indium "
        "the EU imported from outside the EU in 2024, and 24% of US imports in 2024 and 1% in 2025. China's export control of "
        "February 2025 lists indium phosphide and two indium compounds, not indium metal.")
US_YEARS = ("2019", "2020", "2021", "2022", "2023", "2024", "2025", "2026")
EU_YEARS = ("2019", "2020", "2021", "2022", "2023", "2024", "2025")
REV_YEARS = ("2019", "2020", "2021", "2022", "2023", "2024", "2025")
LOW_UV = 0.5  # share of the USGS US price: a country's annual entries declared below it are listed, not removed (USGS counts them)
NAVY, TEAL, AMBER, GREY, INK, RULE = "#15323a", "#0e7c74", "#b7791f", "#aab5ba", "#1a1f24", "#e6e9e8"
FONT = "font-family:Inter,system-ui,Segoe UI,Arial,sans-serif"
ORDER = ("China", "South Korea", "Japan", "Canada", "France", "Belgium", "Russia", "Uzbekistan")


def load(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def pct(x, places=0):
    return f"{100 * x:.{places}f}%"


def t(kg, places=1):
    return f"{kg / 1000:,.{places}f}"


def row(label, cells, numeric=True):
    cls = ' class="n"' if numeric else ""
    return (f'<tr><th scope="row">{escape(str(label))}</th>'
            + "".join(f"<td{cls}>{escape(str(c))}</td>" for c in cells) + "</tr>")


def listing(names):
    return ", ".join(names[:-1]) + " and " + names[-1] if len(names) > 1 else names[0]


def evaluate(inputs):
    pr = inputs["production"]
    m26 = pr["usgs_mcs2026"]
    usgs = {}
    for y in ("2024", "2025"):
        rows = m26["years"][y]
        total = sum(rows.values())
        if abs(total / m26["world"][y] - 1) > 0.015:
            raise SystemExit(f"indium {y}: the USGS country rows do not add to the published world total")
        usgs[y] = {"china": rows["China"], "world": m26["world"][y], "rows_total": total,
                   "china_share": rows["China"] / m26["world"][y], "shares": {k: v / m26["world"][y] for k, v in rows.items()}}
    cap = m26["capacity_2025"]
    capacity = {"china_share": cap["China"] / cap["world"], "world": cap["world"], "output_over_capacity": m26["world"]["2025"] / cap["world"],
                "korea_output_over_capacity": m26["years"]["2025"]["South Korea"] / cap["South Korea"]}
    first, latest = pr["usgs_first_estimates"], pr["usgs_latest"]
    rev = {}
    for y in REV_YEARS:
        f = first[y]
        r = {"first_china": f["China"], "first_world": f["world"], "first_share": f["China"] / f["world"], "first_edition": f["edition"]}
        if y in latest:
            lt = latest[y]
            r.update({"latest_china": lt["China"], "latest_world": lt["world"], "latest_share": lt["China"] / lt["world"],
                      "latest_source": lt["source"], "china_revision": lt["China"] / f["China"] - 1})
        rev[y] = r
    bgs = {y: {"china": v["China"], "recorded": sum(v.values()), "china_share": v["China"] / sum(v.values()), "korea": v["South Korea"]}
           for y, v in pr["bgs"]["years"].items()}
    ec = pr["ec_crm_2023"]
    m23 = pr["myb2023_china_2023"]
    ct = inputs["china_trade"]
    china_trade = {"exports_2023_over_output_myb2023": ct["exports"]["2023"] / m23["China"],
                   "exports_2023_over_output_latest": ct["exports"]["2023"] / latest["2023"]["China"],
                   "reimports_2023": ct["imports_2023_total"] - ct["imports_2023_excl_reimports"]}

    usc = inputs["us_census"]
    us = {}
    for y in US_YEARS:
        r = usc["years"][y]
        kg, usd = r["by_country_kg"], r["by_country_usd"]
        tk = r["kg"]
        p = inputs["usgs_us"]["price_us_warehouse"].get(y)
        low = sorted(((c, v, usd[c] / v) for c, v in kg.items() if p and v >= 1000 and usd[c] / v < LOW_UV * p), key=lambda x: -x[1])
        us[y] = {"kg": tk, "usd": r["usd"], "unit_value": r["usd"] / tk, "china_kg": kg.get("China", 0), "china_share": kg.get("China", 0) / tk,
                 "china_hk_share": (kg.get("China", 0) + kg.get("Hong Kong", 0)) / tk,
                 "shares": {c: v / tk for c, v in kg.items()}, "top": sorted(kg.items(), key=lambda kv: -kv[1])[:4],
                 "low_value": low, "months": r["months"]}
    period = ("2021", "2022", "2023", "2024")
    ptot = sum(us[y]["kg"] for y in period)
    usgs_src = inputs["usgs_us"]["import_sources_2021_2024"]

    def period_share(c):
        names = ("China", "Hong Kong") if c == "China" else (c,)
        return sum(usc["years"][y]["by_country_kg"].get(n, 0) for y in period for n in names) / ptot
    reproduced = {c: period_share(c) for c in usgs_src if c != "Other"}
    totals_gap = {y: us[y]["kg"] / 1000 / inputs["usgs_us"]["imports_t"][y] - 1 for y in period}
    mon = usc["china_monthly_kg"]
    us_china = {"2024": sum(v for m, v in mon.items() if m.startswith("2024")), "2025": sum(v for m, v in mon.items() if m.startswith("2025")),
                "2026": sum(v for m, v in mon.items() if m.startswith("2026")), "mar_2025": mon.get("2025-03", 0),
                "apr_dec_2025": sum(v for m, v in mon.items() if "2025-04" <= m <= "2025-12"),
                "jan_sep_2024": sum(v for m, v in mon.items() if "2024-01" <= m <= "2024-09")}
    basket = inputs["us_census_basket_8112_92_2024"]
    us_basket = {"value_share": basket["8112923000"]["usd"] / sum(v["usd"] for v in basket.values()),
                 "weight_share": basket["8112923000"]["kg"] / sum(v["kg"] for v in basket.values()),
                 "niobium_value_share": basket["8112924000"]["usd"] / sum(v["usd"] for v in basket.values())}

    eu_in = inputs["eu_comext"]
    eu = {}
    for y in EU_YEARS:
        r = eu_in["years"][y]
        by = r["by_partner_kg"]
        eu[y] = {"kg": r["extra_eu_kg"], "eur": r["extra_eu_eur"], "china_kg": by.get("China", 0), "china_share": by.get("China", 0) / r["extra_eu_kg"],
                 "unit_value": r["extra_eu_eur"] / r["extra_eu_kg"], "top": sorted(by.items(), key=lambda kv: -kv[1])[:4],
                 "shares": {c: v / r["extra_eu_kg"] for c, v in by.items()},
                 "china_unit_value": r["by_partner_eur"].get("China", 0) / by["China"],
                 "exports_eur": eu_in["exports_extra_eu"][y]["eur"]}
    eb = eu_in["basket_811292_extra_eu"]["2024"]
    eu_basket = {"value_share": eu["2024"]["eur"] / eb["eur"], "weight_share": eu["2024"]["kg"] / eb["kg"]}

    trade = load(TRADE)
    t24 = trade["years_data"]["2024"]["811292"]
    basket_world = {"world_usd": t24["world_usd"], "leader": t24["exporters"][0]["name"], "leader_share": t24["exporters"][0]["share"],
                    "exporters": [(e["name"], e["share"]) for e in t24["exporters"][:6]]}
    c = inputs["controls"]
    uu = inputs["usgs_us"]
    price = uu["price_us_warehouse"]

    checks = [
        (0.695 <= usgs["2024"]["china_share"] < 0.705, "USGS's 2024 rows no longer give China 70% of the world total"),
        (usgs["2024"]["china"] == 760 and usgs["2024"]["world"] == 1090, "the USGS 2024 figures are no longer 760 of 1,090 tonnes"),
        (abs(pr["iea_2025_china_share_of_refining"] - 0.86) < 1e-9, "the IEA share is no longer 86%"),
        (abs(ec["global_supply"]["China"] - 0.503) < 1e-9 and round(ec["global_supply"]["China"], 2) == 0.50, "the European Commission share no longer rounds to 50%"),
        (0.735 <= bgs["2024"]["china_share"] < 0.745 and bgs["2024"]["china"] == usgs["2024"]["china"], "the BGS 2024 figures no longer read as stated"),
        (bgs["2024"]["korea"] < m26["years"]["2024"]["South Korea"], "BGS no longer gives South Korea less than USGS"),
        (0.64 <= capacity["china_share"] < 0.65, "China's share of USGS refinery capacity no longer rounds to 65%"),
        (0.385 <= rev["2019"]["first_share"] < 0.395 and 0.555 <= rev["2019"]["latest_share"] < 0.565, "the 2019 revision no longer reads 39% to 56%"),
        (all(rev[y]["latest_china"] >= rev[y]["first_china"] for y in REV_YEARS if "latest_china" in rev[y]), "a later USGS figure for China is now below the first"),
        (rev["2023"]["latest_china"] == 756 and m23["China"] == 690, "the 2023 yearbook and 2024 tables no longer differ as described"),
        (abs(pr["usgs_2019_in_mcs2021"]["China"] / latest["2019"]["China"] - 1) < 0.01, "the 2021 summary no longer made most of the 2019 revision"),
        (rev["2022"]["latest_china"] > rev["2022"]["first_china"], "USGS no longer raised China's 2022 figure"),
        (0.235 <= us["2024"]["china_share"] < 0.245, "China's share of US indium imports in 2024 no longer rounds to 24%"),
        (0.005 <= us["2025"]["china_share"] < 0.015, "China's share of US indium imports in 2025 no longer rounds to 1%"),
        ([k for k, _ in us["2024"]["top"][:2]] == ["Japan", "China"], "Japan and China are no longer the two largest US origins in 2024"),
        ([k for k, _ in us["2025"]["top"][:2]] == ["South Korea", "Taiwan"], "South Korea and Taiwan are no longer the two largest US origins in 2025"),
        (sum(us["2024"]["shares"][k] for k in ("South Korea", "Japan", "Taiwan")) > 0.5, "South Korea, Japan and Taiwan no longer supply most US imports in 2024"),
        (all(abs(reproduced[k] - usgs_src[k]) < 0.01 for k in reproduced), "the Census records no longer reproduce the USGS import sources for 2021-24"),
        (all(abs(g) < 0.02 for g in totals_gap.values()), "the Census totals are no longer within 2% of the USGS import figures for 2021-24"),
        (0.615 <= eu["2024"]["china_share"] < 0.625, "China's share of EU indium imports in 2024 no longer rounds to 62%"),
        (eu["2024"]["top"][0][0] == "China" and all(eu[y]["top"][0][0] == "China" for y in EU_YEARS), "China is no longer the EU's largest supplier in every year"),
        (eu["2024"]["kg"] < 30000, "EU imports from outside the EU are no longer under 30 tonnes in 2024"),
        (us_china["2025"] < 2500 and us_china["2024"] > 50000 and us_china["mar_2025"] > 2000, "the US record of China-origin indium around the 2025 control no longer reads as stated"),
        (eu["2025"]["china_kg"] < eu["2024"]["china_kg"], "EU imports from China no longer fell in 2025"),
        (us["2026"]["unit_value"] > 2 * us["2024"]["unit_value"], "the 2026 US customs value no longer exceeds twice the 2024 value"),
        (inputs["china_trade"]["exports"]["2023"] > latest["2023"]["China"], "China's reported exports in 2023 no longer exceed its estimated output"),
        (0.2 < us_basket["value_share"] < 0.3 and eu_basket["value_share"] < 0.05, "indium's share of the basket no longer reads as stated"),
        (basket_world["leader"] == "China" and 0.28 < basket_world["leader_share"] < 0.3, "the basket's leading exporter by value has changed"),
        (len(c["no10"]["indium_items"]) == 4 and not c["no10"]["indium_metal_listed"], "Announcement No. 10 no longer lists four indium items without the metal"),
        (price["2024"] > price["2023"] and uu["price_2025_text"] != price["2025"], "the USGS prices no longer read as stated"),
    ]
    for ok, message in checks:
        if not ok:
            raise SystemExit("indium page text no longer matches the data: " + message)
    return {"usgs_refinery": usgs, "capacity_2025": capacity, "revisions": rev, "bgs": bgs, "china_trade": china_trade,
            "us_imports": us, "us_import_sources_reproduced_2021_2024": reproduced, "us_totals_gap_vs_usgs": totals_gap,
            "us_china_origin_kg": us_china, "us_basket_2024": us_basket, "eu_imports": eu, "eu_basket_2024": eu_basket,
            "basket_world_2024": basket_world}


def link(sources, key, label=None):
    s = sources[key]
    return f'<a href="{escape(s["url"], quote=True)}">{escape(label or s["title"])}</a>.'


def chart_shares(inputs, r):
    """China's share by measure: estimates of output, capacity, each importer's records and the basket, labelled by basis."""
    ec = inputs["production"]["ec_crm_2023"]
    rows = [
        ("Refinery output, 2024 (USGS)", r["usgs_refinery"]["2024"]["china_share"], NAVY, "USGS estimate, primary refined indium"),
        ("Refinery output, 2024 (BGS)", r["bgs"]["2024"]["china_share"], NAVY, "BGS, share of the rows it records"),
        ("Refining, 2025 (IEA)", inputs["production"]["iea_2025_china_share_of_refining"], NAVY, "IEA market share"),
        ("Processing, 2016-20 (EC)", ec["global_supply"]["China"], NAVY, "European Commission study"),
        ("Refinery capacity, 2025 (USGS)", r["capacity_2025"]["china_share"], AMBER, "USGS estimate of capacity, not output"),
        ("EU imports, 2024", r["eu_imports"]["2024"]["china_share"], TEAL, "Eurostat, unwrought indium, by weight"),
        ("EU sourcing, 2016-20 (EC)", ec["eu_sourcing"]["China"], TEAL, "European Commission, own output plus imports"),
        ("US imports, 2024", r["us_imports"]["2024"]["china_share"], TEAL, "US Census, unwrought indium, by weight"),
        ("US imports, 2025", r["us_imports"]["2025"]["china_share"], TEAL, "US Census, unwrought indium, by weight"),
        ("HS 811292 basket exports, 2024", r["basket_world_2024"]["leader_share"], GREY, "BACI, by value, not indium alone"),
    ]
    left, plot, bar, step = 214, 250, 14, 24
    y = 8
    body = [f'<line x1="{left}" x2="{left}" y1="4" y2="{8 + step * len(rows)}" stroke="{RULE}"/>']
    for label, v, colour, basis in rows:
        w = max(v * plot, 1.0)
        rr = min(3, w / 2)
        d = f"M{left} {y}h{w - rr:.1f}a{rr} {rr} 0 0 1 {rr} {rr}v{bar - 2 * rr:.1f}a{rr} {rr} 0 0 1 -{rr} {rr}h-{w - rr:.1f}z"
        body.append(f'<text x="{left - 8}" y="{y + 11}" fill="{INK}" text-anchor="end">{escape(label)}</text>'
                    f'<path d="{d}" fill="{colour}"><title>{escape(label)}: China {v:.0%} ({escape(basis)})</title></path>'
                    f'<text x="{left + w + 6:.1f}" y="{y + 11}" fill="{INK}">{v:.0%}</text>')
        y += step
    return (f'<svg viewBox="0 0 520 {y + 4}" role="img" aria-label="China\'s share of indium by measure" '
            f'style="{FONT};font-size:12.5px">' + "".join(body) + "</svg>")


def render(inputs, r):
    src = inputs["sources"]
    q = {k: escape(v, quote=False) for k, v in inputs["quotes"].items()}
    pr, c, uu, ct = inputs["production"], inputs["controls"], inputs["usgs_us"], inputs["china_trade"]
    m26, ec = pr["usgs_mcs2026"], pr["ec_crm_2023"]
    us, eu, ug, bg, rev = r["us_imports"], r["eu_imports"], r["usgs_refinery"], r["bgs"], r["revisions"]
    price = uu["price_us_warehouse"]

    prod_rows = []
    for k in ORDER:
        cap = m26["capacity_2025"].get(k)
        b = pr["bgs"]["years"]["2024"].get(k)
        sh = ug["2024"]["shares"][k]
        prod_rows.append(row(k, [m26["years"]["2024"][k], pct(sh, 1 if sh < 0.01 else 0), m26["years"]["2025"][k],
                                 f"{cap:,}" if cap else "not available", f"{b:g}" if b is not None else "no row"]))
    prod_rows.append(row("United States", ["0", "0%", "0", "0", "no row"]))
    bgs_other = sum(v for k, v in pr["bgs"]["years"]["2024"].items() if k not in ORDER)
    prod_rows.append(row("Other rows (BGS only)", ["—", "—", "—", "—", f"{bgs_other:g}"]))
    prod_rows.append(row("World total (rounded)", [f'{m26["world"]["2024"]:,}', "", f'{m26["world"]["2025"]:,}', f'{m26["capacity_2025"]["world"]:,}',
                                                   f'{bg["2024"]["recorded"]:,.0f}']))

    rev_rows = []
    labels = {"myb2023": "2023 yearbook", "myb2024": "2024 yearbook tables"}
    for y in REV_YEARS:
        e = rev[y]
        first = f'{e["first_china"]} of {e["first_world"]:,} (summary {e["first_edition"][3:]})'
        if "latest_china" in e:
            lat = f'{e["latest_china"]} of {e["latest_world"]:,} ({labels[e["latest_source"]]})'
            rev_rows.append(row(y, [first, pct(e["first_share"]), lat, pct(e["latest_share"])]))
        else:
            rev_rows.append(row(y, [first, pct(e["first_share"]), "first estimate only", "—"]))

    def others(shares, n=2, skip="China"):
        top = sorted(((k, v) for k, v in shares.items() if k != skip), key=lambda kv: -kv[1])[:n]
        return ", ".join(f"{k} {pct(v)}" for k, v in top)

    market_rows = [
        row("United States", ["US Census, HTS 8112.92.3000, by weight", "2024", f'{t(us["2024"]["kg"])} t', pct(us["2024"]["china_share"]), others(us["2024"]["shares"])]),
        row("United States", ["US Census, HTS 8112.92.3000, by weight", "2025", f'{t(us["2025"]["kg"])} t', pct(us["2025"]["china_share"]), others(us["2025"]["shares"])]),
        row("European Union", ["Eurostat, CN 8112 92 81, by weight, imports from outside the EU", "2024", f'{t(eu["2024"]["kg"])} t',
                               pct(eu["2024"]["china_share"]), others(eu["2024"]["shares"])]),
        row("European Union, all sourcing", ["European Commission, own output plus imports, five-year average", "2016 to 2020", "not given",
                                             pct(ec["eu_sourcing"]["China"]), ", ".join(f"{k} {pct(v)}" for k, v in list(ec["eu_sourcing"].items())[:2])]),
        row("Japan", ["no national indium line opened", "—", "—", "—", "—"]),
        row("South Korea", ["no national indium line opened", "—", "—", "—", "—"]),
        row("India", ["no national indium line opened", "—", "—", "—", "—"]),
        row("China", ["own producer and leading exporter", "—", "—", "own producer", "—"]),
    ]
    series_rows = []
    for y in US_YEARS:
        e = eu.get(y)
        u = us[y]
        label = y if y != "2026" else "2026, January to September"
        p = uu["price_us_warehouse"].get(y)
        series_rows.append(row(label, [t(e["kg"]) if e else "not yet published", pct(e["china_share"]) if e else "—",
                                       t(u["kg"]), pct(u["china_share"]), listing([k for k, _ in u["top"][:3]]), f'{u["unit_value"]:,.0f}',
                                       f"{p:,}" if p else "—"], numeric=True))
    items = c["no10"]["indium_items"]
    item_rows = "\n".join(f'<tr><td>{escape(i["id"])}</td><td lang="zh">{escape(i["zh"])}</td><td>{escape(i["en"])}</td>'
                          f'<td>{escape(", ".join(i["codes"]) or "none given")}</td></tr>' for i in items)
    cap_rows = pr["capacity_companies_2024"]["rows"]
    cap_text = "; ".join(f'{co} at {place}, {country}, {cap} t' for country, co, place, cap in cap_rows)

    tr = load(TRADE)
    tyear = tr["years"][-1]
    ub, ebk = r["us_basket_2024"], r["eu_basket_2024"]
    bnote = {"811292": f' Indium was {pct(ub["value_share"])} of the value of US imports of the basket in 2024 and {pct(ebk["value_share"])} of EU imports from outside the EU.',
             "901380": ""}
    names = {"811292": "Other metals of heading 81.12, unwrought, waste and scrap, powders (811292)",
             "901380": "Liquid crystal devices and other optical devices of heading 90.13 (901380)"}
    trade_rows = []
    for code in tr["codes"]:
        item = tr["years_data"][str(tyear)][code]
        top = next(iter(item["exporters"]), None)
        lead = f'{top["name"]} · {top["share"]:.0%}' if top else "not available"
        cells = (names[code], f'USD {item["world_usd"] / 1e6:,.0f} million', lead, inputs["trade_boundaries"][code] + bnote[code])
        trade_rows.append(f'<tr data-trade-code="{escape(code)}">' + "".join(f"<td>{escape(x)}</td>" for x in cells) + "</tr>")

    bw = r["basket_world_2024"]
    sg_rank = [i + 1 for i, (n, _) in enumerate(bw["exporters"]) if n == "Singapore"]
    ordinal = {1: "first", 2: "second", 3: "third", 4: "fourth", 5: "fifth", 6: "sixth"}
    re_export = (f"Singapore, the {ordinal[sg_rank[0]]} exporter of the basket by value in {tyear}, is named by USGS as a destination of "
                 f"China's indium exports and the source of most of China's indium imports in 2023, not as a producer." if sg_rank else "")
    low_all = [(y, cn, kg, uv) for y in US_YEARS for cn, kg, uv in us[y]["low_value"]]
    the = lambda n: "the " + n if n in ("United Kingdom", "United States", "Netherlands") else n
    low_text = listing([f"{kg / 1000:,.0f} t from {the(cn)} in {y} at US${uv:,.0f} a kilogram" if i == 0 else f"{kg / 1000:,.0f} t from {the(cn)} in {y} at US${uv:,.0f}"
                        for i, (y, cn, kg, uv) in enumerate(low_all)])
    uc = r["us_china_origin_kg"]
    rp = r["us_import_sources_reproduced_2021_2024"]
    lt, fs = pr["usgs_latest"], pr["usgs_first_estimates"]
    values = {
        "title": escape(TITLE), "deck": escape(DECK), "date": inputs["version"],
        "chart_shares": chart_shares(inputs, r), "prod_rows": "\n".join(prod_rows), "rev_rows": "\n".join(rev_rows),
        "market_rows": "\n".join(market_rows), "series_rows": "\n".join(series_rows), "item_rows": item_rows,
        "trade_rows": "\n".join(trade_rows), "value_year": tyear,
        "cn24": pct(ug["2024"]["china_share"]), "cn24_t": f'{ug["2024"]["china"]:,}', "w24": f'{ug["2024"]["world"]:,}',
        "w25": f'{ug["2025"]["world"]:,}', "kr24": pct(ug["2024"]["shares"]["South Korea"]), "jp24": pct(ug["2024"]["shares"]["Japan"]),
        "ca24": pct(ug["2024"]["shares"]["Canada"]), "kr24_t": m26["years"]["2024"]["South Korea"], "kr25_t": m26["years"]["2025"]["South Korea"],
        "kr_tw25": (f'{pct(us["2025"]["shares"]["South Korea"])} each' if pct(us["2025"]["shares"]["South Korea"]) == pct(us["2025"]["shares"]["Taiwan"])
                    else f'{pct(us["2025"]["shares"]["South Korea"])} and {pct(us["2025"]["shares"]["Taiwan"])}'),
        "ec_de": pct(ec["global_supply"]["Germany"], 1),
        "cap_w": f'{m26["capacity_2025"]["world"]:,}', "cap_cn_t": f'{m26["capacity_2025"]["China"]:,}', "cap_cn": pct(r["capacity_2025"]["china_share"]),
        "cap_kr_t": m26["capacity_2025"]["South Korea"], "util": pct(r["capacity_2025"]["output_over_capacity"]),
        "iea25": pct(pr["iea_2025_china_share_of_refining"]), "ec_cn": pct(ec["global_supply"]["China"]), "ec_kr": pct(ec["global_supply"]["South Korea"]),
        "ec_jp": pct(ec["global_supply"]["Japan"]), "ec_ca": pct(ec["global_supply"]["Canada"]), "ec_fr": pct(ec["global_supply"]["France"], 1),
        "ec_be": pct(ec["global_supply"]["Belgium"], 1),
        "ec_src_fr": pct(ec["eu_sourcing"]["France"]), "ec_src_be": pct(ec["eu_sourcing"]["Belgium"]), "ec_src_cn": pct(ec["eu_sourcing"]["China"]),
        "ec_src_tw": pct(ec["eu_sourcing"]["Taiwan"]), "ec_ir": pct(ec["import_reliance_processing"]), "ec_eol": pct(ec["eol_rir"]),
        "ec_sr20": f'{ec["supply_risk"]["2020"]}', "ec_sr23": f'{ec["supply_risk"]["2023"]}',
        "bgs24": pct(bg["2024"]["china_share"]), "bgs_kr": f'{bg["2024"]["korea"]:g}', "bgs_rows": f'{bg["2024"]["recorded"]:,.0f}',
        "f19": f'{fs["2019"]["China"]}', "f19_w": f'{fs["2019"]["world"]}', "f19_s": pct(rev["2019"]["first_share"]),
        "l19": f'{lt["2019"]["China"]}', "l19_w": f'{lt["2019"]["world"]}', "l19_s": pct(rev["2019"]["latest_share"]),
        "f22": f'{fs["2022"]["China"]}', "l22": f'{lt["2022"]["China"]}', "rev22": pct(rev["2022"]["china_revision"]),
        "rev19": pct(rev["2019"]["china_revision"]), "l20_s": pct(rev["2020"]["latest_share"]),
        "m23_cn": pr["myb2023_china_2023"]["China"], "l23_cn": lt["2023"]["China"], "l23_w": f'{lt["2023"]["world"]:,}', "l23_s": pct(rev["2023"]["latest_share"]),
        "fanya_t": f'{pr["fanya"]["tonnes"]:,}',
        "m21_19": pr["usgs_2019_in_mcs2021"]["China"], "m21_19_w": pr["usgs_2019_in_mcs2021"]["world"],
        "cap_text": escape(cap_text), "cap_cn_rows": pr["capacity_companies_2024"]["china_rows_listed"],
        "ex21": ct["exports"]["2021"], "ex22": ct["exports"]["2022"], "ex23": f'{ct["exports"]["2023"]:,}', "im23": ct["imports_2023_total"],
        "im23x": ct["imports_2023_excl_reimports"], "reimp23": r["china_trade"]["reimports_2023"], "jas24": ct["jan_sep_2024"], "im_jas24": ct["imports_jan_sep_2024"],
        "jaa22": ct["jan_aug_2022"], "jaa23": ct["jan_aug_2023"],
        "us_t24": t(us["2024"]["kg"]), "us_cn24": pct(us["2024"]["china_share"]), "us_jp24": pct(us["2024"]["shares"]["Japan"]),
        "us_kr24": pct(us["2024"]["shares"]["South Korea"]), "us_tw24": pct(us["2024"]["shares"]["Taiwan"]), "us_ca24": pct(us["2024"]["shares"]["Canada"]),
        "us_krjptw24": pct(sum(us["2024"]["shares"][k] for k in ("South Korea", "Japan", "Taiwan"))),
        "us_t25": t(us["2025"]["kg"]), "us_cn25": pct(us["2025"]["china_share"]), "us_kr25": pct(us["2025"]["shares"]["South Korea"]),
        "us_tw25": pct(us["2025"]["shares"]["Taiwan"]), "us_jp25": pct(us["2025"]["shares"]["Japan"]), "us_my25": pct(us["2025"]["shares"]["Malaysia"]),
        "us_t26": t(us["2026"]["kg"]), "us_cn23": pct(us["2023"]["china_share"]), "us_cn19": pct(us["2019"]["china_share"]),
        "uv24": f'{us["2024"]["unit_value"]:,.0f}', "uv25": f'{us["2025"]["unit_value"]:,.0f}', "uv26": f'{us["2026"]["unit_value"]:,.0f}',
        "rep_kr": pct(rp["South Korea"]), "rep_jp": pct(rp["Japan"]), "rep_cn": pct(rp["China"]), "rep_ca": pct(rp["Canada"]),
        "usgs_kr": pct(uu["import_sources_2021_2024"]["South Korea"]), "usgs_jp": pct(uu["import_sources_2021_2024"]["Japan"]),
        "usgs_cn": pct(uu["import_sources_2021_2024"]["China"]), "usgs_ca": pct(uu["import_sources_2021_2024"]["Canada"]),
        "usgs_imp25": uu["imports_t"]["2025"], "low_text": low_text, "low_uv": LOW_UV,
        "p23": price["2023"], "p24": price["2024"], "p25": price["2025"], "p25_text": uu["price_2025_text"],
        "pr24": uu["price_rotterdam"]["2024"], "pr25": uu["price_rotterdam"]["2025"],
        "cn_kg24": f'{uc["2024"]:,}', "cn_kg25": f'{uc["2025"]:,}', "cn_mar25": f'{uc["mar_2025"]:,}', "cn_rest25": f'{uc["apr_dec_2025"]:,}',
        "cn_kg26": f'{uc["2026"]:,}', "cn_jas24": f'{uc["jan_sep_2024"]:,}',
        "eu_t24": t(eu["2024"]["kg"]), "eu_cn24": pct(eu["2024"]["china_share"]), "eu_us24": pct(eu["2024"]["shares"]["United States"]),
        "eu_uk24": pct(eu["2024"]["shares"]["United Kingdom"]), "eu_t25": t(eu["2025"]["kg"]), "eu_cn25": pct(eu["2025"]["china_share"]),
        "eu_cn_t24": t(eu["2024"]["china_kg"]), "eu_cn_t25": t(eu["2025"]["china_kg"]), "eu_cn19": pct(eu["2019"]["china_share"]),
        "eu_cnuv24": f'{eu["2024"]["china_unit_value"]:,.0f}', "eu_cnuv25": f'{eu["2025"]["china_unit_value"]:,.0f}',
        "eu_m24": f'{eu["2024"]["eur"] / 1e6:,.1f}', "eu_xm24": f'{eu["2024"]["exports_eur"] / 1e6:,.1f}',
        "eu_x_more": listing([y for y in EU_YEARS if eu[y]["exports_eur"] > eu[y]["eur"]]),
        "eu_x_less": listing([y for y in EU_YEARS if eu[y]["exports_eur"] <= eu[y]["eur"]]),
        "us_basket": pct(ub["value_share"]), "us_basket_w": pct(ub["weight_share"]), "us_nb": pct(ub["niobium_value_share"]),
        "eu_basket": pct(ebk["value_share"]), "eu_basket_w": pct(ebk["weight_share"], 1),
        "basket_usd": f'{bw["world_usd"] / 1e6:,.0f}', "basket_cn": pct(bw["leader_share"]), "re_export": re_export,
        "no10_purpose": escape(c["no10"]["purpose_clause"]), "no10_purpose_en": escape(c["no10"]["purpose_clause_en"]),
        "no10_section": escape(c["no10"]["section_heading"]),
        "no10_clause": escape(c["no10"]["licence_clause"]), "no10_clause_en": escape(c["no10"]["licence_clause_en"]),
        "no10_force": escape(c["no10"]["in_force_clause"]), "no10_force_en": escape(c["no10"]["in_force_clause_en"]),
        "no46_c1": escape(c["no46"]["clause1"]), "no46_c1_en": escape(c["no46"]["clause1_en"].rstrip(".")),
        "references": "\n".join(f'    <li><a href="{escape(s["url"], quote=True)}">{escape(s["title"])}</a> · {escape(s["vintage"])}</li>' for s in src.values()),
    }
    values.update({"q_" + k: v for k, v in q.items()})
    labels = {"mcs2026": "USGS, indium, 2026 edition", "mcs2025": "USGS, indium, 2025 edition", "mcs2024": "USGS, indium, 2024 edition",
              "mcs2023": "USGS, indium, 2023 edition", "mcs2022": "USGS, indium, 2022 edition", "mcs2021": "USGS, indium, 2021 edition",
              "mcs2020": "USGS, indium, 2020 edition", "myb2024": "USGS Minerals Yearbook 2024 tables, indium",
              "myb2023": "USGS Minerals Yearbook 2023, indium", "myb2022": "USGS Minerals Yearbook 2022, indium",
              "myb2021": "USGS Minerals Yearbook 2021, indium", "bgs_wms": "British Geological Survey, World Mineral Statistics",
              "iea2026": "IEA, Global Critical Minerals Outlook 2026", "ec_crm_2023": "European Commission, critical raw materials study 2023",
              "mofcom_2025_10": "MOFCOM and GAC, Announcement 2025 No. 10", "mofcom_2024_46": "MOFCOM, Announcement 2024 No. 46",
              "mofcom_2026_list": "MOFCOM, 2026 announcements", "census": "US Census Bureau", "comext": "Eurostat Comext",
              "wco_2017_ch81": "WCO, HS 2017, Chapter 81", "wco_2022_ch81": "WCO, HS 2022, Chapter 81", "wco_2017_ch90": "WCO, HS 2017, Chapter 90",
              "baci": "CEPII BACI V202601"}
    values.update({"s_" + k: link(src, k, v) for k, v in labels.items()})
    return Template(TEMPLATE.read_text(encoding="utf-8")).substitute(values)


def build():
    inputs = load(INPUTS)
    results = evaluate(inputs)
    ug, e, u, cap = results["usgs_refinery"], results["eu_imports"], results["us_imports"], results["capacity_2025"]
    pr = inputs["production"]
    data = {
        "title": "Indium", "h1": TITLE, "deck": DECK, "published": True, "version": inputs["version"],
        "chokepoint": {
            "product": "Refined indium (indium tin oxide for flat-panel displays, indium phosphide, solders and alloys)",
            "stage": "Refining: recovery from zinc-smelting residues",
            "mechanism": "byproduct",
            "physics": (f'Recovered from the residues of zinc smelting, at plants with an indium circuit; USGS writes that most zinc producers have none, '
                        f'so much of the indium in zinc ores is not recovered. Primary refinery output {ug["2025"]["world"]:,} t in 2025 against '
                        f'{cap["world"]:,} t of capacity (USGS estimates). Indium recovered from ITO scrap, mostly in Japan and South Korea, is not measured'),
            "holder": "China",
            "share": (f'{pct(ug["2024"]["china_share"])} of primary refinery output (2024, USGS, {ug["2024"]["china"]} of {ug["2024"]["world"]:,} t); '
                      f'{pct(pr["iea_2025_china_share_of_refining"])} (2025, IEA); {pct(pr["ec_crm_2023"]["global_supply"]["China"])} (2016-20, European Commission); '
                      f'{pct(e["2024"]["china_share"])} of EU and {pct(u["2024"]["china_share"])} of US unwrought indium imports by weight (2024), '
                      f'{pct(u["2025"]["china_share"])} of US imports in 2025'),
            "control": "Licence required since 4 Feb 2025 for indium phosphide, trimethylindium and triethylindium; indium metal not listed",
            "conf": "estimate",
        },
        "sources": inputs["sources"],
        "inputs": {k: inputs[k] for k in inputs if k not in ("sources", "version", "note")},
        "results": results,
    }
    OUT.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
    html = render(inputs, results)
    ARTICLE.write_text(html, encoding="utf-8", newline="\n")
    print("wrote indium_chain.json and displays-indium-chain.html: China %s of refinery output (USGS 2024); %s of EU and %s of US imports by weight (2024), %s of US imports (2025)"
          % (pct(ug["2024"]["china_share"]), pct(e["2024"]["china_share"]), pct(u["2024"]["china_share"]), pct(u["2025"]["china_share"])))


if __name__ == "__main__":
    build()
