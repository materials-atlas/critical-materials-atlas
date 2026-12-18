"""Build the static zinc study and its evidence JSON.

Inputs: evidence_inputs.json (source tables and quotations transcribed and checked on 29 Nov 2026), article.html.in,
out/zinc_exposure.json (trade by weight and each market's suppliers, written by extract_exposure.py),
out/zinc_trade.json (trade by value, written earlier by extract_baci.py and not rewritten), and for the European
sections (16 Dec 2026) europe.html.in and the files in data/, read through europe_section.py. No network access.
Run from the repository root:
    python zinc-chain/record_zinc.py
"""
from __future__ import annotations

from html import escape
import json
from pathlib import Path
import re
from string import Template
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import europe_section  # noqa: E402

HERE = Path(__file__).resolve().parent
INPUTS = HERE / "evidence_inputs.json"
TEMPLATE = HERE / "article.html.in"
EXPOSURE = HERE / "out" / "zinc_exposure.json"
TRADE = HERE / "out" / "zinc_trade.json"
OUT = HERE / "out" / "zinc_chain.json"
ARTICLE = HERE / "zinc-chain.html"

TITLE = "China made 49% of refined zinc in 2022 and took 36% of traded concentrate in 2024, but exported almost none of its metal"
DECK = ("In 2024 China mined 34% of zinc and the five largest producers 67%. In 2022 China made 49% of smelter output, and in 2024 it took "
        "36% of the ore and concentrate traded by gross weight but shipped 0.3% of the unwrought zinc traded. Indium and cadmium are "
        "recovered at zinc smelters; gallium comes mainly from alumina refining.")
MARKETS = ("United States", "European Union", "Japan", "South Korea", "India", "China")
STAGES = ("concentrate", "unwrought", "alloys", "scrap")      # rows of the exposure table, in the order of the chain
CODES = {  # what each customs category holds
    "concentrate": "Zinc ores and concentrates of every grade. Recorded by gross weight, not zinc content.",
    "unwrought": "Unwrought zinc not alloyed, at least 97.5% zinc: the smelter's product (slab and ingot).",
    "high_grade": "The part of 7901.11 and 7901.12 that is 99.99% zinc or more (special high grade).",
    "alloys": "Unwrought zinc alloys, such as die-casting and galvanizing alloys.",
    "scrap": "Zinc waste and scrap. Zinc recovered from steel-mill dust and galvanizing residues is not under this code.",
}
EU_MEMBERS = ("Austria", "Belgium", "Bulgaria", "Croatia", "Cyprus", "Czechia", "Denmark", "Estonia", "Finland", "France", "Germany", "Greece",
              "Hungary", "Ireland", "Italy", "Latvia", "Lithuania", "Luxembourg", "Malta", "Netherlands", "Poland", "Portugal", "Romania",
              "Slovakia", "Slovenia", "Spain", "Sweden")
SMALL = 10000          # a market importing less than this many tonnes of a form is shown as such, without shares
TOP_MINER, TOP_MINER_SHARE = "China", 34   # USGS 2026 edition, 2024: 4,000 of 11,900 thousand tonnes
LB_PER_T = 2204.62
NAVY, TEAL, AMBER, GREY, INK, RULE = "#15323a", "#0e7c74", "#b7791f", "#aab5ba", "#1a1f24", "#e6e9e8"
FONT = "font-family:Inter,system-ui,Segoe UI,Arial,sans-serif"


def load(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def pct(x, places=0):
    return f"{100 * x:.{places}f}%"


def pct_cell(x):
    """A share in a table cell: one decimal below 1%, so that a small share is not printed as 0% or 1%."""
    if 0 < x < 0.001:
        return "under 0.1%"
    return pct(x, 1) if 0 < x < 0.01 else pct(x)


def mt(x, places=1):
    return f"{x / 1e6:.{places}f}"


def kt(x):
    return f"{x / 1000:,.0f}"


def row(label, cells, numeric=True):
    cls = ' class="n"' if numeric else ""
    return (f'<tr><th scope="row">{escape(str(label))}</th>'
            + "".join(f"<td{cls}>{escape(str(c))}</td>" for c in cells) + "</tr>")


def table_shares(rows, world, name, tolerance=0.01):
    """Shares of a published world total. The tolerance allows for the rounding of that total (USGS rounds it to two or three
    significant figures, so a total printed as 13,000 may stand for anything from 12,500 to 13,499)."""
    if abs(sum(rows.values()) / world - 1) > tolerance:
        raise SystemExit(f"zinc: the {name} country rows do not add to the published world total")
    ranked = sorted((k for k in rows if k != "Other countries"), key=rows.get, reverse=True)
    return {"world": world, "ranked": ranked, "share": {k: v / world for k, v in rows.items()}}


def evaluate(inputs):
    mp, m25 = inputs["mine_production"], inputs["mcs2025_tables"]
    mine24 = table_shares(mp["rows_2024"], mp["world_2024"], "2024 mine")
    mine25 = table_shares(mp["rows_2025"], mp["world_2025"], "2025 mine", tolerance=500 / 13000)
    mine23 = table_shares(m25["rows_2023"], m25["world_2023"], "2023 mine")
    first24 = table_shares(m25["rows_2024_first"], m25["world_2024_first"], "2024 first-estimate mine")
    s24 = mine24["share"]
    mine = {"2024": mine24, "2025e": mine25, "2023": mine23, "first_estimate_2024": first24,
            "top_five_2024": sum(s24[k] for k in mine24["ranked"][:5])}

    sm = inputs["smelter_2022"]
    rows_sum = sum(sm["rows"].values())
    smelter = {"shares_2022": {k: v / sm["world"] for k, v in sm["rows"].items()}, "rows_sum_2022": rows_sum,
               "china_2022": sm["rows"]["China"] / sm["world"], "china_2022_on_row_sum": sm["rows"]["China"] / rows_sum,
               "china_primary_2022": sm["china_primary"] / sm["world_primary"],
               "china_primary_over_china_mine_2022": sm["china_primary"] / sm["mine_china_2022"],
               "china_mine_2022": sm["mine_china_2022"] / sm["mine_world_2022"]}
    smelter["ranked_2022"] = sorted(sm["rows"], key=sm["rows"].get, reverse=True)
    if abs(rows_sum / sm["world"] - 1) > 0.045:
        raise SystemExit("zinc: the 2022 smelter rows are further from the published total than the page states")

    hist = {y: {"mine": r["mine_china"] / r["mine_world"], "smelter": r["smelter_china"] / r["smelter_world"],
                "mine_world": r["mine_world"], "smelter_world": r["smelter_world"], "source": r["source"]}
            for y, r in inputs["history"]["years"].items()}
    hist["2024"] = {"mine": s24["China"], "smelter": None, "mine_world": mp["world_2024"], "smelter_world": None, "source": "mcs2026"}

    il = inputs["ilzsg_2023"]
    il_rank = sorted(il["refined_rows"], key=il["refined_rows"].get, reverse=True)

    exposure = load(EXPOSURE)
    years = [str(y) for y in exposure["years"]]
    year, base = years[-1], years[0]
    trade = {}
    for key in exposure["products"]:
        now, then = exposure["by_year"][year][key], exposure["by_year"][base][key]
        leader = now["world_leader"]
        markets = {}
        for market in MARKETS:
            rec, old_rec = now["markets"][market], then["markets"][market]
            own = market == leader or (market == "European Union" and leader in EU_MEMBERS)
            markets[market] = {"tonnes": rec["tonnes"], "tonnes_base_year": old_rec["tonnes"],
                               "from_world_leader": None if own else rec["share_from_world_leader"],
                               "largest_supplier": rec["top"][0]["name"] if rec["top"] else None,
                               "largest_supplier_share": rec["top"][0]["share"] if rec["top"] else None,
                               "suppliers": [(t["name"], t["share"]) for t in rec["top"]],
                               "named": rec["named"], "named_base_year": old_rec["named"]}
        trade[key] = {"label": exposure["products"][key]["label"], "codes": exposure["products"][key]["codes"],
                      "world_tonnes": now["world"]["tonnes"], "world_tonnes_base_year": then["world"]["tonnes"], "hhi": now["world"]["hhi"],
                      "leader": leader, "leader_share": now["world"]["top"][0]["share"],
                      "leader_base_year": then["world_leader"], "leader_share_base_year": then["world"]["top"][0]["share"],
                      "top_exporters": [(t["name"], t["share"]) for t in now["world"]["top"]],
                      "top_importers": [(t["name"], t["share"]) for t in now["importers"]["top"]],
                      "exporter_shares": now["world"]["named"], "exporter_shares_base_year": then["world"]["named"],
                      "importer_shares": now["importers"]["named"], "importer_shares_base_year": then["importers"]["named"],
                      "destinations": {e: dict((t["name"], t["share"]) for t in d["top"]) for e, d in now["destinations"].items()},
                      "flows_without_weight": now["world"]["flows_without_weight"], "markets": markets}
    series, left = exposure["series"], exposure["left_out"]
    prices = inputs["prices"]["lme_cents_lb"]
    low_price_year = min(prices, key=prices.get)
    defects = {"left_out_t": {y: v["tonnes"] for y, v in left.items()}, "left_out_largest": {y: v["largest"] for y, v in left.items()},
               "spain_mexico_2024": left[year]["largest"][0],
               "lowest_lme_year": low_price_year, "lowest_lme_usd_t": prices[low_price_year] / 100 * LB_PER_T,
               "floor_usd_t": exposure["metal_floor_usd_per_t"],
               "turkey_iran_t": series[year]["concentrate"]["turkey_to_iran_t"],
               "turkey_iran_usd_t": 1000 * series[year]["concentrate"]["turkey_to_iran_kusd"] / series[year]["concentrate"]["turkey_to_iran_t"],
               "conc_low_share": series[year]["concentrate"]["tonnes_below_low_unit_value"] / series[year]["concentrate"]["world_tonnes"],
               "china_conc_imports_2022_t": series["2022"]["concentrate"]["china_imports_t"]}
    burkina = [x for y in ("2017", "2018", "2019") for x in left[y]["largest"] if x["exporter"] == "Burkina Faso"]
    cuba = [x for y in ("2018", "2019", "2020", "2021") for x in left[y]["largest"] if x["exporter"] == "Cuba" and x["importer"] == "China"]
    defects.update({"burkina_t_min": min(x["tonnes"] for x in burkina), "burkina_t_max": max(x["tonnes"] for x in burkina),
                    "cuba_t_min": min(x["tonnes"] for x in cuba), "cuba_t_max": max(x["tonnes"] for x in cuba)})

    c, u, a, s = (trade[k] for k in ("concentrate", "unwrought", "alloys", "scrap"))
    china_unwrought_export_share = series[year]["unwrought"]["china_export_share"]
    by = inputs["byproducts"]
    byp = {"gallium_china_2024": by["gallium_2024"]["China"] / by["gallium_2024"]["world"],
           "indium_china_2024": by["indium_2024"]["China"] / by["indium_2024"]["world"],
           "cadmium_china_2024": by["cadmium_2024"]["China"] / by["cadmium_2024"]["world"],
           "cadmium_korea_2024": by["cadmium_2024"]["South Korea"] / by["cadmium_2024"]["world"]}
    for k in ("indium_2024", "cadmium_2024"):
        rows = {c_: v for c_, v in by[k].items() if c_ != "world"}
        if abs(sum(rows.values()) / by[k]["world"] - 1) > 0.01:
            raise SystemExit(f"zinc: the {k} rows do not add to the published world total")

    us, req, ilf = inputs["united_states"], inputs["req"], inputs["ilzsg_forecast"]
    stages = [
        ("Zinc in concentrate, 2024", s24["China"], "USGS", NAVY),
        ("Smelter output, 2022", smelter["china_2022"], "USGS", NAVY),
        ("Refined output, 2023", il["china_refined_share"], "ILZSG", NAVY),
        ("Refining capacity in operation, 2023", il["china_capacity_share"], "ILZSG", NAVY),
        ("Ore and concentrate imports by gross weight, 2024 (HS 2608)", c["importer_shares"]["China"], "BACI", TEAL),
        ("Unwrought zinc imports by weight, 2024 (HS 7901.11, 7901.12)", u["importer_shares"]["China"], "BACI", TEAL),
        ("Unwrought zinc exports by weight, 2024 (HS 7901.11, 7901.12)", china_unwrought_export_share, "BACI", TEAL),
        ("Use of refined zinc, 2023", il["china_usage_share"], "ILZSG", AMBER),
        ("Indium refinery output, 2024", byp["indium_china_2024"], "USGS", GREY),
        ("Cadmium refinery output, 2024", byp["cadmium_china_2024"], "USGS", GREY),
    ]

    eu = inputs["eu"]
    checks = [
        (mine24["ranked"][0] == TOP_MINER and round(100 * s24["China"]) == TOP_MINER_SHARE, "China's 2024 share of mine output is no longer 34%"),
        (mine24["ranked"][:5] == ["China", "Peru", "Australia", "India", "Mexico"] and round(100 * mine["top_five_2024"]) == 67,
         "the five largest producers of 2024 or their 67% have changed"),
        (round(100 * s24["Peru"]) == 11 and round(100 * s24["Australia"]) == 9 and round(100 * s24["India"]) == 7 and round(100 * s24["United States"]) == 6,
         "the 2024 shares of Peru, Australia, India or the United States have changed"),
        (mine24["ranked"].index("United States") == 5, "the United States is no longer the sixth producer"),
        (round(100 * first24["share"]["China"]) == 33 and round(100 * mine23["share"]["China"]) == 34, "the earlier China shares have changed"),
        (round(100 * smelter["china_2022"]) == 49 and round(100 * smelter["china_2022_on_row_sum"]) == 47, "China's 2022 smelter share no longer reads 49% (47% on the row sum)"),
        (smelter["ranked_2022"][:6] == ["China", "South Korea", "India", "Japan", "Spain", "Canada"], "the order of the 2022 smelters has changed"),
        (round(smelter["china_primary_over_china_mine_2022"], 1) == 1.4, "China's primary smelter output is no longer 1.4 times its mine output"),
        (round(100 * hist["2000"]["smelter"]) == 22 and round(100 * hist["2000"]["mine"]) == 20 and round(100 * hist["2010"]["smelter"]) == 40
         and round(100 * hist["2015"]["smelter"]) == 43 and hist["2022"]["smelter"] > hist["2015"]["smelter"], "the smelter history has changed"),
        (il_rank[:3] == ["China", "South Korea", "India"] and il["china_refined_share"] == 0.49, "the ILZSG 2023 producers have changed"),
        (c["leader"] == "Peru" and round(100 * c["leader_share"]) == 17 and round(100 * c["exporter_shares"]["Australia"]) == 14
         and round(100 * c["exporter_shares"]["United States"]) == 9, "the concentrate exporters no longer read as the page states"),
        (round(100 * c["importer_shares"]["China"]) == 36 and round(100 * c["importer_shares_base_year"]["China"]) == 25
         and round(100 * c["importer_shares"]["South Korea"]) == 13, "the concentrate importers no longer read as the page states"),
        (abs(defects["china_conc_imports_2022_t"] / 1e6 - inputs["myb2022_china"]["concentrate_imports_gross_mt_2022"]) < 0.05,
         "BACI's 2022 concentrate imports of China no longer match the USGS 4.1 Mt within 0.05 Mt"),
        (c["markets"]["China"]["largest_supplier"] == "Australia" and c["markets"]["South Korea"]["largest_supplier"] == "Mexico"
         and c["markets"]["Japan"]["largest_supplier"] == "Bolivia" and c["markets"]["European Union"]["largest_supplier"] == "Peru"
         and c["markets"]["India"]["tonnes"] < SMALL and c["markets"]["United States"]["tonnes"] > SMALL,
         "the concentrate suppliers of the six markets have changed"),
        (c["destinations"]["Australia"]["China"] > 0.5 and c["destinations"]["Peru"]["China"] > 0.35, "the destinations of Australian or Peruvian concentrate have changed"),
        (defects["spain_mexico_2024"]["exporter"] == "Spain" and defects["spain_mexico_2024"]["tonnes"] > 9 * inputs["smelter_2022"]["rows"]["Spain"] * 1000
         and defects["spain_mexico_2024"]["usd_per_t"] < 20, "the Spain to Mexico tonnage defect no longer reads as the page states"),
        (defects["floor_usd_t"] < defects["lowest_lme_usd_t"] / 2, "the unit-value floor is no longer under half the lowest LME price"),
        (round(100 * (c["leader_share"] + c["exporter_shares"]["Australia"])) == 31 and round(100 * c["destinations"]["Australia"]["China"]) == 57
         and round(100 * c["destinations"]["Peru"]["China"]) == 42, "the shares of Peru and Australia or their shipments to China have changed"),
        (u["leader"] == "Spain" and round(100 * u["leader_share"]) == 11 and u["hhi"] < 700, "the unwrought zinc exporters have changed"),
        (china_unwrought_export_share < 0.005 and round(100 * u["importer_shares"]["China"]) == 11 and round(100 * u["importer_shares_base_year"]["China"]) == 14,
         "China's unwrought zinc trade no longer reads as the page states"),
        (u["markets"]["United States"]["largest_supplier"] == "Canada" and u["markets"]["European Union"]["largest_supplier"] == "Peru"
         and u["markets"]["South Korea"]["largest_supplier"] == "Peru" and u["markets"]["India"]["largest_supplier"] == "South Korea"
         and u["markets"]["China"]["largest_supplier"] == "Kazakhstan", "the unwrought zinc suppliers of the six markets have changed"),
        (abs(u["markets"]["United States"]["named"]["Canada"] - us["refined_import_sources_2021_24"]["Canada"]) < 0.08,
         "BACI and USGS no longer agree on US imports of zinc metal from Canada within 8 points"),
        (a["leader"] == "Belgium" and s["leader"] == "Malaysia", "the alloy or scrap exporters have changed"),
        (round(100 * byp["indium_china_2024"]) == 70 and round(100 * byp["cadmium_china_2024"]) == 39 and round(100 * byp["gallium_china_2024"]) == 99,
         "the by-product shares have changed"),
        (eu["zinc_sr"] < eu["sr_threshold"], "zinc's EU supply risk is no longer below the threshold"),
        (ilf["balance_kt"]["2026"] < 0 < ilf["balance_kt"]["2027"], "the ILZSG balance no longer reads deficit then surplus"),
        (req["mine_kt"]["2025"] < mp["world_2025"] - 400, "the USGS and Australian 2025 totals no longer differ as stated"),
        (round(100 * us["net_import_reliance_refined"]["2024"]) == 73, "US net import reliance has changed"),
    ]
    for ok, message in checks:
        if not ok:
            raise SystemExit("zinc page text no longer matches the data: " + message)
    return {"trade_year": int(year), "base_year": int(base), "mine": mine, "smelter": smelter, "history": hist, "ilzsg_rank_2023": il_rank,
            "trade_by_weight": trade, "trade_defects": defects, "china_unwrought_export_share": china_unwrought_export_share,
            "byproducts": byp, "china_by_stage": [{"stage": a_, "share": v, "source": src} for a_, v, src, _ in stages],
            "_stage_colours": [col for *_, col in stages]}


def link(sources, key, label=None):
    s = sources[key]
    return f'<a href="{escape(s["url"], quote=True)}">{escape(label or s["title"])}</a>.'


def bar(x, y, w, h, fill, title):
    w = max(w, 1.0)
    r = min(3, w / 2)
    d = f"M{x} {y}h{w - r:.1f}a{r} {r} 0 0 1 {r} {r}v{h - 2 * r:.1f}a{r} {r} 0 0 1 -{r} {r}h-{w - r:.1f}z"
    return f'<path d="{d}" fill="{fill}"><title>{escape(title)}</title></path>'


def chart_stages(stages, colours):
    """China's share at each stage, one bar per stage, label above the bar."""
    left, plot, h, y = 6, 420, 14, 6
    body = []
    for s, colour in zip(stages, colours):
        body.append(f'<text x="{left}" y="{y + 11}" fill="{INK}">{escape(s["stage"])} ({escape(s["source"])})</text>')
        y += 16
        w = s["share"] * plot
        body.append(bar(left, y, w, h, colour, f'{s["stage"]}, {s["source"]}: China {pct_cell(s["share"])}.'))
        body.append(f'<text x="{left + max(w, 1) + 6:.1f}" y="{y + 11}" fill="{INK}" font-weight="600">{pct_cell(s["share"])}</text>')
        y += h + 12
    return (f'<svg viewBox="0 0 520 {y}" role="img" aria-label="China\'s share at each stage of the zinc chain" style="{FONT};font-size:12.5px">'
            + "".join(body) + "</svg>")


def chart_markets(trade):
    """Share of each market's imports, by weight, from the leading world exporter of two products."""
    left, plot, h, step, head = 118, 300, 14, 19, 26
    body, y = [], 4
    for key in ("concentrate", "unwrought"):
        t = trade[key]
        body.append(f'<text x="4" y="{y + 14}" fill="{INK}" font-weight="600">{escape(t["label"])}: share bought from {escape(t["leader"])}</text>')
        y += head
        for market in MARKETS:
            m = t["markets"][market]
            v = m["from_world_leader"]
            body.append(f'<text x="{left - 8}" y="{y + 11}" fill="{INK}" text-anchor="end">{escape(market)}</text>')
            if m["tonnes"] < SMALL:
                body.append(f'<text x="{left + 6}" y="{y + 11}" fill="{INK}" font-style="italic">under 10,000 t imported</text>')
            elif v is None:
                body.append(f'<text x="{left + 6}" y="{y + 11}" fill="{INK}" font-style="italic">own exporter</text>')
            else:
                w = max(v * plot, 1.0)
                body.append(bar(left, y, w, h, TEAL, f'{market}: {pct_cell(v)} of its {t["label"].lower()} imports came from {t["leader"]}.'))
                body.append(f'<text x="{left + w + 6:.1f}" y="{y + 11}" fill="{INK}">{pct_cell(v)}</text>')
            y += step
        y += 10
    return (f'<svg viewBox="0 0 520 {y}" role="img" aria-label="Share of imports from the leading world exporter, by market, 2024" style="{FONT};font-size:12.5px">'
            f'<line x1="{left}" x2="{left}" y1="24" y2="{y - 8}" stroke="{RULE}"/>' + "".join(body) + "</svg>")


LABELS = {"mcs2026": "USGS, zinc, 2026 edition", "mcs2025": "USGS, zinc, 2025 edition", "myb2022": "USGS Minerals Yearbook 2022, zinc",
          "myb2017": "USGS Minerals Yearbook 2017", "myb2012": "USGS Minerals Yearbook 2012", "myb2003": "USGS Minerals Yearbook 2003",
          "mcs2026_gallium": "USGS, gallium, 2026 edition", "mcs2026_indium": "USGS, indium, 2026 edition",
          "mcs2026_cadmium": "USGS, cadmium, 2026 edition", "mcs2026_germanium": "USGS, germanium, 2026 edition",
          "mcs2023_germanium": "USGS, germanium, 2023 edition", "ilzsg_factbook": "ILZSG, World Zinc Factbook 2024",
          "ilzsg_oct2026": "ILZSG, press release of 19 October 2026", "req": "Australian Government, Resources and Energy Quarterly, September 2026",
          "iea2026": "IEA, Global Critical Minerals Outlook 2026", "ec_crm_2023": "European Commission, critical raw materials study 2023",
          "wco_ch26": "WCO, HS 2017, Chapter 26", "wco_ch79": "WCO, HS 2017, Chapter 79", "baci": "CEPII BACI V202601"}


VERSION = "2026-12-16"


def render(inputs, r, eu_pack):
    src, quotes = inputs["sources"], inputs["quotes"]
    mine, sm, hist, trade, d = r["mine"], r["smelter"], r["history"], r["trade_by_weight"], r["trade_defects"]
    mp, m25, smi = inputs["mine_production"], inputs["mcs2025_tables"], inputs["smelter_2022"]
    il, ilf, rq, us, by, eu = (inputs[k] for k in ("ilzsg_2023", "ilzsg_forecast", "req", "united_states", "byproducts", "eu"))
    year, base = r["trade_year"], r["base_year"]
    s24 = mine["2024"]["share"]

    def q(key):
        return escape(quotes[key]["text"], quote=False)

    order = mine["2024"]["ranked"] + ["Other countries"]
    first = m25["rows_2024_first"]
    mine_rows = [row(c_, [f'{mp["rows_2024"][c_]:,}', f'{mp["rows_2025"][c_]:,}', pct(s24[c_]), f'{first[c_]:,}']) for c_ in order]
    mine_rows.append(row("World (rounded)", [f'{mp["world_2024"]:,}', f'{mp["world_2025"]:,}', "100%", f'{m25["world_2024_first"]:,}']))

    history_rows = []
    for y in sorted(hist):
        h = hist[y]
        history_rows.append(row(y, [pct(h["mine"]), pct(h["smelter"]) if h["smelter"] is not None else "not published",
                                    f'{h["mine_world"] / 1000:.1f}', f'{h["smelter_world"] / 1000:.1f}' if h["smelter_world"] else "",
                                    LABELS[h["source"]]]))

    smelter_rows = [row(c_, [f'{smi["rows"][c_]:,}', pct_cell(sm["shares_2022"][c_]),
                             f'{il["refined_rows"][c_]:,}' if c_ in il["refined_rows"] else "not shown"]) for c_ in sm["ranked_2022"][:12]]
    smelter_rows.append(row("World, published total", [f'{smi["world"]:,}', "100%", "not stated"]))
    smelter_rows.append(row("Sum of the country rows", [f'{sm["rows_sum_2022"]:,}', pct(sm["rows_sum_2022"] / smi["world"]), ""]))

    def exposure_cell(t, market):
        m = t["markets"][market]
        if m["tonnes"] < SMALL:
            return "under 10,000 t"
        text = "own exporter" if m["from_world_leader"] is None else pct_cell(m["from_world_leader"])
        if m["largest_supplier"] != t["leader"]:
            text += f' ({m["largest_supplier"]} {pct(m["largest_supplier_share"])})'
        return text

    exposure_rows = [row(f'{trade[k]["label"]} ({", ".join(c_[:4] + "." + c_[4:] for c_ in trade[k]["codes"])})',
                         [kt(trade[k]["world_tonnes"]), f'{trade[k]["leader"]} {pct(trade[k]["leader_share"])}']
                         + [exposure_cell(trade[k], m) for m in MARKETS]) for k in STAGES]
    code_rows = []
    for k, text in CODES.items():
        t = trade[k]
        codes = ", ".join(c_[:4] + "." + c_[4:] for c_ in t["codes"])
        code_rows.append("<tr>" + f'<th scope="row">{codes}</th><td>{escape(t["label"])}</td>'
                         + f'<td class="n">{kt(t["world_tonnes_base_year"])}</td><td class="n">{kt(t["world_tonnes"])}</td>'
                         + f'<td class="n">{escape(t["leader"])} {pct(t["leader_share"])}</td><td>{escape(text)}</td></tr>')
    byp_rows = [
        ("Gallium", "Mainly alumina refining; also zinc processing", f'{by["gallium_2024"]["world"] / 1000:,.0f} t (primary, low purity)', pct(r["byproducts"]["gallium_china_2024"])),
        ("Indium", "Mostly zinc ore (sphalerite)", f'{by["indium_2024"]["world"]:,} t (refinery)', pct(r["byproducts"]["indium_china_2024"])),
        ("Cadmium", "Zinc ores and concentrates", f'{by["cadmium_2024"]["world"]:,} t (refinery)', pct(r["byproducts"]["cadmium_china_2024"])),
        ("Germanium", "Zinc residues and coal ash", "no USGS world estimate", "see the germanium study"),
    ]
    byp_rows = ["<tr>" + f'<th scope="row">{a_}</th><td>{b_}</td><td class="n">{c_}</td><td class="n">{d_}</td></tr>' for a_, b_, c_, d_ in byp_rows]
    forecast_rows = [
        ("ILZSG, 19 October 2026", "Refined zinc balance", "2026 and 2027", f'Deficit of {-ilf["balance_kt"]["2026"]} kt, then surplus of {ilf["balance_kt"]["2027"]} kt'),
        ("ILZSG, same", "Output of zinc in concentrate", "2026 and 2027", f'{ilf["mine_mt"]["2026"]:.2f} Mt, then {ilf["mine_mt"]["2027"]:.2f} Mt'),
        ("ILZSG, same", "Refined zinc output", "2026", f'{ilf["refined_mt"]["2026"]:.2f} Mt: up {pct(ilf["china_refined_growth_2026"], 1)} in China, down {pct(-ilf["outside_china_refined_growth_2026"])} elsewhere'),
        ("Australian Government, September 2026", "Output of zinc in concentrate", "2025 to 2031", f'{rq["mine_kt"]["2025"] / 1000:.1f} Mt to {rq["mine_kt"]["2031"] / 1000:.1f} Mt'),
        ("Australian Government, same", "Refined output against consumption", "2031", f'{rq["refined_kt"]["2031"] / 1000:.1f} Mt against {rq["consumption_kt"]["2031"] / 1000:.1f} Mt'),
    ]
    forecast_rows = ["<tr>" + f'<th scope="row">{escape(a_)}</th><td>{escape(b_)}</td><td class="n">{escape(c_)}</td><td>{escape(d_)}</td></tr>'
                     for a_, b_, c_, d_ in forecast_rows]

    tr = load(TRADE)
    tyear = tr["years"][-1]
    trade_rows = []
    for code, info in tr["codes"].items():
        item = tr["years_data"][str(tyear)][code]
        top = next(iter(item["exporters"]), None)
        name = {"USA": "United States"}.get(top["name"], top["name"]) if top else None
        lead = f'{name} · {top["share"]:.0%}' if top else "not available"
        cells = (f'{info["title"]} ({code})', f'USD {item["world_usd"] / 1e6:,.0f} million', lead, inputs["trade_boundaries"][code])
        trade_rows.append(f'<tr data-trade-code="{escape(code)}">' + "".join(f"<td>{escape(c_)}</td>" for c_ in cells) + "</tr>")

    c, u, a, s = (trade[k] for k in ("concentrate", "unwrought", "alloys", "scrap"))
    cm, um = c["markets"], u["markets"]
    sp = d["spain_mexico_2024"]
    values = {
        "title": escape(TITLE), "deck": escape(DECK), "date": inputs["version"], "trade_year": year, "base_year": base,
        "chart_stages": chart_stages(r["china_by_stage"], r["_stage_colours"]), "chart_markets": chart_markets(trade),
        "mine_rows": "\n".join(mine_rows), "history_rows": "\n".join(history_rows), "smelter_rows": "\n".join(smelter_rows),
        "exposure_rows": "\n".join(exposure_rows), "code_rows": "\n".join(code_rows), "byp_rows": "\n".join(byp_rows),
        "forecast_rows": "\n".join(forecast_rows), "trade_rows": "\n".join(trade_rows), "value_year": tyear,
        # mine output
        "world_24": f'{mp["world_2024"] / 1000:.1f}', "world_25": f'{mp["world_2025"] / 1000:.1f}', "cn": pct(s24["China"]),
        "pe": pct(s24["Peru"]), "au": pct(s24["Australia"]), "in_m": pct(s24["India"]), "mx": pct(s24["Mexico"]), "us_m": pct(s24["United States"]),
        "top5": pct(mine["top_five_2024"]), "cn_first": pct(mine["first_estimate_2024"]["share"]["China"]), "cn_23": pct(mine["2023"]["share"]["China"]),
        "pe_first": f'{first["Peru"] / 1000:.2f}', "pe_now": f'{mp["rows_2024"]["Peru"] / 1000:.2f}',
        "world_first": f'{m25["world_2024_first"] / 1000:.1f}', "il_conc": pct(il["china_concentrate_share"]),
        # smelting
        "sm_world": f'{smi["world"] / 1000:.1f}', "sm_rows": f'{sm["rows_sum_2022"] / 1000:.1f}', "cn_sm": pct(sm["china_2022"]),
        "cn_sm_rows": pct(sm["china_2022_on_row_sum"]), "cn_sm_t": f'{smi["rows"]["China"] / 1000:.2f}', "cn_prim": f'{smi["china_primary"] / 1000:.2f}',
        "cn_sec": f'{smi["china_secondary"] / 1000:.2f}', "cn_mine22": f'{smi["mine_china_2022"] / 1000:.2f}',
        "cn_ratio": f'{sm["china_primary_over_china_mine_2022"]:.1f}', "cn_mine22_sh": pct(sm["china_mine_2022"]),
        "kr_sm": pct(sm["shares_2022"]["South Korea"]), "in_sm": pct(sm["shares_2022"]["India"]), "jp_sm": pct(sm["shares_2022"]["Japan"]),
        "es_sm": pct(sm["shares_2022"]["Spain"]), "ca_sm": pct(sm["shares_2022"]["Canada"]), "es_sm_kt": f'{smi["rows"]["Spain"]:,}',
        "h00_m": pct(hist["2000"]["mine"]), "h00_s": pct(hist["2000"]["smelter"]), "h10_s": pct(hist["2010"]["smelter"]),
        "h15_s": pct(hist["2015"]["smelter"]), "h10_m": pct(hist["2010"]["mine"]), "h15_m": pct(hist["2015"]["mine"]),
        "il_cn": f'{il["refined_rows"]["China"]:,}', "il_kr": f'{il["refined_rows"]["South Korea"]:,}', "il_in": f'{il["refined_rows"]["India"]:,}',
        "il_cap": pct(il["china_capacity_share"]), "il_top10": pct(il["top10_refined_share"]), "il_capmt": f'{il["capacity_mt"]:.1f}', "il_util": pct(il["utilisation"], 1),
        "il_use": pct(il["china_usage_share"]), "il_use_kt": f'{il["china_usage_kt"]:,}', "il_sec": pct(il["secondary_share"]),
        "myb_net": f'{inputs["myb2022_china"]["net_refined_exports_t_2022"]:,}', "myb_net21": f'{inputs["myb2022_china"]["net_refined_imports_t_2021"]:,}',
        # concentrate
        "c_world": mt(c["world_tonnes"]), "c_world_base": mt(c["world_tonnes_base_year"]), "pe_c": pct(c["leader_share"]),
        "au_c": pct(c["exporter_shares"]["Australia"]), "us_c": pct(c["exporter_shares"]["United States"]), "mx_c": pct(c["exporter_shares"]["Mexico"]),
        "bo_c": pct(c["exporter_shares"]["Bolivia"]), "tr_c": pct(c["exporter_shares"]["Turkey"]),
        "cn_c": pct(c["importer_shares"]["China"]), "cn_c_base": pct(c["importer_shares_base_year"]["China"]),
        "kr_c": pct(c["importer_shares"]["South Korea"]), "es_c": pct(c["importer_shares"]["Spain"]), "jp_c": pct(c["importer_shares"]["Japan"]),
        "fi_c": pct(c["importer_shares"]["Finland"]), "be_c": pct(c["importer_shares"]["Belgium"]),
        "au_to_cn": pct(c["destinations"]["Australia"]["China"]), "pe_to_cn": pct(c["destinations"]["Peru"]["China"]),
        "cn_c_t": mt(c["markets"]["China"]["tonnes"], 2), "cn_c22": mt(d["china_conc_imports_2022_t"], 2),
        "cn_au": pct(cm["China"]["named"]["Australia"]), "cn_pe": pct(cm["China"]["named"]["Peru"]), "cn_kz": pct(cm["China"]["named"]["Kazakhstan"]),
        "kr_mx": pct(cm["South Korea"]["named"]["Mexico"]), "kr_au": pct(cm["South Korea"]["named"]["Australia"]), "kr_bo": pct(cm["South Korea"]["named"]["Bolivia"]),
        "jp_bo": pct(cm["Japan"]["named"]["Bolivia"]), "jp_mx": pct(cm["Japan"]["named"]["Mexico"]), "jp_au": pct(cm["Japan"]["named"]["Australia"]),
        "eu_pe": pct(cm["European Union"]["named"]["Peru"]), "eu_us": pct(cm["European Union"]["named"]["United States"]),
        "eu_tr": pct(cm["European Union"]["named"]["Turkey"]), "us_c_t": f'{cm["United States"]["tonnes"]:,}', "us_c_pe": pct(cm["United States"]["named"]["Peru"]),
        "in_c_t": f'{cm["India"]["tonnes"]:,}',
        "rq_au": pct(rq["map_2025_exporters"]["Australia"]), "rq_pe": pct(rq["map_2025_exporters"]["Peru"]), "rq_us": pct(rq["map_2025_exporters"]["United States"]),
        "rq_cn": pct(rq["map_2025_importers"]["China"]), "rq_kr": pct(rq["map_2025_importers"]["South Korea"]),
        "tr_ir_kt": kt(d["turkey_iran_t"]), "tr_ir_uv": f'{d["turkey_iran_usd_t"]:,.0f}', "c_low": pct(d["conc_low_share"]),
        "us_cx": f'{us["concentrate_exports_kt"]["2024"]:,}', "us_c_gross": mt(c["exporter_shares"]["United States"] * c["world_tonnes"], 2),
        # unwrought zinc
        "u_world": mt(u["world_tonnes"]), "u_world_base": mt(u["world_tonnes_base_year"]), "es_u": pct(u["leader_share"]),
        "ca_u": pct(u["exporter_shares"]["Canada"]), "kr_u": pct(u["exporter_shares"]["South Korea"]), "au_u": pct(u["exporter_shares"]["Australia"]),
        "pe_u": pct(u["exporter_shares"]["Peru"]), "u_hhi": f'{u["hhi"]:,}', "c_hhi": f'{c["hhi"]:,}', "ca_u_base": pct(u["exporter_shares_base_year"]["Canada"]),
        "cn_ux": pct(r["china_unwrought_export_share"], 1), "cn_u": pct(u["importer_shares"]["China"]), "cn_u_base": pct(u["importer_shares_base_year"]["China"]),
        "us_u": pct(u["importer_shares"]["United States"]),
        "us_ca": pct(um["United States"]["named"]["Canada"]), "us_mx": pct(um["United States"]["named"]["Mexico"]), "us_pe_u": pct(um["United States"]["named"]["Peru"]),
        "eu_pe_u": pct(um["European Union"]["named"]["Peru"]), "eu_no_u": pct(um["European Union"]["named"]["Norway"]),
        "kr_pe_u": pct(um["South Korea"]["named"]["Peru"]), "kr_es_u": pct(um["South Korea"]["named"]["Spain"]),
        "in_kr_u": pct(um["India"]["named"]["South Korea"]), "in_jp_u": pct(um["India"]["named"]["Japan"]),
        "cn_kz_u": pct(um["China"]["named"]["Kazakhstan"]), "cn_au_u": pct(um["China"]["named"]["Australia"]),
        "jp_u_t": f'{um["Japan"]["tonnes"]:,}', "jp_pe_u": pct(um["Japan"]["named"]["Peru"]),
        "sp_t": mt(sp["tonnes"], 2), "sp_uv": f'{sp["usd_per_t"]:,}', "left24": mt(d["left_out_t"][str(year)], 2), "left_base": mt(d["left_out_t"][str(base)], 2),
        "floor": f'{d["floor_usd_t"]:,.0f}', "lme_low": f'{d["lowest_lme_usd_t"]:,.0f}', "lme_low_year": d["lowest_lme_year"],
        "bf_lo": kt(d["burkina_t_min"]), "bf_hi": kt(d["burkina_t_max"]), "cu_lo": kt(d["cuba_t_min"]), "cu_hi": kt(d["cuba_t_max"]),
        "a_world": f'{a["world_tonnes"] / 1000:,.0f}', "be_a": pct(a["leader_share"]), "kr_a": pct(a["exporter_shares"]["South Korea"]),
        "s_world": f'{s["world_tonnes"] / 1000:,.0f}', "my_s": pct(s["leader_share"]), "in_s": pct(s["importer_shares"]["India"]),
        # by-products
        "ga_cn": pct(r["byproducts"]["gallium_china_2024"]), "ga_cn_t": f'{by["gallium_2024"]["China"] / 1000:,.0f}', "ga_w_t": f'{by["gallium_2024"]["world"] / 1000:,.0f}',
        "in_cn": pct(r["byproducts"]["indium_china_2024"]), "in_cn_t": f'{by["indium_2024"]["China"]:,}', "in_w_t": f'{by["indium_2024"]["world"]:,}',
        "cd_cn": pct(r["byproducts"]["cadmium_china_2024"]), "cd_kr": pct(r["byproducts"]["cadmium_korea_2024"]),
        "cd_cn_t": f'{by["cadmium_2024"]["China"]:,}', "cd_w_t": f'{by["cadmium_2024"]["world"]:,}', "us_cd": us["cadmium_from_tennessee_t_2025"],
        # outlook
        "il_def": -ilf["balance_kt"]["2026"], "il_sur": ilf["balance_kt"]["2027"], "il_m26": f'{ilf["mine_mt"]["2026"]:.2f}',
        "il_mg25": pct(ilf["mine_growth_2025"], 1), "il_r26": f'{ilf["refined_mt"]["2026"]:.2f}', "il_cn26": pct(ilf["china_refined_growth_2026"], 1),
        "il_d26": f'{ilf["demand_mt"]["2026"]:.2f}', "rq_m25": f'{rq["mine_kt"]["2025"] / 1000:.2f}', "rq_m31": f'{rq["mine_kt"]["2031"] / 1000:.1f}',
        "rq_r31": f'{rq["refined_kt"]["2031"] / 1000:.1f}', "rq_c31": f'{rq["consumption_kt"]["2031"] / 1000:.1f}', "rq_sec": rq["secondary_share_text"],
        # uses
        "fu_galv": pct(il["first_use"]["Galvanizing"]), "fu_alloy": pct(il["first_use"]["Zinc alloys"]), "fu_comp": pct(il["first_use"]["Zinc compounds"]),
        "fu_brass": pct(il["first_use"]["Brass and bronze"]), "fu_semi": pct(il["first_use"]["Zinc semi-manufactures"]),
        "eu_con": pct(il["end_use"]["Construction"]), "eu_tra": pct(il["end_use"]["Transport"]), "eu_inf": pct(il["end_use"]["Infrastructure"]),
        "eu_mach": pct(il["end_use"]["Industrial machinery"]), "eu_hh": pct(il["end_use"]["Household appliances"]),
        # United States and EU
        "us_nir24": pct(us["net_import_reliance_refined"]["2024"]), "us_nir25": pct(us["net_import_reliance_refined"]["2025"]),
        "us_ri24": us["refined_imports_kt"]["2024"], "us_ri25": us["refined_imports_kt"]["2025"], "us_mine24": us["mine_kt"]["2024"],
        "us_mine25": us["mine_kt"]["2025"], "us_ref": us["refined_kt"]["2024"], "us_cx22": us["concentrate_exports_2022_kt"],
        "us_cx_ca": pct(us["concentrate_export_destinations_2022"]["Canada"]), "us_cx_kr": pct(us["concentrate_export_destinations_2022"]["South Korea"]),
        "us_cx_cn": pct(us["concentrate_export_destinations_2022"]["China"]),
        "ec_sr": f'{eu["zinc_sr"]:.1f}', "ec_ei": f'{eu["zinc_ei"]:.1f}',
        "references": "\n".join(f'    <li><a href="{escape(s_["url"], quote=True)}">{escape(s_["title"])}</a> · {escape(s_["vintage"])}</li>' for s_ in src.values()),
    }
    values.update({"q_" + k: q(k) for k in quotes})
    values.update({"s_" + k: link(src, k, v) for k, v in LABELS.items()})
    eu_res, ei = eu_pack
    # China in 2022: the gap between primary smelter output and mine output, against the zinc in its concentrate imports (Modelled
    # on the company-reported grade range used for the EU), and its 2024 exports of zinc metal against its own 2022 smelter output
    ct = eu_res["content"]
    gap_t = (smi["china_primary"] - smi["mine_china_2022"]) * 1000
    imp_lo, imp_hi = d["china_conc_imports_2022_t"] * ct["grade_low"], d["china_conc_imports_2022_t"] * ct["grade_high"]
    if not imp_lo > gap_t:
        raise SystemExit("zinc page text no longer matches the data: China's concentrate imports of 2022 no longer cover the smelter-mine gap")
    cn_ux_t = r["china_unwrought_export_share"] * trade["unwrought"]["world_tonnes"]
    cn_ux_own = cn_ux_t / (smi["rows"]["China"] * 1000)
    if not cn_ux_own < 0.01:
        raise SystemExit("zinc page text no longer matches the data: China exported 1% or more of its smelter output (title)")
    top2 = []
    for m_ in MARKETS:
        s_ = sorted(trade["unwrought"]["markets"][m_]["named"].items(), key=lambda kv: -kv[1])[:2]
        top2.append(f'{s_[0][0]} and {s_[1][0]} ({"the EU" if m_ == "European Union" else m_})')
    values.update({"cn_gap": f"{gap_t / 1e6:.2f}", "cn_imp_zn_lo": f"{imp_lo / 1e6:.1f}", "cn_imp_zn_hi": f"{imp_hi / 1e6:.1f}",
                   "g_lo": pct(ct["grade_low"], 1), "g_hi": pct(ct["grade_high"], 1),
                   "cn_ux_t": f"{cn_ux_t / 1000:,.0f}", "cn_ux_own": pct(cn_ux_own, 1), "u_top2": ", ".join(top2[:-1]) + " and " + top2[-1]})
    values["date"] = VERSION
    values["europe_block"], _ = europe_section.render(eu_res, ei, {"cn": values["cn"], "cn_sm": values["cn_sm"]})
    values["references_eu"] = chr(10).join(f'    <li><a href="{escape(s_["url"], quote=True)}">{escape(s_["title"])}</a></li>'
                                         for s_ in ei["sources"].values())
    return Template(TEMPLATE.read_text(encoding="utf-8")).substitute(values)


COUNTRIES = ("China", "Peru", "Australia", "India", "Mexico", "United States", "Bolivia", "Kazakhstan", "Russia", "Sweden", "South Korea", "Japan",
             "Spain", "Canada", "Turkey", "Iran", "Belgium", "Finland", "Norway", "Netherlands", "Germany", "Brazil", "Malaysia", "Chile", "DR Congo",
             "South Africa", "Portugal", "Namibia", "Alaska", "Tennessee")


def page_checks(page):
    """The page as a reader sees it: no unfilled field, and no sentence that the site-wide check could read as a top miner's share.
    The site-wide check reads a country, then within a few words a share, then 'of ... mine/mining'. This check is stricter: in any
    sentence that holds a share and a mine word, every share that a country is followed by must be China's 34% of 2024, unless a year or
    the basis is named before the country."""
    if "<table" in page and page.count("<table") != page.count('<div class="table-wrap" tabindex="0" role="region"'):
        raise SystemExit("zinc page: a table is not wrapped in a labelled table-wrap")
    for cap in re.findall(r"<(?:caption|figcaption)[^>]*>(.*?)</(?:caption|figcaption)>", page, flags=re.S):
        if "Question:" not in cap:
            raise SystemExit("zinc page: a table or chart does not say the question it answers: " + re.sub(r"<[^>]+>", "", cap)[:120])
    for word in ("reviewer", " reader"):
        if word in re.sub(r"<[^>]+>", " ", page).lower():
            raise SystemExit(f"zinc page uses a word kept off the page: {word.strip()}")
    if re.search(r"\$[a-z_]", page):
        raise SystemExit("zinc page has an unfilled field: " + re.search(r"\$[a-z_]\w*", page).group(0))
    text = re.sub(r"<(script|style)\b.*?</\1>", " ", page, flags=re.S | re.I)
    text = re.sub(r"</(h\d|p|li|caption|figcaption|tr|td|th)>", ". ", text)   # block ends are sentence ends
    text = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", text))
    gap = r"[^.%/→·|]{0,30}?"
    for sent in re.split(r"(?<=[.;!?])\s", text):
        sl = sent.lower()
        if "%" not in sl or not re.search(r"\bmin(e|es|ed|ing)\b", sl):
            continue
        for country in COUNTRIES:
            rx = r"\b" + re.escape(country) + r"\b" + gap + r"(~|about |around |roughly )?\b(\d{1,3}(?:\.\d+)?)\s?%"
            for m in re.finditer(rx, sent):
                if country == TOP_MINER and abs(float(m.group(2)) - TOP_MINER_SHARE) <= 0.5:
                    continue
                before = sent[:m.start()]
                if re.search(r"\b(19|20)\d\d\b", before) or re.search(r"\b(on the|by gross weight|by weight|by value)\b", before.lower()):
                    continue
                if re.search(gap + r"\b(?:of\s+)?(?:the\s+)?(?:world\S*\s+|global\s+)?(?:\w+\s+)?(?:mine|mining|mined)\b", sent[m.end():m.end() + 60]):
                    raise SystemExit("zinc page: a sentence could read as a top-miner share: " + sent[:220])
                if re.search(r"\bmin(e|es|ed|ing)\b", sl) and country != TOP_MINER:
                    raise SystemExit("zinc page: a country share sits in a sentence with a mine word and no year before it: " + sent[:220])
    body = re.sub(r"<head>.*?</head>", " ", page, flags=re.S)
    body = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", re.sub(r"<(script|style).*?</\1>", " ", body, flags=re.S | re.I)))
    for word in ("dominat", "stranglehold", "weaponi", "crisis", "the world's", "—", "–"):
        if word in body.lower():
            raise SystemExit(f"zinc page uses a word or dash the house style excludes: {word}")


def europe_summary(res):
    """The European figures the page prints, in kilograms unless stated, for the evidence JSON."""
    G = res["groups"]
    return {
        "year": europe_section.YEAR, "months_2026": res["months_part"],
        "imports_kg": {g: G[g]["imp"] for g in G}, "exports_kg": {g: G[g]["exp"] for g in G},
        "china_share_of_imports": {g: G[g]["china"] for g in G},
        "leading_origins_2025": {g: [(o, round(s_, 4)) for o, s_, _ in G[g]["top"]] for g in G},
        "concentrate_content_kg_2025_modelled": res["content"],
        "usgs_eu_smelter_t": dict(zip(map(str, res["usgs"]["years"]), res["usgs"]["eu_total"])),
        "usgs_eu_mine_t": dict(zip(map(str, res["usgs"]["years"]), res["usgs"]["eu_mine"])),
        "metal_balance_kg": res["metal_balance"],
        "zinc_inside_hot_dip_steel_kg_2025_modelled": {"coated_steel_kg": res["inside"]["kg"], "china_kg": res["inside"]["cn_kg"],
                                                       "zinc_kg": res["inside"]["zn"], "zinc_china_kg": res["inside"]["zn_cn"],
                                                       "zinc_share_of_sheet": res["inside"]["scen"]},
        "goods_without_factor_2025": [{"goods": a, "why": b, "kg": c, "china_kg": d, "lines": f} for a, b, c, d, e, f in res["inside"]["gaps"]],
        "crosscheck": res["xcheck"],
    }


def build():
    inputs = load(INPUTS)
    results = evaluate(inputs)
    colours = results.pop("_stage_colours")
    ei = europe_section.load("europe_inputs.json")
    world = {"cn_mine": pct(results["mine"]["2024"]["share"]["China"]), "cn_sm": pct(results["smelter"]["china_2022"])}
    eu_res, _ = europe_section.evaluate(ei, world)
    europe_section.checks(eu_res, ei)
    page = render(inputs, {**results, "_stage_colours": colours}, (eu_res, ei))
    page_checks(page)
    t, m, sm = results["trade_by_weight"], results["mine"], results["smelter"]
    data = {
        "title": "Zinc chain", "h1": TITLE, "deck": DECK, "published": True, "version": VERSION,
        "question": "Where does the EU get its zinc, and how far does that supply depend on China?",
        "chokepoint": {
            "product": "Refined zinc · host of indium, cadmium and germanium", "stage": "Smelting", "mechanism": "capability",
            "physics": ("Concentrate is smelted into zinc metal; indium, cadmium and some germanium are recovered from smelter residues or not at all. "
                        f'China made {pct(sm["china_2022"])} of smelter output in 2022 and took {pct(t["concentrate"]["importer_shares"]["China"])} '
                        f'of traded concentrate by gross weight in {results["trade_year"]}, but shipped {pct(results["china_unwrought_export_share"], 1)} '
                        "of the unwrought zinc traded; gallium comes mainly from alumina refining, not zinc"),
            "holder": "China (smelting, concentrate imports and use) · Peru and Australia (concentrate exports)",
            "share": (f'{pct(sm["china_2022"])} of smelter output (2022, USGS); 49% of refined output (2023, ILZSG); '
                      f'{pct(t["concentrate"]["importer_shares"]["China"])} of concentrate imports by gross weight ({results["trade_year"]}, BACI); '
                      f'{pct(m["2024"]["share"]["China"])} of mine output (2024, USGS); indium {pct(results["byproducts"]["indium_china_2024"])} '
                      f'and cadmium {pct(results["byproducts"]["cadmium_china_2024"])} of refinery output (2024, USGS)'),
            "control": "—", "conf": "estimate",
        },
        "related": [{"href": "../germanium-chain/germanium-chain", "label": "Germanium chain"},
                    {"href": "../gallium-chain/gallium-chain", "label": "Gallium chain"},
                    {"href": "../copper-chain/copper-chain", "label": "Copper chain"},
                    {"href": "../steel-alloys-chain/steel-alloys-chain", "label": "Steel alloys chain"}],
        "sources": inputs["sources"],
        "inputs": {k: inputs[k] for k in inputs if k not in ("sources", "version", "note")},
        "results": results,
        "three_layers": europe_section.three_layers_block(eu_res),
        "europe": europe_summary(eu_res),
    }
    OUT.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
    ARTICLE.write_text(page, encoding="utf-8", newline="\n")
    print("wrote zinc_chain.json and zinc-chain.html: China %s of mine output (2024), %s of smelter output (2022), %s of concentrate imports (%s)"
          % (pct(m["2024"]["share"]["China"]), pct(sm["china_2022"]), pct(t["concentrate"]["importer_shares"]["China"]), results["trade_year"]))


if __name__ == "__main__":
    build()
