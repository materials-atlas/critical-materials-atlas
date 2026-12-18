"""Build the static fluorine study and its evidence JSON.

Inputs: evidence_inputs.json (source tables and quotations transcribed and checked 29 Nov 2026), article.html.in,
out/fluorine_exposure.json (trade by weight and each market's suppliers, written by extract_exposure.py),
out/fluorine_trade.json (trade by value, written earlier by the shared extractor) and, read only, the atlas's
mine-share store ../out/mined_shares.json for one consistency check. No network access. Run from the repository root:
    python fluorine-chain/record_fluorine.py
"""
from __future__ import annotations

from html import escape, unescape
import json
from pathlib import Path
import re
from string import Template

import europe_layer

HERE = Path(__file__).resolve().parent
INPUTS = HERE / "evidence_inputs.json"
TEMPLATE = HERE / "article.html.in"
EXPOSURE = HERE / "out" / "fluorine_exposure.json"
TRADE = HERE / "out" / "fluorine_trade.json"
MINED = HERE.parent / "out" / "mined_shares.json"
OUT = HERE / "out" / "fluorine_chain.json"
ARTICLE = HERE / "fluorine-chain.html"

TITLE = "The EU buys its fluorspar mainly from Mexico and South Africa, but 85% of the fluorine salts it imported in 2025, the battery salt among them, came from China"
PRODUCTS = ("acidspar", "metspar", "hf", "complex_salts", "ptfe", "fluoropolymers")
MARKETS = ("United States", "European Union", "Japan", "South Korea", "India", "China")
EU_MEMBERS = ("Austria", "Belgium", "Bulgaria", "Croatia", "Cyprus", "Czechia", "Denmark", "Estonia", "Finland", "France", "Germany", "Greece",
              "Hungary", "Ireland", "Italy", "Latvia", "Lithuania", "Luxembourg", "Malta", "Netherlands", "Poland", "Portugal", "Romania",
              "Slovakia", "Slovenia", "Spain", "Sweden")
COUNTRIES = ("China", "Mexico", "Mongolia", "South Africa", "Vietnam", "Spain", "Thailand", "Iran", "Pakistan", "Brazil", "Germany", "Italy",
             "Japan", "South Korea", "Korea", "India", "United States", "Canada", "Zambia", "Kenya", "Russia", "Tajikistan", "Taiwan", "Belgium")
SMALL = 500         # a market buying fewer tonnes than this gets no share in the table
NAVY, TEAL, GREY, INK, RULE = "#15323a", "#0e7c74", "#aab5ba", "#1a1f24", "#e6e9e8"
FONT = "font-family:Inter,system-ui,Segoe UI,Arial,sans-serif"


def load(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def pct(x, places=0):
    return f"{100 * x:.{places}f}%"


def share(x):
    """A market share for the page: a share that rounds to 100% but is not all is printed as over 99%."""
    return "over 99%" if 0.995 <= x < 1 else pct(x)


def kt(x):
    return f"{x:,}"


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
            raise SystemExit(f"fluorspar {year}: the USGS country rows do not add to the published world total")
        ranked = sorted((k for k in rows if k != "Other countries"), key=rows.get, reverse=True)
        out[year] = {"world": world, "row_sum": total, "rows": rows, "ranked": ranked,
                     "share": {c: rows[c] / world for c in ranked}, "china_share_of_row_sum": rows["China"] / total}
    return out


def evaluate(inputs):
    # production, USGS 2026 and 2025 editions (world totals are rounded, hence the tolerance)
    mine = mine_table(inputs["mine_production"], 0.03)
    old = mine_table(inputs["mine_production_mcs2025"], 0.03)
    revision = {k: [inputs["mine_production_mcs2025"]["rows"][k][1], inputs["mine_production"]["rows"][k][0]]
                for k in ("China", "Mexico", "Mongolia", "South Africa")}
    revision["World"] = [inputs["mine_production_mcs2025"]["world"][1], inputs["mine_production"]["world"][0]]
    revision["china_share_2024"] = [old["2024"]["share"]["China"], mine["2024"]["share"]["China"]]

    t8 = inputs["yearbook_table8"]
    for i, y in enumerate(t8["years"]):
        g = sum(t8["by_grade_world"][k][i] for k in t8["by_grade_world"])
        if abs(g / t8["world"][i] - 1) > 0.01:
            raise SystemExit(f"fluorspar {y}: the yearbook grade totals do not add to the world total")
    yearbook = {y: t8["china"][i] / t8["world"][i] for i, y in enumerate(t8["years"])}
    unspecified_2022 = t8["by_grade_world"]["other_unspecified"][-1] / t8["world"][-1]
    grades = {c: v["acid"] / v["total"] for c, v in t8["by_grade_2022"].items()}

    # China's share by year, each year from the latest USGS edition read that covers it
    history = [(y, yearbook[y], "Minerals Yearbook 2022") for y in t8["years"]]
    history.append(("2023", old["2023"]["share"]["China"], "Mineral Commodity Summaries 2025"))
    history += [(y, mine[y]["share"]["China"], "Mineral Commodity Summaries 2026") for y in ("2024", "2025")]

    cn_t = [t8["china"][3], t8["china"][4], old["2023"]["rows"]["China"] * 1000, mine["2024"]["rows"]["China"] * 1000, mine["2025"]["rows"]["China"] * 1000]
    china_t_2021_2025 = (min(cn_t), max(cn_t))
    bgs = inputs["bgs_production"]
    bgs_share = {y: r["China"] / r["sum"] for y, r in bgs["rows"].items()}
    bgs_all = {y: r["China"] / r["sum"] for y, r in bgs["all_types"].items()}

    res = inputs["reserves"]
    reserves = {"china": res["rows"]["China"] / res["world"], "mexico": res["rows"]["Mexico"] / res["world"],
                "china_2025ed": res["china_mcs2025"] / res["world_mcs2025"]}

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
                      "by_value": [(t["name"], t["share"]) for t in now["world"]["exporters_by_value"]],
                      "china_share_by_year": {y: next((t["share"] for t in ex["by_year"][y][key]["world"]["top"] if t["name"] == "China"), 0.0) for y in years},
                      "china_import_share_by_year": {y: next((t["share"] for t in ex["by_year"][y][key]["world"]["importers"] if t["name"] == "China"), 0.0) for y in years},
                      "china_exports_t": {y: ex["by_year"][y][key]["china_exports"]["tonnes"] for y in years},
                      "china_imports_t": {y: ex["by_year"][y][key]["china_imports"]["tonnes"] for y in years},
                      "china_suppliers": [(t["name"], t["share"]) for t in now["china_imports"]["top"][:3]],
                      "china_destinations": [(t["name"], t["share"]) for t in now["china_exports"]["top"][:4]],
                      "markets": markets}
    acid, met, hf, cs, ptfe, fp = (trade[k] for k in PRODUCTS)
    spar_imp = {y: acid["china_imports_t"][y] + met["china_imports_t"][y] for y in years}
    spar_exp = {y: acid["china_exports_t"][y] + met["china_exports_t"][y] for y in years}
    dest = {k: ex["by_year"][last][k]["destinations"] for k in ("acidspar", "metspar")}
    spar = {"imports_t": spar_imp, "exports_t": spar_exp,
            # a division of two numbers on different bases: customs weight against USGS output of mixed grades
            "imports_over_output_2024": spar_imp[last] / inputs["mine_production"]["rows"]["China"][0] / 1000 if last == "2024" else None,
            "mongolia_met_t": dest["metspar"]["Mongolia"]["tonnes"], "mongolia_met_to_china": dest["metspar"]["Mongolia"]["share_to_china"],
            "mongolia_acid_t": dest["acidspar"]["Mongolia"]["tonnes"],
            "mexico_acid_t": dest["acidspar"]["Mexico"]["tonnes"], "mexico_acid_top": [(t["name"], t["share"]) for t in dest["acidspar"]["Mexico"]["top"]],
            "safrica_acid_top": [(t["name"], t["share"]) for t in dest["acidspar"]["South Africa"]["top"]]}

    tr = load(TRADE)
    value = {code: tr["years_data"][str(tr["years"][-1])][code] for code in tr["codes"]}

    us, fsa, eu = inputs["united_states"], inputs["fsa"], inputs["european_union"]
    fsa_ratio = fsa["us_fsa_equivalent_2025_t"] / (us["apparent_consumption"][-1] * 1000)

    store = {x["c"]: x["v"] for x in load(MINED)["materials"]["fluorspar"]["mined"]}
    m24, m25 = mine["2024"], mine["2025"]
    checks = [
        (m24["ranked"][0] == "China" and round(100 * m24["share"]["China"]) == 58, "China's 2024 share in the 2026 USGS table is no longer 58%"),
        (round(100 * m24["share"]["China"]) == store.get("CN"), "China's 2024 share differs from out/mined_shares.json (same source and year)"),
        (round(100 * m25["share"]["China"]) == 60 and round(100 * m25["china_share_of_row_sum"]) == 59, "the 2025 shares (60% of the rounded total, 59% of the rows) have changed"),
        (m24["ranked"][1:3] == ["Mexico", "Mongolia"] and m25["rows"]["Mexico"] == m25["rows"]["Mongolia"], "Mexico and Mongolia no longer follow China in 2024, or no longer tie in 2025"),
        (round(100 * old["2024"]["share"]["China"]) == 62 and revision["World"] == [9500, 10300], "the 2025 edition's figures for 2024, or the revision, have changed"),
        (round(100 * yearbook["2022"]) == 70 and max(yearbook, key=yearbook.get) == "2022" and round(100 * old["2023"]["share"]["China"]) == 63,
         "the yearbook share for 2022 (70%) is no longer the highest, or 2023 is no longer 63%"),
        (china_t_2021_2025 == (5900000, 6100000) and mine["2024"]["rows"]["Mexico"] * 1000 > 1.4 * t8["by_grade_2022"]["Mexico"]["total"]
         and mine["2024"]["rows"]["Mongolia"] * 1000 > 3 * t8["by_grade_2022"]["Mongolia"]["total"], "China's tonnage, or the rise of Mexico and Mongolia since 2022, no longer reads as stated"),
        (round(100 * (revision["World"][1] / revision["World"][0] - 1)) == 8, "the revision of the 2024 world total is no longer 8%"),
        (round(100 * unspecified_2022) == 75 and grades["Mexico"] > 0.8 and grades["Mongolia"] < 0.1, "the 2022 grade split no longer reads as stated"),
        (round(100 * bgs_all["2000"]) == inputs["previous_page_series"]["China"]["2000"] and round(100 * bgs_all["2010"]) == inputs["previous_page_series"]["China"]["2010"],
         "the previous chart's 2000 and 2010 points are no longer reproduced by counting all BGS statistic types"),
        (inputs["mine_production"]["rows"]["Mongolia"][0] * 1000 - bgs["rows"]["2024"]["Mongolia"] > 0.5 * (mine["2024"]["world"] * 1000 - bgs["rows"]["2024"]["sum"]),
         "Mongolia is no longer the main difference between the BGS and USGS totals for 2024"),
        (round(100 * bgs_share["2000"]) == 53 and round(100 * bgs_share["2010"]) == 67 and round(100 * bgs_share["2024"]) == 65, "the BGS production-only shares have changed"),
        (round(100 * reserves["china"]) == 33 and reserves["china"] > reserves["mexico"], "China no longer holds a third of USGS reserves, ahead of Mexico"),
        (acid["leader"] == "Mexico" and round(100 * acid["china_share_by_year"][last]) == 7 and acid["top_exporters"][1][0] == "South Africa"
         and acid["china_share_by_year"]["2019"] > 2 * acid["china_share_by_year"][last], "China's 7% of acid-grade exports, or the fall from 2019, has changed"),
        (met["leader"] == "Mongolia" and round(100 * met["china_share_by_year"][last]) == 8 and round(100 * met["china_import_share_by_year"][last]) == 64
         and spar["mongolia_met_to_china"] > 0.95, "the metallurgical-grade reading (Mongolia leads, China buys 64%) has changed"),
        (spar_imp[last] > 5 * spar_exp[last] and spar_imp[last] > spar_imp["2019"] and spar_imp[last] > spar_imp["2023"] > spar_imp["2022"],
         "China's fluorspar imports no longer exceed its exports fivefold, or no longer rise from 2022"),
        (hf["leader"] == "China" and round(100 * hf["leader_share"]) == 55 and hf["china_share_by_year"][base] < hf["leader_share"],
         "China's 55% of hydrogen fluoride exports, or its rise since 2017, has changed"),
        (hf["markets"]["Japan"]["from_china"] > 0.95 and hf["markets"]["South Korea"]["from_china"] > 0.75 and hf["markets"]["United States"]["largest_supplier"] == "Mexico"
         and hf["markets"]["United States"]["from_china"] < 0.05 and hf["markets"]["European Union"]["tonnes"] < 5000, "the hydrogen fluoride shares by market have left the range described"),
        (hf["by_value"][0][0] == "China" and hf["by_value"][0][1] < hf["leader_share"], "China's share of HF exports by value is no longer below its share by weight"),
        (cs["leader"] == "China" and round(100 * cs["leader_share"]) == 61 and cs["china_share_by_year"][base] < 0.45
         and all(cs["markets"][m]["from_china"] > 0.7 for m in ("United States", "European Union", "Japan", "South Korea")),
         "China's share of code 282690, or the four markets buying over 70% from China, has changed"),
        (ptfe["leader"] == "China" and fp["leader"] == "China" and fp["by_value"][0][0] == "Japan", "the fluoropolymer leaders by weight and value have changed"),
        (met["top_exporters"][1][0] == "Italy", "Italy is no longer the second exporter of metallurgical-grade fluorspar"),
        (round(100 * fsa_ratio) == 20 and fsa["us_fsa_production_t"]["2020"] < fsa["us_fsa_production_t"]["2018"] < fsa["us_fsa_production_t"]["2025"],
         "the US fluorosilicic acid figures no longer read as stated"),
        (abs(sum(us["import_sources_2021_2024"].values()) - 1) < 0.005 and abs(sum(eu["eu_sourcing"].values()) - 0.98) < 0.005, "the US or EU source shares do not add up as stated"),
        (all(abs(sum(inputs["uses"]["global_consumption_2022"][k] for k in ("hf", "steel_flux", "alf3_cryolite", "other")) - 1) < 0.005 for _ in [0]), "the 2022 consumption shares do not add to 100%"),
    ]
    for ok, message in checks:
        if not ok:
            raise SystemExit("fluorine page text no longer matches the data: " + message)
    return {"trade_year": int(last), "base_year": int(base), "years": [int(y) for y in years], "mine": mine, "mine_mcs2025": old,
            "revision": revision, "yearbook_share": yearbook, "unspecified_grade_2022": unspecified_2022, "acid_share_of_output_2022": grades,
            "history": history, "china_t_2021_2025": china_t_2021_2025, "bgs_production_share": bgs_share, "bgs_all_types_share": bgs_all, "reserves": reserves,
            "trade_by_weight": trade, "china_fluorspar": spar, "us_fsa_over_consumption_2025": fsa_ratio,
            "value_year": tr["years"][-1], "value": value}


def link(sources, key, label=None):
    s = sources[key]
    return f'<a href="{escape(s["url"], quote=True)}">{escape(label or s["title"])}</a>.'


def chart_history(history):
    """China's share of world fluorspar output by year, each year from the latest USGS edition that covers it."""
    left, plot, bar, step = 70, 360, 16, 24
    body, y = [], 6
    for year, v, edition in history:
        w = v * plot
        colour = TEAL if edition.endswith("2026") else NAVY
        body.append(f'<text x="{left - 8}" y="{y + 12}" fill="{INK}" text-anchor="end">{year}</text>'
                    f'<rect x="{left}" y="{y}" width="{w:.1f}" height="{bar}" rx="2" fill="{colour}"><title>{year}: China {pct(v)} of world output ({escape(edition)})</title></rect>'
                    f'<text x="{left + w + 6:.1f}" y="{y + 12}" fill="{INK}">{pct(v)}</text>')
        y += step
    return (f'<svg viewBox="0 0 520 {y + 4}" role="img" aria-label="China\'s share of world fluorspar output by year, USGS" '
            f'style="{FONT};font-size:12.5px"><line x1="{left}" x2="{left}" y1="2" y2="{y}" stroke="{RULE}"/>' + "".join(body) + "</svg>")


def chart_trade(trade, base, last):
    """China's share of world exports by weight, by form, first and last trade year."""
    left, plot, bar, gap, step, head = 210, 260, 12, 2, 34, 26
    body, y = [], 4
    body.append(f'<rect x="{left}" y="{y}" width="10" height="10" fill="{GREY}"/><text x="{left + 14}" y="{y + 9}" fill="{INK}">{base}</text>'
                f'<rect x="{left + 70}" y="{y}" width="10" height="10" fill="{NAVY}"/><text x="{left + 84}" y="{y + 9}" fill="{INK}">{last}</text>')
    y += head
    names = {"acidspar": "Acid-grade fluorspar (252922)", "metspar": "Metallurgical grade (252921)", "hf": "Hydrogen fluoride (281111)",
             "complex_salts": "Complex fluorine salts (282690)", "ptfe": "PTFE (390461)", "fluoropolymers": "Other fluoropolymers (390469)"}
    for key in PRODUCTS:
        body.append(f'<text x="{left - 8}" y="{y + 15}" fill="{INK}" text-anchor="end">{escape(names[key])}</text>')
        for i, (yr, colour) in enumerate(((str(base), GREY), (str(last), NAVY))):
            v = trade[key]["china_share_by_year"][yr]
            w = max(v * plot, 1.0)
            yy = y + i * (bar + gap)
            body.append(f'<rect x="{left}" y="{yy}" width="{w:.1f}" height="{bar}" rx="2" fill="{colour}"><title>{escape(names[key])}, {yr}: China {pct(v)} of world exports by weight</title></rect>'
                        f'<text x="{left + w + 6:.1f}" y="{yy + 10}" fill="{INK}">{pct(v)}</text>')
        y += step
    return (f'<svg viewBox="0 0 520 {y + 4}" role="img" aria-label="China\'s share of world exports by weight, by form of fluorine product" '
            f'style="{FONT};font-size:12.5px"><line x1="{left}" x2="{left}" y1="{head}" y2="{y}" stroke="{RULE}"/>' + "".join(body) + "</svg>")


def deck(r):
    m24, t = r["mine"]["2024"], r["trade_by_weight"]
    acid, hf = t["acidspar"], t["hf"]
    return (f'On USGS estimates China produced {pct(m24["share"]["China"])} of world fluorspar output in 2024, but it imported more fluorspar than it exported, '
            f'and in {r["trade_year"]} it sold {pct(acid["china_share_by_year"][str(r["trade_year"])])} of world exports of the acid grade (252922) by weight. '
            f'Its trade share is higher one step on: in {r["trade_year"]} it sold {pct(hf["leader_share"])} of world exports of hydrogen fluoride (281111) by weight, '
            f'and supplied {share(hf["markets"]["Japan"]["from_china"])} of Japan\'s imports. Mexico supplied most of the fluorspar and hydrogen fluoride the United States imported.')


def render(inputs, r):
    src = inputs["sources"]
    mine, old, rev, trade, spar = r["mine"], r["mine_mcs2025"], r["revision"], r["trade_by_weight"], r["china_fluorspar"]
    us, fsa, eu, uses, t8 = inputs["united_states"], inputs["fsa"], inputs["european_union"], inputs["uses"], inputs["yearbook_table8"]
    mp, m25ed, res, bgs = inputs["mine_production"], inputs["mine_production_mcs2025"], inputs["reserves"], inputs["bgs_production"]
    last, base = r["trade_year"], r["base_year"]
    L, B = str(last), str(base)

    def q(text):
        return escape(text, quote=False)

    m24, m25 = mine["2024"], mine["2025"]
    bgs24 = bgs["rows"]["2024"]
    mine_rows = []
    for c in ("China", "Mexico", "Mongolia", "South Africa", "Vietnam", "Spain", "Thailand", "Iran"):
        mine_rows.append(row(c, [kt(m24["rows"][c]), pct(m24["rows"][c] / m24["world"]), kt(m25["rows"][c]), pct(m25["rows"][c] / m25["world"]),
                                 kt(m25ed["rows"][c][1]) if c in m25ed["rows"] else "—"]))
    mine_rows.append(row("Other countries", [kt(m24["rows"]["Other countries"]), pct(m24["rows"]["Other countries"] / m24["world"]),
                                             kt(m25["rows"]["Other countries"]), pct(m25["rows"]["Other countries"] / m25["world"]), kt(m25ed["rows"]["Other countries"][1])]))
    mine_rows.append(row("World (rounded)", [kt(m24["world"]), "100%", kt(m25["world"]), "100%", kt(m25ed["world"][1])]))

    acid, met, hf, cs, ptfe, fp = (trade[k] for k in PRODUCTS)
    stage_rows = "\n".join([
        row("Fluorspar output, all grades", ["2024", pct(m24["share"]["China"]), "tonnes, share of the USGS world total", "USGS, 2026 edition"], numeric=False),
        row("Fluorspar output, all grades", ["2025", f'{pct(m25["share"]["China"])} ({pct(m25["china_share_of_row_sum"])} of the rows)', "tonnes, estimate", "USGS, 2026 edition"], numeric=False),
        row("Fluorspar output, all grades", ["2022", pct(r["yearbook_share"]["2022"]), "tonnes, share of the world total", "USGS Minerals Yearbook 2022"], numeric=False),
        row("Fluorspar output, all grades", ["2016 to 2020", "56%", "average, share of global supply", "European Commission, 2023"], numeric=False),
        row("Acid-grade fluorspar output", ["2022", "not reported", "China gives no split by grade", "USGS Minerals Yearbook 2022"], numeric=False),
        row("Hydrogen fluoride production", ["2021", "“second only to China” (US capacity)", "capacity ranking, no share", "USGS Minerals Yearbook 2021"], numeric=False),
        row("Exports, acid-grade fluorspar (252922)", [L, pct(acid["china_share_by_year"][L]), "customs net weight", "CEPII BACI"], numeric=False),
        row("Exports, metallurgical-grade fluorspar (252921)", [L, pct(met["china_share_by_year"][L]), "customs net weight", "CEPII BACI"], numeric=False),
        row("Imports, metallurgical-grade fluorspar (252921)", [L, pct(met["china_import_share_by_year"][L]), "customs net weight, share of world imports", "CEPII BACI"], numeric=False),
        row("Exports, hydrogen fluoride (281111)", [L, pct(hf["leader_share"]), "customs net weight", "CEPII BACI"], numeric=False),
        row("Exports, other complex fluorine salts, including LiPF6 (282690)", [L, pct(cs["leader_share"]), "customs net weight", "CEPII BACI"], numeric=False),
        row("Exports, fluoropolymers other than PTFE (390469)", [L, pct(fp["china_share_by_year"][L]), "customs net weight", "CEPII BACI"], numeric=False),
    ])

    hist_rows = "\n".join(row(y, [pct(v), e]) for y, v, e in r["history"])

    def cell(t, market):
        m = t["markets"][market]
        if m["from_world_leader"] is None:
            return "own exporter"
        if m["tonnes"] < SMALL:
            return f"under {SMALL} t"
        text = share(m["from_world_leader"])
        if m["largest_supplier"] != t["leader"]:
            text += f' ({m["largest_supplier"]} {share(m["largest_supplier_share"])})'
        return text

    exposure_rows = [row(f'{trade[k]["label"]} ({", ".join(trade[k]["codes"])})', [kt(trade[k]["world_tonnes"]), f'{trade[k]["leader"]} {pct(trade[k]["leader_share"])}']
                         + [cell(trade[k], m) for m in MARKETS]) for k in PRODUCTS]
    china_rows = [row(f'{trade[k]["label"]} ({", ".join(trade[k]["codes"])})', [pct(trade[k]["china_share_by_year"][str(y)]) for y in r["years"]]) for k in PRODUCTS]
    cn_spar_rows = "\n".join(row(str(y), [kt(spar["imports_t"][str(y)]), kt(spar["exports_t"][str(y)]),
                                          pct(met["china_import_share_by_year"][str(y)])]) for y in r["years"])

    tr = load(TRADE)
    tyear = tr["years"][-1]
    trade_rows = []
    for code, info in tr["codes"].items():
        item = tr["years_data"][str(tyear)][code]
        top = next(iter(item["exporters"]), None)
        lead = f'{top["name"]} · {top["share"]:.0%}' if top else "not available"
        cells = (f'{inputs["hs_codes"][code]} ({code})', f'USD {item["world_usd"] / 1e6:,.0f} million', lead, inputs["trade_boundaries"][code])
        trade_rows.append(f'<tr data-trade-code="{escape(code)}">' + "".join(f"<td>{escape(c)}</td>" for c in cells) + "</tr>")

    g = uses["global_consumption_2022"]
    ust = us["import_sources_2021_2024"]
    mx_top = dict(spar["mexico_acid_top"])
    values = {
        "title": escape(TITLE), "deck": escape(deck(r)), "date": inputs["version"], "trade_year": last, "base_year": base,
        "mine_rows": "\n".join(mine_rows), "stage_rows": stage_rows, "hist_rows": hist_rows, "exposure_rows": "\n".join(exposure_rows),
        "china_rows": "\n".join(china_rows), "cn_spar_rows": cn_spar_rows,
        "chart_history": chart_history(r["history"]), "chart_trade": chart_trade(trade, base, last),
        "cn24": pct(m24["share"]["China"]), "cn25": pct(m25["share"]["China"]), "cn25_rows": pct(m25["china_share_of_row_sum"]),
        "cn24_t": f'{m24["rows"]["China"] / 1000:.1f}', "w24_t": f'{m24["world"] / 1000:.1f}', "w25_t": f'{m25["world"] / 1000:.0f}',
        "w25_rows": f'{m25["row_sum"] / 1000:.3f}', "mx24": pct(m24["share"]["Mexico"]), "mn24": pct(m24["share"]["Mongolia"]),
        "mx24_t": kt(m24["rows"]["Mexico"]), "mn24_t": kt(m24["rows"]["Mongolia"]), "mx25_t": kt(m25["rows"]["Mexico"]),
        "q_world": q(mp["world_quote"]), "q_rev": q(mp["revision_quote"]), "q_cn_supply": q(mp["china_supply_quote"]), "q_cn_imp": q(mp["china_imports_quote"]),
        "q_xinjiang": q(mp["xinjiang_quote"]), "q_canada": q(mp["canada_quote"]), "q_cn_imp24": q(m25ed["china_imports_2024_quote"]),
        "q_tax": q(m25ed["import_tax_quote"]), "q_alf3": q(m25ed["alf3_quote"]),
        "rev_w_old": f'{rev["World"][0] / 1000:.1f}', "rev_w_new": f'{rev["World"][1] / 1000:.1f}', "rev_mx_old": kt(rev["Mexico"][0]), "rev_mx_new": kt(rev["Mexico"][1]),
        "rev_mn_old": kt(rev["Mongolia"][0]), "rev_mn_new": kt(rev["Mongolia"][1]), "rev_cn_old": kt(rev["China"][0]), "rev_cn_new": kt(rev["China"][1]),
        "rev_share_old": pct(rev["china_share_2024"][0]), "cn23": pct(old["2023"]["share"]["China"]),
        "yb22": pct(r["yearbook_share"]["2022"]), "yb18": pct(r["yearbook_share"]["2018"]), "unspec22": pct(r["unspecified_grade_2022"]),
        "acid22_t": f'{t8["by_grade_world"]["acid"][-1] / 1e6:.2f}', "met22_t": f'{t8["by_grade_world"]["metallurgical"][-1] / 1e6:.2f}',
        "w22_t": f'{t8["world"][-1] / 1e6:.2f}', "mx_acid22": pct(r["acid_share_of_output_2022"]["Mexico"]),
        "mn_acid22": pct(r["acid_share_of_output_2022"]["Mongolia"]), "za_acid22": pct(r["acid_share_of_output_2022"]["South Africa"]),
        "mn22_t": kt(t8["by_grade_2022"]["Mongolia"]["total"]),
        "mn22_kt": kt(t8["by_grade_2022"]["Mongolia"]["total"] // 1000), "mx22_t": kt(t8["by_grade_2022"]["Mexico"]["total"] // 1000),
        "cn_min": f'{r["china_t_2021_2025"][0] / 1e6:.1f}', "cn_max": f'{r["china_t_2021_2025"][1] / 1e6:.1f}', "rev_w_pct": pct(rev["World"][1] / rev["World"][0] - 1),
        "q_grade": q(t8["grade_quote"]), "q_metspar": q(t8["metspar_quote"]), "q_fluorine": q(t8["fluorine_quote"]),
        "res_cn": pct(r["reserves"]["china"]), "res_mx": pct(r["reserves"]["mexico"]), "res_cn_t": kt(res["rows"]["China"]), "res_cn_old_t": kt(res["china_mcs2025"]),
        "res_w_t": kt(res["world"]), "q_phos": q(res["phosphate_quote"]), "q_phos_res": q(res["phosphate_reserves_quote"]),
        "bgs00": pct(r["bgs_production_share"]["2000"]), "bgs10": pct(r["bgs_production_share"]["2010"]), "bgs24": pct(r["bgs_production_share"]["2024"]),
        "bgs_all00": pct(r["bgs_all_types_share"]["2000"]), "bgs_all10": pct(r["bgs_all_types_share"]["2010"]),
        "bgs_jp00": kt(bgs["all_types"]["2000"]["japan_imports"]), "bgs_mn24": kt(bgs24["Mongolia"]), "bgs_sum24": f'{bgs24["sum"] / 1e6:.2f}',
        "old24": f'{inputs["previous_page_series"]["China"]["2024"]}%', "old23": f'{inputs["previous_page_series"]["China"]["2023"]}%',
        "fsa_eq25": kt(fsa["us_fsa_equivalent_2025_t"]),
        "acid_t": kt(acid["world_tonnes"]), "acid_mx": pct(acid["leader_share"]), "acid_za": pct(dict(acid["top_exporters"])["South Africa"]),
        "acid_cn": pct(acid["china_share_by_year"][L]), "acid_cn19": pct(acid["china_share_by_year"]["2019"]), "acid_cn_base": pct(acid["china_share_by_year"][B]),
        "acid_us_mx": pct(acid["markets"]["United States"]["from_world_leader"]), "acid_eu_za": pct(acid["markets"]["European Union"]["suppliers"]["South Africa"]),
        "acid_eu_mx": pct(acid["markets"]["European Union"]["from_world_leader"]), "acid_in_za": pct(acid["markets"]["India"]["suppliers"]["South Africa"]),
        "acid_jp_cn": pct(acid["markets"]["Japan"]["from_china"]), "acid_jp_t": kt(acid["markets"]["Japan"]["tonnes"]),
        "acid_imp1": f'{acid["top_importers"][0][0]} ({pct(acid["top_importers"][0][1])})', "acid_imp2": f'{acid["top_importers"][1][0]} ({pct(acid["top_importers"][1][1])})',
        "acid_imp3": f'{acid["top_importers"][2][0]} ({pct(acid["top_importers"][2][1])})',
        "mx_acid_t": kt(spar["mexico_acid_t"]), "mx_to_us": pct(mx_top["United States"]), "mx_to_it": pct(mx_top["Italy"]),
        "cn_acid_x": kt(acid["china_exports_t"][L]), "cn_acid_x19": kt(acid["china_exports_t"]["2019"]),
        "cn_acid_dest": ", ".join(f"{n} {pct(s)}" for n, s in acid["china_destinations"][:3]),
        "met_t": kt(met["world_tonnes"]), "met_mn": pct(met["leader_share"]), "met_it": pct(dict(met["top_exporters"])["Italy"]), "met_cn": pct(met["china_share_by_year"][L]),
        "met_cn_imp": pct(met["china_import_share_by_year"][L]), "met_cn_imp_t": kt(met["china_imports_t"][L]),
        "met_cn_mn": pct(dict(met["china_suppliers"])["Mongolia"]), "mn_met_t": kt(spar["mongolia_met_t"]), "mn_met_cn": pct(spar["mongolia_met_to_china"]),
        "mn_acid_t": kt(spar["mongolia_acid_t"]),
        "cn_imp_t": kt(spar["imports_t"][L]), "cn_exp_t": kt(spar["exports_t"][L]), "cn_imp19": kt(spar["imports_t"]["2019"]), "cn_imp22": kt(spar["imports_t"]["2022"]),
        "cn_imp_out": pct(spar["imports_over_output_2024"]),
        "hf_t": kt(hf["world_tonnes"]), "hf_cn": pct(hf["leader_share"]), "hf_cn_base": pct(hf["china_share_by_year"][B]), "hf_cn_val": pct(hf["by_value"][0][1]),
        "hf_mx": pct(dict(hf["top_exporters"])["Mexico"]), "hf_jp": share(hf["markets"]["Japan"]["from_china"]), "hf_kr": pct(hf["markets"]["South Korea"]["from_china"]),
        "hf_kr_jp": pct(hf["markets"]["South Korea"]["suppliers"]["Japan"]), "hf_us_mx": pct(hf["markets"]["United States"]["suppliers"]["Mexico"]),
        "hf_us_cn": pct(hf["markets"]["United States"]["from_china"]), "hf_eu_t": kt(hf["markets"]["European Union"]["tonnes"]),
        "hf_imp1": f'{hf["top_importers"][0][0]} ({pct(hf["top_importers"][0][1])})', "hf_imp2": f'{hf["top_importers"][1][0]} ({pct(hf["top_importers"][1][1])})',
        "hf_imp3": f'{hf["top_importers"][2][0]} ({pct(hf["top_importers"][2][1])})',
        "hf_cn_dest": ", ".join(f"{n} {pct(s)}" for n, s in hf["china_destinations"][:3]),
        "cs_t": kt(cs["world_tonnes"]), "cs_cn": pct(cs["leader_share"]), "cs_cn_base": pct(cs["china_share_by_year"][B]),
        "cs_us": pct(cs["markets"]["United States"]["from_china"]), "cs_eu": pct(cs["markets"]["European Union"]["from_china"]),
        "cs_jp": pct(cs["markets"]["Japan"]["from_china"]), "cs_kr": pct(cs["markets"]["South Korea"]["from_china"]), "cs_in": pct(cs["markets"]["India"]["from_china"]),
        "ptfe_cn": pct(ptfe["leader_share"]), "fp_cn": pct(fp["china_share_by_year"][L]), "fp_jp_val": pct(fp["by_value"][0][1]),
        "fp_cn_val": pct(dict(fp["by_value"]).get("China", 0.0)),
        "fp_cn_kg": f'{dict(fp["by_value"])["China"] * fp["world_usd"] / (dict(fp["top_exporters"])["China"] * fp["world_tonnes"] * 1000):.0f}',
        "fp_jp_kg": f'{dict(fp["by_value"])["Japan"] * fp["world_usd"] / (dict(fp["top_exporters"])["Japan"] * fp["world_tonnes"] * 1000):.0f}',
        "q_hf_share": q(uses["hf_share_quote"]), "g_steel": pct(g["steel_flux"]), "g_alf3": pct(g["alf3_cryolite"]), "g_other": pct(g["other"]),
        "q_feed": q(uses["hf_feedstock_quote"]), "q_semis": q(uses["semis_quote"]), "q_batt_out": q(uses["battery_outlook_quote"]),
        "q_batt_hf": q(uses["battery_hf_quote"]), "q_pvdf": q(uses["pvdf_quote"]), "q_daikin": q(uses["daikin_quote"]), "q_hf_cap": q(uses["hf_capacity_quote"]),
        "q_mn_route": q(uses["mongolia_route_quote"]), "q_iea_gr": q(uses["iea_graphite_quote"]), "q_lipf6": q(inputs["lipf6_codes"]["quote"]),
        "q_fsa_us": q(fsa["us_2025_quote"]), "q_fsa_plant": q(fsa["us_plant_quote"]), "q_fsa_sub": q(fsa["substitute_quote"]), "q_fsa_water": q(fsa["water_quote"]),
        "q_fsa_unused": q(fsa["unused_quote"]), "q_fsa_cn": q(fsa["china_ahf_quote"]), "q_bgs_fsa": q(bgs["fsa_note_quote"]),
        "fsa18": kt(fsa["us_fsa_production_t"]["2018"]), "fsa20": kt(fsa["us_fsa_production_t"]["2020"]), "fsa25": kt(fsa["us_fsa_production_t"]["2025"]),
        "fsa_ratio": pct(r["us_fsa_over_consumption_2025"]), "us_ac25": kt(us["apparent_consumption"][-1] * 1000),
        "us_acid25": kt(us["acid_imports"][-1] * 1000), "us_met25": kt(us["met_imports"][-1] * 1000), "us_hf25": kt(us["hf_imports"][-1] * 1000),
        "us_hf21": kt(us["hf_imports"][0] * 1000), "us_alf3_25": kt(us["alf3_imports"][-1] * 1000), "us_cry25": kt(us["cryolite_imports"][-1] * 1000),
        "us_src": ", ".join(f"{c} {pct(v)}" for c, v in ust.items() if c != "Other"), "us_other": pct(ust["Other"]),
        "q_us_mine": q(us["mine_quote"]), "q_us_hf22": q(us["hf_imports_quote_2022"]),
        "acid_us_t": kt(acid["markets"]["United States"]["tonnes"]),
        "eu_gl": ", ".join(f"{c} {pct(v)}" for c, v in eu["global_supply"].items()), "eu_src": ", ".join(f"{c} {pct(v)}" for c, v in eu["eu_sourcing"].items()),
        "eu_ir": pct(eu["import_reliance"]), "eu_eol": pct(eu["eol_rir"]), "eu_basis": q(eu["eu_sourcing_basis"]), "eu_uses": ", ".join(u.lower() for u in eu["uses"]),
        "q_crm": q(eu["crm_lists_quote"]), "q_quota": q(eu["china_quota_quote"]),
        "trade_rows": "\n".join(trade_rows), "value_year": tyear,
        "references": "\n".join(f'    <li><a href="{escape(s["url"], quote=True)}">{escape(s["title"])}</a> · {escape(s["vintage"])}</li>' for s in src.values()),
    }
    labels = {"mcs2026": "USGS, fluorspar, 2026 edition", "mcs2025": "USGS, fluorspar, 2025 edition", "myb2022": "USGS Minerals Yearbook 2022, fluorspar",
              "myb2021": "USGS Minerals Yearbook 2021, fluorspar", "bgs": "British Geological Survey", "ec2023": "European Commission, 2023",
              "ec2020": "European Commission, 2020", "iea_gcmo2025": "IEA, Global Critical Minerals Outlook 2025", "usitc_lipf6": "US International Trade Commission, 2026",
              "wco_ch25": "WCO, HS 2017, Chapter 25", "wco_ch28": "WCO, HS 2017, Chapter 28", "wco_ch39": "WCO, HS 2017, Chapter 39", "baci": "CEPII BACI V202601"}
    values.update({"s_" + k: link(src, k, v) for k, v in labels.items()})
    values.update(europe_layer.render(r["europe"], src))
    every = dict(src)
    every.update(r["europe"]["inputs"]["sources"])
    values["references"] = chr(10).join(f'    <li><a href="{escape(s["url"], quote=True)}">{escape(s["title"])}</a> · {escape(s["vintage"])}</li>' for s in every.values())
    page = Template(TEMPLATE.read_text(encoding="utf-8")).substitute(values)
    left = re.findall(r"\$[a-z_][a-z0-9_]*", page)
    if left:
        raise SystemExit("fluorine page has unfilled fields: " + ", ".join(sorted(set(left))))
    return page


def miner_sentences(page, want):
    """The site rule, applied before the page is written: a sentence that names a country, a percentage and a word like
    "mined" is read as the top miner's share in the current USGS year. Every percentage in such a sentence must be China's
    current share (58%), and China must be named; otherwise the sentence is reported."""
    text = re.sub(r"<(script|style)[^>]*>.*?</\1>", " ", page, flags=re.S)
    text = re.sub(r"<title>.*?</title>", " ", text, flags=re.S)
    text = unescape(re.sub(r"<[^>]+>", " ", text))
    text = re.sub(r"\s+", " ", text)
    bad = []
    for sent in re.split(r"(?<=[.;!?])\s", text):
        if "%" not in sent or not re.search(r"\bmin(e|es|ed|ing)\b", sent, flags=re.I):
            continue
        if not any(re.search(r"\b" + re.escape(c) + r"\b", sent) for c in COUNTRIES):
            continue
        nums = [float(n) for n in re.findall(r"(\d{1,3}(?:\.\d+)?)\s?%", sent)]
        if "China" not in sent or any(abs(n - want) > 0.5 for n in nums):
            bad.append(sent[:220])
    return bad


def europe_summary(e):
    """The European figures of the page, compact, for the JSON."""
    L = e["lines"]
    return {
        "imports_kg": {line: {p: L[line][p]["kg"] for p in L[line]} for line in L},
        "china_share_mass": {line: {p: round(L[line][p]["cn_share"], 4) for p in L[line]} for line in L},
        "exports_kg": {line: {p: L[line][p]["export_kg"] for p in L[line]} for line in L},
        "acid_grade_jan_sep_kg": e["acid_js"], "acid_grade_fall_2026": round(e["acid_fall"], 4),
        "prodcom_hf_2025_kg": e["prodcom"]["hf"]["2025"][0],
        "fluorine_in_direct_imports_2025_kg_modelled": [round(e["content_low"]), round(e["content_high"])],
        "fluorine_in_batteries_2025_kg_modelled": {"base": round(e["inside"]["bat_base"]), "low": round(e["inside"]["bat_low"]), "high": round(e["inside"]["bat_cells"])},
        "fgas_in_equipment_2019_t": e["inside"]["fg"]["2019"],
        "sourcing_links": {k: v for k, v in e["links"].items() if k != "classes"},
        "reference_crosscheck": {k: round(v, 4) for k, v in e["ref"].items()},
        "source": "Eurostat Comext bulk files read 16 December 2026 (checked against DS-045409 of 16 December 2026); PRODCOM update of 15 December 2026",
    }


def build():
    inputs = load(INPUTS)
    results = evaluate(inputs)
    results["europe"] = europe_layer.evaluate(results)
    page = render(inputs, results)
    bad = miner_sentences(page, round(100 * results["mine"]["2024"]["share"]["China"]))
    if bad:
        raise SystemExit("fluorine page: a sentence reads as the current mine share with another number: " + " | ".join(bad))
    m24, t = results["mine"]["2024"], results["trade_by_weight"]
    data = {
        "title": "Fluorine chain", "h1": TITLE, "deck": deck(results), "published": True, "version": inputs["version"],
        "chokepoint": {
            "product": "Chips · batteries · cooling", "stage": "Hydrogen fluoride and fluorochemicals", "mechanism": "capability",
            "physics": ("Acid-grade fluorspar is reacted with sulphuric acid to make hydrogen fluoride, the feedstock for nearly all fluorochemicals: "
                        "refrigerants, fluoropolymers, battery electrolyte salts and semiconductor etchants. China produces most fluorspar but is a net importer of it; "
                        "its share of world trade is in hydrogen fluoride and complex fluorine salts, not in the mineral"),
            "holder": "China (fluorspar output, hydrogen fluoride and fluorine salts) · Mexico and South Africa (acid-grade fluorspar exports) · Mongolia (metallurgical grade, to China)",
            "share": (f'{pct(m24["share"]["China"])} of fluorspar output (2024, USGS); {pct(t["hf"]["leader_share"])} of hydrogen fluoride (281111) and '
                      f'{pct(t["complex_salts"]["leader_share"])} of complex-fluorine-salt (282690) exports by weight, but '
                      f'{pct(t["acidspar"]["china_share_by_year"][str(results["trade_year"])])} of acid-grade fluorspar (252922) exports ({results["trade_year"]}, BACI)'),
            "control": "—", "conf": "estimate",
        },
        "related": [{"href": "../battery-chain/battery-chain", "label": "Battery chain"}, {"href": "../phosphate-food-chain/phosphate-food-chain", "label": "Phosphate chain"},
                    {"href": "../silicon-chip/silicon-chain", "label": "Silicon-chip chain"}, {"href": "../heat-pump-chain/heat-pump-chain", "label": "Heat-pump chain"},
                    {"href": "../aluminium-chain/aluminium-chain", "label": "Aluminium chain"}],
        "sources": inputs["sources"],
        "inputs": {k: inputs[k] for k in inputs if k not in ("sources", "version", "note")},
        "results": {k: v for k, v in results.items() if k not in ("value", "europe")},
        "three_layers": {
            "definitions": {
                "layer1": "share of world production of the stage held by the leading country, or of world exports by weight where no production record exists (marked), with stage, year, unit and denominator",
                "layer2": "China's share of EU-27 imports from outside the EU under the customs line that holds the good, by mass and value, with the leading origin; what the line mixes is stated on the page",
                "layer3": "documented sourcing links of buyers with plants in the EU or the European Economic Area: links recorded, links naming a seller, origin or owner, links naming a Chinese seller or origin, links naming a Chinese owner (data/sourcing_links.json)",
            },
            "rows": results["europe"]["three_layers"],
        },
        "europe": europe_summary(results["europe"]),
    }
    OUT.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
    ARTICLE.write_text(page, encoding="utf-8", newline="\n")
    print("wrote fluorine_chain.json and fluorine-chain.html: China %s of fluorspar output (2024); exports by weight (%d): acid grade %s, HF %s, 282690 %s"
          % (pct(m24["share"]["China"]), results["trade_year"], pct(t["acidspar"]["china_share_by_year"][str(results["trade_year"])]),
             pct(t["hf"]["leader_share"]), pct(t["complex_salts"]["leader_share"])))


if __name__ == "__main__":
    build()
