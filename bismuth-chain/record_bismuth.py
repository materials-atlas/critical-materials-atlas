"""Build the static bismuth study and its evidence JSON.

Inputs: evidence_inputs.json (source tables and quotations transcribed and checked 29-30 Nov 2026), article.html.in,
out/bismuth_exposure.json (trade by weight and each market's suppliers, written by extract_exposure.py),
out/bismuth_trade.json (trade by value, written earlier by the shared extractor) and, read only, the atlas's
export-controls results in ../out/export_controls_origins.json and ../out/export_controls.json. No network access.
Run from the repository root:
    python bismuth-chain/record_bismuth.py
"""
from __future__ import annotations

from html import escape
import json
from pathlib import Path
from string import Template

HERE = Path(__file__).resolve().parent
INPUTS = HERE / "evidence_inputs.json"
TEMPLATE = HERE / "article.html.in"
EXPOSURE = HERE / "out" / "bismuth_exposure.json"
TRADE = HERE / "out" / "bismuth_trade.json"
STUDY_ORIGINS = HERE.parent / "out" / "export_controls_origins.json"
STUDY_RESULTS = HERE.parent / "out" / "export_controls.json"
OUT = HERE / "out" / "bismuth_chain.json"
ARTICLE = HERE / "bismuth-chain.html"

MARKETS = ("United States", "European Union", "Japan", "South Korea", "India", "China")
EU_MEMBERS = ("Austria", "Belgium", "Bulgaria", "Croatia", "Cyprus", "Czechia", "Denmark", "Estonia", "Finland", "France", "Germany", "Greece",
              "Hungary", "Ireland", "Italy", "Latvia", "Lithuania", "Luxembourg", "Malta", "Netherlands", "Poland", "Portugal", "Romania",
              "Slovakia", "Slovenia", "Spain", "Sweden")
TOL = 0.025         # USGS rounds its world totals; country rows must add to them within 2.5%
NAVY, TEAL, INK, RULE = "#15323a", "#0e7c74", "#1a1f24", "#e6e9e8"
FONT = "font-family:Inter,system-ui,Segoe UI,Arial,sans-serif"
KOREA = "Korea, Republic of"


def load(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def pct(x, places=0):
    return f"{100 * x:.{places}f}%"


def share(x):
    """A market share for the page: a share that rounds to 100% but is not all is printed as over 99%."""
    return "over 99%" if 0.995 <= x < 1 else pct(x)


def t(x):
    return f"{round(x):,}"


def row(label, cells, numeric=True):
    cls = ' class="n"' if numeric else ""
    return (f'<tr><th scope="row">{escape(str(label))}</th>'
            + "".join(f"<td{cls}>{escape(str(c))}</td>" for c in cells) + "</tr>")


def table_shares(block, label):
    """China's share of each year in a USGS refinery table, after checking that the rows add to the printed world total."""
    out = {}
    for i, year in enumerate(block["years"]):
        rows = {k: v[i] for k, v in block["rows"].items()}
        world = block["world"][i]
        if abs(sum(rows.values()) / world - 1) > TOL:
            raise SystemExit(f"bismuth {label} {year}: the USGS country rows do not add to the published world total")
        out[year] = {"china": rows["China"], "world": world, "share": rows["China"] / world, "rows": rows}
    return out


def evaluate(inputs):
    # refinery output, USGS, four editions
    r26 = table_shares(inputs["refinery_mcs2026"], "MCS 2026")
    r25 = table_shares(inputs["refinery_mcs2025"], "MCS 2025")
    r24 = table_shares(inputs["refinery_mcs2024"], "MCS 2024")
    myb = table_shares(inputs["refinery_myb2022"], "Minerals Yearbook 2022")
    series = [dict(year=y, source="myb2022", **{k: v for k, v in myb[y].items() if k != "rows"}) for y in inputs["refinery_myb2022"]["years"]]
    series.append(dict(year="2023", source="mcs2025", **{k: v for k, v in r25["2023"].items() if k != "rows"}))
    series += [dict(year=y, source="mcs2026", **{k: v for k, v in r26[y].items() if k != "rows"}) for y in ("2024", "2025")]
    revision = {"china_2023": [r24["2023"]["china"], r25["2023"]["china"]], "world_2023": [r24["2023"]["world"], r25["2023"]["world"]],
                "china_2024": [r25["2024"]["china"], r26["2024"]["china"]], "world_2024": [r25["2024"]["world"], r26["2024"]["world"]],
                "laos_2024": [r25["2024"]["rows"]["Laos"], r26["2024"]["rows"]["Laos"]],
                "share_2023_first": r24["2023"]["share"], "share_2023_second": r25["2023"]["share"]}

    # the other production series: World Mining Data and the British Geological Survey
    wmd = inputs["production_wmd"]
    wy = wmd["years"]
    wmd_share = {y: wmd["rows"]["China"][i] / wmd["world"][i] for i, y in enumerate(wy)}
    for i, y in enumerate(wy):
        if abs(sum(v[i] for v in wmd["rows"].values()) - wmd["world"][i]) > 2:
            raise SystemExit(f"bismuth: World Mining Data rows for {y} do not add to its total")
    wmd_2123 = sum(wmd["rows"]["China"][wy.index(y)] for y in ("2021", "2022", "2023")) / sum(wmd["world"][wy.index(y)] for y in ("2021", "2022", "2023"))
    bgs_rows = inputs["production_bgs"]["rows"]
    bgs = {y: {"total": sum(r.values()), "china": r["China"], "share": r["China"] / sum(r.values())} for y, r in bgs_rows.items()}
    bgs_2123 = sum(bgs[y]["china"] for y in ("2021", "2022", "2023")) / sum(bgs[y]["total"] for y in ("2021", "2022", "2023"))
    laos = inputs["refinery_myb2022"]["rows"]["Laos"]
    myb_years = inputs["refinery_myb2022"]["years"]
    twins = {y: {"usgs_laos": laos[myb_years.index(y)] if y in myb_years else r25["2023"]["rows"]["Laos"] if y == "2023" else r26["2024"]["rows"]["Laos"],
                 "wmd_vietnam": wmd["rows"]["Vietnam"][wy.index(y)], "bgs_vietnam": bgs_rows[y]["Vietnam"] if y in bgs_rows else None}
             for y in ("2020", "2021", "2022", "2023", "2024")}

    # trade by weight
    ex = load(EXPOSURE)
    years = [str(y) for y in ex["years"]]
    last, base = years[-1], "2022"
    by = ex["by_year"]

    def cn_share(y):
        return next((x["share"] for x in by[y]["world"]["top"] if x["name"] == "China"), 0.0)

    trade_years = {y: {"world_t": by[y]["world"]["tonnes"], "china_t": by[y]["exporters_all"].get("China", 0.0), "china_share": cn_share(y),
                       "world_usd": by[y]["world"]["usd"]} for y in years}
    now = by[last]
    leader = now["world_leader"]
    markets = {}
    for market in MARKETS:
        rec = now["markets"][market]
        own = market == leader or (market == "European Union" and leader in EU_MEMBERS)
        top = rec["top"][0] if rec["top"] else None
        markets[market] = {"tonnes": rec["tonnes"], "from_world_leader": None if own else rec["share_from_world_leader"],
                           "from_china": None if market == "China" else rec["share_from_china"],
                           "from_china_base": None if market == "China" else by[base]["markets"][market]["share_from_china"],
                           "largest_supplier": top["name"] if top else None, "largest_supplier_share": top["share"] if top else None,
                           "suppliers": {x["name"]: x["share"] for x in rec["top"]}}
    exporters = [(x["name"], x["share"], x["tonnes"]) for x in now["world"]["top"]]
    importers = [(x["name"], x["share"]) for x in now["world"]["importers"]]
    korea_x = now["watch"]["South Korea"]
    china_m = now["china_imports"]
    china_x = {y: by[y]["china_exports"] for y in years}
    laos_x = {y: by[y]["watch"].get("Laos", {}).get("tonnes", 0.0) for y in years}
    vietnam_x = {y: by[y]["exporters_all"].get("Vietnam", 0.0) for y in years}

    # the atlas's export-controls study, read only, to keep the two pages consistent
    origins = load(STUDY_ORIGINS)
    c6 = origins["controls"]["C6"]
    cmp_ = c6["comparison"]
    eu_res = next(x for x in load(STUDY_RESULTS)["results"] if x["control"] == "C6" and x["importer"] == "EU")
    lv = eu_res["levels"]["treated"]
    kx = origins["korea_bismuth_exports"]
    study = {"bgs": cmp_["china_share_world_production"]["bismuth"], "wmd": cmp_["china_share_world_production_wmd"]["bismuth"],
             "usgs": cmp_["china_share_usgs_mcs2025"]["share"], "usgs_china_t": cmp_["china_share_usgs_mcs2025"]["china_t"],
             "usgs_world_t": cmp_["china_share_usgs_mcs2025"]["world_t"], "eu_china_share_pre": cmp_["china_share_eu_imports_pre"],
             "uv_multiple": cmp_["unit_value_multiple"], "china_t_month": [lv["pre"]["china_t_per_month"], lv["post"]["china_t_per_month"]],
             "total_t_month": [lv["pre"]["total_t_per_month"], lv["post"]["total_t_per_month"]],
             "uv": [lv["pre"]["unit_value_per_kg"], lv["post"]["unit_value_per_kg"]], "reading": eu_res["reading_as_filed"],
             "reading_corrected": eu_res["reading_corrected_precedence"],
             "korea_to_us": kx["usa_t_month"], "korea_to_eu": kx["eu27_t_month"], "korea_world": kx["world_t_month"], "korea_months": kx["post_months"]}

    us = inputs["united_states"]
    cx = inputs["china_exports_usgs"]
    ec20, ec23 = inputs["ec2020"], inputs["ec2023"]
    us_cn_baci = markets["United States"]["suppliers"]["China"] * markets["United States"]["tonnes"]
    fall_23 = 1 - trade_years["2023"]["china_t"] / trade_years["2022"]["china_t"]
    change_24 = trade_years["2024"]["china_t"] / trade_years["2023"]["china_t"] - 1
    checks = [
        (round(100 * r26["2024"]["share"]) == 86 and round(100 * r26["2025"]["share"]) == round(100 * inputs["refinery_mcs2026"]["china_share_stated_2025"]),
         "China's 86% (2024) or USGS's own 88% (2025) no longer follows from the table"),
        (all(0.75 <= s["share"] <= 0.90 for s in series), "China's refinery share in the USGS series has left the 76% to 88% range described"),
        (revision["china_2023"] == [16000, 13300] and revision["world_2023"] == [20000, 16200], "the 2023 revision figures have changed"),
        (0.16 < 1 - revision["china_2023"][1] / revision["china_2023"][0] < 0.18, "the 2023 revision is no longer about a sixth"),
        (revision["laos_2024"] == [1100, 749], "the Laos 2024 revision has changed"),
        (round(100 * wmd_share["2024"]) == 82 and round(100 * bgs["2024"]["share"]) == 54, "the 2024 World Mining Data or BGS shares have changed"),
        (bgs_rows["2022"]["China"] == bgs_rows["2023"]["China"] == bgs_rows["2024"]["China"] == 1800, "the BGS China figure is no longer a flat 1,800 t"),
        (all(twins[y]["usgs_laos"] == twins[y]["wmd_vietnam"] for y in ("2020", "2021", "2022")) and abs(twins["2023"]["usgs_laos"] - twins["2023"]["wmd_vietnam"]) <= 2
         and twins["2024"]["usgs_laos"] != twins["2024"]["wmd_vietnam"],
         "the USGS Laos and World Mining Data Vietnam figures no longer match as described"),
        (abs(study["bgs"] - bgs_2123) < 0.001 and abs(study["wmd"] - wmd_2123) < 0.001 and study["usgs_china_t"] == r25["2023"]["china"]
         and study["usgs_world_t"] == r25["2023"]["world"], "the export-controls study no longer uses the BGS, World Mining Data and USGS figures transcribed here"),
        (study["reading"] == "untestable at a 30% fall" and study["reading_corrected"] == "bit", "the export-controls study's reading for bismuth has changed"),
        (leader == "China" and all(trade_years[y]["china_share"] > trade_years[years[0]]["china_share"] for y in years[1:]),
         "China is no longer the leading exporter, or its share in later years no longer exceeds 2019"),
        (0.35 < fall_23 < 0.42 and trade_years["2021"]["china_t"] > trade_years["2022"]["china_t"] > trade_years["2023"]["china_t"] > trade_years["2024"]["china_t"],
         "China's exports no longer fell by about two-fifths in 2023, or no longer fell each year from 2021"),
        (trade_years[last]["world_t"] < 0.45 * trade_years["2021"]["world_t"], "world trade no longer fell by more than half from 2021"),
        (abs(trade_years["2022"]["china_t"] / cx["exports_2022_t"] - 1) < 0.01, "BACI's 2022 China exports no longer match USGS's 6,130 t"),
        (abs(us_cn_baci / us["imports_from_china_mcs2026_t"]["2024"] - 1) < 0.05, "BACI's US imports from China in 2024 no longer match USGS's 760 t"),
        (markets["European Union"]["from_china"] > 0.85 and markets["India"]["from_china"] > 0.9 and markets["South Korea"]["from_china"] > 0.75
         and 0.7 < markets["Japan"]["from_china"] < 0.75, "the EU, India, South Korea or Japan shares from China have left the ranges described"),
        (markets["United States"]["largest_supplier"] == "South Korea" and round(100 * markets["United States"]["suppliers"]["China"]) == 42
         and round(100 * markets["United States"]["largest_supplier_share"]) == 42, "the United States no longer buys 42% each from South Korea and China"),
        (markets["United States"]["from_china_base"] > 0.65 and markets["European Union"]["from_china_base"] < markets["European Union"]["from_china"],
         "the US fall and EU rise in the share from China since 2022 no longer hold"),
        (korea_x["top"][0]["name"] == "United States" and korea_x["share_to_china"] < 0.2, "South Korea's exports no longer go mainly to the United States"),
        (laos_x[last] < 10 and laos_x["2019"] > 1500, "Laos's recorded exports no longer fell from over 1,500 t to almost none"),
        (change_24 < 0, "China's 2024 exports by weight are no longer below 2023, the contrast with the company statement"),
        (study["china_t_month"][1] < 0.5 * study["china_t_month"][0] and study["total_t_month"][1] < study["total_t_month"][0],
         "the export-controls study's EU figures no longer show the falls described"),
        (study["korea_to_us"][1] < study["korea_to_us"][0] and study["korea_to_eu"][1] > study["korea_to_eu"][0], "Korea's redirection no longer reads as described"),
        (us["price_usd_lb"][-1] > 3.5 * us["price_usd_lb"][-2], "the 2025 price is no longer more than 3.5 times 2024"),
        (ec23["annex1"]["global"]["China"] != ec23["annex7_global_processing"]["China"] and ec23["annex1"]["eu_sourcing"]["China"] != ec23["annex8_eu_sourcing_processing"]["China"],
         "the Commission's annexes no longer disagree"),
        (ec20["refined_china_share"] > ec20["mined_shares_wmd2019"]["China"], "the 2020 factsheet's refined share is no longer above its mined share"),
    ]
    for ok, message in checks:
        if not ok:
            raise SystemExit("bismuth page text no longer matches the data: " + message)
    return {"trade_year": int(last), "base_year": int(base), "years": [int(y) for y in years], "refinery_mcs2026": r26, "refinery_series": series,
            "revision": revision, "wmd_share": wmd_share, "wmd_share_2021_2023": wmd_2123, "bgs": bgs, "bgs_share_2021_2023": bgs_2123,
            "laos_vietnam": twins, "trade_by_year": trade_years, "markets": markets, "exporters": exporters, "importers": importers,
            "korea_exports": korea_x, "china_imports": china_m, "china_exports_by_year": china_x, "laos_exports": laos_x, "vietnam_exports": vietnam_x,
            "china_export_fall_2023": fall_23, "china_export_change_2024": change_24, "us_imports_from_china_baci_t": us_cn_baci,
            "eu27_exports_outside_eu_t": now["eu27_exports_outside_eu"], "export_controls_study": study}


def link(sources, key, label=None):
    s = sources[key]
    return f'<a href="{escape(s["url"], quote=True)}">{escape(label or s["title"])}</a>.'


def chart_china(r):
    """Share of each market's HS 810600 imports bought from China, base year and last year, by weight."""
    left, plot, bar, gap, step, head = 118, 300, 12, 2, 32, 26
    base, last = r["base_year"], r["trade_year"]
    body, y = [], 4
    body.append(f'<rect x="{left}" y="{y}" width="10" height="10" fill="{NAVY}"/><text x="{left + 14}" y="{y + 9}" fill="{INK}">{base}</text>'
                f'<rect x="{left + 70}" y="{y}" width="10" height="10" fill="{TEAL}"/><text x="{left + 84}" y="{y + 9}" fill="{INK}">{last}</text>')
    y += head
    for market in MARKETS[:-1]:
        m = r["markets"][market]
        body.append(f'<text x="{left - 8}" y="{y + 15}" fill="{INK}" text-anchor="end">{escape(market)}</text>')
        for i, (v, colour, yr) in enumerate(((m["from_china_base"], NAVY, base), (m["from_china"], TEAL, last))):
            w = max(v * plot, 1.0)
            yy = y + i * (bar + gap)
            body.append(f'<rect x="{left}" y="{yy}" width="{w:.1f}" height="{bar}" rx="2" fill="{colour}"><title>{escape(market)}, {yr}: {share(v)} '
                        f'of bismuth imports (HS 810600) from China, by weight</title></rect>'
                        f'<text x="{left + w + 6:.1f}" y="{yy + 10}" fill="{INK}">{share(v)}</text>')
        y += step
    return (f'<svg viewBox="0 0 520 {y + 4}" role="img" aria-label="Share of each market\'s bismuth imports bought from China, by weight, {base} and {last}" '
            f'style="{FONT};font-size:12.5px"><line x1="{left}" x2="{left}" y1="{head}" y2="{y}" stroke="{RULE}"/>' + "".join(body) + "</svg>")


def deck(r):
    r26, m, ty = r["refinery_mcs2026"], r["markets"], r["trade_by_year"]
    return (f'USGS estimates that China produced {pct(r26["2024"]["share"])} of refined bismuth in 2024 and {pct(r26["2025"]["share"])} in 2025; '
            f'no source measures mine output on one basis. By weight, China\'s recorded exports under HS 810600 fell from '
            f'{t(ty["2022"]["china_t"])} tonnes in 2022 to {t(ty["2023"]["china_t"])} in 2023, before the export licences of February 2025. '
            f'In {r["trade_year"]} the EU bought {pct(m["European Union"]["from_china"])} of its bismuth imports from China, and the United States '
            f'{pct(m["United States"]["from_china"])}, as much as it bought from South Korea.')


def title(r):
    return (f'Bismuth: China has {pct(r["refinery_mcs2026"]["2024"]["share"])} of refinery output, and its metal exports fell '
            f'before the 2025 export controls')


def render(inputs, r):
    src = inputs["sources"]
    r26, rev, m, ty, st = r["refinery_mcs2026"], r["revision"], r["markets"], r["trade_by_year"], r["export_controls_study"]
    us, cx, ec20, ec23 = inputs["united_states"], inputs["china_exports_usgs"], inputs["ec2020"], inputs["ec2023"]
    ctl, pr, uses, co, myb = inputs["controls"], inputs["prices"], inputs["uses"], inputs["company"], inputs["refinery_myb2022"]
    last, base = r["trade_year"], r["base_year"]
    r25rows = inputs["refinery_mcs2025"]["rows"]

    def q(text):
        return escape(text, quote=False)

    order = ["China", KOREA, "Laos", "Japan", "Kazakhstan", "Bolivia", "Bulgaria"]
    refinery_rows = []
    for c in order:
        a, b = r26["2024"]["rows"][c], r26["2025"]["rows"][c]
        refinery_rows.append(row("South Korea" if c == KOREA else c, [t(a), pct(a / r26["2024"]["world"], 1 if a / r26["2024"]["world"] < 0.01 else 0),
                                                                       t(b), pct(b / r26["2025"]["world"], 1 if b / r26["2025"]["world"] < 0.01 else 0),
                                                                       t(r25rows[c][1])]))
    refinery_rows.append(row("World (USGS, rounded)", [t(r26["2024"]["world"]), "100%", t(r26["2025"]["world"]), "100%", t(inputs["refinery_mcs2025"]["world"][1])]))
    labels = {"myb2022": "Minerals Yearbook 2022", "mcs2025": "Summaries 2025", "mcs2026": "Summaries 2026"}
    series_rows = [row(s["year"], [t(s["china"]), t(s["world"]), pct(s["share"]), labels[s["source"]]]) for s in r["refinery_series"]]
    wmd, bgs = r["wmd_share"], r["bgs"]
    stage_rows = [
        row("USGS", ["Refinery production", "2024", pct(r26["2024"]["share"]), f'{t(r26["2024"]["china"])} of {t(r26["2024"]["world"])} t'], numeric=False),
        row("USGS", ["Refinery production", "2023", pct(rev["share_2023_second"]), f'{t(rev["china_2023"][1])} of {t(rev["world_2023"][1])} t; first estimate {t(rev["china_2023"][0])} of {t(rev["world_2023"][0])} t'], numeric=False),
        row("European Commission, 2023 study", ["Processing", "2016-2020", f'{pct(ec23["annex1"]["global"]["China"])} or {pct(ec23["annex7_global_processing"]["China"])}', "two annexes of the same report"], numeric=False),
        row("European Commission, 2020 factsheet", ["Refined metal, at least 99.8% bismuth", "2012-2016", pct(ec20["refined_china_share"]), f'of {t(ec20["refined_world_t"])} t a year'], numeric=False),
        row("World Mining Data", ["Production, stage not stated", "2024", pct(wmd["2024"]), f'{t(inputs["production_wmd"]["rows"]["China"][-1])} of {t(inputs["production_wmd"]["world"][-1])} t'], numeric=False),
        row("European Commission, 2020 factsheet, from World Mining Data", ["Mined bismuth", "2012-2016", pct(ec20["mined_shares_wmd2019"]["China"]), f'of {t(ec20["mined_world_t"])} t a year'], numeric=False),
        row("British Geological Survey", ["Mine production, metal content", "2024", pct(bgs["2024"]["share"]), f'{t(bgs["2024"]["china"])} of {t(bgs["2024"]["total"])} t, sum of listed countries'], numeric=False),
    ]

    def cell(market):
        x = m[market]
        if x["from_world_leader"] is None:
            return "own exporter"
        text = share(x["from_world_leader"])
        if x["largest_supplier"] != r["exporters"][0][0]:
            text += f' ({x["largest_supplier"]} {share(x["largest_supplier_share"])})'
        return text

    lead = r["exporters"][0]
    exposure_rows = [row("Bismuth and articles, including waste and scrap (HS 810600)", [t(ty[str(last)]["world_t"]), f'{lead[0]} {pct(lead[1])}'] + [cell(k) for k in MARKETS])]
    tonnes_rows = [row(y, [t(ty[str(y)]["world_t"]), t(ty[str(y)]["china_t"]), pct(ty[str(y)]["china_share"]), f'{ty[str(y)]["world_usd"] / 1e6:,.0f}'])
                   for y in r["years"]]
    item_rows = "\n".join(f'<tr><td>{escape(it["code"])}</td><td lang="zh">{escape(it["zh"])}</td><td>{escape(it["en"])}</td><td>{escape(it["ref"])}</td></tr>'
                          for it in ctl["no10"]["items"])

    tr = load(TRADE)
    tyear = tr["years"][-1]
    trade_rows = []
    fmt = {"us_t": t(dict((n, tt) for n, _, tt in r["exporters"]).get("United States", 0)), "last": last}
    for code, info in tr["codes"].items():
        item = tr["years_data"][str(tyear)][code]
        top = next(iter(item["exporters"]), None)
        lead_v = f'{top["name"]} · {top["share"]:.0%}' if top else "not available"
        cells = (f'Bismuth and articles thereof, including waste and scrap ({code})', f'USD {item["world_usd"] / 1e6:,.0f} million', lead_v,
                 inputs["trade_boundaries"][code].format(**fmt))
        trade_rows.append(f'<tr data-trade-code="{escape(code)}">' + "".join(f"<td>{escape(c)}</td>" for c in cells) + "</tr>")
    cn_value_share = tr["years_data"][str(tyear)]["810600"]["exporters"][0]["share"]

    exp = dict((n, (s, tt)) for n, s, tt in r["exporters"])
    imp = dict(r["importers"])
    cnx = r["china_exports_by_year"]
    cnx_last = ", ".join(f'{x["name"]} {pct(x["share"])}' for x in cnx[str(last)]["top"][:4])
    cnm = ", ".join(f'{x["name"]} {pct(x["share"])}' for x in r["china_imports"]["top"][:3])
    kx = r["korea_exports"]
    lv = r["laos_vietnam"]
    us_y = us["years"]
    eu_sources = inputs["ec2023"]["annex8_eu_sourcing_processing"]
    values = {
        "title": escape(title(r)), "deck": escape(deck(r)), "date": inputs["version"], "trade_year": last, "base_year": base,
        "refinery_rows": "\n".join(refinery_rows), "series_rows": "\n".join(series_rows), "stage_rows": "\n".join(stage_rows),
        "exposure_rows": "\n".join(exposure_rows), "tonnes_rows": "\n".join(tonnes_rows), "item_rows": item_rows, "chart_china": chart_china(r),
        "cn24": pct(r26["2024"]["share"]), "cn25": pct(r26["2025"]["share"]), "cn24_t": t(r26["2024"]["china"]), "w24": t(r26["2024"]["world"]),
        "w25": t(r26["2025"]["world"]), "kr24": pct(r26["2024"]["rows"][KOREA] / r26["2024"]["world"]), "kr24_t": t(r26["2024"]["rows"][KOREA]),
        "la24_t": t(r26["2024"]["rows"]["Laos"]), "jp24_t": t(r26["2024"]["rows"]["Japan"]),
        "q_stated": q(inputs["refinery_mcs2026"]["stated_quote"]), "q_rev26": q(inputs["refinery_mcs2026"]["revision_text"]),
        "rev_cn23_old": t(rev["china_2023"][0]), "rev_cn23_new": t(rev["china_2023"][1]), "rev_w23_old": t(rev["world_2023"][0]),
        "rev_w23_new": t(rev["world_2023"][1]), "rev_cn24_old": t(rev["china_2024"][0]), "rev_cn24_new": t(rev["china_2024"][1]),
        "rev_la24_old": t(rev["laos_2024"][0]), "rev_la24_new": t(rev["laos_2024"][1]), "rev_w24_old": t(rev["world_2024"][0]),
        "rev_cut": pct(1 - rev["china_2023"][1] / rev["china_2023"][0]), "q_mcs2024_unavail": q(inputs["refinery_mcs2024"]["quote_2023"]),
        "myb_lo": pct(min(s["share"] for s in r["refinery_series"])), "myb_w18": t(myb["world"][0]), "myb_w22": t(myb["world"][-1]),
        "q_not_covered": q(myb["not_covered_quote"]), "q_no_mine_total": q(myb["no_mine_total_quote"]),
        "q_china_hosts": q(myb["china_hosts_quote"]), "q_other_hosts": q(myb["other_hosts_quote"]), "belgium_note": q(myb["belgium_note"]),
        "q_ec_confusion": q(ec20["confusion_quote"]), "q_ec_wmd": q(ec20["wmd_quote"]), "q_ec_byproduct": q(ec20["by_product_quote"]),
        "q_ec_lead": q(ec20["lead_share_quote"]), "q_ec_chain": q(ec20["chain_quote"]), "q_ec_recycle": q(ec20["recycling_quote"]),
        "q_ec_tox": q(ec20["toxicity_quote"]),
        "wmd24": pct(wmd["2024"]), "wmd2123": pct(r["wmd_share_2021_2023"]), "wmd_cn24_t": t(inputs["production_wmd"]["rows"]["China"][-1]),
        "wmd_w24_t": t(inputs["production_wmd"]["world"][-1]), "bgs24": pct(bgs["2024"]["share"]), "bgs2123": pct(r["bgs_share_2021_2023"]),
        "bgs_w24_t": t(bgs["2024"]["total"]),
        "lv21": t(lv["2021"]["usgs_laos"]), "lv22": t(lv["2022"]["usgs_laos"]), "lv23_la": t(lv["2023"]["usgs_laos"]), "lv23_vn": t(lv["2023"]["wmd_vietnam"]),
        "lv24_la": t(lv["2024"]["usgs_laos"]), "lv24_vn": t(lv["2024"]["wmd_vietnam"]),
        "ec20_cn": pct(ec20["refined_china_share"]), "ec20_mined_cn": pct(ec20["mined_shares_wmd2019"]["China"]), "ec20_mined_vn": pct(ec20["mined_shares_wmd2019"]["Vietnam"]),
        "ec20_w": t(ec20["refined_world_t"]), "ec20_mined_w": t(ec20["mined_world_t"]),
        "ec23_a1": pct(ec23["annex1"]["global"]["China"]), "ec23_a7": pct(ec23["annex7_global_processing"]["China"]),
        "ec23_a1_vn": pct(ec23["annex1"]["global"]["Vietnam"]), "ec23_a7_la": pct(ec23["annex7_global_processing"]["Laos"]),
        "ec23_a7_vn": pct(ec23["annex7_global_processing"]["Vietnam"]), "ec23_a7_be": pct(ec23["annex7_global_processing"]["Belgium"]),
        "ec23_eu_a1": pct(ec23["annex1"]["eu_sourcing"]["China"]), "ec23_eu_a8": pct(eu_sources["China"]), "ec23_eu_be": pct(eu_sources["Belgium"]),
        "ec23_ir_a1": pct(ec23["annex1"]["import_reliance"]), "ec23_ir_a10": pct(ec23["annex10_import_reliance_processing"]),
        "ec23_eol": pct(ec23["annex1"]["eol_rir"]),
        "ec23_uses": ", ".join(u.lower() for u in ec23["annex1"]["uses"][:-1]) + " and " + ec23["annex1"]["uses"][-1].lower(),
        "ec20_eu_cons": t(ec20["eu_apparent_consumption_t"]), "ec20_be": t(ec20["eu_belgium_production_t"]), "ec20_eu_imp": t(ec20["eu_imports_t"]),
        "ec20_eu_cn": pct(ec20["china_share_eu_imports"]), "ec20_pharma": pct(ec20["uses"]["Pharmaceutical and animal-feed industries"]),
        "ec20_fusible": pct(ec20["uses"]["Fusible alloys"]),
        "st_bgs": pct(st["bgs"]), "st_wmd": pct(st["wmd"]), "st_usgs": pct(st["usgs"]), "st_eu_cn": pct(st["eu_china_share_pre"]),
        "st_cn0": f'{st["china_t_month"][0]:.0f}', "st_cn1": f'{st["china_t_month"][1]:.0f}', "st_tot0": f'{st["total_t_month"][0]:.0f}',
        "st_tot1": f'{st["total_t_month"][1]:.0f}', "st_uv": f'{st["uv_multiple"]:.1f}', "st_uv0": f'{st["uv"][0]:.1f}', "st_uv1": f'{st["uv"][1]:.1f}',
        "st_kus0": f'{st["korea_to_us"][0]:.0f}', "st_kus1": f'{st["korea_to_us"][1]:.0f}', "st_keu0": f'{st["korea_to_eu"][0]:.0f}',
        "st_keu1": f'{st["korea_to_eu"][1]:.0f}',
        "x21": t(ty["2021"]["china_t"]), "x22": t(ty["2022"]["china_t"]), "x23": t(ty["2023"]["china_t"]), "x24": t(ty["2024"]["china_t"]),
        "x_fall": pct(r["china_export_fall_2023"]), "x_chg24": pct(-r["china_export_change_2024"]),
        "w19": t(ty["2019"]["world_t"]), "w21": t(ty["2021"]["world_t"]), "w_last": t(ty[str(last)]["world_t"]),
        "cn_sh19": pct(ty["2019"]["china_share"]), "cn_sh_last": pct(ty[str(last)]["china_share"]), "cn_val_last": pct(cn_value_share),
        "exp2": f'South Korea ({pct(exp["South Korea"][0])})', "us_x_t": t(exp["United States"][1]), "us_x_sh": pct(exp["United States"][0]),
        "be_x": pct(exp["Belgium"][0]), "nl_x": pct(exp["Netherlands"][0]), "de_x": pct(exp["Germany"][0]),
        "eu_x_t": t(r["eu27_exports_outside_eu_t"]),
        "imp_us": pct(imp["United States"]), "imp_de": pct(imp["Germany"]),
        "cnx_last": cnx_last, "cnm_t": t(r["china_imports"]["tonnes"]), "cnm": cnm,
        "usgs_x22": f'{cx["exports_2022_t"]:,}', "q_myb_cnx": q(cx["myb_quote"]), "q_mcs24_cnx": q(cx["mcs2024_quote"]), "q_mcs25_feed": q(cx["mcs2025_quote"]),
        "kr_x_t": t(kx["tonnes"]), "kr_x_us": pct(kx["top"][0]["share"]),
        "kr_m_t": t(m["South Korea"]["tonnes"]),
        "la_x19": t(r["laos_exports"]["2019"]), "la_x_last": t(r["laos_exports"][str(last)]), "vn_x22": t(r["vietnam_exports"]["2022"]),
        "q_masan_x": q(co["masan_exports_quote"]), "q_masan_rev": q(co["masan_revenue_quote"]),
        "m_us": pct(m["United States"]["from_china"]), "m_us_base": pct(m["United States"]["from_china_base"]),
        "m_us_kr": pct(m["United States"]["suppliers"]["South Korea"]), "m_us_t": t(m["United States"]["tonnes"]),
        "m_eu": pct(m["European Union"]["from_china"]), "m_eu_base": pct(m["European Union"]["from_china_base"]), "m_eu_t": t(m["European Union"]["tonnes"]),
        "m_jp": pct(m["Japan"]["from_china"]), "m_jp_kr": pct(m["Japan"]["suppliers"]["South Korea"]),
        "m_kr": pct(m["South Korea"]["from_china"]), "m_in": pct(m["India"]["from_china"]), "m_in_t": t(m["India"]["tonnes"]),
        "us_cn_baci": t(r["us_imports_from_china_baci_t"]),
        "q10_purpose": q(ctl["no10"]["purpose_zh"]), "q10_purpose_en": q(ctl["no10"]["purpose_en"]),
        "q10_licence": q(ctl["no10"]["licence_zh"]), "q10_licence_en": q(ctl["no10"]["licence_en"]),
        "q10_effect": q(ctl["no10"]["effect_zh"]), "q10_effect_en": q(ctl["no10"]["effect_en"]),
        "q46_1": q(ctl["no46_clause1_zh"]), "q46_1_en": q(ctl["no46_clause1_en"]), "q46_2_metals": q(ctl["no46_clause2_metals"]),
        "q_jp": q(ctl["japan_zh"]), "q_jp_en": q(ctl["japan_en"]),
        "q_price": q(pr["monthly_quote"]), "q_price_annual": q(pr["annual_quote"]),
        "p23": f'{us["price_usd_lb"][us_y.index("2023")]:.2f}', "p24": f'{us["price_usd_lb"][us_y.index("2024")]:.2f}',
        "q_us_cn26": q(us["imports_from_china_2026_quote"]), "us_cn24_old": t(us["imports_from_china_mcs2025_t"]["2024"]),
        "us_cn24_new": t(us["imports_from_china_mcs2026_t"]["2024"]),
        "q_us_prod": q(us["production_quote"]), "q_us_use": q(us["use_quote"]), "q_us_rec": q(us["recycling_quote"]),
        "us_nir24": pct(us["net_import_reliance"][us_y.index("2024")]), "us_nir25": pct(us["net_import_reliance"][us_y.index("2025")]),
        "us_imp24": t(us["imports_total_t"][us_y.index("2024")]), "us_imp25": t(us["imports_total_t"][us_y.index("2025")]),
        "us_x24": t(us["exports_total_t"][us_y.index("2024")]), "us_ac24": t(us["apparent_consumption_t"][us_y.index("2024")]),
        "us_ac25": t(us["apparent_consumption_t"][us_y.index("2025")]), "us_rep24": t(us["reported_consumption_t"][us_y.index("2024")]),
        "us_src": ", ".join(f'{"South Korea" if k == "Republic of Korea" else k} {pct(v)}' for k, v in us["import_sources_2021_2024"].items() if k != "other"),
        "us_src_old": ", ".join(f'{"South Korea" if k == "Republic of Korea" else k} {pct(v)}' for k, v in us["import_sources_2020_2023_mcs2025"].items() if k != "other"),
        "us_alloys22": pct(us["alloys_2022_t"] / us["reported_2022_kg"]), "us_alloys22_text": pct(us["alloys_text_share_2022"]), "q_lead_free": q(us["lead_free_quote"]),
        "q_repl": q(uses["usgs_replacement_quote"]), "q_sub_lead": q(uses["usgs_substitute_quote"]), "q_compounds": q(uses["usgs_compounds_quote"]),
        "q_pharma": q(uses["usgs_pharma_quote"]), "q_fusible": q(uses["usgs_fusible_quote"]), "q_subs": q(uses["usgs_substitutes_quote"]),
        "q_sprinkler": q(uses["usgs_sprinkler_sub_quote"]), "q_outlook": q(myb["outlook_quote"]),
        "trade_rows": "\n".join(trade_rows), "value_year": tyear,
        "references": "\n".join(f'    <li><a href="{escape(s["url"], quote=True)}">{escape(s["title"])}</a> · {escape(s["vintage"])}</li>' for s in src.values()),
    }
    labels_src = {"mcs2026": "USGS, bismuth, 2026 edition", "mcs2025": "USGS, bismuth, 2025 edition", "mcs2024": "USGS, bismuth, 2024 edition",
                  "myb2022": "USGS Minerals Yearbook 2022, bismuth", "bgs": "British Geological Survey", "wmd": "World Mining Data 2026",
                  "ec2023": "European Commission, 2023 study", "ec2020": "European Commission, 2020 factsheet", "mofcom10": "Announcement 2025 No. 10",
                  "mofcom46": "Announcement 2024 No. 46", "mofcom2026_1": "Announcement 2026 No. 1", "mofcom_lists": "Ministry of Commerce announcement lists",
                  "wco2017": "HS 2017, chapter 81", "wco2022": "HS 2022, chapter 81", "wco_ch26": "HS 2017, chapter 26",
                  "wco_ch28": "HS 2017, chapter 28", "wco_ch29": "HS 2017, chapter 29", "masan": "Masan High-Tech Materials, Annual Report 2024",
                  "baci": "CEPII BACI V202601"}
    values.update({"s_" + k: link(src, k, v) for k, v in labels_src.items()})
    return Template(TEMPLATE.read_text(encoding="utf-8")).substitute(values)


def build():
    inputs = load(INPUTS)
    results = evaluate(inputs)
    r26, ty = results["refinery_mcs2026"], results["trade_by_year"]
    last = str(results["trade_year"])
    data = {
        "title": "Bismuth chain", "h1": title(results), "deck": deck(results), "published": True, "version": inputs["version"],
        "chokepoint": {
            "product": "Pharmaceuticals · lead-free alloys", "stage": "Refining (by-product recovery)", "mechanism": "byproduct",
            "physics": ("Bismuth is recovered mostly as a by-product of lead, tungsten and zinc processing, and world output is counted only once refined. "
                        "USGS estimates put most refinery output in China; mine-stage figures from other agencies disagree with each other"),
            "holder": "China",
            "share": (f'{pct(r26["2024"]["share"])} of refinery output (2024, USGS estimate); '
                      f'{pct(ty[last]["china_share"])} of HS 810600 exports by weight ({last}, BACI)'),
            "control": "Export licence for bismuth metal and three compounds from 4 Feb 2025 (Announcement 2025 No. 10)",
            # "estimate" until the source ledger carries the quoted rows; the basis note gives them
            "conf": "estimate",
        },
        "sources": inputs["sources"],
        "inputs": {k: inputs[k] for k in inputs if k not in ("sources", "version", "note")},
        "results": results,
    }
    OUT.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
    ARTICLE.write_text(render(inputs, results), encoding="utf-8", newline="\n")
    print("wrote bismuth_chain.json and bismuth-chain.html: China %s of refinery output (2024), %s of HS 810600 exports by weight (%s)"
          % (pct(r26["2024"]["share"]), pct(ty[last]["china_share"]), last))


if __name__ == "__main__":
    build()
