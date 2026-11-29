"""Build the static graphite study and its evidence JSON.

Inputs: evidence_inputs.json (source tables and quotations transcribed and checked 29 Nov 2026), article.html.in,
out/graphite_exposure.json (trade by weight and each market's suppliers, written by extract_exposure.py),
out/graphite_trade.json (trade by value, written earlier by the shared extractor) and, read only, the atlas's
export-controls results in ../out/export_controls.json and ../out/export_controls_origins.json. No network access.
Run from the repository root:
    python graphite-chain/record_graphite.py
"""
from __future__ import annotations

from html import escape
import json
from pathlib import Path
from string import Template

HERE = Path(__file__).resolve().parent
INPUTS = HERE / "evidence_inputs.json"
TEMPLATE = HERE / "article.html.in"
EXPOSURE = HERE / "out" / "graphite_exposure.json"
TRADE = HERE / "out" / "graphite_trade.json"
CONTROLS_STUDY = HERE.parent / "out" / "export_controls.json"
CONTROLS_ORIGINS = HERE.parent / "out" / "export_controls_origins.json"
OUT = HERE / "out" / "graphite_chain.json"
ARTICLE = HERE / "graphite-chain.html"

TITLE = "Graphite: China sold two-thirds of traded synthetic graphite in 2024, and a third of traded natural flake"
PRODUCTS = ("flake", "natural_other", "synthetic", "preparations", "electrodes")
MARKETS = ("United States", "European Union", "Japan", "South Korea", "India", "China")
EU_MEMBERS = ("Austria", "Belgium", "Bulgaria", "Croatia", "Cyprus", "Czechia", "Denmark", "Estonia", "Finland", "France", "Germany", "Greece",
              "Hungary", "Ireland", "Italy", "Latvia", "Lithuania", "Luxembourg", "Malta", "Netherlands", "Poland", "Portugal", "Romania",
              "Slovakia", "Slovenia", "Spain", "Sweden")
SMALL = 500         # a market buying fewer tonnes than this gets no share in the table
NAVY, TEAL, INK, RULE = "#15323a", "#0e7c74", "#1a1f24", "#e6e9e8"
FONT = "font-family:Inter,system-ui,Segoe UI,Arial,sans-serif"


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


def mine_table(table, tolerance):
    """Shares of the published world total for each year of a USGS table; the rows must add to that total within the tolerance."""
    out = {}
    for i, year in enumerate(table["years"]):
        rows = {k: v[i] for k, v in table["rows"].items()}
        world = table["world"][i]
        total = sum(rows.values())
        if abs(total / world - 1) > tolerance:
            raise SystemExit(f"graphite {year}: the USGS country rows do not add to the published world total")
        ranked = sorted(rows, key=rows.get, reverse=True)
        out[year] = {"world": world, "row_sum": total, "rows": rows, "ranked": ranked[:8],
                     "share": {c: rows[c] / world for c in ranked[:8]}, "china_share_of_row_sum": rows["China"] / total}
    return out


def evaluate(inputs):
    # mine output, USGS 2026 edition (2025 world total is rounded to two significant figures, hence the wider tolerance)
    mine = mine_table(inputs["mine_production"], 0.03)
    old = mine_table(inputs["mine_production_mcs2025"], 0.03)
    revision = {k: [inputs["mine_production_mcs2025"]["rows"][k][1], inputs["mine_production"]["rows"][k][0]]
                for k in ("China", "Mozambique", "Brazil", "Madagascar", "Canada", "Tanzania", "India")}
    revision["World"] = [inputs["mine_production_mcs2025"]["world"][1], inputs["mine_production"]["world"][0]]
    revision["china_share_2024"] = [old["2024"]["share"]["China"], mine["2024"]["share"]["China"]]
    t22 = inputs["mine_by_type_2022"]
    by_type = {"flake": t22["china"]["flake"] / t22["world"]["flake"], "amorphous": t22["china"]["amorphous"] / t22["world"]["amorphous"],
               "total": t22["china"]["total"] / t22["world"]["total"], "flake_share_of_world": t22["world"]["flake"] / t22["world"]["total"]}
    b = inputs["mine_production_bgs"]["rows"]
    bgs = {"total": sum(b.values()), "china": b["China"] / sum(b.values()), "france_t": b["France"], "india_t": b["India"]}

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
    now, then = ex["by_year"][last], ex["by_year"][base]
    flake = {"mozambique_to_china": [then["flake_destinations"]["Mozambique"]["share_to_china"], now["flake_destinations"]["Mozambique"]["share_to_china"]],
             "madagascar_to_china": [then["flake_destinations"]["Madagascar"]["share_to_china"], now["flake_destinations"]["Madagascar"]["share_to_china"]],
             "mozambique_t": [then["flake_destinations"]["Mozambique"]["tonnes"], now["flake_destinations"]["Mozambique"]["tonnes"]],
             "madagascar_t": [then["flake_destinations"]["Madagascar"]["tonnes"], now["flake_destinations"]["Madagascar"]["tonnes"]],
             "mozambique_top": [(t["name"], t["share"]) for t in now["flake_destinations"]["Mozambique"]["top"]],
             "madagascar_top": [(t["name"], t["share"]) for t in now["flake_destinations"]["Madagascar"]["top"]],
             "china_imports_t": [then["china_flake_suppliers"]["tonnes"], now["china_flake_suppliers"]["tonnes"]],
             "china_exports_t": [then["china_flake_destinations"]["tonnes"], now["china_flake_destinations"]["tonnes"]],
             "china_suppliers": [(t["name"], t["share"]) for t in now["china_flake_suppliers"]["top"][:3]],
             "china_destinations": [(t["name"], t["share"]) for t in now["china_flake_destinations"]["top"][:4]],
             "uae_2023": next((t["share"] for t in ex["by_year"]["2023"]["flake"]["world"]["top"] if t["name"] == "United Arab Emirates"), 0.0)}
    synthetic_dest = [(t["name"], t["share"]) for t in now["china_synthetic_destinations"]["top"][:4]]
    synthetic_t = [then["china_synthetic_destinations"]["tonnes"], now["china_synthetic_destinations"]["tonnes"]]

    # the value extract's own series for 250490, to show its noise
    tr = load(TRADE)
    noisy = {str(r["year"]): r["world_tonnes"] for r in tr["series"]["250490"]}

    # the atlas's export-controls study, read only, to keep the two pages consistent
    ecs = load(CONTROLS_ORIGINS)["controls"]["C2"]
    eu = next(r for r in load(CONTROLS_STUDY)["results"] if r["control"] == "C2" and r["importer"] == "EU")
    study = {"china_t_month": ecs["china_t_month"], "others_t_month": ecs["others_t_month"],
             "china_share_eu_imports_pre": ecs["comparison"]["china_share_eu_imports_pre"],
             "china_after_over_before": ecs["comparison"]["china_tonnes_after_over_before"],
             "unit_value_multiple": ecs["comparison"]["unit_value_multiple"],
             "china_share_bgs": ecs["comparison"]["china_share_world_production"]["graphite"],
             "china_share_wmd": ecs["comparison"]["china_share_world_production_wmd"]["graphite"],
             "pre": ecs["pre"], "post": ecs["post"], "y_china_ci95": eu["outcomes"]["y_china"]["ci95"],
             "largest_falls": [(f["name"], f["change_t_month"]) for f in ecs["largest_falls"]]}

    pr, us, eun, ctl = inputs["processing"], inputs["united_states"], inputs["european_union"], inputs["controls"]
    fl, sy, el, no = trade["flake"], trade["synthetic"], trade["electrodes"], trade["natural_other"]
    m24, m25 = mine["2024"], mine["2025"]
    checks = [
        (m24["ranked"][0] == "China" and round(100 * m24["share"]["China"]) == 82, "China's 2024 share in the 2026 USGS table is no longer 82%"),
        (round(100 * m25["share"]["China"]) == 78 and round(100 * m25["china_share_of_row_sum"]) == 80 and "82%" in inputs["mine_production"]["china_text_quote"],
         "the 2025 shares (78% of the rounded total, 80% of the row sum, 82% in the text) have changed"),
        (round(100 * old["2024"]["share"]["China"]) == 79 and "78%" in inputs["mine_production_mcs2025"]["china_text_quote"],
         "the 2025 edition's figures for 2024 have changed"),
        (revision["Mozambique"] == [75000, 39000] and revision["World"] == [1600000, 1550000], "the revision of Mozambique or the world total for 2024 has changed"),
        (m24["ranked"][1] == "Madagascar" and m25["ranked"][1:3] == ["Madagascar", "Tanzania"], "the order after China has changed"),
        (round(100 * by_type["flake"]) == 70 and round(100 * by_type["amorphous"]) == 88, "the 2022 shares by type have changed"),
        (round(100 * bgs["china"]) == 74 and bgs["france_t"] > 30000, "the BGS reading for 2024 has changed"),
        (fl["leader"] == "China" and 0.34 <= fl["leader_share"] < 0.36 and abs(fl["china_share_by_year"]["2023"] - fl["leader_share"]) < 0.01,
         "China's 35% of traded flake has changed"),
        ([n for n, _ in fl["top_exporters"][1:3]] == ["Mozambique", "Madagascar"], "Mozambique and Madagascar are no longer second and third in flake exports"),
        (sy["leader"] == "China" and 0.655 <= sy["leader_share"] < 0.665 and sy["china_share_by_year"][base] < 0.4
         and sy["china_share_by_year"][base] < sy["china_share_by_year"]["2022"] < sy["china_share_by_year"]["2023"] < sy["leader_share"],
         "China's share of synthetic graphite exports no longer rises year by year from 39% to 66%"),
        (all(sy["markets"][m]["from_china"] > 0.85 for m in ("Japan", "South Korea", "India")) and 0.7 < sy["markets"]["United States"]["from_china"] < 0.78
         and 0.6 < sy["markets"]["European Union"]["from_china"] < 0.7, "the synthetic graphite shares by market have left the range described"),
        (fl["markets"]["South Korea"]["from_china"] > 0.95 and fl["markets"]["Japan"]["from_china"] > 0.8 and fl["markets"]["India"]["from_china"] < 0.2
         and fl["markets"]["India"]["largest_supplier"] == "Madagascar" and fl["markets"]["European Union"]["from_china"] < 0.3
         and fl["markets"]["United States"]["largest_supplier"] == "China", "the flake shares by market have left the range described"),
        (flake["mozambique_to_china"][0] > 0.7 and flake["mozambique_to_china"][1] < 0.2 and flake["mozambique_top"][0][0] == "India"
         and flake["china_imports_t"][1] < 0.25 * flake["china_imports_t"][0], "the reading of flake sent to China has changed"),
        (fr_check(ex, last, inputs), "Mozambique's recorded flake exports no longer exceed the USGS figure for its 2024 output"),
        (el["top_importers"][0][0] == "Iceland" and el["top_exporters"][1][0] == "Netherlands", "Iceland is no longer the largest buyer, or the Netherlands the second exporter, of furnace electrodes"),
        (noisy["2021"] > 5 * noisy["2022"], "the 250490 tonnage no longer jumps between 2021 and 2022"),
        (abs(study["china_share_eu_imports_pre"] - 0.30) < 0.01 and study["china_after_over_before"] > 1
         and abs(fl["markets"]["European Union"]["from_china"] - study["china_share_eu_imports_pre"]) < 0.05,
         "the export-controls study's EU graphite figures no longer match the reading given"),
        ("over 95%" in pr["iea_battery_grade_quote"] and "more than 90%" in pr["iea_aam_2025_quote"], "the IEA quotations have changed"),
        (abs(sum(us["import_sources_2021_2024"].values()) - 1) < 0.005 and sum(eun["eu_sourcing"].values()) <= 1, "the US or EU source shares do not add up"),
        (ctl["no70"]["dated"] == "7 November 2025" and "2025年11月8日" in ctl["no58"]["in_force_quote"], "the dates of Announcements No. 58 and No. 70 have changed"),
        (pr["iea_numbers"]["synthetic_total_mt_2024"] > 2 * m24["world"] / 1e6, "IEA's synthetic output is no longer more than twice USGS's natural output"),
    ]
    for ok, message in checks:
        if not ok:
            raise SystemExit("graphite page text no longer matches the data: " + message)
    return {"trade_year": int(last), "base_year": int(base), "years": [int(y) for y in years], "mine": mine, "mine_mcs2025": old,
            "revision": revision, "by_type_2022": by_type, "bgs_2024": bgs, "trade_by_weight": trade, "flake_routes": flake,
            "china_synthetic_destinations": synthetic_dest, "china_synthetic_exports_t": synthetic_t, "natural_other_tonnes": noisy,
            "controls_study": study}


def fr_check(ex, last, inputs):
    """Mozambique's recorded flake exports in the last trade year exceed the 2024 output in the 2026 USGS table."""
    return ex["by_year"][last]["flake_destinations"]["Mozambique"]["tonnes"] > inputs["mine_production"]["rows"]["Mozambique"][0]


def link(sources, key, label=None):
    s = sources[key]
    return f'<a href="{escape(s["url"], quote=True)}">{escape(label or s["title"])}</a>.'


def chart_china(trade):
    """Share of each market's imports bought from China, natural flake and synthetic graphite, last year."""
    left, plot, bar, gap, step, head = 118, 300, 12, 2, 32, 26
    body, y = [], 4
    body.append(f'<rect x="{left}" y="{y}" width="10" height="10" fill="{NAVY}"/><text x="{left + 14}" y="{y + 9}" fill="{INK}">Natural, powder or flakes (250410)</text>'
                f'<rect x="{left + 230}" y="{y}" width="10" height="10" fill="{TEAL}"/><text x="{left + 244}" y="{y + 9}" fill="{INK}">Artificial (380110)</text>')
    y += head
    for market in MARKETS[:-1]:
        body.append(f'<text x="{left - 8}" y="{y + 15}" fill="{INK}" text-anchor="end">{escape(market)}</text>')
        for i, (key, colour) in enumerate((("flake", NAVY), ("synthetic", TEAL))):
            v = trade[key]["markets"][market]["from_china"] or 0.0
            w = max(v * plot, 1.0)
            yy = y + i * (bar + gap)
            body.append(f'<rect x="{left}" y="{yy}" width="{w:.1f}" height="{bar}" rx="2" fill="{colour}"><title>{escape(market)}: {share(v)} of '
                        f'{escape(trade[key]["label"].lower())} imports from China</title></rect>'
                        f'<text x="{left + w + 6:.1f}" y="{yy + 10}" fill="{INK}">{share(v)}</text>')
        y += step
    return (f'<svg viewBox="0 0 520 {y + 4}" role="img" aria-label="Share of each market\'s graphite imports bought from China, by weight" '
            f'style="{FONT};font-size:12.5px"><line x1="{left}" x2="{left}" y1="{head}" y2="{y}" stroke="{RULE}"/>' + "".join(body) + "</svg>")


def deck(r):
    m24, fl, sy = r["mine"]["2024"], r["trade_by_weight"]["flake"], r["trade_by_weight"]["synthetic"]
    lo = min(sy["markets"][m]["from_china"] for m in ("Japan", "South Korea", "India"))
    return (f'On USGS figures, {pct(m24["share"]["China"])} of the natural graphite mined in 2024 came from China, and the IEA puts over 95% of '
            f'battery-grade graphite there. By weight, China sold {pct(fl["leader_share"])} of the natural flake traded in {r["trade_year"]} and '
            f'{pct(sy["leader_share"])} of the synthetic graphite, up from {pct(sy["china_share_by_year"][str(r["base_year"])])} in {r["base_year"]}; '
            f'Japan, South Korea and India bought {pct(lo)} or more of their synthetic graphite from China.')


def render(inputs, r):
    src = inputs["sources"]
    mine, rev, bt, bgs, trade, fr, study = r["mine"], r["revision"], r["by_type_2022"], r["bgs_2024"], r["trade_by_weight"], r["flake_routes"], r["controls_study"]
    pr, ctl, us, eun, ce = inputs["processing"], inputs["controls"], inputs["united_states"], inputs["european_union"], inputs["china_exports_2024_usgs"]
    last, base = r["trade_year"], r["base_year"]

    def q(text):
        return escape(text, quote=False)

    m24, m25 = mine["2024"], mine["2025"]
    bgs_rows = inputs["mine_production_bgs"]["rows"]
    mine_rows = []
    for c in ("China", "Madagascar", "Tanzania", "Mozambique", "Brazil", "Russia", "India", "Canada"):
        bv = bgs_rows.get(c)
        mine_rows.append(row(c, [f'{m24["rows"][c]:,}', pct(m24["rows"][c] / m24["world"]), f'{m25["rows"][c]:,}', pct(m25["rows"][c] / m25["world"]),
                                 f'{bv:,}' if bv is not None else "—"]))
    mine_rows.append(row("World", [f'{m24["world"]:,}', "100%", f'{m25["world"]:,}', "100%", f'{bgs["total"]:,}']))

    fl, sy, el, no, pp = (trade[k] for k in ("flake", "synthetic", "electrodes", "natural_other", "preparations"))
    stage_rows = "\n".join([
        row("Natural graphite, mine output", ["2024", pct(m24["share"]["China"]), "tonnes, share of the USGS world total", "USGS, 2026 edition"], numeric=False),
        row("Natural graphite, mine output", ["2025", f'{pct(m25["share"]["China"])} (82% in the USGS text)', "tonnes, estimate", "USGS, 2026 edition"], numeric=False),
        row("Crystalline flake, mine output", ["2022", pct(bt["flake"]), "tonnes, share of world flake", "USGS Minerals Yearbook 2022"], numeric=False),
        row("Synthetic graphite, all grades", ["2022", "66%", "production, consultancy estimate", "USGS yearbook, citing Benchmark"], numeric=False),
        row("Synthetic graphite", ["2024", "“nearly all”", "production, no figure", "IEA, 2025"], numeric=False),
        row("Spherical purified graphite", ["2022", "“nearly 100%”", "production, consultancy estimate", "USGS yearbook, citing Benchmark"], numeric=False),
        row("Battery-grade graphite (spherical and synthetic)", ["2024", "over 95%", "production, by location and by ownership", "IEA, 2025"], numeric=False),
        row("Anode active material for electric-car batteries", ["2025", "more than 90%", "production", "IEA, 2026"], numeric=False),
        row("Exports, natural graphite in powder or flakes (250410)", [str(last), pct(fl["leader_share"]), "customs net weight", "CEPII BACI"], numeric=False),
        row("Exports, artificial graphite (380110)", [str(last), pct(sy["leader_share"]), "customs net weight", "CEPII BACI"], numeric=False),
    ])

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
    china_rows = [row(f'{trade[k]["label"]} ({", ".join(trade[k]["codes"])})', [pct(trade[k]["china_share_by_year"][str(y)]) for y in r["years"]])
                  for k in ("flake", "synthetic", "preparations", "electrodes")]
    item_rows = "\n".join(f'<tr><td lang="zh">{escape(z)}</td><td>{escape(e)}</td></tr>' for z, e in (
        (ctl["no39"]["item1_quote"], ctl["no39"]["item1_en"]), (ctl["no39"]["item2_quote"], ctl["no39"]["item2_en"])))
    no58_rows = "\n".join(f'<tr><td lang="zh">{escape(it["zh"])}</td><td>{escape(it["en"])}</td></tr>' for it in ctl["no58"]["items"])

    tr = load(TRADE)
    tyear = tr["years"][-1]
    noisy = r["natural_other_tonnes"]
    fmt = {"t21": f'{noisy["2021"]:,.0f}', "t22": f'{noisy["2022"]:,.0f}'}
    trade_rows = []
    for code, info in tr["codes"].items():
        item = tr["years_data"][str(tyear)][code]
        top = next(iter(item["exporters"]), None)
        lead = f'{top["name"]} · {top["share"]:.0%}' if top else "not available"
        cells = (f'{info["title"]} ({code})', f'USD {item["world_usd"] / 1e6:,.0f} million', lead, inputs["trade_boundaries"][code].format(**fmt))
        trade_rows.append(f'<tr data-trade-code="{escape(code)}">' + "".join(f"<td>{escape(c)}</td>" for c in cells) + "</tr>")

    ust = us["import_sources_2021_2024"]
    values = {
        "title": escape(TITLE), "deck": escape(deck(r)), "date": inputs["version"], "trade_year": last, "base_year": base,
        "mine_rows": "\n".join(mine_rows), "stage_rows": stage_rows, "exposure_rows": "\n".join(exposure_rows), "china_rows": "\n".join(china_rows),
        "item_rows": item_rows, "no58_rows": no58_rows, "chart_china": chart_china(trade),
        "cn24": pct(m24["share"]["China"]), "cn25": pct(m25["share"]["China"]), "cn25_rows": pct(m25["china_share_of_row_sum"]),
        "cn24_t": f'{m24["rows"]["China"] / 1e6:.2f}', "w24_t": f'{m24["world"] / 1e6:.2f}', "cn25_t": f'{m25["rows"]["China"] / 1e6:.1f}',
        "w25_t": f'{m25["world"] / 1e6:.1f}', "w25_rows": f'{m25["row_sum"] / 1e6:.2f}',
        "mg24": pct(m24["share"]["Madagascar"]), "mg25": pct(m25["share"]["Madagascar"]), "tz25": pct(m25["share"]["Tanzania"]),
        "tz24_t": f'{m24["rows"]["Tanzania"]:,}', "tz25_t": f'{m25["rows"]["Tanzania"]:,}',
        "q_text82": q(inputs["mine_production"]["china_text_quote"]), "q_flake": q(inputs["mine_production"]["flake_quote"]), "q_mozambique": q(inputs["mine_production"]["mozambique_quote"]),
        "q_rev": q(inputs["mine_production"]["revision_quote"]), "q_text78": q(inputs["mine_production_mcs2025"]["china_text_quote"]),
        "q_type": q(inputs["mine_production_mcs2025"]["china_type_quote"]),
        "rev_mz_old": f'{rev["Mozambique"][0]:,}', "rev_mz_new": f'{rev["Mozambique"][1]:,}', "rev_w_old": f'{rev["World"][0] / 1e6:.2f}',
        "rev_w_new": f'{rev["World"][1] / 1e6:.2f}', "rev_cn_old": pct(rev["china_share_2024"][0]), "rev_br_old": f'{rev["Brazil"][0]:,}', "rev_br_new": f'{rev["Brazil"][1]:,}',
        "flake22": pct(bt["flake"]), "amor22": pct(bt["amorphous"]), "tot22": pct(bt["total"]), "flake_world22": pct(bt["flake_share_of_world"]),
        "bgs_cn": pct(bgs["china"]), "bgs_fr": f'{bgs["france_t"]:,}', "bgs_in": f'{bgs["india_t"]:,}', "in24_t": f'{m24["rows"]["India"]:,}',
        "bgs_total": f'{bgs["total"] / 1e6:.2f}',
        "q_spg_def": q(pr["spg_definition_quote"]), "q_spg22": q(pr["spg_china_2022_quote"]), "q_syn22": q(pr["synthetic_china_2022_quote"]),
        "q_coat": q(pr["coating_quote"]), "q_outside": q(pr["outside_china_2022_quote"]), "q_electrode": q(pr["electrode_quote"]),
        "q_enduse": q(pr["world_end_use_2022_quote"]), "spg_x22": f'{pr["china_exports_2022_t"]["spg"]:,}', "anode_x22": f'{pr["china_exports_2022_t"]["synthetic_anode_material"]:,}',
        "q_iea95": q(pr["iea_battery_grade_quote"]), "q_iea_sph": q(pr["iea_spherodisation_quote"]), "q_iea_synctl": q(pr["iea_synthetic_control_quote"]),
        "q_iea_syn": q(pr["iea_synthetic_total_quote"]), "q_iea_synanode": q(pr["iea_synthetic_anode_quote"]), "q_iea_natanode": q(pr["iea_natural_anode_quote"]),
        "q_iea_sph24": q(pr["iea_spherical_2024_quote"]), "q_iea_flake": q(pr["iea_flake_quote"]), "q_iea_cons": q(pr["iea_consumption_quote"]),
        "q_aam": q(pr["iea_aam_2025_quote"]), "q_spg25": q(pr["usgs_spg_2025_quote"]), "q_spg_rec": q(pr["usgs_spg_recipients_quote"]),
        "q_indonesia": q(pr["usgs_indonesia_quote"]), "q_elsewhere": q(pr["usgs_elsewhere_quote"]), "q_us_spg": q(pr["usgs_us_spg_quote"]),
        "q_subst": q(pr["usgs_substitute_quote"]),
        "q_ce_flake": q(ce["flake_quote"]), "q_ce_early": q(ce["early_quote"]), "q_ce_lic": q(ce["licensing_quote"]), "q_ce_sph": q(ce["spherical_quote"]),
        "fl_t": f'{fl["world_tonnes"]:,}', "fl_cn": pct(fl["leader_share"]), "fl_mz": pct(dict(fl["top_exporters"])["Mozambique"]),
        "fl_mg": pct(dict(fl["top_exporters"])["Madagascar"]), "fl_cn_base": pct(fl["china_share_by_year"][str(base)]),
        "fl_kr": share(fl["markets"]["South Korea"]["from_china"]), "fl_jp": pct(fl["markets"]["Japan"]["from_china"]),
        "fl_us": pct(fl["markets"]["United States"]["from_china"]), "fl_eu": pct(fl["markets"]["European Union"]["from_china"]),
        "fl_in": pct(fl["markets"]["India"]["from_china"]), "fl_in_mg": pct(fl["markets"]["India"]["suppliers"]["Madagascar"]),
        "fl_in_mz": pct(fl["markets"]["India"]["suppliers"]["Mozambique"]), "fl_eu_mz": pct(fl["markets"]["European Union"]["suppliers"]["Mozambique"]),
        "fl_eu_mg": pct(fl["markets"]["European Union"]["suppliers"]["Madagascar"]), "fl_us_ca": pct(fl["markets"]["United States"]["suppliers"]["Canada"]),
        "fl_cn_imp_share": pct(fl["markets"]["China"]["tonnes"] / fl["world_tonnes"]),
        "uae23": pct(fr["uae_2023"]),
        "sy_t": f'{sy["world_tonnes"]:,}', "sy_cn": pct(sy["leader_share"]), "sy_cn_base": pct(sy["china_share_by_year"][str(base)]),
        "sy_cn_22": pct(sy["china_share_by_year"]["2022"]), "sy_cn_23": pct(sy["china_share_by_year"]["2023"]),
        "sy_jp": pct(sy["markets"]["Japan"]["from_china"]), "sy_kr": pct(sy["markets"]["South Korea"]["from_china"]), "sy_in": pct(sy["markets"]["India"]["from_china"]),
        "sy_us": pct(sy["markets"]["United States"]["from_china"]), "sy_eu": pct(sy["markets"]["European Union"]["from_china"]),
        "sy_2": f'{sy["top_exporters"][1][0]} ({pct(sy["top_exporters"][1][1])})', "sy_3": f'{sy["top_exporters"][2][0]} ({pct(sy["top_exporters"][2][1])})',
        "sy_cn_x_base": f'{r["china_synthetic_exports_t"][0]:,}', "sy_cn_x": f'{r["china_synthetic_exports_t"][1]:,}',
        "sy_dest": ", ".join(f"{n} {pct(s)}" for n, s in r["china_synthetic_destinations"]),
        "el_t": f'{el["world_tonnes"]:,}', "el_cn": pct(el["leader_share"]), "el_nl": pct(dict(el["top_exporters"])["Netherlands"]),
        "el_is": pct(dict(el["top_importers"])["Iceland"]), "el_us_in": pct(el["markets"]["United States"]["suppliers"]["India"]),
        "pp_cn": pct(pp["leader_share"]), "pp_jp": pct(pp["markets"]["Japan"]["from_china"]),
        "no_t": f'{no["world_tonnes"]:,}', "no_t21": f'{noisy["2021"]:,.0f}', "no_t22": f'{noisy["2022"]:,.0f}', "no_cn": pct(no["leader_share"]),
        "no_tz": pct(dict(no["top_exporters"])["Tanzania"]), "no_cn_tz": pct(no["markets"]["China"]["suppliers"]["Tanzania"]),
        "mz_cn_base": pct(fr["mozambique_to_china"][0]), "mz_cn": pct(fr["mozambique_to_china"][1]), "mz_t_base": f'{fr["mozambique_t"][0]:,}', "mz_t": f'{fr["mozambique_t"][1]:,}',
        "mg_cn_base": pct(fr["madagascar_to_china"][0]), "mg_cn": pct(fr["madagascar_to_china"][1]),
        "mz_top": ", ".join(f"{n} {pct(s)}" for n, s in fr["mozambique_top"]),
        "cn_imp_base": f'{fr["china_imports_t"][0]:,}', "cn_imp": f'{fr["china_imports_t"][1]:,}',
        "cn_sup": ", ".join(f"{n} {pct(s)}" for n, s in fr["china_suppliers"]),
        "cn_exp_base": f'{fr["china_exports_t"][0]:,}', "cn_exp": f'{fr["china_exports_t"][1]:,}',
        "cn_dest": ", ".join(f"{n} {pct(s)}" for n, s in fr["china_destinations"]),
        "q39_pre": q(ctl["no39"]["preamble_quote"]), "q39_pre_en": q(ctl["no39"]["preamble_en"]), "q39_c2": q(ctl["no39"]["clause2_quote"]),
        "q39_c2_en": q(ctl["no39"]["clause2_en"]), "q39_force": q(ctl["no39"]["in_force_quote"]), "q39_force_en": q(ctl["no39"]["in_force_en"]),
        "q46": q(ctl["no46"]["clause2_graphite_quote"]), "q46_en": q(ctl["no46"]["clause2_graphite_en"]),
        "q72": q(ctl["no72"]["quote"]), "q72_en": q(ctl["no72"]["en"]), "q59": q(ctl["no59"]["quote"]), "q59_en": q(ctl["no59"]["en"]),
        "q58_force": q(ctl["no58"]["in_force_quote"]), "q58_force_en": q(ctl["no58"]["in_force_en"]),
        "q70": q(ctl["no70"]["quote"]), "q70_en": q(ctl["no70"]["en"]), "q2658": q(ctl["no2658"]["quote"]), "q2658_en": q(ctl["no2658"]["en"]),
        "q_permits": q(ctl["iea_permits_quote"]),
        "ec_pre": f'{study["china_t_month"][0]:,.0f}', "ec_post": f'{study["china_t_month"][1]:,.0f}', "ec_share": pct(study["china_share_eu_imports_pre"]),
        "ec_bgs": pct(study["china_share_bgs"]), "ec_wmd": pct(study["china_share_wmd"]), "ec_uv": f'{study["unit_value_multiple"]:.2f}',
        "ec_oth_pre": f'{study["others_t_month"][0]:,.0f}', "ec_oth_post": f'{study["others_t_month"][1]:,.0f}',
        "us_imp24": f'{us["imports_t"]["2024"]:,}', "us_imp25": f'{us["imports_t"]["2025"]:,}', "us_ac25": f'{us["apparent_consumption_t"]["2025"]:,}',
        "us_flake": pct(us["import_mix_2025"]["flake and high-purity"], 1), "us_amor": pct(us["import_mix_2025"]["amorphous"], 1),
        "us_src": ", ".join(f"{c} {pct(v)}" for c, v in ust.items() if c != "Other"), "us_other": pct(ust["Other"]),
        "q_us_anode": q(us["anode_imports_quote"]), "q_us_anode_src": q(us["anode_sources_quote"]), "q_duties": q(us["duties_quote"]),
        "q_tariff": q(us["tariff_quote"]), "q_us_use": q(us["end_use_2022_quote"]), "q_us_syn": q(us["synthetic_use_2022_quote"]),
        "q_hp": q(us["high_purity_quote"]), "us_syn22": f'{us["synthetic_production_2022_t"]:,}', "us_synimp22": f'{us["synthetic_imports_2022_t"]:,}',
        "us_el22": f'{us["electrode_imports_2022_t"]:,}', "us_el_src": ", ".join(f"{c} {pct(v)}" for c, v in us["electrode_sources_2022"].items()),
        "eu_gl": ", ".join(f"{c} {pct(v)}" for c, v in eun["global_supply"].items()), "eu_src": ", ".join(f"{c} {pct(v)}" for c, v in eun["eu_sourcing"].items()),
        "eu_ir": pct(eun["import_reliance"]), "eu_eol": pct(eun["eol_rir"]),
        "trade_rows": "\n".join(trade_rows), "value_year": tyear,
        "references": "\n".join(f'    <li><a href="{escape(s["url"], quote=True)}">{escape(s["title"])}</a> · {escape(s["vintage"])}</li>' for s in src.values()),
    }
    labels = {"mcs2026": "USGS, graphite, 2026 edition", "mcs2025": "USGS, graphite, 2025 edition", "myb2022": "USGS Minerals Yearbook 2022, graphite",
              "bgs": "British Geological Survey", "iea_gcmo2025": "IEA, Global Critical Minerals Outlook 2025", "iea_gevo2026": "IEA, Global EV Outlook 2026",
              "ec2023": "European Commission, 2023", "mofcom39": "Announcement 2023 No. 39", "mofcom46": "Announcement 2024 No. 46",
              "mofcom72": "Announcement 2025 No. 72", "mofcom59": "Announcement 2026 No. 59", "mofcom58": "Announcement 2025 No. 58",
              "mofcom70": "Announcement 2025 No. 70", "mofcom2658": "Announcement 2026 No. 58", "wco_ch25": "WCO, HS 2017, Chapter 25",
              "wco_ch38": "WCO, HS 2017, Chapter 38", "wco_ch85": "WCO, HS 2017, Chapter 85", "baci": "CEPII BACI V202601"}
    values.update({"s_" + k: link(src, k, v) for k, v in labels.items()})
    return Template(TEMPLATE.read_text(encoding="utf-8")).substitute(values)


def build():
    inputs = load(INPUTS)
    results = evaluate(inputs)
    m24, sy, fl = results["mine"]["2024"], results["trade_by_weight"]["synthetic"], results["trade_by_weight"]["flake"]
    data = {
        "title": "Graphite chain", "h1": TITLE, "deck": deck(results), "published": True, "version": inputs["version"],
        "chokepoint": {
            "product": "Battery anode", "stage": "Spherical and synthetic anode material", "mechanism": "capability",
            "physics": ("Anode material is made by rounding, purifying and coating natural flake, or by graphitising petroleum coke into synthetic graphite. "
                        "The IEA names spherodisation as the most concentrated step and puts over 95% of battery-grade graphite in China"),
            "holder": "China",
            "share": (f'over 95% of battery-grade graphite (2024, IEA); {pct(m24["share"]["China"])} of natural graphite mine output (2024, USGS); '
                      f'{pct(sy["leader_share"])} of artificial-graphite and {pct(fl["leader_share"])} of natural-flake exports by weight ({results["trade_year"]}, BACI)'),
            "control": "Export licences from 1 Dec 2023 (natural flake, spherical graphite, high-grade synthetic); anode-material controls of Oct 2025 suspended to 10 Jan 2027",
            # "estimate" until the source ledger carries the quoted rows; the basis note gives them
            "conf": "estimate",
        },
        "sources": inputs["sources"],
        "inputs": {k: inputs[k] for k in inputs if k not in ("sources", "version", "note")},
        "results": results,
    }
    OUT.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
    ARTICLE.write_text(render(inputs, results), encoding="utf-8", newline="\n")
    print("wrote graphite_chain.json and graphite-chain.html: China %s of natural graphite mined (2024), %s of flake and %s of synthetic exports (%d)"
          % (pct(m24["share"]["China"]), pct(fl["leader_share"]), pct(sy["leader_share"]), results["trade_year"]))


if __name__ == "__main__":
    build()
