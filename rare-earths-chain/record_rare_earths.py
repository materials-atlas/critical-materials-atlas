"""Build the static rare-earths study and its evidence JSON.

Inputs: evidence_inputs.json (USGS, BGS, IEA and European Commission figures and quotations, China's import records
from UN Comtrade, and the Chinese export-control texts, transcribed and checked 29 Nov 2026), article.html.in,
out/rare_earths_exposure.json (trade by weight and each market's suppliers, written by extract_exposure.py),
out/rare_earths_trade.json (trade by value, written earlier by the shared extractor and left unchanged) and, read
only, the atlas's export-controls results in ../out/export_controls_origins.json. No network access. Run from the
repository root:
    python rare-earths-chain/record_rare_earths.py
"""
from __future__ import annotations

from html import escape
import json
from pathlib import Path
from string import Template

HERE = Path(__file__).resolve().parent
INPUTS = HERE / "evidence_inputs.json"
TEMPLATE = HERE / "article.html.in"
EXPOSURE = HERE / "out" / "rare_earths_exposure.json"
TRADE = HERE / "out" / "rare_earths_trade.json"
CONTROLS_STUDY = HERE.parent / "out" / "export_controls_origins.json"
OUT = HERE / "out" / "rare_earths_chain.json"
ARTICLE = HERE / "rare-earths-chain.html"

TITLE = "Rare earths: China refines more than it mines, and the compounds it imports come mainly from Myanmar"
PRODUCTS = ("metals", "cerium", "compounds")
MARKETS = ("United States", "European Union", "Japan", "South Korea", "India", "China")
SMALL = 50          # a market buying fewer tonnes than this gets no share in the table
LARGE = 1000        # markets buying more than this are summarised in the deck
PLACE = {"Burma": "Myanmar"}
MINE_ROWS = ("China", "United States", "Australia", "Burma", "Russia", "India", "Thailand", "Madagascar", "Brazil", "Nigeria", "Vietnam", "Malaysia", "Other")
HUBS = ("Hong Kong", "Singapore", "Netherlands", "Belgium")
NAVY, TEAL, AMBER, GREY, INK, RULE = "#15323a", "#0e7c74", "#b7791f", "#aab5ba", "#1a1f24", "#e6e9e8"
FONT = "font-family:Inter,system-ui,Segoe UI,Arial,sans-serif"


def load(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def pct(x, places=0):
    return f"{100 * x:.{places}f}%"


def share(x):
    """A share for the page: one that rounds to 100% but is not all is printed as over 99%."""
    return "over 99%" if 0.995 <= x < 1 else pct(x)


def t(x):
    return f"{x:,.0f}"


def small(x):
    """A table share: under half a percent is printed as under 1%."""
    return "under 1%" if x < 0.005 else pct(x)


def row(label, cells, numeric=True):
    cls = ' class="n"' if numeric else ""
    return (f'<tr><th scope="row">{escape(str(label))}</th>'
            + "".join(f"<td{cls}>{escape(str(c))}</td>" for c in cells) + "</tr>")


def listing(names):
    return ", ".join(names[:-1]) + " and " + names[-1] if len(names) > 1 else names[0]


def market_names(markets):
    return listing([("the " + m) if m in ("United States", "European Union") else m for m in markets])


def evaluate(inputs):
    mp = inputs["mine_production"]

    def edition(key):
        ed = mp[key]
        out = {}
        for i, year in enumerate(ed["years"]):
            rows = {k: v[i] for k, v in ed["rows"].items()}
            world = ed["world"][i]
            if abs(sum(rows.values()) / world - 1) > 0.015:
                raise SystemExit(f"rare earths {key} {year}: the USGS country rows do not add to the published world total")
            out[year] = {"world": world, "rows": rows, "share": {k: v / world for k, v in rows.items()}}
        return out

    m26, m25 = edition("mcs2026"), edition("mcs2025")
    revision_2024 = {c: [m25["2024"]["rows"][c], m26["2024"]["rows"][c]] for c in m26["2024"]["rows"] if c in m25["2024"]["rows"]}
    bgs = {}
    for year in ("2023", "2024"):
        rows = inputs["mine_production_bgs"][year]
        total = sum(rows.values())
        bgs[year] = {"total": total, "china": rows["China"] / total, "myanmar": rows["Myanmar"] / total, "rows": rows}
    myb = {"china_2018": mp["china_series_myb2022"]["2018"], "world_2018": mp["world_series_myb2022"]["2018"]}
    myb["china_share_2018"] = myb["china_2018"] / myb["world_2018"]
    quota = mp["china_quota_2023"]
    quota_r = {"ion_adsorption_share": quota["ion_adsorption"] / quota["mining"], "light_share": quota["light"] / quota["mining"]}

    # Myanmar: USGS and BGS estimates against China's recorded imports from Myanmar (HS 284690, product weight)
    ci = inputs["china_imports_comtrade"]
    burma = mp["burma_series"]
    mm = {}
    for year, usgs in (("2023", burma["mcs2025"]["2023"]), ("2024", burma["mcs2026"]["2024"]), ("2025", burma["mcs2026"]["2025"])):
        gross = ci["284690"][year]["partners_t"]["Myanmar"]
        mm[year] = {"usgs": usgs, "china_recorded_t": gross, "usd": ci["284690"][year]["myanmar_usd"], "usgs_over_gross": usgs / gross,
                    "bgs": bgs[year]["rows"]["Myanmar"] if year in bgs else None,
                    "share_of_china_284690": gross / ci["284690"][year]["world_t"]}
    china_imp = {code: {y: dict(v, shares={p: q / (v.get("world_t") or v.get("total_t")) for p, q in v.get("partners_t", {}).items()})
                        for y, v in ci[code].items()} for code in ("284690", "261220", "280530")}
    ore = ci["25309020"]
    china_imp["25309020"] = {y: dict(v, us_share=v["united_states_t"] / v["total_t"]) for y, v in ore.items()}

    # trade by weight, BACI
    ex = load(EXPOSURE)
    years = [str(y) for y in ex["years"]]
    last, base = years[-1], years[0]
    trade = {}
    for key in ex["products"]:
        now = ex["by_year"][last][key]
        markets = {}
        for market in MARKETS:
            rec = now["markets"][market]
            top = rec["top"][0] if rec["top"] else None
            markets[market] = {"tonnes": rec["tonnes"], "from_china": None if market == "China" else rec["share_from_china"],
                               "largest_supplier": top["name"] if top else None, "largest_supplier_share": top["share"] if top else None,
                               "suppliers": {x["name"]: x["share"] for x in rec["top"]}}
        w = now["world"]
        trade[key] = {"label": ex["products"][key]["label"], "codes": ex["products"][key]["codes"], "world_tonnes": w["tonnes"], "world_usd": w["usd"],
                      "leader": now["world_leader"], "leader_share": w["top"][0]["share"],
                      "top_exporters": [(x["name"], x["share"]) for x in w["top"]], "top_importers": [(x["name"], x["share"]) for x in w["importers"]],
                      "value_shares": {k: v / w["usd"] for k, v in w["usd_by_exporter"].items()},
                      "china_share_by_year": {y: next((x["share"] for x in ex["by_year"][y][key]["world"]["top"] if x["name"] == "China"), 0.0) for y in years},
                      "eu_suppliers_by_year": {y: {x["name"]: x["share"] for x in ex["by_year"][y][key]["markets"]["European Union"]["top"]} for y in years},
                      "china_exports": now["china_exports"], "feed_destinations": now["feed_destinations"], "markets": markets,
                      "flows_without_weight": w["flows_without_weight"]}
    cm = trade["compounds"]
    big = [m for m in MARKETS[:-1] if cm["markets"][m]["tonnes"] > LARGE]
    big_range = (min(cm["markets"][m]["from_china"] for m in big), max(cm["markets"][m]["from_china"] for m in big))
    met = trade["metals"]
    metals_uv = {c: met["value_shares"][c] * met["world_usd"] / (dict(met["top_exporters"])[c] * met["world_tonnes"]) / 1000 for c in ("China", "Vietnam")}
    hubs = {k: [(n, s) for n, s in trade[k]["top_exporters"] if n in HUBS] for k in trade}

    iea, ec, us = inputs["iea"], inputs["ec2023"], inputs["united_states"]
    m24 = iea["magnet_ree_2024"]
    ecs_all = load(CONTROLS_STUDY)["controls"]
    c4r, c4 = ecs_all["C4r"], ecs_all["C4"]
    study = {"china_share_bgs": c4["comparison"]["china_share_world_production"]["rare_earths"],
             "china_share_wmd": c4["comparison"]["china_share_world_production_wmd"]["rare_earths"],
             "hree_china_share_eu_pre": c4r["comparison"]["china_share_eu_imports_pre"], "hree_china_t_month": c4r["china_t_month"],
             "hree_others_t_month": c4r["others_t_month"], "hree_unit_value_multiple": c4r["comparison"]["unit_value_multiple"]}
    ctl = inputs["controls"]
    p26 = m26["2024"]["share"]
    checks = [
        (round(100 * p26["China"]) == 71 and round(100 * m26["2025"]["share"]["China"]) == 69, "China's share of USGS world mine output is no longer 71% (2024) and 69% (2025)"),
        (round(100 * p26["United States"]) == 12 and round(100 * p26["Australia"]) == 8 and round(100 * p26["Burma"]) == 7, "the US, Australian or Myanmar 2024 shares have changed"),
        (revision_2024["Thailand"] == [13000, 2100] and revision_2024["Nigeria"] == [13000, 1500] and revision_2024["Burma"] == [31000, 27000]
         and revision_2024["Australia"] == [13000, 29000], "the 2024 revisions between the 2025 and 2026 editions no longer read as stated"),
        (abs(mm["2023"]["bgs"] - mm["2023"]["china_recorded_t"]) < 100 and abs(mm["2024"]["bgs"] - mm["2024"]["china_recorded_t"]) < 100,
         "BGS's Myanmar figures no longer match China's recorded gross imports from Myanmar to the nearest hundred tonnes"),
        (all(0.5 < mm[y]["usgs_over_gross"] < 0.65 for y in mm), "USGS's Myanmar estimates are no longer 55-61% of China's recorded gross imports"),
        (mm["2023"]["china_recorded_t"] > mm["2024"]["china_recorded_t"] > mm["2025"]["china_recorded_t"], "China's recorded imports from Myanmar no longer fall year by year 2023-2025"),
        (ci["284690"]["2024"]["partners_t"]["Malaysia"] + ci["284690"]["2024"]["partners_t"]["Laos"] > 0.5 * (ci["284690"]["2024"]["world_t"] - mm["2024"]["china_recorded_t"]),
         "Malaysia and Laos no longer supply most of China's non-Myanmar 284690 imports"),
        (round(100 * mm["2024"]["share_of_china_284690"]) == 60, "Myanmar's share of China's 284690 imports in 2024 is no longer 60%"),
        (china_imp["25309020"]["2024"]["us_share"] > 0.98 and china_imp["25309020"]["2025"]["united_states_t"] < 0.5 * china_imp["25309020"]["2024"]["united_states_t"],
         "China's recorded ore imports from the United States no longer fell by more than half in 2025"),
        (us["exports_ores_and_compounds"]["2025"] < 0.5 * us["exports_ores_and_compounds"]["2024"], "USGS's US export estimate no longer fell by more than half in 2025"),
        (m24["refined_china"] - m24["mined_china"] > 0.3, "the IEA's refined and mined shares for magnet rare earths no longer differ by more than 30 points"),
        (cm["leader"] == "Myanmar" and round(100 * cm["leader_share"]) == 34 and round(100 * cm["china_share_by_year"][last]) == 22,
         "Myanmar 34% and China 22% of world 284690 exports by weight have changed"),
        (round(100 * cm["markets"]["China"]["suppliers"]["Myanmar"]) == 60 and cm["markets"]["China"]["largest_supplier"] == "Myanmar",
         "Myanmar is no longer 60% of China's 284690 imports in BACI"),
        (big_range[0] >= 0.7 and big_range[1] <= 0.93 and sorted(big) == sorted(["United States", "European Union", "Japan", "South Korea"]),
         "the four large markets no longer buy 72% to 92% of their 284690 from China"),
        (cm["eu_suppliers_by_year"][base].get("Russia", 0) > cm["eu_suppliers_by_year"][base].get("China", 0) and
         all(cm["eu_suppliers_by_year"][y]["China"] > 0.65 for y in years[1:]), "the EU's switch from Russia to China in 284690 no longer reads as stated"),
        (met["leader"] == "China" and round(100 * met["leader_share"]) == 64 and met["value_shares"]["Vietnam"] > 0.5 > met["value_shares"]["China"],
         "the metals reading (China 64% by weight, Vietnam over half by value) has changed"),
        (metals_uv["Vietnam"] > 4 * metals_uv["China"], "Vietnam's metal unit value is no longer more than four times China's"),
        (met["markets"]["Japan"]["tonnes"] / met["world_tonnes"] > 0.6 and met["markets"]["Japan"]["suppliers"]["Vietnam"] > 0.3, "Japan's metal imports no longer read as stated"),
        (trade["cerium"]["markets"]["European Union"]["largest_supplier"] == "Russia", "Russia is no longer the EU's largest supplier of cerium compounds"),
        (trade["thorium_ores"]["markets"]["China"]["tonnes"] / trade["thorium_ores"]["world_tonnes"] > 0.999, "China no longer takes nearly all traded thorium ores"),
        (ctl["no70"]["until"] == "2026-11-10" and ctl["no2658"]["from"] == "2026-11-11", "the suspension notices no longer join without a gap"),
        (1.9 < m26["2024"]["rows"]["China"] / myb["china_2018"] < 2.4 and 1.9 < m26["2024"]["world"] / myb["world_2018"] < 2.4,
         "China's and world output no longer roughly doubled from 2018 to 2024"),
        (round(100 * quota_r["ion_adsorption_share"]) == 8, "the ion-adsorption share of China's 2023 mining quota is no longer 8%"),
        (ec["global_china"]["HREE"] == 1.0 and ec["global_china"]["LREE"] == 0.85, "the Commission's processing shares have changed"),
        (round(100 * study["china_share_bgs"]) == 70 and round(100 * study["hree_china_share_eu_pre"]) == 25, "the export-controls study's rare-earth figures have changed"),
    ]
    for ok, message in checks:
        if not ok:
            raise SystemExit("rare-earths page text no longer matches the data: " + message)
    return {"trade_year": int(last), "base_year": int(base), "years": [int(y) for y in years], "mine_mcs2026": m26, "mine_mcs2025": m25,
            "revision_2024": revision_2024, "bgs": bgs, "myb2022": myb, "quota_2023": quota_r, "myanmar": mm, "china_imports": china_imp,
            "trade_by_weight": trade, "compounds_large_markets": big, "compounds_large_market_range": big_range, "metals_unit_value_usd_per_kg": metals_uv,
            "hubs_among_exporters": hubs, "controls_study": study}


def link(sources, key, label=None):
    s = sources[key]
    return f'<a href="{escape(s["url"], quote=True)}">{escape(label or s["title"])}</a>.'


def chart_shares(inputs, r):
    """China's share at each stage, labelled by measure and source; trade bars by weight."""
    iea, ec = inputs["iea"]["magnet_ree_2024"], inputs["ec2023"]["global_china"]
    tr = r["trade_by_weight"]
    rows = [
        ("Mine output, all rare earths, 2024", r["mine_mcs2026"]["2024"]["share"]["China"], NAVY, "USGS, oxide equivalent"),
        ("Mine output, magnet rare earths, 2024", iea["mined_china"], NAVY, "IEA, Nd, Pr, Dy and Tb"),
        ("Refined magnet rare earths, 2024", iea["refined_china"], NAVY, "IEA, Nd, Pr, Dy and Tb"),
        ("Processing, light rare earths, 2016-20", ec["LREE"], NAVY, "European Commission"),
        ("Processing, heavy rare earths, 2016-20", ec["HREE"], NAVY, "European Commission"),
        ("Exports of metals (280530), 2024", tr["metals"]["china_share_by_year"][str(r["trade_year"])], TEAL, "BACI, by weight"),
        ("Exports of compounds (284690), 2024", tr["compounds"]["china_share_by_year"][str(r["trade_year"])], TEAL, "BACI, by weight"),
    ]
    left, plot, bar, step = 236, 240, 14, 24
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
    return (f'<svg viewBox="0 0 540 {y + 4}" role="img" aria-label="China\'s share of rare earths, by stage and measure" '
            f'style="{FONT};font-size:12.5px">' + "".join(body) + "</svg>")


def render(inputs, r):
    src = inputs["sources"]
    q = {k: escape(v, quote=False) for k, v in inputs["quotes"].items()}
    mp, iea, ec, us, ctl = inputs["mine_production"], inputs["iea"], inputs["ec2023"], inputs["united_states"], inputs["controls"]
    m26, m25, rev, bgs, mm, ci = r["mine_mcs2026"], r["mine_mcs2025"], r["revision_2024"], r["bgs"], r["myanmar"], r["china_imports"]
    tr = r["trade_by_weight"]
    last, base = r["trade_year"], r["base_year"]
    est = set(mp["mcs2026"]["estimated_from_china_imports"])

    mine_rows = []
    for c in MINE_ROWS:
        name = PLACE.get(c, c) + (" *" if c in est else "")
        b = inputs["mine_production_bgs"]["2024"].get(PLACE.get(c, c))
        mine_rows.append(row(name, [t(m26["2024"]["rows"][c]), small(m26["2024"]["share"][c]), t(m26["2025"]["rows"][c]), small(m26["2025"]["share"][c]),
                                    t(m25["2024"]["rows"][c]), t(b) if b is not None else "not listed"]))
    mine_rows.append(row("World", [t(m26["2024"]["world"]), "100%", t(m26["2025"]["world"]), "100%", t(m25["2024"]["world"]), f'{t(bgs["2024"]["total"])} (sum)']))

    m24 = iea["magnet_ree_2024"]
    stage = [
        ("Mine", "All rare earths, oxide equivalent, share of the USGS world total", "2024", pct(m26["2024"]["share"]["China"]), "USGS, 2026 edition"),
        ("Mine", "All rare earths, oxide equivalent, share of the USGS world total", "2025", pct(m26["2025"]["share"]["China"]), "USGS, 2026 edition"),
        ("Mine", "Magnet rare earths (neodymium, praseodymium, dysprosium, terbium)", "2024", pct(m24["mined_china"]), "IEA, April 2026"),
        ("Mine", "Heavy magnet rare earths, China and Myanmar together", "2024", f'about {pct(m24["myanmar_china_heavy_mined"])} with Myanmar', "IEA, April 2026"),
        ("Separation and refining", "Refined magnet rare earths", "2024", pct(m24["refined_china"]), "IEA, April 2026"),
        ("Separation and refining", "All rare-earth refining, share of the top supplier (not named)", "2025", pct(iea["refining_top_supplier"]["2025"]), "IEA, July 2026"),
        ("Processing", "Light rare earths (Commission list)", "2016-2020", pct(ec["global_china"]["LREE"]), "European Commission, 2023"),
        ("Processing", "Heavy rare earths (Commission list)", "2016-2020", pct(ec["global_china"]["HREE"]), "European Commission, 2023"),
        ("Metals", "Exports of rare-earth metals (280530), by weight", str(last), pct(tr["metals"]["china_share_by_year"][str(last)]), "BACI"),
        ("Metals", "Exports of rare-earth metals (280530), by value", str(last), pct(tr["metals"]["value_shares"]["China"]), "BACI"),
        ("Compounds", "Exports of other rare-earth compounds (284690), by weight", str(last), pct(tr["compounds"]["china_share_by_year"][str(last)]), "BACI"),
        ("Magnets", "Sintered permanent magnets (see the magnet study)", "2024", pct(m24["sintered_magnets_china"]), "IEA, April 2026"),
    ]
    stage_rows = "\n".join(f'<tr><th scope="row">{escape(a)}</th><td>{escape(b)}</td><td class="n">{escape(c)}</td><td class="n">{escape(d)}</td><td>{escape(e)}</td></tr>'
                           for a, b, c, d, e in stage)

    myanmar_rows = []
    for y in ("2023", "2024", "2025"):
        x = mm[y]
        u25 = mp["burma_series"]["mcs2025"].get(y)
        u26 = mp["burma_series"]["mcs2026"].get(y)
        myanmar_rows.append(row(y, [t(u25) if u25 else "—", t(u26) if u26 else "—", t(x["bgs"]) if x["bgs"] else "not yet published", t(x["china_recorded_t"]),
                                    f'{x["usd"] / 1e6:,.0f}', pct(x["usgs_over_gross"])]))

    def sup(rec, n=3):
        return ", ".join(f"{k} {pct(v)}" for k, v in list(rec["shares"].items())[:n])

    names = {"284690": "Other rare-earth compounds (284690)", "25309020": "Rare-earth ores, China's tariff line (25309020)",
             "261220": "Thorium ores and concentrates (261220)", "280530": "Rare-earth metals (280530)"}
    imp_rows = []
    for code in ("284690", "25309020", "261220", "280530"):
        rec = ci[code]
        if code == "25309020":
            cells = [t(rec[y]["total_t"]) for y in ("2023", "2024", "2025")] + [f'United States {pct(rec["2025"]["us_share"])}']
        else:
            cells = [t(rec[y]["world_t"]) for y in ("2023", "2024", "2025")] + [sup(rec["2025"])]
        imp_rows.append(f'<tr><th scope="row">{escape(names[code])}</th>' + "".join(f'<td class="n">{escape(c)}</td>' for c in cells[:3])
                        + f"<td>{escape(cells[3])}</td></tr>")

    def cell(key, market):
        m = tr[key]["markets"][market]
        if market == "China":
            return f'{m["largest_supplier"]} {share(m["largest_supplier_share"])}' if m["tonnes"] >= SMALL else f"under {SMALL} t"
        if m["tonnes"] < SMALL:
            return f"under {SMALL} t"
        text = share(m["from_china"])
        if m["largest_supplier"] != "China":
            text += f' ({m["largest_supplier"]} {share(m["largest_supplier_share"])})'
        return text

    exposure_rows = [row(f'{tr[k]["label"]} ({", ".join(tr[k]["codes"])})', [t(tr[k]["world_tonnes"]), f'{tr[k]["leader"]} {pct(tr[k]["leader_share"])}']
                         + [f'{t(tr[k]["markets"][m]["tonnes"])} t · {cell(k, m)}' for m in MARKETS]) for k in PRODUCTS]

    items = ctl["no18"]["items"]
    def magnet(text):
        if not text:
            return "—"
        zh, en = text.split(" (", 1)
        return f'<span lang="zh">{escape(zh)}</span> ({escape(en)}'

    item_rows = "\n".join(f'<tr><td>{escape(i["code"])}</td><td><span lang="zh">{escape(i["zh"])}</span> {escape(i["en"])}</td><td>{escape(i["metal_ref"])}</td>'
                          f'<td>{escape(i["oxide_ref"])}</td><td>{magnet(i["magnet"])}</td></tr>' for i in items)

    trv = load(TRADE)
    tyear = trv["years"][-1]
    trade_rows = []
    for code, info in trv["codes"].items():
        item = trv["years_data"][str(tyear)][code]
        top = next(iter(item["exporters"]), None)
        lead = f'{top["name"]} · {top["share"]:.0%}' if top else "not available"
        title = {"280530": "Rare-earth metals, scandium and yttrium", "284690": "Other rare-earth compounds"}.get(code, info["title"])
        cells = (f'{title} ({code})', f'USD {item["world_usd"] / 1e6:,.0f} million', lead, inputs["trade_boundaries"][code])
        trade_rows.append(f'<tr data-trade-code="{escape(code)}">' + "".join(f"<td>{escape(c)}</td>" for c in cells) + "</tr>")

    cm, met, ce, th = tr["compounds"], tr["metals"], tr["cerium"], tr["thorium_ores"]
    eu_b, eu_l = cm["eu_suppliers_by_year"][str(base)], cm["eu_suppliers_by_year"]
    eu_cn = [eu_l[str(y)]["China"] for y in r["years"][1:]]
    s26 = m26["2024"]["share"]
    study = r["controls_study"]
    hubs = sorted({n for k in r["hubs_among_exporters"] for n, _ in r["hubs_among_exporters"][k]})
    big = r["compounds_large_markets"]
    lo, hi = r["compounds_large_market_range"]
    values = {
        "title": escape(TITLE), "deck": escape(deck(inputs, r)), "date": inputs["version"], "trade_year": last, "base_year": base,
        "chart_shares": chart_shares(inputs, r), "stage_rows": stage_rows, "mine_rows": "\n".join(mine_rows), "myanmar_rows": "\n".join(myanmar_rows),
        "china_imp_rows": "\n".join(imp_rows), "exposure_rows": "\n".join(exposure_rows), "item_rows": item_rows,
        "trade_rows": "\n".join(trade_rows), "value_year": tyear,
        # mine
        "w24": t(m26["2024"]["world"]), "w25": t(m26["2025"]["world"]), "cn_t": t(m26["2024"]["rows"]["China"]),
        "cn24": pct(s26["China"]), "cn25": pct(m26["2025"]["share"]["China"]), "us24": pct(s26["United States"]), "au24": pct(s26["Australia"]),
        "mm24": pct(s26["Burma"]), "us24_t": t(m26["2024"]["rows"]["United States"]), "us25_t": t(m26["2025"]["rows"]["United States"]),
        "rev_th": f'{t(rev["Thailand"][0])} to {t(rev["Thailand"][1])}', "rev_ng": f'{t(rev["Nigeria"][0])} to {t(rev["Nigeria"][1])}',
        "rev_mm": f'{t(rev["Burma"][0])} to {t(rev["Burma"][1])}', "rev_au": f'{t(rev["Australia"][0])} to {t(rev["Australia"][1])}',
        "q_revision": escape(mp["revision_quote"]), "fn_quota": escape(mp["mcs2025"]["china_footnote"]), "fn_myb": escape(mp["myb2022_china_footnote"]),
        "fn12": escape(mp["mcs2026"]["footnote_12"]), "q_quota23": escape(mp["china_quota_2023_quote"]), "q_quota25": escape(mp["china_quota_2025_quote"]),
        "quota_ion": pct(r["quota_2023"]["ion_adsorption_share"]),
        "cn18_t": t(r["myb2022"]["china_2018"]), "w18_t": t(r["myb2022"]["world_2018"]), "cn18": pct(r["myb2022"]["china_share_2018"]),
        "bgs_cn24": pct(bgs["2024"]["china"]), "bgs_mm24": pct(bgs["2024"]["myanmar"]), "bgs_total24": t(bgs["2024"]["total"]),
        "n_est": str(len(est)),
        # IEA, EC
        "iea_mined": pct(m24["mined_china"]), "iea_refined": pct(m24["refined_china"]), "iea_gap": f'{round(100 * (m24["refined_china"] - m24["mined_china"]))}',
        "iea_top3_mine": pct(m24["mined_top3"]), "iea_mm_dytb": pct(m24["myanmar_dy_tb_mined_over"]), "iea_83": pct(m24["myanmar_china_heavy_mined"]), "iea_76": pct(m24["myanmar_china_light_mined"]), "iea_top3_ref": pct(m24["refined_top3"]), "iea_magnets": pct(m24["sintered_magnets_china"]),
        "iea_ref25": pct(iea["refining_top_supplier"]["2025"]), "iea_ref35": pct(iea["refining_top_supplier"]["2035_projected"]),
        "iea_refiners": listing(iea["ex_china_refiners"]),
        "ec_l": pct(ec["global_china"]["LREE"]), "ec_h": pct(ec["global_china"]["HREE"]), "ec_lree": escape(ec["lree"].lower()), "ec_hree": escape(ec["hree"].lower()),
        # Myanmar
        "mm23_g": t(mm["2023"]["china_recorded_t"]), "mm24_g": t(mm["2024"]["china_recorded_t"]), "mm25_g": t(mm["2025"]["china_recorded_t"]),
        "mm23_bgs": t(mm["2023"]["bgs"]), "mm24_bgs": t(mm["2024"]["bgs"]), "mm23_u": t(mm["2023"]["usgs"]), "mm24_u": t(mm["2024"]["usgs"]), "mm25_u": t(mm["2025"]["usgs"]),
        "mm_ratio_lo": pct(min(x["usgs_over_gross"] for x in mm.values())), "mm_ratio_hi": pct(max(x["usgs_over_gross"] for x in mm.values())),
        "mm_cn_share24": pct(mm["2024"]["share_of_china_284690"]), "mm_cn_share23": pct(mm["2023"]["share_of_china_284690"]),
        "mm_cn_share25": pct(mm["2025"]["share_of_china_284690"]),
        "mm16": t(mp["burma_series"]["myb2020"]["2016"]), "mm20_old": t(mp["burma_series"]["myb2020"]["2020"]), "mm20_new": t(mp["burma_series"]["myb2022"]["2020"]),
        "mm22": t(mp["burma_series"]["myb2022"]["2022"]),
        "la24": t(ci["284690"]["2024"]["partners_t"]["Laos"]), "la25": t(ci["284690"]["2025"]["partners_t"]["Laos"]),
        # China's imports
        "ci_c24": t(ci["284690"]["2024"]["world_t"]), "ci_my24": pct(ci["284690"]["2024"]["shares"]["Malaysia"]), "ci_la24": pct(ci["284690"]["2024"]["shares"]["Laos"]),
        "ci_ore24": t(ci["25309020"]["2024"]["total_t"]), "ci_ore_us24": pct(ci["25309020"]["2024"]["us_share"]),
        "ci_ore_us24_t": t(ci["25309020"]["2024"]["united_states_t"]), "ci_ore_us25_t": t(ci["25309020"]["2025"]["united_states_t"]),
        "ci_th24": t(ci["261220"]["2024"]["world_t"]), "ci_th25": t(ci["261220"]["2025"]["world_t"]),
        "us_x24": t(us["exports_ores_and_compounds"]["2024"]), "us_x25": t(us["exports_ores_and_compounds"]["2025"]),
        "cn_imp_share": pct(cm["markets"]["China"]["tonnes"] / cm["world_tonnes"]), "cn_imp_t": t(cm["markets"]["China"]["tonnes"]),
        "cn_exp_t": t(cm["china_exports"]["tonnes"]), "cn_exp_dest": listing([x["name"] for x in cm["china_exports"]["top"][:3]]),
        "th_t": t(th["world_tonnes"]), "th_lead": f'{th["top_exporters"][0][0]} ({pct(th["top_exporters"][0][1])}) and {th["top_exporters"][1][0]} ({pct(th["top_exporters"][1][1])})',
        "th_cn": share(th["markets"]["China"]["tonnes"] / th["world_tonnes"]),
        # trade by weight
        "cm_t": t(cm["world_tonnes"]), "cm_mm": pct(cm["leader_share"]), "cm_cn": pct(cm["china_share_by_year"][str(last)]),
        "cm_cn_base": pct(cm["china_share_by_year"][str(base)]), "cm_my": pct(dict(cm["top_exporters"])["Malaysia"]), "cm_la": pct(dict(cm["top_exporters"])["Laos"]),
        "cm_cn_mm": pct(cm["markets"]["China"]["suppliers"]["Myanmar"]),
        "big_markets": market_names(big), "big_lo": pct(lo), "big_hi": pct(hi),
        "cm_us": pct(cm["markets"]["United States"]["from_china"]), "cm_eu": pct(cm["markets"]["European Union"]["from_china"]),
        "cm_jp": pct(cm["markets"]["Japan"]["from_china"]), "cm_kr": pct(cm["markets"]["South Korea"]["from_china"]),
        "cm_in": pct(cm["markets"]["India"]["from_china"]), "cm_in_t": t(cm["markets"]["India"]["tonnes"]),
        "eu_ru_base": pct(eu_b.get("Russia", 0)), "eu_cn_base": pct(eu_b.get("China", 0)), "eu_cn_lo": pct(min(eu_cn)), "eu_cn_hi": pct(max(eu_cn)),
        "met_t": t(met["world_tonnes"]), "met_cn": pct(met["leader_share"]), "met_vn": pct(dict(met["top_exporters"])["Vietnam"]),
        "met_cn_base": pct(met["china_share_by_year"][str(base)]),
        "met_v_vn": pct(met["value_shares"]["Vietnam"]), "met_v_cn": pct(met["value_shares"]["China"]),
        "met_uv_cn": f'{r["metals_unit_value_usd_per_kg"]["China"]:.0f}', "met_uv_vn": f'{r["metals_unit_value_usd_per_kg"]["Vietnam"]:.0f}',
        "met_jp_take": pct(met["markets"]["Japan"]["tonnes"] / met["world_tonnes"]), "met_jp_cn": pct(met["markets"]["Japan"]["from_china"]),
        "met_jp_vn": pct(met["markets"]["Japan"]["suppliers"]["Vietnam"]), "met_eu_cn": pct(met["markets"]["European Union"]["from_china"]),
        "met_cn_imp_vn": pct(met["markets"]["China"]["suppliers"]["Vietnam"]),
        "ce_t": t(ce["world_tonnes"]), "ce_cn": pct(ce["leader_share"]), "ce_eu_ru": pct(ce["markets"]["European Union"]["suppliers"]["Russia"]),
        "ce_eu_my": pct(ce["markets"]["European Union"]["suppliers"]["Malaysia"]), "ce_eu_cn": pct(ce["markets"]["European Union"]["from_china"]),
        "noweight": pct(max(tr[k]["flows_without_weight"] for k in PRODUCTS)),
        "hubs": (listing([("the " + h) if h in ("Netherlands",) else h for h in hubs]) + " appear among the exporters by weight and may ship goods made elsewhere.") if hubs else "",
        # US
        "us_nir24": pct(us["net_import_reliance_compounds_metals"]["2024"]), "us_nir25": pct(us["net_import_reliance_compounds_metals"]["2025"]),
        "us_src": ", ".join(f"{c} {pct(v)}" for c, v in us["import_sources_2021_2024"].items()),
        "us_cm24": t(us["compounds_and_metals_production"]["2024"]), "us_cm25": t(us["compounds_and_metals_production"]["2025"]),
        "us_imp24": t(us["imports_compounds"]["2024"]), "us_imp25": t(us["imports_compounds"]["2025"]),
        "us_heavy": "; ".join(f"{k.lower()}, {v}" for k, v in us["heavy_import_sources_2021_2024"].items()),
        "us_y_cn": pct(us["yttrium_import_sources_2021_2024"]["China"]),
        # controls
        "no18_title": escape(ctl["no18"]["title_zh"]), "no18_title_en": escape(ctl["no18"]["title_en"]),
        "no18_lic": escape(ctl["no18"]["licence_zh"]), "no18_lic_en": escape(ctl["no18"]["licence_en"]),
        "no18_force": escape(ctl["no18"]["force_zh"]), "no18_force_en": escape(ctl["no18"]["force_en"]),
        "no18_mag": escape(ctl["no18"]["magnet_note_zh"]), "no18_mag_en": escape(ctl["no18"]["magnet_note_en"]),
        "no57_el": listing([f'{e["en"]} (<span lang="zh">{e["zh"]}</span>)' for e in ctl["no57"]["elements"]]),
        "no57_force": escape(ctl["no57"]["force_zh"]), "no57_force_en": escape(ctl["no57"]["force_en"]),
        "no56_title": escape(ctl["no56"]["title_zh"]), "no56_title_en": escape(ctl["no56"]["title_en"]),
        "no56_ore": escape(ctl["no56"]["ore_item_zh"]), "no56_ore_en": escape(ctl["no56"]["ore_item_en"]),
        "no56_kinds": "、".join(ctl["no56"]["ore_kinds_zh"]),
        "no61_thr": escape(ctl["no61"]["threshold_zh"]), "no61_thr_en": escape(ctl["no61"]["threshold_en"]),
        "no61_force": escape(ctl["no61"]["force_zh"]), "no61_force_en": escape(ctl["no61"]["force_en"]),
        "no62_scope": escape(ctl["no62"]["scope_zh"]), "no62_scope_en": escape(ctl["no62"]["scope_en"]),
        "no70": escape(ctl["no70"]["text_zh"]), "no70_en": escape(ctl["no70"]["text_en"]),
        "no2658": escape(ctl["no2658"]["text_zh"]), "no2658_en": escape(ctl["no2658"]["text_en"]),
        # export-controls study
        "ec_bgs": pct(study["china_share_bgs"]), "ec_wmd": pct(study["china_share_wmd"]), "ec_hree_cn": pct(study["hree_china_share_eu_pre"]),
        "ec_hree_pre": f'{study["hree_china_t_month"][0]:.1f}', "ec_hree_post": f'{study["hree_china_t_month"][1]:.1f}',
        "ec_hree_uv": f'{study["hree_unit_value_multiple"]:.1f}',
        "references": "\n".join(f'    <li><a href="{escape(s["url"], quote=True)}">{escape(s["title"])}</a> · {escape(s["vintage"])}</li>' for s in src.values()),
    }
    values.update({"q_" + k: v for k, v in q.items()})
    labels = {"mcs2026": "USGS, rare earths, 2026 edition", "mcs2026_heavy": "USGS, heavy rare earths, 2026 edition", "mcs2026_yttrium": "USGS, yttrium, 2026 edition",
              "mcs2025": "USGS, rare earths, 2025 edition", "mcs2024": "USGS, rare earths, 2024 edition", "myb2022": "USGS Minerals Yearbook 2022, rare-earth tables",
              "myb2020": "USGS Minerals Yearbook 2020, rare earths", "bgs": "British Geological Survey", "iea_ree": "IEA, Rare Earth Elements, April 2026",
              "iea_news": "IEA, 16 July 2026", "ec2023": "European Commission, 2023", "mofcom18": "Announcement 2025 No. 18", "mofcom55": "No. 55",
              "mofcom56": "No. 56", "mofcom57": "No. 57", "mofcom58": "No. 58", "mofcom61": "No. 61", "mofcom62": "No. 62", "mofcom70": "Announcement 2025 No. 70",
              "mofcom2658": "Announcement 2026 No. 58", "mofcom_list": "Ministry of Commerce, 2026 announcements", "comtrade": "UN Comtrade, China's imports",
              "tariff_db": "China tariff line 25309020", "wco28": "WCO, HS 2017, Chapter 28", "wco26": "WCO, HS 2017, Chapter 26", "wco25": "WCO, HS 2017, Chapter 25",
              "wco85": "WCO, HS 2017, Chapter 85", "baci": "CEPII BACI V202601"}
    values.update({"s_" + k: link(src, k, v) for k, v in labels.items()})
    return Template(TEMPLATE.read_text(encoding="utf-8")).substitute(values)


def deck(inputs, r):
    m26, iea, cm, mm = r["mine_mcs2026"]["2024"], inputs["iea"]["magnet_ree_2024"], r["trade_by_weight"]["compounds"], r["myanmar"]["2024"]
    lo, hi = r["compounds_large_market_range"]
    return (f'Of the rare earths mined in 2024, USGS puts China at {pct(m26["share"]["China"])}. For the four magnet rare earths the IEA gives China a larger '
            f'share of refined output ({pct(iea["refined_china"])}) than of mined output ({pct(iea["mined_china"])}). '
            f'China separates feed from elsewhere: by weight, {pct(mm["share_of_china_284690"])} of the rare-earth compounds (HS 284690) it imported in 2024 came from Myanmar, '
            f'whose output USGS estimates from those Chinese records. {market_names(r["compounds_large_markets"]).capitalize()[0]}{market_names(r["compounds_large_markets"])[1:]} '
            f'bought {pct(lo)} to {pct(hi)} of their imports of these compounds from China.')


def build():
    inputs = load(INPUTS)
    results = evaluate(inputs)
    m26, iea, ec = results["mine_mcs2026"]["2024"], inputs["iea"]["magnet_ree_2024"], inputs["ec2023"]["global_china"]
    data = {
        "title": "Rare earths chain", "h1": TITLE, "deck": deck(inputs, results), "published": True, "version": inputs["version"],
        "chokepoint": {
            "product": "Separated rare-earth oxides and metals (magnets, catalysts, phosphors, polishing)", "stage": "Separation", "mechanism": "capability",
            "physics": ("Mixed concentrates are separated into single-element oxides in solvent-extraction stages; heavy rare earths need, in some cases, up to "
                        "40 times more stages than light ones (IEA). China's share of refined magnet rare earths exceeds its share of their mined output, and it "
                        "imports feed recorded from Myanmar, Malaysia, Laos and the United States"),
            "holder": "China",
            "share": (f'{pct(iea["refined_china"])} of refined magnet rare earths (IEA, 2024); {pct(ec["LREE"])} of light and {pct(ec["HREE"])} of heavy '
                      f'rare-earth processing (European Commission, 2016-2020); {pct(m26["share"]["China"])} of mine output (USGS, 2024)'),
            "control": "Licences for seven medium and heavy rare earths since 4 Apr 2025; October 2025 controls suspended to 10 Jan 2027",
            "conf": "estimate",
        },
        "sources": inputs["sources"],
        "inputs": {k: inputs[k] for k in inputs if k not in ("sources", "version", "note")},
        "results": results,
    }
    OUT.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
    ARTICLE.write_text(render(inputs, results), encoding="utf-8", newline="\n")
    print("wrote rare_earths_chain.json and rare-earths-chain.html: China %s of mine output (2024, USGS), %s of refined magnet rare earths (IEA); "
          "Myanmar %s of China's 284690 imports"
          % (pct(m26["share"]["China"]), pct(iea["refined_china"]), pct(results["myanmar"]["2024"]["share_of_china_284690"])))


if __name__ == "__main__":
    build()
