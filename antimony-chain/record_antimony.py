"""Build the static antimony study and its evidence JSON.

Inputs: evidence_inputs.json (source tables and quotations transcribed and checked 29 Nov 2026), article.html.in,
out/antimony_exposure.json (trade by weight and each market's suppliers, written by extract_exposure.py),
out/antimony_trade.json (trade by value, written earlier by the shared extractor) and, read only, the atlas's
export-controls results in ../out/export_controls_origins.json. No network access. Run from the repository root:
    python antimony-chain/record_antimony.py
"""
from __future__ import annotations

from html import escape
import json
from pathlib import Path
from string import Template

HERE = Path(__file__).resolve().parent
INPUTS = HERE / "evidence_inputs.json"
TEMPLATE = HERE / "article.html.in"
EXPOSURE = HERE / "out" / "antimony_exposure.json"
TRADE = HERE / "out" / "antimony_trade.json"
CONTROLS_STUDY = HERE.parent / "out" / "export_controls_origins.json"
OUT = HERE / "out" / "antimony_chain.json"
ARTICLE = HERE / "antimony-chain.html"

TITLE = "Antimony: China's largest share is in traded oxide; the metal Europe buys now comes from Tajikistan"
PRODUCTS = ("ore", "oxide", "unwrought", "articles", "scrap")
MARKETS = ("United States", "European Union", "Japan", "South Korea", "India", "China")
EU_MEMBERS = ("Austria", "Belgium", "Bulgaria", "Croatia", "Cyprus", "Czechia", "Denmark", "Estonia", "Finland", "France", "Germany", "Greece",
              "Hungary", "Ireland", "Italy", "Latvia", "Lithuania", "Luxembourg", "Malta", "Netherlands", "Poland", "Portugal", "Romania",
              "Slovakia", "Slovenia", "Spain", "Sweden")
SMALL = 50          # a market buying fewer tonnes than this gets no share in the table
NAVY, TEAL, AMBER, INK, RULE = "#15323a", "#0e7c74", "#b7791f", "#1a1f24", "#e6e9e8"
FONT = "font-family:Inter,system-ui,Segoe UI,Arial,sans-serif"
PLACE = {"Burma": "Myanmar"}


def load(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def pct(x, places=0):
    return f"{100 * x:.{places}f}%"


def share(x):
    """A market share for the page: a share that rounds to 100% but is not all is printed as over 99%."""
    return "over 99%" if 0.995 <= x < 1 else pct(x)


def row(label, cells, numeric=True):
    cls = ' class="n"' if numeric else ""
    return (f'<tr><th scope="row">{escape(str(label))}</th>'
            + "".join(f"<td{cls}>{escape(str(c))}</td>" for c in cells) + "</tr>")


def evaluate(inputs):
    # mine output, USGS 2026 edition: the country rows must add to the published world totals
    mp = inputs["mine_production"]
    mine = {}
    for i, year in enumerate(mp["years"]):
        rows = {PLACE.get(k, k): v[i] for k, v in mp["rows"].items()}
        world = mp["world"][i]
        if abs(sum(rows.values()) / world - 1) > 0.01:
            raise SystemExit(f"antimony {year}: the USGS country rows do not add to the published world total")
        ranked = sorted(rows, key=rows.get, reverse=True)
        mine[year] = {"world": world, "rows": rows, "ranked": ranked[:6], "share": {c: rows[c] / world for c in ranked[:6]}}
    m25 = inputs["mine_production_mcs2025"]
    revision = {"china_2024": [m25["rows"]["China"][1], mp["rows"]["China"][0]], "russia_2024": [m25["rows"]["Russia"][1], mp["rows"]["Russia"][0]],
                "tajikistan_2024": [m25["rows"]["Tajikistan"][1], mp["rows"]["Tajikistan"][0]], "world_2024": [m25["world"][1], mp["world"][0]],
                "china_share_2023_mcs2025": m25["rows"]["China"][0] / m25["world"][0], "china_share_2024_mcs2025": m25["rows"]["China"][1] / m25["world"][1]}
    bgs = {}
    for year in ("2000", "2024"):
        rows = inputs["mine_production_bgs"][year]
        total = sum(rows.values())
        bgs[year] = {"total": total, "china": rows["China"] / total, "tajikistan": rows["Tajikistan"] / total, "russia": rows["Russia"] / total,
                     "rows": rows}
    long_run = [dict(r, china_share=r["china"] / r["world"], others=r["world"] - r["china"]) for r in inputs["mine_long_run_usgs"]["rows"]]

    # trade by weight
    ex = load(EXPOSURE)
    years = [str(y) for y in ex["years"]]
    last, base = years[-1], years[0]
    trade = {}
    for key in PRODUCTS:
        now = ex["by_year"][last][key]
        leader = now["world_leader"]
        markets = {}
        for market in MARKETS:
            rec = now["markets"][market]
            own = market == leader or (market == "European Union" and leader in EU_MEMBERS)
            top = rec["top"][0] if rec["top"] else None
            markets[market] = {"tonnes": rec["tonnes"], "from_world_leader": None if own else rec["share_from_world_leader"],
                               "from_china": None if market == "China" else rec["share_from_china"],
                               "largest_supplier": top["name"] if top else None, "largest_supplier_share": top["share"] if top else None,
                               "suppliers": {t["name"]: t["share"] for t in rec["top"]}}
        trade[key] = {"label": ex["products"][key]["label"], "codes": ex["products"][key]["codes"], "world_tonnes": now["world"]["tonnes"],
                      "world_usd": now["world"]["usd"], "leader": leader, "leader_share": now["world"]["top"][0]["share"],
                      "top_exporters": [(t["name"], t["share"]) for t in now["world"]["top"]],
                      "top_importers": [(t["name"], t["share"]) for t in now["world"]["importers"]],
                      "china_share_by_year": {y: next((t["share"] for t in ex["by_year"][y][key]["world"]["top"] if t["name"] == "China"), 0.0) for y in years},
                      "world_tonnes_by_year": {y: ex["by_year"][y][key]["world"]["tonnes"] for y in years},
                      "markets": markets}
    ore_now, ore_base = ex["by_year"][last], ex["by_year"][base]
    exp_share = dict(trade["ore"]["top_exporters"])
    imp_share = dict(trade["ore"]["top_importers"])
    ore = {"thailand_import_share": imp_share.get("Thailand", 0.0), "thailand_export_share": exp_share.get("Thailand", 0.0),
           "myanmar_to_thailand_share": next(t["share"] for t in ore_now["ore_destinations"]["Myanmar"]["top"] if t["name"] == "Thailand"),
           "tajikistan_to_china_base": ore_base["ore_destinations"]["Tajikistan"]["share_to_china"],
           "tajikistan_ore_t": [ore_base["ore_destinations"]["Tajikistan"]["tonnes"], ore_now["ore_destinations"]["Tajikistan"]["tonnes"]],
           "russia_ore_t": [ore_base["ore_destinations"]["Russia"]["tonnes"], ore_now["ore_destinations"]["Russia"]["tonnes"]],
           "china_ore_imports_t": [ore_base["china_ore_suppliers"]["tonnes"], ore_now["china_ore_suppliers"]["tonnes"]],
           "china_ore_suppliers": [(t["name"], t["share"]) for t in ore_now["china_ore_suppliers"]["top"][:4]],
           "china_ore_suppliers_base": [(t["name"], t["share"]) for t in ore_base["china_ore_suppliers"]["top"][:3]]}
    unw = ex["by_year"][last]["unwrought"]["world"]["top"]
    tj_unw = {y: next((t["tonnes"] for t in ex["by_year"][y]["unwrought"]["world"]["top"] if t["name"] == "Tajikistan"), 0) for y in years}

    # the atlas's export-controls study, read only, to keep the two pages consistent
    ecs = load(CONTROLS_STUDY)["controls"]["C5"]
    cmp_ = ecs["comparison"]
    study = {"china_share_eu_imports_pre": cmp_["china_share_eu_imports_pre"], "china_t_month": ecs["china_t_month"],
             "unit_value_multiple": cmp_["unit_value_multiple"], "china_share_bgs": cmp_["china_share_world_production"]["antimony"],
             "china_share_wmd": cmp_["china_share_world_production_wmd"]["antimony"], "china_share_usgs": cmp_["china_share_usgs_mcs2025"]["share"],
             "usgs_china_t": cmp_["china_share_usgs_mcs2025"]["china_t"], "usgs_world_t": cmp_["china_share_usgs_mcs2025"]["world_t"]}

    us = inputs["united_states"]
    pr = inputs["prices"]
    pi = inputs["processing"]
    uses = inputs["uses"]["ec2023_eu"]
    ox, uw = trade["oxide"], trade["unwrought"]
    m24, m25s = mine["2024"], mine["2025"]
    checks = [
        (m24["ranked"][:2] == ["China", "Russia"] and m24["rows"]["China"] == m24["rows"]["Russia"] and round(100 * m24["share"]["China"]) == 34,
         "China and Russia no longer tie at 34% of 2024 mine output"),
        (m25s["ranked"][:3] == ["China", "Russia", "Tajikistan"] and round(100 * m25s["share"]["China"]) == 36,
         "the 2025 order or China's 36% has changed"),
        (revision["china_2024"] == [60000, 40000] and revision["russia_2024"] == [13000, 40000], "the 2024 revision figures have changed"),
        (abs(revision["china_2024"][1] / revision["china_2024"][0] - 2 / 3) < 0.01 and 2.9 < revision["russia_2024"][1] / revision["russia_2024"][0] < 3.2,
         "the 2026 edition no longer cuts China's 2024 estimate by a third and triples Russia's"),
        (lr_both(long_run), "China's share no longer fell both through its own fall and through growth elsewhere"),
        (abs(study["china_share_usgs"] - m25["rows"]["China"][0] / m25["world"][0]) < 0.001 and study["usgs_china_t"] == m25["rows"]["China"][0],
         "the export-controls study no longer uses the USGS 2025-edition figure for 2023 transcribed here"),
        (round(100 * bgs["2000"]["china"]) == 84 and round(100 * bgs["2024"]["china"]) == 43, "the BGS shares for China in 2000 and 2024 have changed"),
        (long_run[1]["china"] > 3 * long_run[3]["china"] and long_run[3]["others"] > 4 * long_run[1]["others"],
         "the long-run fall in China's output and rise elsewhere no longer read as the page states"),
        (ox["leader"] == "China" and 0.465 <= ox["leader_share"] < 0.475, "China's 47% of traded oxide has changed"),
        (all(ox["markets"][m]["from_china"] >= 0.8 for m in ("South Korea", "Japan", "India")) and ox["markets"]["South Korea"]["from_china"] > 0.99,
         "South Korea, Japan and India no longer buy 80% or more of their oxide from China"),
        (0.45 < ox["markets"]["United States"]["from_china"] < 0.55 and 0.5 < ox["markets"]["European Union"]["from_china"] < 0.6
         and ox["markets"]["United States"]["largest_supplier"] == "China",
         "the oxide shares for the United States and the EU have left the range described"),
        ([n for n, _ in ox["top_exporters"][:3]] == ["China", "Belgium", "France"], "Belgium and France are no longer second and third in oxide exports"),
        (uw["leader"] == "Tajikistan" and uw["china_share_by_year"][base] > 0.4 and uw["china_share_by_year"][last] < 0.15
         and uw["china_share_by_year"][base] > uw["china_share_by_year"]["2022"] > uw["china_share_by_year"]["2023"] > uw["china_share_by_year"][last],
         "China's share of unwrought antimony exports no longer falls year by year from 2019 to 2024, or Tajikistan no longer leads"),
        (uw["markets"]["European Union"]["from_world_leader"] > 0.65 and uw["markets"]["European Union"]["from_china"] < 0.1,
         "the EU no longer buys most of its unwrought antimony from Tajikistan"),
        (tj_unw[last] > 3 * tj_unw[base], "Tajikistan's unwrought exports no longer rose more than threefold"),
        (trade["ore"]["leader"] == "Myanmar" and ore["thailand_import_share"] > 0.3 and ore["thailand_export_share"] > 0.25 and ore["myanmar_to_thailand_share"] > 0.8,
         "the Myanmar-Thailand ore reading has changed"),
        (ore["tajikistan_to_china_base"] == 1.0 and ore["tajikistan_ore_t"][1] < 0.3 * ore["tajikistan_ore_t"][0], "Tajikistan's ore exports no longer read as described"),
        (ore["russia_ore_t"][1] < 0.06 * ore["russia_ore_t"][0], "Russia's recorded ore exports no longer fell below 6% of their 2019 level"),
        (ore["china_ore_suppliers"][0][0] == "Thailand" and ore["china_ore_suppliers_base"][0][0] == "Tajikistan", "China's leading ore suppliers have changed"),
        (round(100 * study["china_share_eu_imports_pre"]) == 11 and study["china_t_month"][1] < 0.05 * study["china_t_month"][0],
         "the export-controls study's EU figures have changed"),
        (ox["markets"]["United States"]["from_china"] < us["import_sources_2021_2024"]["oxide"]["China"], "BACI's 2024 US oxide share from China is no longer below the USGS 2021-2024 figure"),
        (pr["annual"]["2025"] > 2 * pr["annual"]["2024"], "the 2025 price is no longer more than double 2024"),
        (abs(sum(uses.values()) - 1) < 0.005, "the EU end-use shares do not add to 100%"),
        (pi["ec2023_processing_2016_2020"]["China"] < inputs["processing"]["ec2023_extraction_2016_2020"]["China"],
         "the Commission's processing share for China is no longer below its extraction share"),
        (pi["china_refinery_metal_t"]["2023"] > m25["world"][0], "USGS's China refinery figure no longer exceeds world mine output"),
    ]
    for ok, message in checks:
        if not ok:
            raise SystemExit("antimony page text no longer matches the data: " + message)
    return {"trade_year": int(last), "base_year": int(base), "years": [int(y) for y in years], "mine": mine, "revision": revision, "bgs": bgs,
            "long_run": long_run, "trade_by_weight": trade, "ore": ore, "tajikistan_unwrought_t": tj_unw, "controls_study": study}


def lr_both(long_run):
    """Between 2010 and 2024, holding either China's or everyone else's output at its 2010 level still lowers China's share by a large margin."""
    a, b = long_run[1], long_run[3]
    only_china = b["china"] / (b["china"] + a["others"])
    only_others = a["china"] / (a["china"] + b["others"])
    return a["china_share"] - only_china > 0.15 and a["china_share"] - only_others > 0.15


def link(sources, key, label=None):
    s = sources[key]
    return f'<a href="{escape(s["url"], quote=True)}">{escape(label or s["title"])}</a>.'


def chart_china(trade):
    """Share of each market's imports bought from China, oxide and unwrought metal, last year."""
    left, plot, bar, gap, step, head = 118, 300, 12, 2, 32, 26
    body, y = [], 4
    body.append(f'<rect x="{left}" y="{y}" width="10" height="10" fill="{NAVY}"/><text x="{left + 14}" y="{y + 9}" fill="{INK}">Antimony oxides (282580)</text>'
                f'<rect x="{left + 190}" y="{y}" width="10" height="10" fill="{TEAL}"/><text x="{left + 204}" y="{y + 9}" fill="{INK}">Unwrought (811010)</text>')
    y += head
    for market in MARKETS[:-1]:
        body.append(f'<text x="{left - 8}" y="{y + 15}" fill="{INK}" text-anchor="end">{escape(market)}</text>')
        for i, (key, colour) in enumerate((("oxide", NAVY), ("unwrought", TEAL))):
            v = trade[key]["markets"][market]["from_china"] or 0.0
            w = max(v * plot, 1.0)
            yy = y + i * (bar + gap)
            body.append(f'<rect x="{left}" y="{yy}" width="{w:.1f}" height="{bar}" rx="2" fill="{colour}"><title>{escape(market)}: {share(v)} of '
                        f'{escape(trade[key]["label"].lower())} imports from China</title></rect>'
                        f'<text x="{left + w + 6:.1f}" y="{yy + 10}" fill="{INK}">{share(v)}</text>')
        y += step
    return (f'<svg viewBox="0 0 520 {y + 4}" role="img" aria-label="Share of each market\'s antimony imports bought from China, by weight" '
            f'style="{FONT};font-size:12.5px"><line x1="{left}" x2="{left}" y1="{head}" y2="{y}" stroke="{RULE}"/>' + "".join(body) + "</svg>")


def render(inputs, r):
    src = inputs["sources"]
    mine, rev, bgs, trade, ore, study = r["mine"], r["revision"], r["bgs"], r["trade_by_weight"], r["ore"], r["controls_study"]
    pi, ctl, us, pr, uses = inputs["processing"], inputs["controls"], inputs["united_states"], inputs["prices"], inputs["uses"]
    last, base = r["trade_year"], r["base_year"]

    def q(text):
        return escape(text, quote=False)

    m24, m25 = mine["2024"], mine["2025"]
    bgs24 = inputs["mine_production_bgs"]["2024"]
    mine_rows = []
    for c in ("China", "Russia", "Tajikistan", "Bolivia", "Myanmar", "Turkey"):
        b = bgs24.get(c)
        mine_rows.append(row(c, [f'{m24["rows"][c]:,}', pct(m24["rows"][c] / m24["world"]), f'{m25["rows"][c]:,}', pct(m25["rows"][c] / m25["world"]),
                                 f'{b:,}' if b is not None else "—"]))
    mine_rows.append(row("World", [f'{m24["world"]:,}', "100%", f'{m25["world"]:,}', "100%", f'{bgs["2024"]["total"]:,}']))
    long_rows = [row(lr["year"], [f'{lr["china"]:,}', f'{lr["world"]:,}', pct(lr["china_share"]), f'{lr["others"]:,}', src[lr["source"]]["title"].replace("USGS ", "")])
                 for lr in r["long_run"]]

    def cell(t, market):
        m = t["markets"][market]
        if m["from_world_leader"] is None:
            return "own exporter"
        if m["tonnes"] < SMALL:
            return f'under {SMALL} t'
        text = share(m["from_world_leader"])
        if m["largest_supplier"] != t["leader"]:
            text += f' ({m["largest_supplier"]} {share(m["largest_supplier_share"])})'
        return text

    exposure_rows = [row(f'{trade[k]["label"]} ({", ".join(trade[k]["codes"])})', [f'{trade[k]["world_tonnes"]:,}', f'{trade[k]["leader"]} {pct(trade[k]["leader_share"])}']
                         + [cell(trade[k], m) for m in MARKETS]) for k in PRODUCTS]
    china_rows = [row(trade[k]["label"], [pct(trade[k]["china_share_by_year"][str(y)]) for y in r["years"]]) for k in ("oxide", "unwrought")]
    proc = pi["ec2023_processing_2016_2020"]
    proc_text = ", ".join(f"{c} {pct(v)}" for c, v in list(proc.items())[:4])
    item_rows = "\n".join(f'<tr><td lang="zh">{escape(it["zh"])}</td><td>{escape(it["en"])}</td><td>{escape(it["codes"])}</td></tr>' for it in ctl["no33"]["items"])

    tr = load(TRADE)
    tyear = tr["years"][-1]
    ux = trade["unwrought"]
    fmt = {"cn_base": pct(ux["china_share_by_year"][str(base)]), "cn_last": pct(ux["china_share_by_year"][str(last)]), "base": base, "last": last, "leader": ux["leader"]}
    trade_rows = []
    for code, info in tr["codes"].items():
        item = tr["years_data"][str(tyear)][code]
        top = next(iter(item["exporters"]), None)
        lead = f'{top["name"]} · {top["share"]:.0%}' if top else "not available"
        title = {"811010": "Unwrought antimony; powders", "282580": "Antimony oxides"}.get(code, info["title"])
        cells = (f'{title} ({code})', f'USD {item["world_usd"] / 1e6:,.0f} million', lead, inputs["trade_boundaries"][code].format(**fmt))
        trade_rows.append(f'<tr data-trade-code="{escape(code)}">' + "".join(f"<td>{escape(c)}</td>" for c in cells) + "</tr>")

    ox, uw, orr, ar = trade["oxide"], trade["unwrought"], trade["ore"], trade["articles"]
    lr = {x["year"]: x for x in r["long_run"]}
    values = {
        "title": escape(TITLE), "deck": escape(deck(r)), "date": inputs["version"], "trade_year": last, "base_year": base,
        "mine_rows": "\n".join(mine_rows), "long_rows": "\n".join(long_rows), "exposure_rows": "\n".join(exposure_rows), "china_rows": "\n".join(china_rows),
        "chart_china": chart_china(trade), "item_rows": item_rows,
        "cn24": pct(m24["share"]["China"]), "ru24": pct(m24["share"]["Russia"]), "tj24": pct(m24["share"]["Tajikistan"]),
        "cn25": pct(m25["share"]["China"]), "ru25": pct(m25["share"]["Russia"]), "tj25": pct(m25["share"]["Tajikistan"]),
        "w24": f'{m24["world"]:,}', "w25": f'{m25["world"]:,}',
        "rev_cn_old": f'{rev["china_2024"][0]:,}', "rev_cn_new": f'{rev["china_2024"][1]:,}', "rev_ru_old": f'{rev["russia_2024"][0]:,}',
        "rev_ru_new": f'{rev["russia_2024"][1]:,}', "rev_w_old": f'{rev["world_2024"][0]:,}', "rev_cn_share_old": pct(rev["china_share_2024_mcs2025"]),
        "rev_text": q(inputs["mine_production"]["revision_text"]),
        "bgs_cn00": pct(bgs["2000"]["china"]), "bgs_cn24": pct(bgs["2024"]["china"]), "bgs_tj24": pct(bgs["2024"]["tajikistan"]), "bgs_ru24": pct(bgs["2024"]["russia"]),
        "bgs_ru24_t": f'{bgs24["Russia"]:,}', "bgs_tj24_t": f'{bgs24["Tajikistan"]:,}',
        "lr10_cn": f'{lr[2010]["china"]:,}', "lr24_cn": f'{lr[2024]["china"]:,}', "lr10_oth": f'{lr[2010]["others"]:,}', "lr24_oth": f'{lr[2024]["others"]:,}',
        "lr10_w": f'{lr[2010]["world"]:,}', "lr22_w": f'{lr[2022]["world"]:,}',
        "ru22_myb": f'{inputs["mine_long_run_usgs"]["russia_2022_myb_antimony_t"]:,}', "ru22_cty": f'{inputs["mine_long_run_usgs"]["russia_2022_myb_country_t"]:,}',
        "polyus22": f'{inputs["mine_long_run_usgs"]["polyus_2022_t_in_concentrate"]:,}', "polyus20": f'{inputs["mine_long_run_usgs"]["polyus_2020_t_in_concentrate"]:,}',
        "olimpiada": f'{inputs["mine_long_run_usgs"]["olimpiada_capacity_t"]:,}',
        "ec_bgs": pct(study["china_share_bgs"]), "ec_wmd": pct(study["china_share_wmd"]), "ec_usgs": pct(study["china_share_usgs"]),
        "ec_eu_cn": pct(study["china_share_eu_imports_pre"]), "ec_cn_pre": f'{study["china_t_month"][0]:.0f}', "ec_cn_post": f'{study["china_t_month"][1]:.1f}',
        "ec_uv": f'{study["unit_value_multiple"]:.1f}',
        "q_usgs_china": q(pi["usgs_china_quote"]), "q_usgs_feed": q(pi["usgs_feedstock_quote"]),
        "cn_ref23": f'{pi["china_refinery_metal_t"]["2023"]:,}', "w23_mine": f'{inputs["mine_production_mcs2025"]["world"][0]:,}',
        "cn_unw_x22": f'{pi["china_exports_unwrought_t"]["2022"]:,}', "cn_unw_x23": f'{pi["china_exports_unwrought_t"]["2023"]:,}',
        "proc_text": proc_text, "proc_cn": pct(proc["China"], 1), "extr_cn": pct(pi["ec2023_extraction_2016_2020"]["China"], 1),
        "q_ec_nodata": q(pi["ec2020_no_data_quote"]), "q_ec_reexport": q(pi["ec2020_reexport_quote"]), "ec20_cn": pct(pi["ec2020_china_exported_share_2012_2016"]),
        "eu_src_tr": pct(pi["ec2023_eu_sourcing_extraction"]["Turkey"]), "eu_src_bo": pct(pi["ec2023_eu_sourcing_extraction"]["Bolivia"]),
        "eu_src_cn": pct(pi["ec2023_eu_sourcing_extraction"]["China"]), "eu_eol": pct(pi["ec2023_eu_eol_rir"]),
        "q_tj_ore": q(pi["tajikistan_ore_quote"]), "tj_fr": pct(pi["tajikistan_metal_partners_2023"]["France"]), "tj_be": pct(pi["tajikistan_metal_partners_2023"]["Belgium"]),
        "tj_metal_usd": pi["tajikistan_metal_exports_usd_m"]["2023"], "tj_ore_usd": pi["tajikistan_ore_exports_usd_m"]["2023"], "q_talco": q(pi["talco_plant"]),
        "q_oman": q(pi["ec2020_oman_plant"]), "q_byproduct": q(pi["usgs_byproduct_quote"]), "q_ec_eu_oxide": q(pi["ec2020_eu_oxide_quote"]), "oman_us": f'{pi["us_imports_unwrought_oman_2022_t_gross"]:,}',
        "ox_t": f'{ox["world_tonnes"]:,}', "ox_cn": pct(ox["leader_share"]), "ox_be": pct(dict(ox["top_exporters"])["Belgium"]), "ox_fr": pct(dict(ox["top_exporters"])["France"]),
        "ox_kr": share(ox["markets"]["South Korea"]["from_china"]), "ox_jp": pct(ox["markets"]["Japan"]["from_china"]), "ox_in": pct(ox["markets"]["India"]["from_china"]),
        "ox_us": pct(ox["markets"]["United States"]["from_china"]), "ox_eu": pct(ox["markets"]["European Union"]["from_china"]),
        "ox_us_t": f'{ox["markets"]["United States"]["tonnes"]:,}', "ox_us_take": pct(ox["markets"]["United States"]["tonnes"] / ox["world_tonnes"]),
        "ox_us_be": pct(ox["markets"]["United States"]["suppliers"]["Belgium"]),
        "ox_cn_base": pct(ox["china_share_by_year"][str(base)]), "ox_eu_kr": pct(ox["markets"]["European Union"]["suppliers"]["South Korea"]),
        "uw_t": f'{uw["world_tonnes"]:,}', "uw_tj": pct(uw["leader_share"]), "uw_cn_base": pct(uw["china_share_by_year"][str(base)]),
        "uw_cn_22": pct(uw["china_share_by_year"]["2022"]), "uw_cn_23": pct(uw["china_share_by_year"]["2023"]), "uw_cn": pct(uw["china_share_by_year"][str(last)]),
        "uw_2": f'{uw["top_exporters"][1][0]} ({pct(uw["top_exporters"][1][1])})', "uw_3": f'{uw["top_exporters"][2][0]} ({pct(uw["top_exporters"][2][1])})',
        "uw_eu_tj": pct(uw["markets"]["European Union"]["from_world_leader"]), "uw_eu_cn": pct(uw["markets"]["European Union"]["from_china"]),
        "uw_eu_take": pct(uw["markets"]["European Union"]["tonnes"] / uw["world_tonnes"]),
        "uw_jp_cn": pct(uw["markets"]["Japan"]["from_china"]), "uw_kr_cn": pct(uw["markets"]["South Korea"]["from_china"]),
        "uw_us_lead": f'{uw["markets"]["United States"]["largest_supplier"]} ({pct(uw["markets"]["United States"]["largest_supplier_share"])})',
        "tj_unw_base": f'{r["tajikistan_unwrought_t"][str(base)]:,}', "tj_unw": f'{r["tajikistan_unwrought_t"][str(last)]:,}',
        "ore_t": f'{orr["world_tonnes"]:,}', "ore_t_base": f'{orr["world_tonnes_by_year"][str(base)]:,}', "ore_mm": pct(orr["leader_share"]),
        "ore_th_x": pct(ore["thailand_export_share"]), "ore_th_m": pct(ore["thailand_import_share"]), "ore_mm_th": pct(ore["myanmar_to_thailand_share"]),
        "ore_cn_m": f'{ore["china_ore_imports_t"][1]:,}', "ore_cn_m_base": f'{ore["china_ore_imports_t"][0]:,}',
        "ore_cn_sup": ", ".join(f"{n} {pct(s)}" for n, s in ore["china_ore_suppliers"]),
        "ore_cn_sup_base": ", ".join(f"{n} {pct(s)}" for n, s in ore["china_ore_suppliers_base"]),
        "tj_ore_base": f'{ore["tajikistan_ore_t"][0]:,}', "tj_ore": f'{ore["tajikistan_ore_t"][1]:,}',
        "ru_ore_base": f'{ore["russia_ore_t"][0]:,}', "ru_ore": f'{ore["russia_ore_t"][1]:,}',
        "ore_eu_tr": pct(orr["markets"]["European Union"]["largest_supplier_share"]), "ore_us_mx": pct(orr["markets"]["United States"]["largest_supplier_share"]),
        "ar_lead": f'{ar["leader"]} ({pct(ar["leader_share"])})', "ar_2": f'{ar["top_exporters"][1][0]} ({pct(ar["top_exporters"][1][1])})',
        "q33_oxide": q(ctl["no33"]["oxide_quote"]), "q33_oxide_en": q(ctl["no33"]["oxide_quote_en"]), "q33_force": q(ctl["no33"]["in_force_quote"]),
        "q46_1": q(ctl["no46"]["clause1_quote"]), "q46_1_en": q(ctl["no46"]["clause1_en"]), "q46_2": q(ctl["no46"]["clause2_quote"]),
        "q46_2_en": q(ctl["no46"]["clause2_en"]), "q46_eff": q(ctl["no46"]["effective_quote"]),
        "q72": q(ctl["no72"]["quote"]), "q72_en": q(ctl["no72"]["en"]), "q59": q(ctl["no59"]["quote"]), "q59_en": q(ctl["no59"]["en"]),
        "q_usgs_scope": q(ctl["usgs_2025_scope_quote"]),
        "q_price": q(pr["monthly_quote"]), "p24": f'{pr["annual"]["2024"]:.2f}', "p25": f'{pr["annual"]["2025"]:g}', "p23": f'{pr["annual"]["2023"]:.2f}',
        "p_jun25": f'{pr["june_2025"]:.2f}', "p_nov25": f'{pr["november_2025"]:.2f}',
        "us_fr": pct(us["end_use_2025"]["metal products, including flame retardants"]), "us_lead": pct(us["end_use_2025"]["antimonial lead and ammunition"]),
        "us_nonmetal": pct(us["end_use_2025"]["nonmetal products, including ceramics and glass and rubber products"]),
        "us24_lead": pct(us["end_use_2024_mcs2025"]["antimonial lead and ammunition"]), "us24_fr": pct(us["end_use_2024_mcs2025"]["flame retardants"]),
        "us_nir24": pct(us["net_import_reliance"]["2024"]), "us_nir25": pct(us["net_import_reliance"]["2025"]),
        "us_ox_src": ", ".join(f"{c} {pct(v)}" for c, v in us["import_sources_2021_2024"]["oxide"].items()),
        "us_uw_src": ", ".join(f"{c} {pct(v)}" for c, v in us["import_sources_2021_2024"]["unwrought"].items()),
        "us_all_cn": pct(us["import_sources_2021_2024"]["metal_and_oxide"]["China"]), "us_ore_mx": pct(us["import_sources_2021_2024"]["ore"]["Mexico"]),
        "us_ox24": f'{us["oxide_imports_t_sb"]["2024"]:,}', "us_ox25": f'{us["oxide_imports_t_sb"]["2025"]:,}',
        "us_ac24": f'{us["apparent_consumption_t"]["2024"]:,}', "us_ac25": f'{us["apparent_consumption_t"]["2025"]:,}',
        "us_rec": pct(us["recycling_share_2025"]), "q_us_mine": q(us["mine_2025_quote"]), "us_stock": f'{us["stockpile_fy2025_acquisitions_t"]:,}',
        "eu_fr": pct(uses["ec2023_eu"]["Flame retardants"]), "eu_lab": pct(uses["ec2023_eu"]["Lead-acid batteries"]), "eu_alloy": pct(uses["ec2023_eu"]["Lead alloys"]),
        "eu_plast": pct(uses["ec2023_eu"]["Plastics (catalysts and stabilisers)"]), "eu_glass": pct(uses["ec2023_eu"]["Glass and ceramics"]),
        "q_outlook": q(uses["usgs_outlook_quote"]), "ox_sb": pct(uses["usgs_oxide_sb_content"]), "q_subs": q(uses["usgs_substitutes_quote"]),
        "trade_rows": "\n".join(trade_rows), "value_year": tyear,
        "references": "\n".join(f'    <li><a href="{escape(s["url"], quote=True)}">{escape(s["title"])}</a> · {escape(s["vintage"])}</li>' for s in src.values()),
    }
    labels = {"mcs2026": "USGS, antimony, 2026 edition", "mcs2025": "USGS, antimony, 2025 edition", "myb2022": "USGS Minerals Yearbook 2022, antimony",
              "myb2010": "USGS Minerals Yearbook 2010, antimony", "myb2004": "USGS Minerals Yearbook 2004, antimony",
              "myb3_china": "USGS Minerals Yearbook 2023, China", "myb3_tajikistan": "USGS Minerals Yearbook 2023, Tajikistan",
              "myb3_russia": "USGS Minerals Yearbook 2022, Russia", "myb3_burma": "USGS Minerals Yearbook 2019, Burma", "bgs": "British Geological Survey",
              "ec2023": "European Commission, 2023", "ec2020": "European Commission, 2020 factsheet", "mofcom33": "Announcement 2024 No. 33",
              "mofcom46": "Announcement 2024 No. 46", "mofcom72": "Announcement 2025 No. 72", "mofcom59": "Announcement 2026 No. 59", "baci": "CEPII BACI V202601"}
    values.update({"s_" + k: link(src, k, v) for k, v in labels.items()})
    return Template(TEMPLATE.read_text(encoding="utf-8")).substitute(values)


def deck(r):
    m24, ox, uw = r["mine"]["2024"], r["trade_by_weight"]["oxide"], r["trade_by_weight"]["unwrought"]
    return (f'Of the antimony mined in 2024, China and Russia each had {pct(m24["share"]["China"])} on USGS estimates. '
            f'China sold {pct(ox["leader_share"])} of the antimony oxide traded that year, by weight, and South Korea, Japan and India bought '
            f'{pct(min(ox["markets"][m]["from_china"] for m in ("South Korea", "Japan", "India")))} or more of theirs from China. '
            f'In unwrought metal China\'s share of exports fell from {pct(uw["china_share_by_year"][str(r["base_year"])])} in {r["base_year"]} to '
            f'{pct(uw["china_share_by_year"][str(r["trade_year"])])}, and the EU bought {pct(uw["markets"]["European Union"]["from_world_leader"])} '
            f'of its unwrought-metal imports from Tajikistan.')


def build():
    inputs = load(INPUTS)
    results = evaluate(inputs)
    m24, ox = results["mine"]["2024"], results["trade_by_weight"]["oxide"]
    data = {
        "title": "Antimony chain", "h1": TITLE, "deck": deck(results), "published": True, "version": inputs["version"],
        "chokepoint": {
            "product": "Flame retardant · munitions", "stage": "Refining (oxide)", "mechanism": "capability",
            "physics": ("Antimony is mined in China, Russia, Tajikistan and Myanmar, and China has imported ore from the other three for processing. "
                        "No source publishes refined output by country; in traded antimony oxide, the form used with flame retardants, China is the largest seller"),
            "holder": "China",
            "share": (f'{pct(ox["leader_share"])} of antimony oxide exports by weight ({results["trade_year"]}, BACI); '
                      f'{pct(m24["share"]["China"])} of mine output (2024, USGS), level with Russia'),
            "control": "Export licences from 15 Sep 2024; ban in principle on the US suspended to 27 Jan 2027",
            # "estimate" until the source ledger carries the quoted rows; the basis note gives them
            "conf": "estimate",
        },
        "sources": inputs["sources"],
        "inputs": {k: inputs[k] for k in inputs if k not in ("sources", "version", "note")},
        "results": results,
    }
    OUT.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
    ARTICLE.write_text(render(inputs, results), encoding="utf-8", newline="\n")
    print("wrote antimony_chain.json and antimony-chain.html: China %s of mine output (2024), %s of oxide trade, %s of unwrought trade (%d)"
          % (pct(m24["share"]["China"]), pct(ox["leader_share"]), pct(results["trade_by_weight"]["unwrought"]["china_share_by_year"][str(results["trade_year"])]),
             results["trade_year"]))


if __name__ == "__main__":
    build()
