"""Build the static lead study and its evidence JSON.

Inputs: evidence_inputs.json (source tables and quotations transcribed and checked on 30 Nov 2026), article.html.in,
out/lead_exposure.json (trade by weight and each market's suppliers, written by extract_exposure.py) and
out/lead_trade.json (trade by value, written earlier by extract_baci.py and not rewritten). No network access.
Run from the repository root:
    python lead-chain/record_lead.py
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
EXPOSURE = HERE / "out" / "lead_exposure.json"
TRADE = HERE / "out" / "lead_trade.json"
OUT = HERE / "out" / "lead_chain.json"
ARTICLE = HERE / "lead-chain.html"

TITLE = "Recycled lead was 62% of refined output in 2022; China made 66% of the primary metal and took about half of traded concentrate in 2024"
DECK = ("In 2024 China mined 42% of lead. Most refined lead is made from scrap, and that secondary output is "
        "spread across many countries. Primary refining from ore is not: China made two thirds of it in 2022, and in 2024 it took 45% to 50% "
        "of the ore and concentrate traded by gross weight. The recycling loop also crosses borders: the United States, which has made no "
        "primary lead since 2013, shipped 49% of the spent batteries traded by weight in 2024.")
MARKETS = ("United States", "European Union", "Japan", "South Korea", "India", "China")
STAGES = ("concentrate", "unwrought", "refined", "scrap", "batteries")   # rows of the exposure table, in the order of the chain
CODES = {  # what each customs category holds
    "concentrate": "Lead ores and concentrates of every grade. Recorded by gross weight, not lead content; silver in them is not recorded.",
    "unwrought": "All unwrought lead: refined lead, antimonial lead (7801.91) and other alloys and unrefined lead.",
    "refined": "Unwrought lead of at least 99.9% purity, from primary and secondary refineries alike; customs does not separate the two.",
    "scrap": "Lead waste and scrap, including scrap from lead-acid batteries that has been taken apart.",
    "batteries": "Spent cells, batteries and accumulators of every chemistry, whole, and their waste and scrap. Gross weight; lead content not recorded.",
}
EU_MEMBERS = ("Austria", "Belgium", "Bulgaria", "Croatia", "Cyprus", "Czechia", "Denmark", "Estonia", "Finland", "France", "Germany", "Greece",
              "Hungary", "Ireland", "Italy", "Latvia", "Lithuania", "Luxembourg", "Malta", "Netherlands", "Poland", "Portugal", "Romania",
              "Slovakia", "Slovenia", "Spain", "Sweden")
SMALL = 10000          # a market importing less than this many tonnes of a form is shown as such, without shares
TOP_MINER, TOP_MINER_SHARE = "China", 42   # USGS 2026 edition, 2024: 1,940 of 4,600 thousand tonnes (and 1,900 of 4,500 in 2025)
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


def mt(x, places=2):
    return f"{x / 1e6:.{places}f}"


def kt(x):
    return f"{x / 1000:,.0f}"


def row(label, cells, numeric=True):
    cls = ' class="n"' if numeric else ""
    return (f'<tr><th scope="row">{escape(str(label))}</th>'
            + "".join(f"<td{cls}>{escape(str(c))}</td>" for c in cells) + "</tr>")


def table_shares(rows, world, name, tolerance=0.01):
    """Shares of a published world total. The tolerance allows for the rounding of that total."""
    if abs(sum(rows.values()) / world - 1) > tolerance:
        raise SystemExit(f"lead: the {name} country rows do not add to the published world total")
    ranked = sorted((k for k in rows if k != "Other countries"), key=rows.get, reverse=True)
    return {"world": world, "ranked": ranked, "share": {k: v / world for k, v in rows.items()}}


def evaluate(inputs):
    mp, m25 = inputs["mine_production"], inputs["mcs2025_tables"]
    mine24 = table_shares(mp["rows_2024"], mp["world_2024"], "2024 mine")
    mine25 = table_shares(mp["rows_2025"], mp["world_2025"], "2025 mine")
    mine23 = table_shares(m25["rows_2023"], m25["world_2023"], "2023 mine")
    first24 = table_shares(m25["rows_2024_first"], m25["world_2024_first"], "2024 first-estimate mine")
    s24 = mine24["share"]
    mine = {"2024": mine24, "2025e": mine25, "2023": mine23, "first_estimate_2024": first24,
            "top_five_2024": sum(s24[k] for k in mine24["ranked"][:5])}

    # refinery output 2022, primary and secondary (USGS yearbook table 14)
    rf = inputs["refinery_2022"]
    rows = rf["rows"]
    sums = {k: sum(r.get(k, 0) or 0 for r in rows.values()) for k in ("primary", "secondary", "undifferentiated")}
    total = {c: sum(v or 0 for v in r.values()) for c, r in rows.items()}
    for k in ("primary", "secondary"):
        if abs(sums[k] / rf["world_" + k] - 1) > 0.01:
            raise SystemExit(f"lead: the 2022 {k} refinery rows do not add to the published total")
    if abs(sum(total.values()) / rf["world"] - 1) > 0.01:
        raise SystemExit("lead: the 2022 refinery rows do not add to the published grand total")
    split = {c: r for c, r in rows.items() if "undifferentiated" not in r and (r.get("secondary") or r.get("primary"))}
    majority_secondary = sorted(c for c, r in split.items() if (r.get("secondary") or 0) > (r.get("primary") or 0))
    secondary_only = sorted(c for c, r in split.items() if (r.get("secondary") or 0) > 0 and not r.get("primary"))
    ranked = sorted(total, key=total.get, reverse=True)
    refinery = {
        "rows_sum": sums, "ranked": ranked, "total": total,
        "secondary_share_world": rf["world_secondary"] / rf["world"],
        "secondary_share_split": rf["world_secondary"] / (rf["world_secondary"] + rf["world_primary"]),
        "china_total": total["China"] / rf["world"], "china_primary": rows["China"]["primary"] / rf["world_primary"],
        "china_secondary": rows["China"]["secondary"] / rf["world_secondary"],
        "china_secondary_own": rows["China"]["secondary"] / total["China"],
        "secondary_world_shares": {c: (r.get("secondary") or 0) / rf["world_secondary"] for c, r in rows.items()},
        "primary_world_shares": {c: (r.get("primary") or 0) / rf["world_primary"] for c, r in rows.items()},
        "own_secondary_share": {c: (r.get("secondary") or 0) / total[c] for c, r in split.items() if total[c]},
        "n_split": len(split), "n_majority_secondary": len(majority_secondary), "n_secondary_only": len(secondary_only),
        "china_primary_over_china_mine": rows["China"]["primary"] / rf["mine_china_2022"],
        "china_mine_2022": rf["mine_china_2022"] / rf["mine_world_2022"],
    }
    refinery["top_two_primary"] = sorted(refinery["primary_world_shares"], key=refinery["primary_world_shares"].get, reverse=True)[:3]

    hist = {}
    for y, r in inputs["history"]["years"].items():
        hist[y] = {"mine": r["mine_china"] / r["mine_world"], "primary": r["ref_china_primary"] / r["ref_world_primary"],
                   "secondary": r["ref_china_secondary"] / r["ref_world_secondary"], "refined": r["ref_china"] / r["ref_world"],
                   "world_secondary": r["ref_world_secondary"] / r["ref_world"], "source": r["source"]}
    hist["2024"] = {"mine": s24["China"], "primary": None, "secondary": None, "refined": None, "world_secondary": None, "source": "mcs2026"}

    il = inputs["ilzsg_2025"]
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
    series, left, low = exposure["series"], exposure["left_out"], exposure["concentrate_low"]
    prices = inputs["prices"]
    lme = prices["lme_cents_lb"]
    low_price_year = min(lme, key=lme.get)
    sy = series[year]["concentrate"]
    cuba = [x for y in ("2018", "2019", "2020", "2021", "2022") for x in left[y]["largest"] if x["exporter"] == "Cuba" and x["importer"] == "China"]
    defects = {
        "left_out_t": {y: v["tonnes_by_heading"] for y, v in left.items()},
        "lowest_lme_year": low_price_year, "lowest_lme_usd_t": lme[low_price_year] / 100 * LB_PER_T,
        "metal_floor": exposure["floors_usd_per_t"]["7801"], "scrap_floor": exposure["floors_usd_per_t"]["7802"],
        "battery_floor": exposure["floors_usd_per_t"]["8548"], "conc_low": exposure["concentrate_low_usd_per_t"],
        "spent_battery_low_usd_t": prices["spent_battery_cents_lb_2019"][0] / 100 * LB_PER_T,
        "conc_low_share": low[year]["share_of_world"], "conc_low_t": low[year]["tonnes"],
        "peru_china_t": sy["peru_to_china_t"], "peru_china_uv": sy["peru_to_china_usd_t"], "peru_other_uv": sy["peru_other_usd_t"],
        "peru_china_uv_by_year": {y: series[y]["concentrate"]["peru_to_china_usd_t"] for y in series},
        "peru_exports_t": sy["peru_exports_t"],
        "china_conc_without_peru": sy["china_import_share_without_peru_china"], "peru_without": sy["peru_export_share_without_peru_china"],
        "cuba_t_min": min(x["tonnes"] for x in cuba), "cuba_t_max": max(x["tonnes"] for x in cuba),
        "cuba_uv_max": max(x["usd_per_t"] for x in cuba),
        "scrap_left": [x for y in ("2020", "2021", "2022", "2023") for x in left[y]["largest"] if x["code"] == "780200" and x["importer"] == "India"],
    }
    png = [x for x in defects["scrap_left"] if x["exporter"] == "Papua New Guinea"]
    moz = [x for x in defects["scrap_left"] if x["exporter"] == "Mozambique"]
    defects.update({"png_max_t": max(x["tonnes"] for x in png), "png_max_uv": max(x["usd_per_t"] for x in png),
                    "moz_min_t": min(x["tonnes"] for x in moz), "moz_max_t": max(x["tonnes"] for x in moz)})

    c, u, f, s, b = (trade[k] for k in ("concentrate", "unwrought", "refined", "scrap", "batteries"))
    china_unwrought_export = series[year]["unwrought"]["china_export_share"]
    us = inputs["united_states"]
    modelled_lead_t = us["spent_sli_exported_units"]["2022"] * us["lead_per_battery_kg_2019"] / 1000
    modelled = {"spent_sli_lead_t_2022": modelled_lead_t, "share_of_us_secondary_2022": modelled_lead_t / us["secondary_t_2022"],
                "assumption": "every exported spent SLI battery held the 2019 North American average of 8.34 kg of lead"}
    bis = inputs["bismuth"]
    stages = [
        ("Lead in concentrate, 2024", s24["China"], "USGS", NAVY),
        ("Primary refined output, 2022", refinery["china_primary"], "USGS", NAVY),
        ("Secondary refined output, 2022", refinery["china_secondary"], "USGS", NAVY),
        ("All refined output, 2025", il["china_refined_share"], "ILZSG", NAVY),
        ("Ore and concentrate imports by gross weight, 2024 (HS 2607)", c["importer_shares"]["China"], "BACI", TEAL),
        ("Unwrought lead imports by weight, 2024 (HS 7801)", u["importer_shares"]["China"], "BACI", TEAL),
        ("Unwrought lead exports by weight, 2024 (HS 7801)", china_unwrought_export, "BACI", TEAL),
        ("Spent battery imports by gross weight, 2024 (HS 8548.10)", series[year]["batteries"]["china_imports_t"] / series[year]["batteries"]["world_tonnes"], "BACI", TEAL),
        ("Use of refined lead, 2025", il["china_use_share"], "ILZSG", AMBER),
        ("Bismuth refinery output, 2025", bis["china_share_2025_text"], "USGS", GREY),
    ]
    um, cm, bm, fm = u["markets"], c["markets"], b["markets"], f["markets"]

    eu = inputs["eu"]
    ilf = inputs["ilzsg_forecast"]
    checks = [
        (mine24["ranked"][0] == TOP_MINER and round(100 * s24["China"]) == TOP_MINER_SHARE and round(100 * mine25["share"]["China"]) == TOP_MINER_SHARE,
         "China's 2024 or 2025 share of mine output is no longer 42%"),
        (mine24["ranked"][:5] == ["China", "Australia", "United States", "Peru", "Russia"] and round(100 * mine["top_five_2024"]) == 71,
         "the five largest producers of 2024 or their 71% have changed"),
        (round(100 * s24["Australia"]) == 10 and round(100 * s24["United States"]) == 7 and round(100 * s24["Peru"]) == 6,
         "the 2024 shares of Australia, the United States or Peru have changed"),
        (mine25["ranked"][:3] == ["China", "Australia", "Peru"], "the 2025 order of China, Australia and Peru has changed"),
        (round(100 * first24["share"]["China"]) == 44 and round(100 * mine23["share"]["China"]) == 45, "the earlier China shares have changed"),
        (round(100 * refinery["secondary_share_world"]) == 62 and round(100 * refinery["secondary_share_split"]) == 64,
         "the 2022 secondary share no longer reads 62% (64% of output with a known split)"),
        (round(100 * refinery["china_primary"]) == 66 and round(100 * refinery["china_secondary"]) == 33 and round(100 * refinery["china_total"]) == 44,
         "China's 2022 primary, secondary or total refined shares have changed"),
        (round(100 * refinery["secondary_world_shares"]["United States"]) == 14 and round(100 * refinery["secondary_world_shares"]["India"]) == 10,
         "the US or Indian share of secondary output has changed"),
        (ranked[:4] == ["China", "United States", "India", "South Korea"], "the order of the largest refiners of 2022 has changed"),
        (refinery["n_split"] == 53 and refinery["n_majority_secondary"] == 47
         and sorted(set(split) - set(majority_secondary)) == ["Australia", "Bulgaria", "China", "Kazakhstan", "North Korea", "South Korea"],
         "the count of countries whose refined output is mostly secondary has changed"),
        (round(refinery["china_primary_over_china_mine"], 2) == 1.44, "China's primary refined output is no longer 1.44 times its mine output"),
        (round(100 * hist["2000"]["primary"]) == 31 and round(100 * hist["2010"]["primary"]) == 67 and round(100 * hist["2000"]["mine"]) == 21
         and round(100 * hist["2000"]["secondary"]) == 3 and round(100 * hist["2000"]["world_secondary"]) == 46, "the refinery history has changed"),
        (il_rank[:4] == ["China", "India", "United States", "South Korea"], "the ILZSG 2025 order of refiners has changed"),
        (c["leader"] == "United States" and round(100 * c["leader_share"]) == 16 and round(100 * c["exporter_shares"]["Peru"]) == 13
         and round(100 * c["exporter_shares"]["Russia"]) == 13 and round(100 * c["exporter_shares"]["Australia"]) == 9,
         "the concentrate exporters no longer read as the page states"),
        (round(100 * c["importer_shares"]["China"]) == 50 and round(100 * defects["china_conc_without_peru"]) == 45
         and round(100 * c["importer_shares_base_year"]["China"]) == 42 and round(100 * c["importer_shares"]["South Korea"]) == 17,
         "the concentrate importers no longer read as the page states"),
        (defects["peru_china_uv"] < 600 < defects["peru_other_uv"] / 3 and max(defects["peru_china_uv_by_year"][y] for y in ("2022", "2023", "2024")) < 600
         and min(defects["peru_china_uv_by_year"][y] for y in ("2017", "2018", "2019", "2020")) > 1600,
         "the Peru to China unit values no longer read as the page states"),
        (cm["China"]["largest_supplier"] == "Russia" and cm["South Korea"]["largest_supplier"] == "Australia"
         and cm["Japan"]["largest_supplier"] == "United States" and cm["European Union"]["largest_supplier"] == "United States"
         and cm["India"]["tonnes"] < SMALL and cm["United States"]["named"]["Canada"] > 0.9, "the concentrate suppliers of the six markets have changed"),
        (c["destinations"]["Russia"]["China"] > 0.9 and round(100 * c["destinations"]["Peru"]["China"]) == 72, "the destinations of Russian or Peruvian concentrate have changed"),
        (u["leader"] == "India" and round(100 * u["leader_share"]) == 11 and u["hhi"] < 500 and f["leader"] == "India" and round(100 * f["leader_share"]) == 13,
         "the unwrought or refined lead exporters have changed"),
        (round(100 * china_unwrought_export) == 2 and round(100 * series["2023"]["unwrought"]["china_export_share"]) == 6
         and round(100 * u["importer_shares"]["China"]) == 6, "China's unwrought lead trade no longer reads as the page states"),
        (um["United States"]["largest_supplier"] == "Canada" and um["South Korea"]["largest_supplier"] == "India"
         and um["India"]["largest_supplier"] == "South Korea" and um["European Union"]["largest_supplier"] == "United Kingdom"
         and um["China"]["largest_supplier"] == "Malaysia" and um["Japan"]["largest_supplier"] == "Australia",
         "the unwrought lead suppliers of the six markets have changed"),
        (abs(um["United States"]["named"]["Canada"] - us["refined_import_sources_2021_24"]["Canada"]) < 0.08,
         "BACI and USGS no longer agree on US imports of lead metal from Canada within 8 points"),
        (fm["China"]["largest_supplier"] == "Singapore" and f["destinations"]["India"]["Singapore"] > 0.4, "the Singapore re-export pattern has changed"),
        (b["leader"] == "United States" and round(100 * b["leader_share"]) == 49 and round(100 * b["destinations"]["United States"]["Mexico"]) == 49
         and round(100 * b["destinations"]["United States"]["South Korea"]) == 37 and round(100 * bm["South Korea"]["from_world_leader"]) == 74
         and b["importer_shares"]["China"] < 0.001, "the spent battery trade no longer reads as the page states"),
        (s["leader"] == "France" and round(100 * s["importer_shares"]["India"]) == 33, "the lead scrap trade has changed"),
        (defects["metal_floor"] < defects["lowest_lme_usd_t"] / 2 and defects["battery_floor"] < defects["spent_battery_low_usd_t"] / 3,
         "a unit-value floor is no longer below the price it is set against"),
        (defects["cuba_uv_max"] < defects["metal_floor"] and "Cuba" not in inputs["refinery_2022"]["rows"], "the Cuba to China flows no longer read as the page states"),
        (round(modelled["spent_sli_lead_t_2022"] / 1000) == 258 and round(100 * modelled["share_of_us_secondary_2022"]) == 26, "the modelled lead in exported batteries has changed"),
        (eu["lead_sr"] < eu["sr_threshold"], "lead's EU supply risk is no longer below the threshold"),
        (ilf["balance_kt"]["2026"] > 0 and ilf["balance_kt"]["2027"] > ilf["balance_kt"]["2026"], "the ILZSG balance no longer reads as two surpluses"),
        (round(100 * us["net_import_reliance"]["2024"]) == 27 and round(100 * us["net_import_reliance"]["2025"]) == 33, "US net import reliance has changed"),
        (round(100 * bis["china_2024"] / bis["world_2024"]) == 86, "the bismuth table has changed"),
    ]
    for ok, message in checks:
        if not ok:
            raise SystemExit("lead page text no longer matches the data: " + message)
    return {"trade_year": int(year), "base_year": int(base), "mine": mine, "refinery_2022": refinery, "history": hist, "ilzsg_rank_2025": il_rank,
            "trade_by_weight": trade, "trade_defects": defects, "china_unwrought_export_share": china_unwrought_export, "modelled": modelled,
            "china_by_stage": [{"stage": a_, "share": v, "source": src} for a_, v, src, _ in stages],
            "_stage_colours": [col for *_, col in stages]}


def link(sources, key, label=None):
    s = sources[key]
    return f'<a href="{escape(s["url"], quote=True)}">{escape(label or s["title"])}</a>.'


def bar(x, y, w, h, fill, title):
    w = max(w, 1.0)
    r = min(3, w / 2)
    d = f"M{x} {y}h{w - r:.1f}a{r} {r} 0 0 1 {r} {r}v{h - 2 * r:.1f}a{r} {r} 0 0 1 -{r} {r}h-{w - r:.1f}z"
    return f'<path d="{d}" fill="{fill}"><title>{escape(title)}</title></path>'


def rect(x, y, w, h, fill, title):
    return f'<rect x="{x:.1f}" y="{y}" width="{max(w, 0.5):.1f}" height="{h}" fill="{fill}"><title>{escape(title)}</title></rect>'


def chart_label(x):
    """Bar-end label: one decimal below 10%, so that small shares keep their size."""
    return pct_cell(x) if x >= 0.1 or x < 0.001 else pct(x, 1)


def chart_stages(stages, colours):
    """China's share at each stage, one bar per stage, label above the bar."""
    left, plot, h, y = 6, 420, 14, 6
    body = []
    for s, colour in zip(stages, colours):
        body.append(f'<text x="{left}" y="{y + 11}" fill="{INK}">{escape(s["stage"])} ({escape(s["source"])})</text>')
        y += 16
        w = s["share"] * plot
        body.append(bar(left, y, w, h, colour, f'{s["stage"]}, {s["source"]}: China {chart_label(s["share"])}.'))
        body.append(f'<text x="{left + max(w, 1) + 6:.1f}" y="{y + 11}" fill="{INK}" font-weight="600">{chart_label(s["share"])}</text>')
        y += h + 12
    return (f'<svg viewBox="0 0 520 {y}" role="img" aria-label="China\'s share at each stage of the lead chain" style="{FONT};font-size:12.5px">'
            + "".join(body) + "</svg>")


def chart_refiners(inputs, ref):
    """Refined output of the twelve largest producers of 2022, primary and secondary stacked, total at the bar end."""
    rows = inputs["refinery_2022"]["rows"]
    left, plot, h, step = 112, 330, 14, 21
    top = ref["ranked"][:12]
    scale = plot / max(ref["total"][c] for c in top)
    body, y = [], 30
    body.append(f'<rect x="{left}" y="6" width="10" height="10" fill="{NAVY}"/><text x="{left + 14}" y="15" fill="{INK}">Primary (from ore)</text>')
    body.append(f'<rect x="{left + 140}" y="6" width="10" height="10" fill="{TEAL}"/><text x="{left + 154}" y="15" fill="{INK}">Secondary (from scrap)</text>')
    body.append(f'<rect x="{left + 300}" y="6" width="10" height="10" fill="{GREY}"/><text x="{left + 314}" y="15" fill="{INK}">Not split</text>')
    for c in top:
        r = rows[c]
        x = left
        body.append(f'<text x="{left - 8}" y="{y + 11}" fill="{INK}" text-anchor="end">{escape(c)}</text>')
        for kind, colour in (("primary", NAVY), ("secondary", TEAL), ("undifferentiated", GREY)):
            v = r.get(kind) or 0
            if v:
                body.append(rect(x, y, v * scale, h, colour, f"{c}, 2022: {kind} {v / 1000:,.0f} thousand tonnes."))
                x += v * scale
        body.append(f'<text x="{x + 6:.1f}" y="{y + 11}" fill="{INK}" font-weight="600">{ref["total"][c] / 1000:,.0f}</text>')
        y += step
    return (f'<svg viewBox="0 0 520 {y + 4}" role="img" aria-label="Refined lead output by country, 2022, primary and secondary" style="{FONT};font-size:12.5px">'
            f'<line x1="{left}" x2="{left}" y1="26" y2="{y}" stroke="{RULE}"/>' + "".join(body) + "</svg>")


def chart_markets(trade):
    """Share of each market's imports, by weight, from the leading world exporter of three products."""
    left, plot, h, step, head = 118, 300, 14, 19, 26
    body, y = [], 4
    for key in ("concentrate", "refined", "batteries"):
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


LABELS = {"mcs2026": "USGS, lead, 2026 edition", "mcs2025": "USGS, lead, 2025 edition", "myb2022": "USGS Minerals Yearbook 2022, lead",
          "myb2019": "USGS Minerals Yearbook 2019, lead", "myb2017": "USGS Minerals Yearbook 2017", "myb2012": "USGS Minerals Yearbook 2012",
          "myb2003": "USGS Minerals Yearbook 2003", "mcs2026_bismuth": "USGS, bismuth, 2026 edition",
          "ilzsg_factbook": "ILZSG, World Lead Factbook 2026", "ilzsg_oct2026": "ILZSG, press release of 19 October 2026",
          "iea2026": "IEA, Global Critical Minerals Outlook 2026", "who_fact": "WHO, lead poisoning fact sheet, 10 June 2026",
          "who_ulab": "WHO, Recycling used lead-acid batteries, 2017", "basel": "Basel Convention, text and annexes",
          "ec_crm_2023": "European Commission, critical raw materials study 2023", "wco_ch26": "WCO, HS 2017, Chapter 26",
          "wco_ch78": "WCO, HS 2017, Chapter 78", "wco_ch85": "WCO, HS 2017, Chapter 85", "baci": "CEPII BACI V202601"}


def render(inputs, r):
    src, quotes = inputs["sources"], inputs["quotes"]
    mine, ref, hist, trade, d, mo = r["mine"], r["refinery_2022"], r["history"], r["trade_by_weight"], r["trade_defects"], r["modelled"]
    mp, m25, rf = inputs["mine_production"], inputs["mcs2025_tables"], inputs["refinery_2022"]
    il, ilf, us, eu, bis = (inputs[k] for k in ("ilzsg_2025", "ilzsg_forecast", "united_states", "eu", "bismuth"))
    year, base = r["trade_year"], r["base_year"]
    s24 = mine["2024"]["share"]

    def q(key):
        return escape(quotes[key]["text"], quote=False)

    order = mine["2024"]["ranked"] + ["Other countries"]
    first = m25["rows_2024_first"]
    mine_rows = [row(c_, [f'{mp["rows_2024"][c_]:,}', f'{mp["rows_2025"][c_]:,}', pct(s24[c_]), f'{first[c_]:,}']) for c_ in order]
    mine_rows.append(row("World (rounded)", [f'{mp["world_2024"]:,}', f'{mp["world_2025"]:,}', "100%", f'{m25["world_2024_first"]:,}']))

    rows = rf["rows"]
    ref_rows = []
    for c_ in ref["ranked"][:12]:
        rr = rows[c_]
        if "undifferentiated" in rr:
            cells = ["not split", "not split", kt(ref["total"][c_]), "not split", "", ""]
        else:
            cells = [kt(rr["primary"]) if rr.get("primary") else "none", kt(rr.get("secondary") or 0), kt(ref["total"][c_]), pct(ref["own_secondary_share"][c_]),
                     pct_cell(ref["primary_world_shares"][c_]) if rr.get("primary") else "none",
                     pct_cell(ref["secondary_world_shares"][c_])]
        cells.append(f'{il["refined_rows"][c_]:,}' if c_ in il["refined_rows"] else "not shown")
        ref_rows.append(row(c_, cells))
    ref_rows.append(row("World, published total", [kt(rf["world_primary"]), kt(rf["world_secondary"]), kt(rf["world"]),
                                                   pct(ref["secondary_share_world"]), "100%", "100%", "not stated"]))

    history_rows = []
    for y in sorted(hist):
        h = hist[y]
        cells = [pct(h["mine"])] + [pct(h[k]) if h[k] is not None else "not published" for k in ("primary", "secondary", "refined", "world_secondary")]
        history_rows.append(row(y, cells + [LABELS[h["source"]]]))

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
    use_rows = [row(k, [pct(v, 1)]) for k, v in il["use_by_sector"].items()]
    lab_rows = [row(k, [pct(v)]) for k, v in il["battery_share_of_use"].items()]
    forecast_rows = [
        ("ILZSG, 19 October 2026", "Refined lead balance", "2026 and 2027", f'Surplus of {ilf["balance_kt"]["2026"]} kt, then {ilf["balance_kt"]["2027"]} kt'),
        ("ILZSG, same", "Demand for refined lead", "2026 and 2027", f'{ilf["demand_mt"]["2026"]:.2f} Mt, then {ilf["demand_mt"]["2027"]:.2f} Mt'),
        ("ILZSG, same", "Refined lead supply", "2026 and 2027", f'{ilf["refined_mt"]["2026"]:.2f} Mt, then {ilf["refined_mt"]["2027"]:.2f} Mt'),
        ("ILZSG, same", "Mine supply of lead", "2026 and 2027", f'{ilf["mine_mt"]["2026"]:.2f} Mt (down {pct(-ilf["mine_growth"]["2026"], 1)}), then {ilf["mine_mt"]["2027"]:.2f} Mt'),
    ]
    forecast_rows = ["<tr>" + f'<th scope="row">{escape(a_)}</th><td>{escape(b_)}</td><td class="n">{escape(c_)}</td><td>{escape(d_)}</td></tr>'
                     for a_, b_, c_, d_ in forecast_rows]

    tr = load(TRADE)
    tyear = tr["years"][-1]
    trade_rows = []
    for code in tr["codes"]:
        item = tr["years_data"][str(tyear)][code]
        top = next(iter(item["exporters"]), None)
        name = {"USA": "United States", "Rep. of Korea": "South Korea", "Russian Federation": "Russia"}.get(top["name"], top["name"]) if top else None
        lead = f'{name} · {top["share"]:.0%}' if top else "not available"
        cells = (f'{inputs["trade_titles"][code]} ({code})', f'USD {item["world_usd"] / 1e6:,.0f} million', lead, inputs["trade_boundaries"][code])
        trade_rows.append(f'<tr data-trade-code="{escape(code)}">' + "".join(f"<td>{escape(c_)}</td>" for c_ in cells) + "</tr>")
    conc_value_leader = tr["years_data"][str(tyear)]["260700"]["exporters"][0]

    c, u, f, s, b = (trade[k] for k in ("concentrate", "unwrought", "refined", "scrap", "batteries"))
    cm, um, fm, bm, sm = (trade[k]["markets"] for k in ("concentrate", "unwrought", "refined", "batteries", "scrap"))
    values = {
        "title": escape(TITLE), "deck": escape(DECK), "date": inputs["version"], "trade_year": year, "base_year": base,
        "chart_stages": chart_stages(r["china_by_stage"], r["_stage_colours"]), "chart_markets": chart_markets(trade),
        "chart_refiners": chart_refiners(inputs, ref),
        "mine_rows": "\n".join(mine_rows), "history_rows": "\n".join(history_rows), "ref_rows": "\n".join(ref_rows),
        "exposure_rows": "\n".join(exposure_rows), "code_rows": "\n".join(code_rows), "use_rows": "\n".join(use_rows), "lab_rows": "\n".join(lab_rows),
        "forecast_rows": "\n".join(forecast_rows), "trade_rows": "\n".join(trade_rows), "value_year": tyear,
        # mine output
        "world_24": f'{mp["world_2024"] / 1000:.1f}', "world_25": f'{mp["world_2025"] / 1000:.1f}', "cn": pct(s24["China"]),
        "au": pct(s24["Australia"]), "us_m": pct(s24["United States"]), "pe": pct(s24["Peru"]), "ru": pct(s24["Russia"]),
        "mx": pct(s24["Mexico"]), "in_m": pct(s24["India"]), "top5": pct(mine["top_five_2024"]),
        "cn25": pct(mine["2025e"]["share"]["China"]), "au25": pct(mine["2025e"]["share"]["Australia"]), "pe25": pct(mine["2025e"]["share"]["Peru"]),
        "cn_first": pct(mine["first_estimate_2024"]["share"]["China"]), "cn_23": pct(mine["2023"]["share"]["China"]),
        "world_first": f'{m25["world_2024_first"] / 1000:.1f}', "mx_first": first["Mexico"], "mx_now": mp["rows_2024"]["Mexico"],
        "bo_first": first["Bolivia"], "bo_now": mp["rows_2024"]["Bolivia"], "au_first": first["Australia"], "au_now": mp["rows_2024"]["Australia"],
        "il_countries": il["countries_mining_2025"],
        # refining
        "rf_world": f'{rf["world"] / 1e6:.1f}', "rf_prim": f'{rf["world_primary"] / 1e6:.2f}', "rf_sec": f'{rf["world_secondary"] / 1e6:.2f}',
        "rf_und": kt(rf["world_undifferentiated"]), "sec_sh": pct(ref["secondary_share_world"]), "sec_sh_split": pct(ref["secondary_share_split"]),
        "n_split": ref["n_split"], "n_major": ref["n_majority_secondary"], "n_only": ref["n_secondary_only"],
        "cn_prim": pct(ref["china_primary"]), "cn_sec": pct(ref["china_secondary"]), "cn_tot": pct(ref["china_total"]),
        "cn_sec_own": pct(ref["china_secondary_own"]), "us_sec": pct(ref["secondary_world_shares"]["United States"]),
        "in_sec": pct(ref["secondary_world_shares"]["India"]), "kr_prim": pct(ref["primary_world_shares"]["South Korea"]),
        "cn_prim_t": f'{rows["China"]["primary"] / 1e6:.2f}', "cn_sec_t": f'{rows["China"]["secondary"] / 1e6:.2f}',
        "cn_mine22": f'{rf["mine_china_2022"] / 1e6:.2f}', "cn_ratio": f'{ref["china_primary_over_china_mine"]:.2f}',
        "cn_mine22_sh": pct(ref["china_mine_2022"]), "us_sec_t": f'{rows["United States"]["secondary"] / 1e6:.2f}',
        "h00_m": pct(hist["2000"]["mine"]), "h00_p": pct(hist["2000"]["primary"]), "h00_s": pct(hist["2000"]["secondary"]),
        "h00_w": pct(hist["2000"]["world_secondary"]), "h10_p": pct(hist["2010"]["primary"]), "h10_m": pct(hist["2010"]["mine"]),
        "h15_p": pct(hist["2015"]["primary"]), "h10_w": pct(hist["2010"]["world_secondary"]), "h15_w": pct(hist["2015"]["world_secondary"]),
        "il_cn": f'{il["refined_rows"]["China"] / 1000:.3f}', "il_in": f'{il["refined_rows"]["India"] / 1000:.3f}',
        "il_us": f'{il["refined_rows"]["United States"] / 1000:.3f}', "il_kr": f'{il["refined_rows"]["South Korea"]:,}',
        "il_use_cn": f'{il["china_use_kt"] / 1000:.2f}', "il_use_us": f'{il["us_use_kt"] / 1000:.2f}', "il_use_us_sh": pct(il["us_use_share"]),
        "il_use_in": f'{il["india_use_kt"] / 1000:.2f}',
        "il_am": pct(il["secondary_share_2025"]["the Americas"]), "il_eu": pct(il["secondary_share_2025"]["Europe"]), "il_as": pct(il["secondary_share_2025"]["Asia"]),
        # concentrate
        "c_world": mt(c["world_tonnes"]), "c_world_base": mt(c["world_tonnes_base_year"]), "us_c": pct(c["leader_share"]),
        "pe_c": pct(c["exporter_shares"]["Peru"]), "ru_c": pct(c["exporter_shares"]["Russia"]), "au_c": pct(c["exporter_shares"]["Australia"]),
        "mx_c": pct(c["exporter_shares"]["Mexico"]), "bo_c": pct(c["exporter_shares"]["Bolivia"]),
        "cn_c": pct(c["importer_shares"]["China"]), "cn_c_base": pct(c["importer_shares_base_year"]["China"]), "cn_c_wo": pct(d["china_conc_without_peru"]),
        "kr_c": pct(c["importer_shares"]["South Korea"]), "de_c": pct(c["importer_shares"]["Germany"]), "ca_c": pct(c["importer_shares"]["Canada"]),
        "ru_to_cn": pct(c["destinations"]["Russia"]["China"]), "pe_to_cn": pct(c["destinations"]["Peru"]["China"]),
        "us_to_ca": pct(c["destinations"]["United States"]["Canada"]), "us_to_cn": pct(c["destinations"]["United States"]["China"]),
        "au_to_kr": pct(c["destinations"]["Australia"]["South Korea"]), "au_to_cn": pct(c["destinations"]["Australia"]["China"]),
        "cn_c_t": mt(cm["China"]["tonnes"]), "cn_ru": pct(cm["China"]["named"]["Russia"]), "cn_pe": pct(cm["China"]["named"]["Peru"]),
        "cn_us": pct(cm["China"]["named"]["United States"]), "cn_au": pct(cm["China"]["named"]["Australia"]),
        "kr_au": pct(cm["South Korea"]["named"]["Australia"]), "kr_mx": pct(cm["South Korea"]["named"]["Mexico"]), "kr_pe": pct(cm["South Korea"]["named"]["Peru"]),
        "jp_us": pct(cm["Japan"]["named"]["United States"]), "jp_au": pct(cm["Japan"]["named"]["Australia"]),
        "eu_us": pct(cm["European Union"]["named"]["United States"]), "eu_za": pct(cm["European Union"]["named"]["South Africa"]),
        "eu_mk": pct(cm["European Union"]["suppliers"][1][1]), "eu_mk_name": cm["European Union"]["suppliers"][1][0],
        "us_c_t": f'{cm["United States"]["tonnes"]:,}', "us_c_ca": pct(cm["United States"]["named"]["Canada"]), "in_c_t": f'{cm["India"]["tonnes"]:,}',
        "us_c_gross": mt(c["leader_share"] * c["world_tonnes"]),
        "pe_cn_t": kt(d["peru_china_t"]), "pe_cn_uv": f'{d["peru_china_uv"]:,}', "pe_other_uv": f'{d["peru_other_uv"]:,}',
        "pe_uv_22": f'{d["peru_china_uv_by_year"]["2022"]:,}', "pe_uv_23": f'{d["peru_china_uv_by_year"]["2023"]:,}',
        "pe_uv_lo": f'{min(d["peru_china_uv_by_year"][y] for y in ("2017", "2018", "2019", "2020")):,}',
        "pe_uv_hi": f'{max(d["peru_china_uv_by_year"][y] for y in ("2017", "2018", "2019", "2020")):,}',
        "pe_x_t": kt(d["peru_exports_t"]), "pe_wo": pct(d["peru_without"]), "conc_low": f'{d["conc_low"]:,.0f}', "c_low": pct(d["conc_low_share"]),
        "pe_mine": mp["rows_2024"]["Peru"],
        "val_lead": {"USA": "the United States"}.get(conc_value_leader["name"], conc_value_leader["name"]), "val_lead_sh": pct(conc_value_leader["share"]),
        "il_c_cn": pct(il["conc_imports_china"]["2025"]), "il_c_kr": pct(il["conc_imports_korea"]["2025"]), "il_c_pe": pct(il["conc_exports_peru"]["2025"]),
        "il_c_au": pct(il["conc_exports_2025"]["Australia"]), "il_c_mx": pct(il["conc_exports_2025"]["Mexico"]), "il_c_us": pct(il["conc_exports_2025"]["United States"]),
        "il_c_ru": pct(il["conc_exports_2025"]["Russia"]),
        # unwrought and refined lead
        "u_world": mt(u["world_tonnes"]), "u_world_base": mt(u["world_tonnes_base_year"]), "in_u": pct(u["leader_share"]),
        "kr_u": pct(u["exporter_shares"]["South Korea"]), "au_u": pct(u["exporter_shares"]["Australia"]), "my_u": pct(u["exporter_shares"]["Malaysia"]),
        "u_hhi": f'{u["hhi"]:,}', "c_hhi": f'{c["hhi"]:,}', "f_world": mt(f["world_tonnes"]), "in_f": pct(f["leader_share"]), "kr_f": pct(f["exporter_shares"]["South Korea"]),
        "cn_ux": pct(r["china_unwrought_export_share"], 1), "cn_ux23": pct(load(EXPOSURE)["series"]["2023"]["unwrought"]["china_export_share"]),
        "cn_u": pct(u["importer_shares"]["China"]), "us_u": pct(u["importer_shares"]["United States"]), "in_um": pct(u["importer_shares"]["India"]),
        "us_fm": pct(f["importer_shares"]["United States"]), "sg_fm": pct(f["importer_shares"]["Singapore"]), "vn_fm": pct(f["importer_shares"]["Vietnam"]),
        "us_ca": pct(um["United States"]["named"]["Canada"]), "us_mx": pct(um["United States"]["named"]["Mexico"]),
        "us_kr": pct(um["United States"]["named"]["South Korea"]), "us_au": pct(um["United States"]["named"]["Australia"]),
        "kr_in": pct(um["South Korea"]["named"]["India"]), "in_kr": pct(um["India"]["named"]["South Korea"]), "in_my": pct(um["India"]["named"]["Malaysia"]),
        "eu_uk": pct(um["European Union"]["named"]["United Kingdom"]), "cn_my": pct(um["China"]["named"]["Malaysia"]), "cn_sg": pct(um["China"]["named"]["Singapore"]),
        "cn_sg_f": pct(fm["China"]["named"]["Singapore"]), "in_to_sg": pct(f["destinations"]["India"]["Singapore"]),
        "jp_u_t": f'{um["Japan"]["tonnes"]:,}', "jp_au_u": pct(um["Japan"]["named"]["Australia"]), "jp_tw_u": pct(um["Japan"]["named"]["Taiwan"]),
        "metal_floor": f'{d["metal_floor"]:,.0f}', "lme_low": f'{d["lowest_lme_usd_t"]:,.0f}', "lme_low_year": d["lowest_lme_year"],
        "cu_lo": kt(d["cuba_t_min"]), "cu_hi": kt(d["cuba_t_max"]), "left_u24": kt(d["left_out_t"][str(year)]["7801"]),
        "il_imp_us": pct(il["refined_imports_us_share_2025"], 1), "il_exp_in": il["refined_exports_india_kt_2025"], "il_exp_top5": pct(il["refined_exports_top5_2025"]),
        # scrap and spent batteries
        "b_world": mt(b["world_tonnes"]), "b_world_base": mt(b["world_tonnes_base_year"]), "us_b": pct(b["leader_share"]),
        "us_b_base": pct(b["leader_share_base_year"]), "us_b_t": mt(b["leader_share"] * b["world_tonnes"]),
        "us_b_mx": pct(b["destinations"]["United States"]["Mexico"]), "us_b_kr": pct(b["destinations"]["United States"]["South Korea"]),
        "us_b_in": pct(b["destinations"]["United States"]["India"]), "kr_b": pct(b["importer_shares"]["South Korea"]),
        "mx_b": pct(b["importer_shares"]["Mexico"]), "in_b": pct(b["importer_shares"]["India"]),
        "kr_b_us": pct(bm["South Korea"]["from_world_leader"]), "in_b_us": pct(bm["India"]["from_world_leader"]), "eu_b_us": pct(bm["European Union"]["from_world_leader"]),
        "cn_b_t": f'{bm["China"]["tonnes"]:,}',
        "s_world": kt(s["world_tonnes"]), "fr_s": pct(s["leader_share"]), "us_s": pct(s["exporter_shares"]["United States"]), "in_s": pct(s["importer_shares"]["India"]),
        "es_s": pct(s["importer_shares"]["Spain"]), "in_s_us": pct(sm["India"]["named"]["United States"]),
        "scrap_floor": f'{d["scrap_floor"]:,.0f}', "spent_low": f'{d["spent_battery_low_usd_t"]:,.0f}',
        "png_t": kt(d["png_max_t"]), "png_uv": d["png_max_uv"], "moz_lo": kt(d["moz_min_t"]), "moz_hi": kt(d["moz_max_t"]),
        "sli_21": f'{us["spent_sli_exported_units"]["2021"] / 1e6:.1f}', "sli_22": f'{us["spent_sli_exported_units"]["2022"] / 1e6:.1f}',
        "sli_kg": us["lead_per_battery_kg_2019"], "mo_t": kt(mo["spent_sli_lead_t_2022"]), "mo_sh": pct(mo["share_of_us_secondary_2022"]),
        "us_sec22": f'{us["secondary_t_2022"] / 1e6:.2f}',
        # uses
        "lab": pct(il["use_by_sector"]["Lead-acid batteries"], 1), "lab_asia": pct(il["battery_makers_by_region"]["Asia"]),
        "lab_am": pct(il["battery_makers_by_region"]["the Americas"]), "lab_eu": pct(il["battery_makers_by_region"]["Europe"]),
        "sli_lo": il["lead_per_sli_kg"][0], "sli_hi": il["lead_per_sli_kg"][1], "us_lab24": pct(us["lab_share"]["2024_reported_mcs2025"]),
        "us_lab25": pct(us["lab_share"]["2025_apparent_mcs2026"]), "il_lab_us": pct(il["battery_share_of_use"]["United States"]),
        # by-products
        "bi_cn": pct(bis["china_share_2025_text"]), "bi_w": f'{bis["world_2025"]:,}', "bi_cn24": pct(bis["china_2024"] / bis["world_2024"]),
        # outlook
        "il_s26": ilf["balance_kt"]["2026"], "il_s27": ilf["balance_kt"]["2027"], "il_d26": f'{ilf["demand_mt"]["2026"]:.2f}',
        "il_m26": f'{ilf["mine_mt"]["2026"]:.2f}', "il_r26": f'{ilf["refined_mt"]["2026"]:.2f}',
        # United States and EU
        "us_nir24": pct(us["net_import_reliance"]["2024"]), "us_nir25": pct(us["net_import_reliance"]["2025"]),
        "us_ri24": us["refined_imports_kt"]["2024"], "us_ri25": us["refined_imports_kt"]["2025"], "us_sec24": f'{us["secondary_kt"]["2024"]:,}',
        "us_mine24": us["mine_kt"]["2024"], "us_cx24": us["concentrate_exports_kt"]["2024"], "us_ac24": f'{us["apparent_consumption_kt"]["2024"]:,}',
        "ec_sr": f'{eu["lead_sr"]:.1f}', "ec_ei": f'{eu["lead_ei"]:.1f}',
        "references": "\n".join(f'    <li><a href="{escape(s_["url"], quote=True)}">{escape(s_["title"])}</a> · {escape(s_["vintage"])}</li>' for s_ in src.values()),
    }
    values.update({"q_" + k: q(k) for k in quotes})
    values.update({"s_" + k: link(src, k, v) for k, v in LABELS.items()})
    return Template(TEMPLATE.read_text(encoding="utf-8")).substitute(values)


COUNTRIES = ("China", "Australia", "United States", "Peru", "Russia", "Mexico", "India", "Bolivia", "Iran", "Sweden", "Tajikistan", "Turkey",
             "South Korea", "Japan", "Germany", "Brazil", "United Kingdom", "Spain", "Canada", "Kazakhstan", "Malaysia", "Singapore", "Cuba",
             "Mozambique", "Papua New Guinea", "Myanmar", "Portugal", "Belgium", "France", "Netherlands", "Vietnam", "Bulgaria", "Poland",
             "Alaska", "Missouri", "Idaho", "Europe", "Asia", "Americas")


def page_checks(page):
    """The page as a reader sees it: no unfilled field, and no sentence that the site-wide check could read as a top miner's share.
    The site-wide check reads a country, then within a few words a share, then 'of ... mine/mining'. This check is stricter: in any
    sentence that holds a share and a mine word, every share that a country is followed by must be China's 42% of 2024 and 2025, unless a
    year or the basis is named before the country."""
    if re.search(r"\$[a-z_]", page):
        raise SystemExit("lead page has an unfilled field: " + re.search(r"\$[a-z_]\w*", page).group(0))
    text = re.sub(r"<(script|style)\b.*?</\1>", " ", page, flags=re.S | re.I)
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
                    raise SystemExit("lead page: a sentence could read as a top-miner share: " + sent[:220])
                if country != TOP_MINER:
                    raise SystemExit("lead page: a country share sits in a sentence with a mine word and no year before it: " + sent[:220])
    body = re.sub(r"<head>.*?</head>", " ", page, flags=re.S)
    body = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", re.sub(r"<(script|style).*?</\1>", " ", body, flags=re.S | re.I)))
    for word in ("dominat", "stranglehold", "weaponi", "crisis", "the world's", "—", "–"):
        if word in body.lower():
            raise SystemExit(f"lead page uses a word or dash the house style excludes: {word}")


def build():
    inputs = load(INPUTS)
    results = evaluate(inputs)
    colours = results.pop("_stage_colours")
    page = render(inputs, {**results, "_stage_colours": colours})
    page_checks(page)
    t, m, ref = results["trade_by_weight"], results["mine"], results["refinery_2022"]
    year = results["trade_year"]
    data = {
        "title": "Lead chain", "h1": TITLE, "deck": DECK, "published": True, "version": inputs["version"],
        "chokepoint": {
            "product": "Refined lead · lead-acid batteries", "stage": "Recycling loop (secondary refining)", "mechanism": "diffuse",
            "physics": (f'Secondary refining from scrap (in the United States mostly spent lead-acid batteries) made {pct(ref["secondary_share_world"])} of refined lead in 2022 '
                        f'and is spread across many countries (China {pct(ref["china_secondary"])}, United States {pct(ref["secondary_world_shares"]["United States"])}, '
                        f'India {pct(ref["secondary_world_shares"]["India"])}); primary refining from ore is not (China {pct(ref["china_primary"])}). '
                        f'Spent batteries cross borders: the United States shipped {pct(t["batteries"]["leader_share"])} of spent-battery exports by weight in {year}'),
            "holder": "Spread (secondary refining) · China (primary refining, concentrate imports and use) · United States (spent-battery exports)",
            "share": (f'Secondary {pct(ref["secondary_share_world"])} of refined output (2022, USGS; 55% to 70% in 2005 to 2025, ILZSG); '
                      f'China {pct(ref["china_secondary"])} of secondary and {pct(ref["china_primary"])} of primary refined output (2022, USGS); '
                      f'China {pct(m["2024"]["share"]["China"])} of mine output (2024, USGS); China {pct(t["concentrate"]["importer_shares"]["China"])} '
                      f'of concentrate imports by gross weight ({year}, BACI; {pct(results["trade_defects"]["china_conc_without_peru"])} without one low-priced flow); '
                      f'United States {pct(t["batteries"]["leader_share"])} of spent-battery exports by gross weight ({year}, BACI)'),
            "control": "—", "conf": "estimate",
        },
        "related": [{"href": "../zinc-chain/zinc-chain", "label": "Zinc chain"},
                    {"href": "../silver-chain/silver-chain", "label": "Silver chain"},
                    {"href": "../battery-chain/battery-chain", "label": "Lithium-ion battery chain"},
                    {"href": "../antimony-chain/antimony-chain", "label": "Antimony chain"}],
        "sources": inputs["sources"],
        "inputs": {k: inputs[k] for k in inputs if k not in ("sources", "version", "note")},
        "results": results,
    }
    OUT.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
    ARTICLE.write_text(page, encoding="utf-8", newline="\n")
    print("wrote lead_chain.json and lead-chain.html: secondary %s of refined output (2022); China %s of primary, %s of mine output (2024), %s of concentrate imports (%s)"
          % (pct(ref["secondary_share_world"]), pct(ref["china_primary"]), pct(m["2024"]["share"]["China"]),
             pct(t["concentrate"]["importer_shares"]["China"]), year))


if __name__ == "__main__":
    build()
