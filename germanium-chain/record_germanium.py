"""Build the static germanium study and its evidence JSON.

Inputs: evidence_inputs.json (USGS, British Geological Survey and European Commission figures and quotations, the
Chinese export-control texts, and the US Census and Eurostat records for the germanium tariff lines, transcribed and
checked 29 Nov 2026), article.html.in and out/germanium_trade.json (trade by value for the HS 811292 basket, written by
an earlier extract and left unchanged). No network access. Run from the repository root:
    python germanium-chain/record_germanium.py
"""
from __future__ import annotations

from html import escape
import json
from pathlib import Path
from string import Template

HERE = Path(__file__).resolve().parent
INPUTS = HERE / "evidence_inputs.json"
TEMPLATE = HERE / "article.html.in"
TRADE = HERE / "out" / "germanium_trade.json"
OUT = HERE / "out" / "germanium_chain.json"
ARTICLE = HERE / "germanium-chain.html"

TITLE = "Germanium output by country is estimated, not reported; in 2024 the EU imported it mainly from China, the United States from Germany and Belgium"
DECK = ("USGS has published no country estimate of germanium output since 2020, when it put China at 68%. For 2024 the British "
        "Geological Survey, which records only three producing countries, gives China 94%. By weight, China supplied 89% of the "
        "unwrought germanium the EU imported in 2024 and 17% of the germanium metal the United States imported.")
US_YEARS = ("2019", "2020", "2021", "2022", "2023", "2024", "2025", "2026")
EU_YEARS = ("2019", "2020", "2021", "2022", "2023", "2024", "2025")
BGS_YEARS = ("2019", "2020", "2021", "2022", "2023", "2024")
NAVY, TEAL, AMBER, GREY, INK, RULE = "#15323a", "#0e7c74", "#b7791f", "#aab5ba", "#1a1f24", "#e6e9e8"
FONT = "font-family:Inter,system-ui,Segoe UI,Arial,sans-serif"


def load(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def pct(x, places=0):
    return f"{100 * x:.{places}f}%"


def tonnes(kg, places=1):
    return f"{kg / 1000:,.{places}f}"


def row(label, cells, numeric=True):
    cls = ' class="n"' if numeric else ""
    return (f'<tr><th scope="row">{escape(str(label))}</th>'
            + "".join(f"<td{cls}>{escape(str(c))}</td>" for c in cells) + "</tr>")


def listing(names):
    return ", ".join(names[:-1]) + " and " + names[-1] if len(names) > 1 else names[0]


def us_filtered(rec):
    """US metal imports for one year with the low-value records removed (USGS excludes low unit-value shipments)."""
    kg, usd = dict(rec["by_country_kg"]), dict(rec["by_country_usd"])
    for e in rec["excluded_low_value_records"]:
        kg[e["country"]] -= e["kg"]
        usd[e["country"]] -= e["usd"]
    kg = {k: v for k, v in kg.items() if v > 0}
    return kg, usd


def evaluate(inputs):
    pr = inputs["production"]
    # USGS refinery production estimates (last published for 2020)
    ur = pr["usgs_refinery"]["years"]
    usgs = {}
    for y, r in ur.items():
        rows = r["China"] + r["Russia"] + r["Other"]
        if abs(rows / r["world"] - 1) > 0.015:
            raise SystemExit(f"germanium {y}: the USGS country rows do not add to the published world total")
        usgs[y] = {"china": r["China"], "world": r["world"], "china_share": r["China"] / rows}
    # BGS production of germanium metal: rows for three countries only
    bgs = {y: {"china": r["China"], "recorded": sum(r.values()), "china_share": r["China"] / sum(r.values()),
               "us": r["United States"], "russia": r["Russia"]} for y, r in pr["bgs"]["years"].items()}
    bgs_2123 = sum(bgs[y]["china"] for y in ("2021", "2022", "2023")) / sum(bgs[y]["recorded"] for y in ("2021", "2022", "2023"))
    ec = pr["ec_crm_2023"]
    cs = pr["china_company_statements"]
    companies_2023 = sum(v["2023"] for k, v in cs.items() if k != "source")
    companies_2022 = sum(v["2022"] for k, v in cs.items() if k != "source")
    lo, hi = pr["usgs_refinery"]["world_range_2023_kg"]

    ce = inputs["china_exports"]
    jas = ce["jan_sep"]
    exports = {"fall_2023_2025": 1 - jas["2025"] / jas["2023"], "fall_2023_2024": 1 - jas["2024"] / jas["2023"],
               "aug_nov_2023": sum(v for m, v in ce["monthly_2023"].items() if m <= "2023-11"),
               "full_2023": ce["full_year"]["2023"], "full_2022": ce["full_year"]["2022"]}

    # US imports of germanium metal: unwrought, powder, wrought (three ten-digit lines)
    usm = inputs["us_census_metal"]["years"]
    us = {}
    for y in US_YEARS:
        kg, usd = us_filtered(usm[y])
        tk, tu = sum(kg.values()), sum(usd.values())
        us[y] = {"kg": tk, "usd": tu, "unit_value": tu / tk, "china_share": kg.get("China", 0) / tk, "china_kg": kg.get("China", 0),
                 "shares": {c: v / tk for c, v in kg.items()}, "top": sorted(kg.items(), key=lambda kv: -kv[1])[:3],
                 "raw_kg": usm[y]["kg"], "excluded_kg": usm[y]["kg"] - tk, "months": usm[y]["months"]}
    period = ("2021", "2022", "2023", "2024")
    ptot = sum(us[y]["kg"] for y in period)
    usgs_src = inputs["usgs_us"]["import_sources_metal_2021_2024"]
    reproduced = {c: sum(us[y]["shares"].get(c, 0) * us[y]["kg"] for y in period) / ptot for c in usgs_src if c != "Other"}
    raw_china_2124 = sum(usm[y]["by_country_kg"].get("China", 0) for y in period) / sum(usm[y]["kg"] for y in period)
    usgs_tot = inputs["usgs_us"]["imports_metal_kg"]
    totals_gap = {y: us[y]["kg"] / usgs_tot[y] - 1 for y in period}
    monthly = inputs["us_census_metal"]["china_monthly_kg"]
    mon = {"aug_dec_2023": sum(v for m, v in monthly.items() if "2023-08" <= m <= "2023-12"),
           "oct_dec_2023": sum(v for m, v in monthly.items() if "2023-10" <= m <= "2023-12"),
           "aug_2023": monthly["2023-08"],
           "jan_apr_2025": sum(v for m, v in monthly.items() if "2025-01" <= m <= "2025-04"),
           "may_oct_2025": sum(v for m, v in monthly.items() if "2025-05" <= m <= "2025-10"),
           "nov_2025_may_2026": sum(v for m, v in monthly.items() if "2025-11" <= m <= "2026-05"),
           "jun_aug_2026": sum(v for m, v in monthly.items() if "2026-06" <= m <= "2026-08"),
           "year_2025": sum(v for m, v in monthly.items() if m.startswith("2025"))}
    basket = inputs["us_census_basket_8112_92_2024"]
    b_usd = sum(v["usd"] for v in basket.values())
    b_kg = sum(v["kg"] for v in basket.values())
    ge_lines = ("8112926000", "8112926500")
    us_basket = {"value_share": sum(basket[l]["usd"] for l in ge_lines) / b_usd, "weight_share": sum(basket[l]["kg"] for l in ge_lines) / b_kg}
    geo2 = inputs["us_census_geo2"]["2026"]
    low = {c: v for c, v in geo2["by_country_kg"].items() if v and geo2["by_country_usd"][c] / v < 100}
    geo2_r = {"usd": geo2["usd"], "canada_value_share": geo2["by_country_usd"]["Canada"] / geo2["usd"],
              "china_value_share": geo2["by_country_usd"].get("China", 0) / geo2["usd"],
              "low_value_kg": sum(low.values()), "low_value_countries": sorted(low, key=lambda c: -low[c])[:4],
              "canada_unit_value": geo2["by_country_usd"]["Canada"] / geo2["by_country_kg"]["Canada"]}

    eu_in = inputs["eu_comext"]
    eu = {}
    for y in EU_YEARS:
        r = eu_in["years"][y]
        by = r["by_partner_kg"]
        eu[y] = {"kg": r["extra_eu_kg"], "eur": r["extra_eu_eur"], "china_kg": by.get("China", 0), "china_share": by.get("China", 0) / r["extra_eu_kg"],
                 "unit_value": r["extra_eu_eur"] / r["extra_eu_kg"], "top": sorted(by.items(), key=lambda kv: -kv[1])[:3],
                 "shares": {c: v / r["extra_eu_kg"] for c, v in by.items()}}
    eb = eu_in["basket_811292_extra_eu"]["2024"]
    eu_basket = {"value_share": eu["2024"]["eur"] / eb["eur"], "weight_share": eu["2024"]["kg"] / eb["kg"]}
    ox = eu_in["oxide_28256000_extra_eu"]["2024"]
    eu_oxide = {"kg": ox["kg"], "unit_value": ox["eur"] / ox["kg"]}

    trade = load(TRADE)
    t24 = trade["years_data"]["2024"]["811292"]
    basket_world = {"world_usd": t24["world_usd"], "leader": t24["exporters"][0]["name"], "leader_share": t24["exporters"][0]["share"],
                    "exporters": [(e["name"], e["share"]) for e in t24["exporters"][:6]]}
    c = inputs["controls"]
    ecp = inputs["atlas_export_controls_page"]
    prices = inputs["usgs_us"]["price_metal_usd_kg"]

    checks = [
        (0.675 <= usgs["2020"]["china_share"] < 0.685, "USGS's 2020 estimate no longer gives China 68%"),
        (0.935 <= bgs["2024"]["china_share"] < 0.945, "the BGS 2024 figure no longer gives China 94% of the recorded rows"),
        (abs(bgs_2123 - ecp["bgs_germanium_share_2021_2023"]) < 0.005, "the BGS share for 2021-23 no longer matches the export-controls study"),
        (all(set(pr["bgs"]["years"][y]) == {"China", "Russia", "United States"} for y in BGS_YEARS), "BGS now records more than three countries"),
        (0.885 <= eu["2024"]["china_share"] < 0.895, "China's share of EU germanium imports in 2024 no longer rounds to 89%"),
        (0.165 <= us["2024"]["china_share"] < 0.175, "China's share of US germanium metal imports in 2024 no longer rounds to 17%"),
        ([k for k, _ in us["2024"]["top"][:2]] == ["Germany", "Belgium"] and (us["2024"]["shares"]["Germany"] + us["2024"]["shares"]["Belgium"]) > 0.75,
         "Germany and Belgium are no longer the two largest origins of US germanium metal imports in 2024"),
        (eu["2024"]["top"][0][0] == "China", "China is no longer the EU's largest supplier of unwrought germanium in 2024"),
        (all(abs(reproduced[k] - usgs_src[k]) < 0.015 for k in reproduced), "the filtered Census records no longer reproduce the USGS metal import sources for 2021-24"),
        (all(abs(g) < 0.03 for g in totals_gap.values()), "the filtered Census totals are no longer within 3% of the USGS import figures for 2021-24"),
        (raw_china_2124 > 0.5, "the unfiltered Census share of China for 2021-24 is no longer above half"),
        (companies_2023 > lo and companies_2023 < bgs["2023"]["china"] * 1000, "the two Chinese company statements no longer sit between the USGS lower bound and the BGS figure"),
        (0.78 < exports["fall_2023_2025"] < 0.8, "China's January-September exports no longer fell by about four-fifths from 2023 to 2025"),
        (mon["aug_2023"] > 1000 and mon["oct_dec_2023"] > 0 and mon["jan_apr_2025"] > 1000, "the US monthly record of China-origin germanium no longer reads as stated"),
        (mon["nov_2025_may_2026"] < 200 and mon["jun_aug_2026"] > 700, "the US record of China-origin germanium after the suspension no longer reads as stated"),
        (eu["2022"]["china_kg"] > eu["2023"]["china_kg"] < eu["2024"]["china_kg"] > eu["2025"]["china_kg"], "EU imports from China no longer fall, rise and fall as described"),
        (0.52 <= eu["2025"]["china_share"] < 0.54, "China's share of EU germanium imports in 2025 no longer rounds to 53%"),
        (us_basket["value_share"] < 0.5 and eu_basket["value_share"] < 0.25 and eu_basket["weight_share"] < 0.02, "germanium's share of the basket no longer reads as stated"),
        (eu_oxide["unit_value"] < 20, "the EU oxide line's unit value no longer rules out germanium dioxide as most of it"),
        (geo2_r["canada_value_share"] > 0.9 and geo2_r["low_value_kg"] > 150000, "the US germanium dioxide line no longer reads as stated"),
        (basket_world["leader"] == "China" and 0.28 < basket_world["leader_share"] < 0.3, "the basket's leading exporter by value has changed"),
        (us["2026"]["unit_value"] > us["2025"]["unit_value"] > us["2024"]["unit_value"] > us["2023"]["unit_value"], "US unit values no longer rise year by year"),
        (prices["2025"] / prices["2023"] > 2.9, "the USGS European price no longer nearly tripled from 2023 to 2025"),
        (c["no59"]["from"] == "2026-11-28" and c["no72"]["until"] == "2026-11-27", "the suspension notices no longer join without a gap"),
        (len(c["no23"]["germanium_items"]) == 6, "Announcement No. 23 no longer lists six germanium items"),
        (us["2025"]["china_kg"] > 1000, "US records no longer show over a tonne of China-origin germanium metal in 2025"),
    ]
    for ok, message in checks:
        if not ok:
            raise SystemExit("germanium page text no longer matches the data: " + message)
    return {"usgs_refinery": usgs, "bgs": bgs, "bgs_china_share_2021_2023": bgs_2123, "ec_processing_china_share_2016_2020": ec["global_supply"]["China"],
            "ec_eu_sourcing_china_2016_2020": ec["eu_sourcing"]["China"], "china_companies_2023_kg": companies_2023, "china_companies_2022_kg": companies_2022,
            "china_exports": exports, "us_metal_imports": us, "us_import_sources_reproduced_2021_2024": reproduced, "us_raw_china_share_2021_2024": raw_china_2124,
            "us_totals_gap_vs_usgs": totals_gap, "us_china_monthly": mon, "us_basket_2024": us_basket, "us_germanium_dioxide_2026": geo2_r,
            "eu_imports": eu, "eu_basket_2024": eu_basket, "eu_oxide_line_2024": eu_oxide, "basket_world_2024": basket_world}


def link(sources, key, label=None):
    s = sources[key]
    return f'<a href="{escape(s["url"], quote=True)}">{escape(label or s["title"])}</a>.'


def chart_shares(r):
    """China's share by measure: production estimates and each importer's records, labelled by basis."""
    rows = [
        ("Output, 2024 (BGS)", r["bgs"]["2024"]["china_share"], NAVY, "BGS, three countries recorded"),
        ("Processing, 2016-20 (EC)", r["ec_processing_china_share_2016_2020"], NAVY, "European Commission study"),
        ("Refinery output, 2020 (USGS)", r["usgs_refinery"]["2020"]["china_share"], NAVY, "USGS estimate, last published"),
        ("EU imports, 2024", r["eu_imports"]["2024"]["china_share"], TEAL, "Eurostat, unwrought and powders, by weight"),
        ("EU sourcing, 2016-20 (EC)", r["ec_eu_sourcing_china_2016_2020"], TEAL, "European Commission, own output plus imports"),
        ("US metal imports, 2024", r["us_metal_imports"]["2024"]["china_share"], TEAL, "US Census, by weight"),
        ("HS 811292 basket exports, 2024", r["basket_world_2024"]["leader_share"], GREY, "BACI, by value, not germanium alone"),
    ]
    left, plot, bar, step = 206, 260, 14, 24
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
    return (f'<svg viewBox="0 0 520 {y + 4}" role="img" aria-label="China\'s share of germanium by measure" '
            f'style="{FONT};font-size:12.5px">' + "".join(body) + "</svg>")


def render(inputs, r):
    src = inputs["sources"]
    q = {k: escape(v, quote=False) for k, v in inputs["quotes"].items()}
    pr, c, uu, ce = inputs["production"], inputs["controls"], inputs["usgs_us"], inputs["china_exports"]
    us, eu, ug, bg = r["us_metal_imports"], r["eu_imports"], r["usgs_refinery"], r["bgs"]
    ec = pr["ec_crm_2023"]
    cs = pr["china_company_statements"]
    ur = pr["usgs_refinery"]

    est_rows = []
    for y in ("2019", "2020"):
        rec = ur["years"][y]
        est_rows.append(row(f"USGS, {y}", ["refinery output, estimated, primary and secondary", f'{tonnes(rec["China"])}',
                                           f'Russia {tonnes(rec["Russia"], 0)}, others {tonnes(rec["Other"], 0)} (Belgium, Canada, Germany and others)',
                                           pct(ug[y]["china_share"])], numeric=False))
    w21 = ur["withdrawn_2021"]
    est_rows.append(row("USGS, 2021", ["first estimated in the 2022 summary, later “not available”", f'{tonnes(w21["China"])}',
                                       f'Russia {tonnes(w21["Russia"], 0)}, others {tonnes(w21["Other"], 0)}', "withdrawn"], numeric=False))
    est_rows.append(row("USGS, 2023", ["world output from industry reports, no country figures", "not given",
                                       f'world {tonnes(ur["world_range_2023_kg"][0], 0)} to {tonnes(ur["world_range_2023_kg"][1], 0)}', "not given"], numeric=False))
    for y in ("2021", "2022", "2023", "2024"):
        est_rows.append(row(f"BGS, {y}", ["production of germanium metal; rows for three countries", f'{bg[y]["china"]:.1f}',
                                          f'Russia {bg[y]["russia"]}, United States {bg[y]["us"]}; none for other countries', pct(bg[y]["china_share"])], numeric=False))
    est_rows.append(row("European Commission, 2016 to 2020", ["processing, five-year average", "not given",
                                                               ", ".join(f"{k} {pct(v)}" for k, v in list(ec["global_supply"].items())[1:]),
                                                               pct(ec["global_supply"]["China"])], numeric=False))
    est_rows.append(row("Chinese industry estimate, 2021", ["germanium metal, China only (Antaike, reported by USGS)", tonnes(pr["antaike_china_2021_kg"]), "—", "—"], numeric=False))
    est_rows.append(row("Two Chinese producers, 2023", ["germanium in products, company statements reported by USGS",
                                                        tonnes(r["china_companies_2023_kg"]), "—", "—"], numeric=False))

    series_rows = []
    for y in US_YEARS:
        e = eu.get(y)
        u = us[y]
        label = y if y != "2026" else "2026, January to September"
        price = uu["price_metal_usd_kg"].get(y)
        series_rows.append(row(label, [tonnes(e["kg"]) if e else "not yet published", pct(e["china_share"]) if e else "—",
                                       tonnes(u["kg"]), pct(u["china_share"]), f'{u["unit_value"]:,.0f}', f"{price:,}" if price else "—"]))

    def others(shares, n=2, skip="China"):
        top = sorted(((k, v) for k, v in shares.items() if k != skip), key=lambda kv: -kv[1])[:n]
        return ", ".join(f"{k} {pct(v)}" for k, v in top)

    market_rows = [
        row("United States", ["US Census, three ten-digit metal lines, by weight", "2024", f'{tonnes(us["2024"]["kg"])} t', pct(us["2024"]["china_share"]),
                              others(us["2024"]["shares"])]),
        row("European Union", ["Eurostat, CN 8112 92 95, by weight, imports from outside the EU", "2024", f'{tonnes(eu["2024"]["kg"])} t',
                               pct(eu["2024"]["china_share"]), others(eu["2024"]["shares"])]),
        row("European Union, all sourcing", ["European Commission, own output plus imports, five-year average", "2016 to 2020", "not given",
                                             pct(ec["eu_sourcing"]["China"]), ", ".join(f"{k} {pct(v)}" for k, v in list(ec["eu_sourcing"].items())[1:])]),
        row("Japan", ["not opened", "—", "—", "—", "—"]),
        row("South Korea", ["not opened", "—", "—", "—", "—"]),
        row("India", ["not opened", "—", "—", "—", "—"]),
        row("China", ["own producer", "—", "—", "own producer", "—"]),
    ]
    items = c["no23"]["germanium_items"]
    item_rows = "\n".join(f'<tr><td lang="zh">{escape(i["zh"])}</td><td>{escape(i["en"])}</td><td>{escape(", ".join(i["codes"]))}</td></tr>' for i in items)

    tr = load(TRADE)
    tyear = tr["years"][-1]
    trade_rows = []
    for code in tr["codes"]:
        item = tr["years_data"][str(tyear)][code]
        top = next(iter(item["exporters"]), None)
        lead = f'{top["name"]} · {top["share"]:.0%}' if top else "not available"
        cells = (f'Other metals of heading 81.12, unwrought, powders, waste and scrap ({code})', f'USD {item["world_usd"] / 1e6:,.0f} million', lead,
                 inputs["trade_boundaries"][code])
        trade_rows.append(f'<tr data-trade-code="{escape(code)}">' + "".join(f"<td>{escape(x)}</td>" for x in cells) + "</tr>")

    bw = r["basket_world_2024"]
    hubs = [(i + 1, n) for i, (n, _) in enumerate(bw["exporters"]) if n in ("Singapore", "China, Hong Kong SAR")]
    ordinal = {1: "first", 2: "second", 3: "third", 4: "fourth", 5: "fifth", 6: "sixth"}
    re_exporters = " ".join(f'{"Hong Kong" if n == "China, Hong Kong SAR" else n}, the {ordinal[i]} exporter of the basket by value in {tyear}, '
                            f'is named as a producer of none of its metals in the germanium sources read here.' for i, n in hubs)
    mon = r["us_china_monthly"]
    ex = r["china_exports"]
    g2 = r["us_germanium_dioxide_2026"]
    d23 = ce["destinations_2023"]
    values = {
        "title": escape(TITLE), "deck": escape(DECK), "date": inputs["version"],
        "chart_shares": chart_shares(r), "est_rows": "\n".join(est_rows), "series_rows": "\n".join(series_rows), "market_rows": "\n".join(market_rows),
        "item_rows": item_rows, "trade_rows": "\n".join(trade_rows), "value_year": tyear,
        "usgs20": pct(ug["2020"]["china_share"]), "usgs20_cn": f'{ur["years"]["2020"]["China"] / 1000:g}', "usgs20_w": tonnes(ur["years"]["2020"]["world"], 0),
        "usgs19": pct(ug["2019"]["china_share"]),
        "bgs24": pct(bg["2024"]["china_share"]), "bgs24_cn": f'{bg["2024"]["china"]:.0f}', "bgs21_cn": f'{bg["2021"]["china"]:.0f}', "bgs20_cn": f'{bg["2020"]["china"]:.0f}',
        "bgs24_us": f'{bg["2024"]["us"]}', "bgs24_ru": f'{bg["2024"]["russia"]}', "bgs2123": pct(r["bgs_china_share_2021_2023"]),
        "bgs_note": escape(pr["bgs"]["note_2018_2021"]),
        "ec_cn": pct(ec["global_supply"]["China"]), "ec_eu": pct(ec["eu_share_of_global_processing"]), "ec_src_cn": pct(ec["eu_sourcing"]["China"]),
        "ec_src_be": pct(ec["eu_sourcing"]["Belgium"]), "ec_src_de": pct(ec["eu_sourcing"]["Germany"]), "ec_ir": pct(ec["import_reliance"]), "ec_eol": pct(ec["eol_rir"]),
        "range_lo": tonnes(ur["world_range_2023_kg"][0], 0), "range_hi": tonnes(ur["world_range_2023_kg"][1], 0),
        "co23": tonnes(r["china_companies_2023_kg"]), "co22": tonnes(r["china_companies_2022_kg"]),
        "chihong_cap": tonnes(cs["Yunnan Chihong Zinc and Germanium"]["capacity_kg_yr"], 0), "antaike": tonnes(pr["antaike_china_2021_kg"], 0),
        "ru_cap1": tonnes(pr["russia_capacity_kg_yr"]["Germanium and Applications"], 0), "ru_cap2": tonnes(pr["russia_capacity_kg_yr"]["JSC Germanium"], 0),
        "zinc3": pct(pr["zinc_recovery_share"]), "scrap30": pct(pr["scrap_share_2020"]),
        "ex23": tonnes(ex["full_2023"]), "ex22": tonnes(ex["full_2022"]), "ex21": tonnes(ce["full_year"]["2021"]), "ex20": tonnes(ce["full_year"]["2020"]),
        "ex18": tonnes(ce["full_year"]["2018"]),
        "jas23": tonnes(ce["jan_sep"]["2023"]), "jas24": tonnes(ce["jan_sep"]["2024"]), "jas25": tonnes(ce["jan_sep"]["2025"]),
        "jas23_old": tonnes(ce["jan_sep_2023_earlier_estimate"]), "ex_fall": pct(ex["fall_2023_2025"]),
        "d23": ", ".join(f"{k} {pct(v)}" for k, v in d23.items()),
        "us_cn": pct(us["2024"]["china_share"]), "us_t": tonnes(us["2024"]["kg"]), "us_de": pct(us["2024"]["shares"]["Germany"]),
        "us_be": pct(us["2024"]["shares"]["Belgium"]), "us_cn_23": pct(us["2023"]["china_share"]), "us_cn_25": pct(us["2025"]["china_share"]),
        "us_cn_26": pct(us["2026"]["china_share"]), "us_t_25": tonnes(us["2025"]["kg"]), "us_t_26": tonnes(us["2026"]["kg"]), "us_t_23": tonnes(us["2023"]["kg"]),
        "us_uv_23": f'{us["2023"]["unit_value"]:,.0f}', "us_uv_26": f'{us["2026"]["unit_value"]:,.0f}',
        "us_top26": listing([n for n, _ in us["2026"]["top"]]),
        "rep_cn": pct(r["us_import_sources_reproduced_2021_2024"]["China"]), "rep_be": pct(r["us_import_sources_reproduced_2021_2024"]["Belgium"]),
        "rep_de": pct(r["us_import_sources_reproduced_2021_2024"]["Germany"]), "raw_cn": pct(r["us_raw_china_share_2021_2024"]),
        "usgs_cn": pct(uu["import_sources_metal_2021_2024"]["China"]), "usgs_be": pct(uu["import_sources_metal_2021_2024"]["Belgium"]),
        "usgs_de": pct(uu["import_sources_metal_2021_2024"]["Germany"]),
        "comb_be": pct(uu["import_sources_combined_2021_2024"]["Belgium"]), "comb_cn": pct(uu["import_sources_combined_2021_2024"]["China"]),
        "comb_ca": pct(uu["import_sources_combined_2021_2024"]["Canada"]), "comb_de": pct(uu["import_sources_combined_2021_2024"]["Germany"]),
        "ox_be": pct(uu["import_sources_dioxide_2021_2024"]["Belgium"]), "ox_ca": pct(uu["import_sources_dioxide_2021_2024"]["Canada"]),
        "excl_21": tonnes(us["2021"]["excluded_kg"]), "raw_21": tonnes(us["2021"]["raw_kg"]),
        "lowv": f'{inputs["us_census_metal"]["low_value_threshold_usd_per_kg"]:,}',
        "eu_cn": pct(eu["2024"]["china_share"]), "eu_t": tonnes(eu["2024"]["kg"]), "eu_cn_25": pct(eu["2025"]["china_share"]), "eu_t_25": tonnes(eu["2025"]["kg"]),
        "eu_cn_23": pct(eu["2023"]["china_share"]), "eu_cn_19": pct(eu["2019"]["china_share"]),
        "eu_cn_22_t": tonnes(eu["2022"]["china_kg"]), "eu_cn_23_t": tonnes(eu["2023"]["china_kg"]), "eu_cn_24_t": tonnes(eu["2024"]["china_kg"]),
        "eu_cn_25_t": tonnes(eu["2025"]["china_kg"]), "eu_uv_23": f'{eu["2023"]["unit_value"]:,.0f}', "eu_uv_25": f'{eu["2025"]["unit_value"]:,.0f}',
        "eu_others_25": listing([f"{k} ({pct(v)})" for k, v in sorted(((k, v) for k, v in eu["2025"]["shares"].items() if k != "China"), key=lambda kv: -kv[1])[:2]]).replace("United States", "the United States"),
        "mon_aug23": f'{mon["aug_2023"]:,}', "mon_oct_dec23": f'{mon["oct_dec_2023"]:,}', "mon_25a": f'{mon["jan_apr_2025"]:,}', "mon_25b": f'{mon["may_oct_2025"]:,}',
        "mon_lull": f'{mon["nov_2025_may_2026"]:,}', "mon_26": f'{mon["jun_aug_2026"]:,}', "us_cn_kg_25": f'{us["2025"]["china_kg"]:,}',
        "p_m_23": f'{uu["price_metal_usd_kg"]["2023"]:,}', "p_m_25": f'{uu["price_metal_usd_kg"]["2025"]:,}',
        "p_o_23": f'{uu["price_dioxide_usd_kg"]["2023"]:,}', "p_o_25": f'{uu["price_dioxide_usd_kg"]["2025"]:,}',
        "stock_disp": f'{uu["stockpile_fy2025"]["potential_disposals_gross_kg"]:,}',
        "usgs_imp_25": tonnes(uu["imports_metal_kg"]["2025"], 0), "usgs_imp_24": tonnes(uu["imports_metal_kg"]["2024"], 0),
        "g2_m": f'{g2["usd"] / 1e6:,.0f}', "g2_ca": pct(g2["canada_value_share"]), "g2_low_t": tonnes(g2["low_value_kg"], 0),
        "g2_low_c": listing([n for n in g2["low_value_countries"]]), "g2_cn": pct(g2["china_value_share"], 1),
        "us_basket": pct(r["us_basket_2024"]["value_share"]), "us_basket_w": pct(r["us_basket_2024"]["weight_share"], 1),
        "eu_basket": pct(r["eu_basket_2024"]["value_share"]), "eu_basket_w": pct(r["eu_basket_2024"]["weight_share"], 1),
        "eu_ox_t": f'{r["eu_oxide_line_2024"]["kg"] / 1e6:,.1f}', "eu_ox_uv": f'{r["eu_oxide_line_2024"]["unit_value"]:.0f}',
        "basket_usd": f'{bw["world_usd"] / 1e6:,.0f}', "basket_cn": pct(bw["leader_share"]), "re_exporters": re_exporters,
        "no23_purpose": escape(c["no23"]["purpose_clause"]), "no23_purpose_en": escape(c["no23"]["purpose_clause_en"]),
        "no23_clause": escape(c["no23"]["licence_clause"]), "no23_clause_en": escape(c["no23"]["licence_clause_en"]),
        "no23_force": escape(c["no23"]["in_force_clause"]),
        "no46_c1": escape(c["no46"]["clause1"]), "no46_c1_en": escape(c["no46"]["clause1_en"].rstrip(".;")),
        "no46_c2": escape(c["no46"]["clause2"]), "no46_c2_en": escape(c["no46"]["clause2_en"].rstrip(".;")),
        "no72": escape(c["no72"]["text"]), "no72_en": escape(c["no72"]["text_en"].rstrip(".;")), "no59": escape(c["no59"]["text"]), "no59_en": escape(c["no59"]["text_en"].rstrip(".;")),
        "ec_bgs": pct(inputs["atlas_export_controls_page"]["bgs_germanium_share_2021_2023"]),
        "ec_comb_cn": pct(inputs["atlas_export_controls_page"]["eu_china_share_before_combined"]),
        "references": "\n".join(f'    <li><a href="{escape(s["url"], quote=True)}">{escape(s["title"])}</a> · {escape(s["vintage"])}</li>' for s in src.values()),
    }
    values.update({"q_" + k: v for k, v in q.items()})
    labels = {"mcs2026_germanium": "USGS, germanium, 2026 edition", "mcs2025_germanium": "USGS, germanium, 2025 edition",
              "mcs2024_germanium": "USGS, germanium, 2024 edition", "mcs2023_germanium": "USGS, germanium, 2023 edition",
              "mcs2022_germanium": "USGS, germanium, 2022 edition", "myb2023_germanium": "USGS Minerals Yearbook 2023, germanium",
              "myb2021_germanium": "USGS Minerals Yearbook 2021, germanium", "myb2020_germanium": "USGS Minerals Yearbook 2020, germanium",
              "bgs_wms": "British Geological Survey, World Mineral Statistics", "ec_crm_2023": "European Commission, critical raw materials study 2023",
              "mofcom_2023_23": "MOFCOM and GAC, Announcement 2023 No. 23", "mofcom_2024_46": "MOFCOM, Announcement 2024 No. 46",
              "mofcom_2025_72": "MOFCOM, Announcement 2025 No. 72", "mofcom_2026_59": "MOFCOM, Announcement 2026 No. 59",
              "mofcom_2026_list": "MOFCOM, 2026 announcements", "census": "US Census Bureau", "comext": "Eurostat Comext",
              "wco_2017_ch81": "WCO, HS 2017, Chapter 81", "wco_2022_ch81": "WCO, HS 2022, Chapter 81", "baci": "CEPII BACI V202601"}
    values.update({"s_" + k: link(src, k, v) for k, v in labels.items()})
    return Template(TEMPLATE.read_text(encoding="utf-8")).substitute(values)


def build():
    inputs = load(INPUTS)
    results = evaluate(inputs)
    bg, ug, e, u = results["bgs"], results["usgs_refinery"], results["eu_imports"], results["us_metal_imports"]
    lo, hi = inputs["production"]["usgs_refinery"]["world_range_2023_kg"]
    data = {
        "title": "Germanium", "h1": TITLE, "deck": DECK, "published": True, "version": inputs["version"],
        "chokepoint": {
            "product": "Germanium metal and compounds (fibre optics, infrared optics, space solar cells)",
            "stage": "By-product recovery from zinc residues and coal ash, and refining",
            "mechanism": "byproduct",
            "physics": (f'Recovered from zinc-refining residues and coal fly ash. Most producers do not publish output: USGS has given no country estimate '
                        f'since 2020 and put world output at {lo / 1000:.0f} to {hi / 1000:.0f} t in 2023, from industry reports. In 2023 two Chinese producers '
                        f'reported {results["china_companies_2023_kg"] / 1000:.1f} t of germanium in products (company statements)'),
            "holder": "China",
            "share": (f'Estimates of output: {pct(ug["2020"]["china_share"])} (USGS, 2020) to {pct(bg["2024"]["china_share"])} (BGS, 2024, three countries recorded); '
                      f'{pct(e["2024"]["china_share"])} of EU and {pct(u["2024"]["china_share"])} of US germanium metal imports by weight (2024)'),
            "control": "Licence required since 1 Aug 2023; US refusal in principle suspended to 27 Jan 2027",
            "conf": "estimate",
        },
        "sources": inputs["sources"],
        "inputs": {k: inputs[k] for k in inputs if k not in ("sources", "version", "note")},
        "results": results,
    }
    OUT.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
    ARTICLE.write_text(render(inputs, results), encoding="utf-8", newline="\n")
    print("wrote germanium_chain.json and germanium-chain.html: China %s (USGS 2020) to %s (BGS 2024) of output; %s of EU and %s of US imports by weight (2024)"
          % (pct(ug["2020"]["china_share"]), pct(bg["2024"]["china_share"]), pct(e["2024"]["china_share"]), pct(u["2024"]["china_share"])))


if __name__ == "__main__":
    build()
